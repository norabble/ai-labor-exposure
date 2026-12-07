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

from composition_era_validation import COVID_PERIODS, SCORE_CONFIGS, is_ai_era
from weighted_stats import weighted_mean, weighted_pearson

MINIMUM_TRAINING_PERIODS = 5
TRAILING_TREND_WINDOW = 5
TRAILING_TREND_MINIMUM_PERIODS = 3
CONSTANT_SHARE = "constant_share"
MINIMUM_COVERAGE_SHARE = 0.80
BOOTSTRAP_BLOCK_LENGTH = 3
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261207
INTERVAL_PERCENTILES = (5, 95)
PERFECT_CORRELATION_CLIP = 1 - 1e-12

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

RANKING_COLUMNS = [
    "level",
    "candidate",
    "label",
    "family",
    "kind",
    "era",
    "n_periods_r",
    "mean_signed_r",
    "n_periods_oos",
    "mean_oos_r2",
    "oos_r2_low",
    "oos_r2_high",
    "coverage_share",
    "ranked",
    "rank",
]

PAIRED_COLUMNS = [
    "level",
    "candidate",
    "reference",
    "metric",
    "n_periods",
    "mean_difference",
    "interval_low",
    "interval_high",
]

COLLINEARITY_COLUMNS = ["level", "candidate_a", "candidate_b", "weighted_r", "n_units"]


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


