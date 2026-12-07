"""Model comparison levels: one `LevelPanel` per scoring level, and the reproduction gate.

Purpose: build the four panels the share-change model comparison scores — OEWS sector,
OEWS occupation (harmonized SOC units), the ten CPS groups, and CPS detailed occupations
(occ1990dd) — by calling the same aggregation code the era comparison uses, so the
project's own four scores scored through `model_comparison_core.score_periods` reproduce
the existing era tables. `reproduction_mismatches` asserts that they do.

Each builder merges the project's own scores itself and adds the external static
candidates it is given: `soc_candidates_df` keyed `OCC_CODE` (SOC 2018), and at the
detailed level `occ1990dd_candidates_df` keyed `occ1990dd`. SOC candidates are
aggregated exactly as the own scores are at every level.

Inputs (read-only; no file is written here):
  • data/output/occupation_composition_model_report.csv, occupation_dynamic_model_report.csv,
    bls_trends.csv, bls_sector_trends.csv, data/raw/anthropic_job_exposure.csv (optional)
  • data/output/bls_harmonized_trends.csv, soc_harmonization_units.csv
  • data/output/cps_group_trends.csv
  • seeds/cps_detailed_occupation_panel.csv and the occ1990dd bridge seeds
  • the existing era tables, for the reproduction gate
Outputs: `LevelPanel` objects and a mismatch DataFrame.
"""

import os
import warnings

import numpy as np
import pandas as pd

import composition_era_validation as era_validation
from composition_era_validation import (
    COVID_PERIODS,
    MINIMUM_CPS_GROUPS,
    MINIMUM_OCCUPATIONS,
    MINIMUM_SECTORS,
    MINIMUM_UNITS,
    cps_group_scores,
    discover_period_columns,
    is_ai_era,
    period_key,
    summarise_eras,
)
from model_comparison_core import LevelPanel, score_periods
from synthesize_dynamic import _sector_weighted_means, sector_growth_series, sector_start_employment
from weighted_stats import start_employment_column

OWN_SCORES = ["composition_net_change", "net_employment_change", "occupation_exposure", "observed_exposure"]

MISMATCH_COLUMNS = ["score", "era", "n_periods_existing", "n_periods_reproduced", "mean_r_existing", "mean_r_reproduced", "difference"]


def _warn_missing(paths: list[str], level: str) -> bool:
    """Warn naming every absent input file; True when any is absent."""
    missing = [path for path in paths if not os.path.exists(path)]
    if missing:
        warnings.warn(f"{level} panel skipped; missing {missing}", UserWarning, stacklevel=3)
    return bool(missing)


def _candidate_columns(candidates_df: pd.DataFrame, key: str) -> list[str]:
    """External candidate columns of a keyed frame; a name clash with an own score is an error."""
    columns = [column for column in candidates_df.columns if column != key]
    clashing = [column for column in columns if column in OWN_SCORES]
    if clashing:
        raise ValueError(f"External candidates reuse own-score names: {clashing}")
    return columns


def _with_soc_candidates(scored_df: pd.DataFrame, soc_candidates_df: pd.DataFrame, how: str = "left") -> tuple[pd.DataFrame, list[str]]:
    """Join the external SOC candidates onto the scored occupations (left join by default)."""
    candidate_columns = _candidate_columns(soc_candidates_df, "OCC_CODE")
    if not candidate_columns:
        return scored_df, []
    candidates_df = soc_candidates_df.assign(OCC_CODE=soc_candidates_df["OCC_CODE"].astype(str))
    merged_df = scored_df.merge(candidates_df, on="OCC_CODE", how=how, validate="many_to_one")
    return merged_df, candidate_columns


def _load_scored_with_candidates(soc_candidates_df: pd.DataFrame, level: str):
    """load_scored_occupations plus the external candidates, or None when its inputs are absent."""
    if _warn_missing([era_validation.COMPOSITION_REPORT_PATH, era_validation.DYNAMIC_REPORT_PATH, era_validation.BLS_TRENDS_PATH], level):
        return None
    scored_df, employment_col, sector_growth_df, own_columns = era_validation.load_scored_occupations()
    scored_df, candidate_columns = _with_soc_candidates(scored_df, soc_candidates_df)
    return scored_df, employment_col, sector_growth_df, own_columns + candidate_columns


