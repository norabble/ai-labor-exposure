"""Model comparison core: per-period scoring of share-change candidates at one level.

Purpose: the level-agnostic scoring machinery for the share-change model comparison.
A `LevelPanel` holds, for one level of aggregation (OEWS sector, OEWS occupation, CPS
group, CPS detailed occupation), the raw growth of every unit in every year-over-year
period, the start-of-period employment, and each candidate's score for each period.
`score_periods` turns that into one row per (candidate, period) with the in-sample
weighted correlation and an out-of-sample R-squared.

Within each period the target is unit growth minus the employment-weighted mean growth
of the units scored; the score is demeaned the same way (r is unchanged by this). The
out-of-sample slope is one weighted least-squares slope through the origin, pooled over
the demeaned pairs of every earlier non-excluded period (each period's weights rescaled
to sum to one), and is used to predict the next period. Periods with fewer than
`MINIMUM_TRAINING_PERIODS` training periods have no out-of-sample R-squared.

Inputs: a `LevelPanel` built by a level builder, and the registered `CANDIDATES`.
Outputs: a DataFrame with `PERIOD_SCORE_COLUMNS`. No file I/O happens here.
"""

import warnings
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from composition_era_validation import COVID_PERIODS, is_ai_era
from weighted_stats import weighted_mean, weighted_pearson

MINIMUM_TRAINING_PERIODS = 5
TRAILING_TREND_WINDOW = 5
TRAILING_TREND_MINIMUM_PERIODS = 3
CONSTANT_SHARE = "constant_share"

PERIOD_SCORE_COLUMNS = [
    "level",
    "candidate",
    "period",
    "era",
    "is_excluded",
    "n_units",
    "coverage_share",
    "fit_r",
    "fit_r_unweighted",
    "fit_p",
    "signed_r",
    "oos_r2",
    "oos_slope",
    "n_training_periods",
    "is_covid",
]


@dataclass(frozen=True)
class LevelPanel:
    """Growth, employment and candidate scores for every period at one level."""

    level: str  # "oews_sector" | "oews_occupation" | "cps_group" | "cps_detailed"
    periods: list[str]  # chronological period keys, e.g. "1999_2000"
    growth: pd.DataFrame  # index unit, columns period keys: raw unit growth
    start_employment: pd.DataFrame  # index unit, columns period keys
    scores_by_period: dict[str, pd.DataFrame]  # period -> index unit, columns candidate names
    eligible_units: dict[str, pd.Index]  # period -> units allowed to be scored
    excluded_periods: frozenset[str]
    minimum_units: int


@dataclass(frozen=True)
class Candidate:
    """A registered model of share change."""

    name: str
    label: str
    family: str
    declared_sign: int
    kind: str  # "static" | "naive" | "macro"


CANDIDATES: dict[str, Candidate] = {}


def register(candidate: Candidate) -> None:
    """Add a candidate to the registry under its name."""
    CANDIDATES[candidate.name] = candidate


def _end_year(period: str) -> int:
    return int(period.split("_")[1])


def _start_year(period: str) -> int:
    return int(period.split("_")[0])


def _scored_units(panel: LevelPanel, period: str, candidate: str) -> pd.DataFrame:
    """Eligible units with a finite score, growth and positive start employment."""
    if period not in panel.scores_by_period or candidate not in panel.scores_by_period[period].columns:
        return pd.DataFrame(columns=["score", "growth", "start_employment"])
    eligible = panel.eligible_units.get(period, pd.Index([]))
    unit_df = pd.DataFrame(
        {
            "score": panel.scores_by_period[period][candidate],
            "growth": panel.growth[period],
            "start_employment": panel.start_employment[period],
        }
    )
    unit_df = unit_df.loc[unit_df.index.intersection(eligible)]
    usable = np.isfinite(unit_df.to_numpy(dtype=float)).all(axis=1) & (unit_df["start_employment"] > 0)
    return unit_df[usable]