def _block_indices(length: int, block_length: int, draws: int, seed: int) -> np.ndarray:
    """Moving-block resampling indices, shape (draws, length), from a seeded generator."""
    block_length = max(1, min(block_length, length))
    blocks_per_draw = -(-length // block_length)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, length - block_length + 1, size=(draws, blocks_per_draw))
    indices = (starts[:, :, None] + np.arange(block_length)[None, None, :]).reshape(draws, -1)
    return indices[:, :length]


def block_bootstrap_means(
    values: np.ndarray,
    block_length: int = BOOTSTRAP_BLOCK_LENGTH,
    draws: int = BOOTSTRAP_DRAWS,
    seed: int = BOOTSTRAP_SEED,
) -> np.ndarray:
    """Means of moving-block bootstrap resamples of a chronological vector."""
    values = np.asarray(values, dtype=float)
    return values[_block_indices(len(values), block_length, draws, seed)].mean(axis=1)


def _interval(values: np.ndarray) -> tuple[float, float]:
    """5th and 95th percentile of the block-bootstrap means; NaN with fewer than two values."""
    if len(values) < 2:
        return float("nan"), float("nan")
    low, high = np.percentile(block_bootstrap_means(values), INTERVAL_PERCENTILES)
    return float(low), float(high)


def _fisher_z(correlations: np.ndarray) -> np.ndarray:
    """arctanh with |r| clipped below one so a perfect correlation stays finite."""
    return np.arctanh(np.clip(np.asarray(correlations, dtype=float), -PERFECT_CORRELATION_CLIP, PERFECT_CORRELATION_CLIP))


def _era_subsets(scored_df: pd.DataFrame):
    yield "all", scored_df
    for era in ("pre_ai", "ai"):
        yield era, scored_df[scored_df["era"] == era]


def rank_candidates(period_scores_df: pd.DataFrame) -> pd.DataFrame:
    """Rank candidates by mean out-of-sample R-squared within each level and era.

    Excluded periods are dropped first. `mean_signed_r` is the Fisher-z average of the
    per-period signed r. Macro candidates, candidates covering under
    `MINIMUM_COVERAGE_SHARE` of eligible employment, and candidates with no
    out-of-sample R-squared are reported but unranked. Intervals are computed for eras
    `all` and `pre_ai` only.
    """
    scored_df = period_scores_df[~period_scores_df["is_excluded"]]
    rows = []
    for (level, candidate), candidate_df in scored_df.groupby(["level", "candidate"], sort=False):
        registered = CANDIDATES.get(candidate)
        for era, era_df in _era_subsets(candidate_df):
            if era_df.empty:
                continue
            signed_r = era_df["signed_r"].dropna().to_numpy(dtype=float)
            oos_r2 = era_df["oos_r2"].dropna().to_numpy(dtype=float)
            low, high = _interval(oos_r2) if era != "ai" else (float("nan"), float("nan"))
            rows.append(
                {
                    "level": level,
                    "candidate": candidate,
                    "label": registered.label if registered else candidate,
                    "family": registered.family if registered else "",
                    "kind": registered.kind if registered else "",
                    "era": era,
                    "n_periods_r": len(signed_r),
                    "mean_signed_r": float(np.tanh(_fisher_z(signed_r).mean())) if len(signed_r) else np.nan,
                    "n_periods_oos": len(oos_r2),
                    "mean_oos_r2": float(oos_r2.mean()) if len(oos_r2) else np.nan,
                    "oos_r2_low": low,
                    "oos_r2_high": high,
                    "coverage_share": float(era_df["coverage_share"].mean()),
                }
            )
    ranking_df = pd.DataFrame(rows, columns=RANKING_COLUMNS[:-2])
    ranking_df["ranked"] = (
        (ranking_df["kind"] != "macro") & (ranking_df["coverage_share"] >= MINIMUM_COVERAGE_SHARE) & ranking_df["mean_oos_r2"].notna()
    )
    ranking_df["rank"] = ranking_df[ranking_df["ranked"]].groupby(["level", "era"])["mean_oos_r2"].rank(ascending=False, method="first")
    return ranking_df[RANKING_COLUMNS]


def paired_comparisons(
    period_scores_df: pd.DataFrame,
    references: tuple[str, ...] = ("net_employment_change", "composition_net_change"),
) -> pd.DataFrame:
    """Per-period differences between each candidate and each reference, with 90% intervals.

    Differences are taken over the periods both have a value for, in chronological order,
    and bootstrapped with the same block indices. The Fisher-z metric differences the
    arctanh of the signed r; the oos_r2 metric differences the R-squared directly.
    Macro candidates are left out: they use each period's realised macro data, so they
    are shown in their own block and never compared head to head with the others.
    """
    is_macro = period_scores_df["candidate"].map(lambda candidate: candidate in CANDIDATES and CANDIDATES[candidate].kind == "macro")
    scored_df = period_scores_df[~period_scores_df["is_excluded"] & ~is_macro]
    rows = []
    for level, level_df in scored_df.groupby("level", sort=False):
        for metric, column in (("fisher_z_signed_r", "signed_r"), ("oos_r2", "oos_r2")):
            wide = level_df.pivot(index="period", columns="candidate", values=column).sort_index()
            if metric == "fisher_z_signed_r":
                wide = wide.apply(_fisher_z)
            for reference in references:
                if reference not in wide.columns:
                    continue
                for candidate in wide.columns:
                    if candidate == reference:
                        continue
                    differences = (wide[candidate] - wide[reference]).dropna().to_numpy(dtype=float)
                    if not len(differences):
                        continue
                    low, high = _interval(differences)
                    rows.append(
                        {
                            "level": level,
                            "candidate": candidate,
                            "reference": reference,
                            "metric": metric,
                            "n_periods": len(differences),
                            "mean_difference": float(differences.mean()),
                            "interval_low": low,
                            "interval_high": high,
                        }
                    )
    return pd.DataFrame(rows, columns=PAIRED_COLUMNS)


def collinearity(panel: LevelPanel, candidates: list[str]) -> pd.DataFrame:
    """Employment-weighted correlation between every pair of candidates' scores.

    Uses the last non-excluded period with scores; one row per unordered pair in the
    given candidate order, over eligible units with both scores present.
    """
    scored_periods = [period for period in panel.periods if period not in panel.excluded_periods and period in panel.scores_by_period]
    rows = []
    if not scored_periods:
        return pd.DataFrame(rows, columns=COLLINEARITY_COLUMNS)
    period = scored_periods[-1]
    scores = panel.scores_by_period[period]
    eligible = panel.eligible_units.get(period, pd.Index([]))
    for position, candidate_a in enumerate(candidates):
        for candidate_b in candidates[position + 1 :]:
            if candidate_a not in scores.columns or candidate_b not in scores.columns:
                continue
            pair_df = pd.DataFrame(
                {
                    "a": scores[candidate_a],
                    "b": scores[candidate_b],
                    "weight": panel.start_employment[period],
                }
            )
            pair_df = pair_df.loc[pair_df.index.intersection(eligible)]
            pair_df = pair_df[np.isfinite(pair_df.to_numpy(dtype=float)).all(axis=1) & (pair_df["weight"] > 0)]
            if len(pair_df) < 3 or pair_df["a"].nunique() < 2 or pair_df["b"].nunique() < 2:
                continue
            correlation = weighted_pearson(pair_df["a"], pair_df["b"], pair_df["weight"])
            rows.append(
                {
                    "level": panel.level,
                    "candidate_a": candidate_a,
                    "candidate_b": candidate_b,
                    "weighted_r": correlation.r,
                    "n_units": len(pair_df),
                }
            )
    return pd.DataFrame(rows, columns=COLLINEARITY_COLUMNS)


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


OWN_SCORE_SIGNS_AND_FAMILIES = {
    "composition_net_change": (1, "taxonomy"),
    "net_employment_change": (1, "taxonomy"),
    "occupation_exposure": (-1, "ai"),
    "observed_exposure": (-1, "ai"),
}


def register_own_scores() -> None:
    """Register the project's four era-test scores, labelled as in the era comparison chart."""
    labels = {score_col: label.split(" (")[0] for score_col, label, _, _ in SCORE_CONFIGS}
    for name, (declared_sign, family) in OWN_SCORE_SIGNS_AND_FAMILIES.items():
        register(Candidate(name, labels[name], family, declared_sign, "static"))


# External static indices loaded by competing_models: name -> (label, family, declared sign).
EXTERNAL_INDEX_CANDIDATES = {
    "routine_task_intensity": ("Routine task intensity (Autor-Dorn 2013)", "routine", -1),
    "abstract_task_content": ("Abstract task content (Autor-Dorn 2013)", "routine", 1),
    "offshorability": ("Offshorability (Autor-Dorn 2013)", "offshoring", -1),
    "computerisation_probability": ("Probability of computerisation (Frey-Osborne 2017)", "automation", -1),
    "software_exposure": ("Software exposure (Webb 2020)", "automation", -1),
    "robot_exposure": ("Robot exposure (Webb 2020)", "automation", -1),
    "ai_occupational_exposure": ("AI occupational exposure (Felten-Raj-Seamans 2021)", "ai", -1),
    "gpt_exposure": ("GPT exposure (Eloundou et al. 2024)", "ai", -1),
    "log_median_wage_2022": ("Log median annual wage, 2022", "skills", 1),
}


def register_external_indices() -> None:
    """Register the published task, automation, AI and wage indices as static candidates."""
    for name, (label, family, declared_sign) in EXTERNAL_INDEX_CANDIDATES.items():
        register(Candidate(name, label, family, declared_sign, "static"))


register_benchmarks()
register_own_scores()
register_external_indices()