def _static_panel(
    level: str,
    growth_table_df: pd.DataFrame,
    unit_column: str,
    unit_scores_df: pd.DataFrame,
    minimum_units: int,
    excluded_periods: frozenset[str],
    eligible_units: dict[str, pd.Index] | None = None,
) -> LevelPanel:
    """A panel whose unit scores are the same in every period, growth and weights from one trend table."""
    trends_df = growth_table_df.set_index(unit_column)
    growth_columns = discover_period_columns(growth_table_df)
    periods = [period_key(column) for column in growth_columns]
    growth, start_employment = {}, {}
    for growth_col, period in zip(growth_columns, periods):
        growth[period] = pd.to_numeric(trends_df[growth_col], errors="coerce")
        employment_col = start_employment_column(growth_col)
        start_employment[period] = (
            pd.to_numeric(trends_df[employment_col], errors="coerce")
            if employment_col in trends_df.columns
            else pd.Series(np.nan, index=trends_df.index)
        )
    return LevelPanel(
        level=level,
        periods=periods,
        growth=pd.DataFrame(growth, index=trends_df.index),
        start_employment=pd.DataFrame(start_employment, index=trends_df.index),
        scores_by_period={period: unit_scores_df for period in periods},
        eligible_units=eligible_units if eligible_units is not None else {period: trends_df.index for period in periods},
        excluded_periods=excluded_periods,
        minimum_units=minimum_units,
    )


def assemble_sector_panel(
    scored_df: pd.DataFrame, employment_col: str, sector_growth_df: pd.DataFrame, score_columns: list[str]
) -> LevelPanel:
    """Sector panel: per period and score, the employment-weighted sector score over occupations with growth that period.

    Mirrors composition_era_validation.sector_correlation: a score with fewer than
    MINIMUM_OCCUPATIONS scored occupations in a period is left unscored, and sector
    growth and weights come from the major-group table. A period the table lacks is
    left unscored rather than falling back to the survivor mean.
    """
    sectors = pd.Index(sector_growth_df.index.astype(str), name="soc_major")
    growth_columns = discover_period_columns(scored_df)
    periods = [period_key(column) for column in growth_columns]
    growth, start_employment, scores_by_period = {}, {}, {}
    for growth_col, period in zip(growth_columns, periods):
        sector_growth = sector_growth_series(sector_growth_df, growth_col, sectors)
        if sector_growth is None:
            growth[period] = pd.Series(np.nan, index=sectors)
            start_employment[period] = pd.Series(np.nan, index=sectors)
        else:
            growth[period] = pd.Series(sector_growth.to_numpy(dtype=float), index=sectors)
            start_employment[period] = pd.Series(
                sector_start_employment(sector_growth_df, growth_col, sectors).to_numpy(dtype=float), index=sectors
            )
        period_scores = {}
        for score_col in score_columns:
            subset_df = scored_df[[score_col, growth_col, "soc_major", employment_col]].dropna()
            if len(subset_df) < MINIMUM_OCCUPATIONS or sector_growth is None:
                period_scores[score_col] = pd.Series(np.nan, index=sectors)
                continue
            sector_means_df = _sector_weighted_means(subset_df, score_col, growth_col, employment_col, "soc_major", sector_growth_df)
            period_scores[score_col] = sector_means_df["sector_score"].reindex(sectors)
        scores_by_period[period] = pd.DataFrame(period_scores, index=sectors, columns=score_columns)
    return LevelPanel(
        level="oews_sector",
        periods=periods,
        growth=pd.DataFrame(growth, index=sectors),
        start_employment=pd.DataFrame(start_employment, index=sectors),
        scores_by_period=scores_by_period,
        eligible_units={period: sectors for period in periods},
        excluded_periods=frozenset(COVID_PERIODS),
        minimum_units=MINIMUM_SECTORS,
    )


def assemble_occupation_panel(
    scored_df: pd.DataFrame,
    employment_col: str,
    harmonized_trends_df: pd.DataFrame,
    unit_membership_df: pd.DataFrame,
    score_columns: list[str],
) -> LevelPanel:
    """Harmonized-unit panel: scores from validate_bls.build_unit_scores, growth and weights from the harmonized table."""
    from validate_bls import build_unit_scores

    unit_scores_df = build_unit_scores(scored_df, unit_membership_df, employment_col, score_columns).set_index("unit_id")
    return _static_panel("oews_occupation", harmonized_trends_df, "unit_id", unit_scores_df, MINIMUM_UNITS, frozenset(COVID_PERIODS))


def assemble_cps_group_panel(
    scored_df: pd.DataFrame, employment_col: str, cps_trends_df: pd.DataFrame, score_columns: list[str]
) -> LevelPanel:
    """Ten-group CPS panel: scores from cps_group_scores, growth and CPS weights from the group trend table."""
    group_scores_df = cps_group_scores(scored_df, score_columns, employment_col)
    return _static_panel("cps_group", cps_trends_df, "cps_group", group_scores_df, MINIMUM_CPS_GROUPS, frozenset(COVID_PERIODS))