def period_pairs(panel: LevelPanel, period: str, candidate: str) -> pd.DataFrame | None:
    """Demeaned (score, target) pairs for one candidate in one period.

    Columns are score, target and start_employment, indexed by unit. Both score and
    target have the employment-weighted mean of the scored units subtracted. Returns
    None when fewer than `panel.minimum_units` units are scored or the score or the
    growth has no variance across them, which is when the existing harness skips a period.
    """
    unit_df = _scored_units(panel, period, candidate)
    if len(unit_df) < panel.minimum_units:
        return None
    weights = unit_df["start_employment"]
    is_constant_benchmark = candidate == CONSTANT_SHARE
    if (unit_df["score"].nunique() < 2 and not is_constant_benchmark) or unit_df["growth"].nunique() < 2:
        return None
    pairs = pd.DataFrame(
        {
            "score": unit_df["score"] - weighted_mean(unit_df["score"], weights),
            "target": unit_df["growth"] - weighted_mean(unit_df["growth"], weights),
            "start_employment": weights,
        }
    )
    if (pairs["score"] ** 2 * weights).sum() <= 0 and not is_constant_benchmark:
        return None
    if (pairs["target"] ** 2 * weights).sum() <= 0:
        return None
    return pairs


def _training_slope(training_pairs: list[pd.DataFrame]) -> float:
    """Pooled weighted slope through the origin, each period's weights summing to one."""
    cross_product = 0.0
    score_square = 0.0
    for pairs in training_pairs:
        weights = pairs["start_employment"] / pairs["start_employment"].sum()
        cross_product += float((weights * pairs["score"] * pairs["target"]).sum())
        score_square += float((weights * pairs["score"] ** 2).sum())
    return cross_product / score_square if score_square > 0 else 0.0


def score_periods(panel: LevelPanel, candidates: list[str]) -> pd.DataFrame:
    """One row per (candidate, period) with in-sample r and out-of-sample R-squared."""
    rows = []
    for candidate in candidates:
        declared_sign = CANDIDATES[candidate].declared_sign
        pairs_by_period = {period: period_pairs(panel, period, candidate) for period in panel.periods}
        for period in panel.periods:
            is_excluded = period in panel.excluded_periods
            pairs = pairs_by_period[period]
            unit_df = _scored_units(panel, period, candidate)
            eligible = panel.eligible_units.get(period, pd.Index([]))
            eligible_growth = panel.growth[period].reindex(eligible)
            eligible_employment = panel.start_employment[period].reindex(eligible)
            eligible_mask = eligible_growth.notna() & (eligible_employment > 0)
            eligible_total = float(eligible_employment[eligible_mask].sum())
            coverage_share = float(unit_df["start_employment"].sum()) / eligible_total if eligible_total > 0 else float("nan")
            row = {
                "level": panel.level,
                "candidate": candidate,
                "period": period,
                "era": "ai" if is_ai_era(f"emp_growth_{period}") else "pre_ai",
                "is_excluded": is_excluded,
                "n_units": len(pairs) if pairs is not None else len(unit_df),
                "coverage_share": coverage_share,
                "fit_r": np.nan,
                "fit_r_unweighted": np.nan,
                "fit_p": np.nan,
                "signed_r": np.nan,
                "oos_r2": np.nan,
                "oos_slope": np.nan,
                "n_training_periods": 0,
                "is_covid": period in COVID_PERIODS,
            }
            if pairs is not None and candidate != CONSTANT_SHARE:
                correlation = weighted_pearson(pairs["score"], pairs["target"], pairs["start_employment"])
                row["fit_r"] = correlation.r
                row["fit_r_unweighted"] = correlation.unweighted_r
                row["fit_p"] = correlation.p
                row["signed_r"] = declared_sign * correlation.r
            if not is_excluded:
                training_pairs = [
                    pairs_by_period[other]
                    for other in panel.periods
                    if other not in panel.excluded_periods
                    and _end_year(other) <= _start_year(period)
                    and pairs_by_period[other] is not None
                ]
                row["n_training_periods"] = len(training_pairs)
                if pairs is not None and len(training_pairs) >= MINIMUM_TRAINING_PERIODS:
                    slope = _training_slope(training_pairs)
                    weights = pairs["start_employment"]
                    residual = (weights * (pairs["target"] - slope * pairs["score"]) ** 2).sum()
                    total = (weights * pairs["target"] ** 2).sum()
                    row["oos_slope"] = slope
                    row["oos_r2"] = 1.0 - float(residual / total)
            rows.append(row)
    return pd.DataFrame(rows, columns=PERIOD_SCORE_COLUMNS)


def _with_scores(panel: LevelPanel, column: str, scores_by_period: dict[str, pd.Series]) -> LevelPanel:
    """Return a new panel whose per-period score frames carry one more column."""
    updated = {}
    for period in panel.periods:
        frame = panel.scores_by_period.get(period, pd.DataFrame(index=panel.growth.index)).copy()
        frame[column] = scores_by_period[period].reindex(frame.index)
        updated[period] = frame
    return replace(panel, scores_by_period=updated)