def detailed_unit_scores(
    bridge_weights_df: pd.DataFrame,
    soc_scores_df: pd.DataFrame,
    own_columns: list[str],
    soc_candidates_df: pd.DataFrame,
    occ1990dd_candidates_df: pd.DataFrame,
) -> pd.DataFrame:
    """occ1990dd scores: own and SOC candidates through score_units, then occ1990dd-native candidates joined.

    SOC candidates are blended over the same bridge weights as the own scores, joined
    outer so a code the model reports lack still carries its candidate value.
    `labeled_share` depends on the composition score alone, so adding them leaves it unchanged.
    A candidate published at occ1990dd also reaches the SOC table (carried there over the
    bridge for the OEWS levels); here its native occ1990dd value is used and the SOC copy,
    a round trip through the bridge, is dropped.
    """
    native_columns = _candidate_columns(occ1990dd_candidates_df, "occ1990dd")
    soc_candidates_df = soc_candidates_df.drop(columns=[column for column in native_columns if column in soc_candidates_df.columns])
    soc_scores_df, soc_candidate_columns = _with_soc_candidates(soc_scores_df, soc_candidates_df, how="outer")
    from occ1990dd_soc_bridge import score_units

    unit_scores_df = score_units(bridge_weights_df, "occ1990dd", soc_scores_df, own_columns + soc_candidate_columns)
    if native_columns:
        unit_scores_df = unit_scores_df.merge(occ1990dd_candidates_df, on="occ1990dd", how="left", validate="one_to_one")
    return unit_scores_df


def assemble_cps_detailed_panel(unit_scores_df: pd.DataFrame, panel_df: pd.DataFrame, score_columns: list[str]) -> LevelPanel:
    """Detailed-occupation panel under the headline rules of cps_detailed_validation.

    Units per period are RSE-eligible at both ends and labeled; seam and COVID periods
    are excluded. Growth and weights come from build_detailed_trends of the panel.
    """
    from cps_detailed_measurement import (
        HEADLINE_EXCLUDED_SEAM_PERIODS,
        build_detailed_trends,
        eligible_for_period,
        relative_standard_errors,
    )
    from cps_detailed_validation import RSE_CUTOFF, labeled_units

    trends_df = build_detailed_trends(panel_df)
    rse_df = relative_standard_errors(panel_df)
    labeled = labeled_units(unit_scores_df)
    eligible_units = {}
    for growth_col in discover_period_columns(trends_df):
        period = period_key(growth_col)
        start_year, end_year = (int(part) for part in period.split("_"))
        eligible_units[period] = eligible_for_period(rse_df, start_year, end_year, RSE_CUTOFF).intersection(labeled)
    return _static_panel(
        "cps_detailed",
        trends_df,
        "occ1990dd",
        unit_scores_df.set_index("occ1990dd")[score_columns],
        MINIMUM_UNITS,
        frozenset(COVID_PERIODS) | frozenset(HEADLINE_EXCLUDED_SEAM_PERIODS),
        eligible_units,
    )


def build_oews_sector_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None:
    """The OEWS sector panel from data/output, or None with a warning when an input is absent."""
    loaded = _load_scored_with_candidates(soc_candidates_df, "oews_sector")
    if loaded is None or _warn_missing([era_validation.SECTOR_TRENDS_PATH], "oews_sector"):
        return None
    scored_df, employment_col, sector_growth_df, score_columns = loaded
    return assemble_sector_panel(scored_df, employment_col, sector_growth_df, score_columns)


def build_oews_occupation_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None:
    """The harmonized-unit OEWS panel, or None with a warning when an input is absent."""
    loaded = _load_scored_with_candidates(soc_candidates_df, "oews_occupation")
    if loaded is None or _warn_missing([era_validation.HARMONIZED_TRENDS_PATH, era_validation.UNIT_MEMBERSHIP_PATH], "oews_occupation"):
        return None
    scored_df, employment_col, _, score_columns = loaded
    harmonized_trends_df, unit_membership_df = era_validation.load_harmonized_inputs()
    return assemble_occupation_panel(scored_df, employment_col, harmonized_trends_df, unit_membership_df, score_columns)


def build_cps_group_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None:
    """The ten-group CPS panel, or None with a warning when an input is absent."""
    loaded = _load_scored_with_candidates(soc_candidates_df, "cps_group")
    if loaded is None or _warn_missing([era_validation.CPS_GROUP_TRENDS_PATH], "cps_group"):
        return None
    scored_df, employment_col, _, score_columns = loaded
    return assemble_cps_group_panel(scored_df, employment_col, pd.read_csv(era_validation.CPS_GROUP_TRENDS_PATH), score_columns)


def build_cps_detailed_panel(soc_candidates_df: pd.DataFrame, occ1990dd_candidates_df: pd.DataFrame) -> LevelPanel | None:
    """The occ1990dd panel from the IPUMS seed and the chained bridge, or None with a warning when an input is absent."""
    from cps_detailed_measurement import load_detailed_panel
    from cps_detailed_panel import SEED_PATH
    from occ1990dd_soc_bridge import (
        COMPOSITION_REPORT_PATH,
        DYNAMIC_REPORT_PATH,
        OEWS_TRENDS_PATH,
        build_bridge_weights,
        load_anchor_employment,
        load_soc_scores,
    )

    if _warn_missing([SEED_PATH, COMPOSITION_REPORT_PATH, DYNAMIC_REPORT_PATH, OEWS_TRENDS_PATH], "cps_detailed"):
        return None
    panel_df = load_detailed_panel(SEED_PATH)
    soc_scores_df, own_columns = load_soc_scores()
    bridge_weights_df = build_bridge_weights(load_anchor_employment())
    unit_scores_df = detailed_unit_scores(bridge_weights_df, soc_scores_df, own_columns, soc_candidates_df, occ1990dd_candidates_df)
    candidate_columns = _candidate_columns(soc_candidates_df, "OCC_CODE") + _candidate_columns(occ1990dd_candidates_df, "occ1990dd")
    score_columns = [column for column in unit_scores_df.columns if column in own_columns] + [
        column for column in dict.fromkeys(candidate_columns) if column in unit_scores_df.columns
    ]
    return assemble_cps_detailed_panel(unit_scores_df, panel_df, score_columns)


def reproduction_mismatches(panel: LevelPanel, existing_era_csv: str, run: str | None = None, tolerance: float = 1e-9) -> pd.DataFrame:
    """(score, era) rows where the panel's own scores do not reproduce the existing era table.

    Scores OWN_SCORES through score_periods, drops non-COVID excluded periods (the
    detailed level's seams, as run_views does), summarises with summarise_eras, and
    compares n_periods and mean_r. A (score, era) present on one side only is a
    mismatch, as is any difference in n_periods or a mean_r difference over `tolerance`.
    """
    present_scores = [score for score in OWN_SCORES if any(score in scores_df.columns for scores_df in panel.scores_by_period.values())]
    period_scores_df = score_periods(panel, present_scores)
    dropped_periods = panel.excluded_periods - frozenset(COVID_PERIODS)
    period_scores_df = period_scores_df[period_scores_df["fit_r"].notna() & ~period_scores_df["period"].isin(dropped_periods)]
    correlation_df = pd.DataFrame(
        {
            "period": period_scores_df["period"],
            "score": period_scores_df["candidate"],
            "fit_r": period_scores_df["fit_r"],
            "fit_r_unweighted": period_scores_df["fit_r_unweighted"],
            "fit_p": period_scores_df["fit_p"],
            "n_units": period_scores_df["n_units"],
            "era": ["ai" if is_ai_era(f"emp_growth_{period}") else "pre_ai" for period in period_scores_df["period"]],
            "is_covid": period_scores_df["is_covid"],
        }
    )
    reproduced_df = (
        summarise_eras(correlation_df) if not correlation_df.empty else pd.DataFrame(columns=["score", "era", "n_periods", "mean_r"])
    )

    existing_df = pd.read_csv(existing_era_csv)
    if run is not None:
        existing_df = existing_df[existing_df["run"] == run]
    comparison_df = existing_df[["score", "era", "n_periods", "mean_r"]].merge(
        reproduced_df[["score", "era", "n_periods", "mean_r"]],
        on=["score", "era"],
        how="outer",
        suffixes=("_existing", "_reproduced"),
    )
    comparison_df["difference"] = comparison_df["mean_r_reproduced"] - comparison_df["mean_r_existing"]
    is_mismatch = (
        comparison_df["n_periods_existing"].isna()
        | comparison_df["n_periods_reproduced"].isna()
        | (comparison_df["n_periods_existing"] != comparison_df["n_periods_reproduced"])
        | ~(comparison_df["difference"].abs() <= tolerance)
    )
    return comparison_df.loc[is_mismatch, MISMATCH_COLUMNS].reset_index(drop=True)