def _previous_period_key(period: str, lag: int = 0) -> str:
    """Key of the one-year period that ends `lag` years before this period starts."""
    start_year = _start_year(period) - lag
    return f"{start_year - 1}_{start_year}"


def add_naive_benchmarks(panel: LevelPanel) -> LevelPanel:
    """Add persistence, trailing_trend and constant_share scores to every period.

    Persistence is the growth of the period ending where this one starts, and the
    trailing trend is the mean of up to five such earlier periods (NaN with fewer than
    three present). Neither reads the period being scored. An excluded period may supply
    an input value, since its growth is known by the time the next period starts.
    """
    persistence, trailing_trend, constant_share = {}, {}, {}
    for period in panel.periods:
        previous_keys = [_previous_period_key(period, lag) for lag in range(TRAILING_TREND_WINDOW)]
        earlier_growth = pd.DataFrame(
            {key: panel.growth[key] if key in panel.growth.columns else np.nan for key in previous_keys},
            index=panel.growth.index,
        )
        persistence[period] = earlier_growth[previous_keys[0]]
        present_count = earlier_growth.notna().sum(axis=1)
        trailing_trend[period] = earlier_growth.mean(axis=1).where(present_count >= TRAILING_TREND_MINIMUM_PERIODS)
        constant_share[period] = pd.Series(0.0, index=panel.growth.index)
    panel = _with_scores(panel, "persistence", persistence)
    panel = _with_scores(panel, "trailing_trend", trailing_trend)
    return _with_scores(panel, CONSTANT_SHARE, constant_share)


def add_cyclical_beta(panel: LevelPanel, unemployment_change: pd.Series | None) -> LevelPanel:
    """Add the cyclical_beta score: each unit's past sensitivity to unemployment change.

    For the period s_e a unit's beta is the OLS slope of its demeaned growth (the unit's
    growth minus the employment-weighted mean growth of that period) on the unemployment
    change, over non-excluded periods ending no later than s, and needs at least
    `MINIMUM_TRAINING_PERIODS` of them. The score is beta times the unemployment change
    of s_e. With no unemployment series the panel is returned unchanged with a warning.
    """
    if unemployment_change is None:
        warnings.warn("Unemployment change is unavailable; cyclical_beta is omitted.", UserWarning, stacklevel=2)
        return panel
    demeaned_growth = {}
    for period in panel.periods:
        growth = panel.growth[period]
        employment = panel.start_employment[period]
        usable = growth.notna() & (employment > 0)
        mean_growth = weighted_mean(growth[usable], employment[usable]) if usable.any() else np.nan
        demeaned_growth[period] = growth - mean_growth
    scores = {}
    for period in panel.periods:
        score = pd.Series(np.nan, index=panel.growth.index)
        current_change = unemployment_change.get(period, np.nan)
        training_periods = [
            other
            for other in panel.periods
            if other not in panel.excluded_periods
            and _end_year(other) <= _start_year(period)
            and np.isfinite(unemployment_change.get(other, np.nan))
        ]
        if np.isfinite(current_change) and len(training_periods) >= MINIMUM_TRAINING_PERIODS:
            change_vector = np.array([unemployment_change[other] for other in training_periods], dtype=float)
            centred_change = change_vector - change_vector.mean()
            change_variance = float((centred_change**2).sum())
            if change_variance > 0:
                growth_matrix = pd.DataFrame({other: demeaned_growth[other] for other in training_periods})
                for unit, unit_growth in growth_matrix.iterrows():
                    observed = unit_growth.notna().to_numpy()
                    if observed.sum() < MINIMUM_TRAINING_PERIODS:
                        continue
                    unit_change = change_vector[observed]
                    unit_centred = unit_change - unit_change.mean()
                    unit_variance = float((unit_centred**2).sum())
                    if unit_variance > 0:
                        beta = float((unit_centred * unit_growth.to_numpy(dtype=float)[observed]).sum() / unit_variance)
                        score[unit] = beta * current_change
        scores[period] = score
    return _with_scores(panel, "cyclical_beta", scores)


def register_benchmarks() -> None:
    """Register the naive and macro benchmark candidates."""
    for name, label in (
        ("persistence", "Persistence (last period's growth)"),
        ("trailing_trend", "Trailing five-period trend"),
        (CONSTANT_SHARE, "Constant share (no change)"),
    ):
        register(Candidate(name, label, "naive", 1, "naive"))
    register(Candidate("cyclical_beta", "Cyclical beta x unemployment change", "macro", 1, "macro"))


register_benchmarks()
