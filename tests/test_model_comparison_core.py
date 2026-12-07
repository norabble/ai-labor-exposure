"""Tests for model_comparison_core: LevelPanel scoring on a synthetic panel."""

import numpy as np
import pandas as pd
import pytest

import model_comparison_core as core
from model_comparison_core import Candidate, LevelPanel, period_pairs, score_periods
from weighted_stats import weighted_mean, weighted_pearson

PERIODS = [f"{year}_{year + 1}" for year in range(2000, 2010)]
EXCLUDED = "2005_2006"
UNITS = [f"u{index}" for index in range(8)]


@pytest.fixture(autouse=True)
def clean_registry():
    saved = dict(core.CANDIDATES)
    core.CANDIDATES.clear()
    yield
    core.CANDIDATES.clear()
    core.CANDIDATES.update(saved)


def register(name="cand", declared_sign=1):
    core.register(Candidate(name, name, "test", declared_sign, "static"))


def synthetic_panel(target_slope=None, minimum_units=5, seed=0, flip_last=False):
    """Build a panel; with target_slope set, growth = target_slope * score + a level shift."""
    rng = np.random.default_rng(seed)
    index = pd.Index(UNITS)
    growth, employment, scores = {}, {}, {}
    for position, period in enumerate(PERIODS):
        score = pd.Series(rng.normal(size=len(UNITS)), index=index)
        employment[period] = pd.Series(rng.uniform(100, 1000, size=len(UNITS)), index=index)
        if target_slope is None:
            growth[period] = pd.Series(rng.normal(size=len(UNITS)), index=index)
        else:
            slope = -target_slope if flip_last and position == len(PERIODS) - 1 else target_slope
            growth[period] = slope * score + 0.03
        scores[period] = pd.DataFrame({"cand": score})
    return LevelPanel(
        level="oews_sector",
        periods=list(PERIODS),
        growth=pd.DataFrame(growth),
        start_employment=pd.DataFrame(employment),
        scores_by_period=scores,
        eligible_units={period: index for period in PERIODS},
        excluded_periods=frozenset({EXCLUDED}),
        minimum_units=minimum_units,
    )


def test_period_pairs_demeans_target_and_score():
    register()
    panel = synthetic_panel()
    pairs = period_pairs(panel, "2001_2002", "cand")
    assert weighted_mean(pairs["score"], pairs["start_employment"]) == pytest.approx(0, abs=1e-12)
    assert weighted_mean(pairs["target"], pairs["start_employment"]) == pytest.approx(0, abs=1e-12)


def test_fit_r_equals_weighted_pearson_on_raw_growth():
    register()
    panel = synthetic_panel()
    scored = score_periods(panel, ["cand"]).set_index("period")
    expected = weighted_pearson(panel.scores_by_period["2002_2003"]["cand"], panel.growth["2002_2003"], panel.start_employment["2002_2003"])
    assert scored.loc["2002_2003", "fit_r"] == pytest.approx(expected.r, abs=1e-12)
    assert scored.loc["2002_2003", "fit_r_unweighted"] == pytest.approx(expected.unweighted_r, abs=1e-12)


def test_period_pairs_none_when_score_constant():
    register()
    panel = synthetic_panel()
    panel.scores_by_period["2001_2002"]["cand"] = 1.0
    assert period_pairs(panel, "2001_2002", "cand") is None


def test_period_pairs_none_below_minimum_units():
    register()
    panel = synthetic_panel(minimum_units=5)
    panel.eligible_units["2001_2002"] = pd.Index(UNITS[:4])
    assert period_pairs(panel, "2001_2002", "cand") is None


def test_oos_r2_nan_before_five_training_periods():
    register()
    scored = score_periods(synthetic_panel(), ["cand"])
    scored = scored[~scored["is_excluded"]].reset_index(drop=True)
    assert scored.loc[:4, "oos_r2"].isna().all()
    assert scored.loc[5, "n_training_periods"] == 5
    assert scored.loc[5:, "oos_r2"].notna().all()


def test_excluded_period_neither_scored_nor_trained_on():
    register()
    scored = score_periods(synthetic_panel(), ["cand"]).set_index("period")
    assert bool(scored.loc[EXCLUDED, "is_excluded"])
    assert np.isnan(scored.loc[EXCLUDED, "oos_r2"])
    assert scored.loc["2008_2009", "n_training_periods"] == 7


def test_oos_r2_is_one_for_a_perfect_stable_predictor():
    register()
    scored = score_periods(synthetic_panel(target_slope=2.0), ["cand"])
    valid = scored.dropna(subset=["oos_r2"])
    assert len(valid) > 0
    assert valid["oos_r2"].to_numpy() == pytest.approx(1.0, abs=1e-12)
    assert valid["oos_slope"].to_numpy() == pytest.approx(2.0, abs=1e-12)


def test_oos_r2_negative_when_slope_flips():
    register()
    scored = score_periods(synthetic_panel(target_slope=1.0, flip_last=True), ["cand"]).set_index("period")
    assert scored.loc["2009_2010", "oos_r2"] < 0


def test_training_weights_sum_to_one_per_period():
    register()
    panel = synthetic_panel()
    baseline = score_periods(panel, ["cand"]).set_index("period").loc["2008_2009", "oos_slope"]
    panel.start_employment["2003_2004"] = panel.start_employment["2003_2004"] * 2
    doubled = score_periods(panel, ["cand"]).set_index("period").loc["2008_2009", "oos_slope"]
    assert doubled == pytest.approx(baseline, abs=1e-12)


def test_signed_r_uses_declared_sign():
    register("negative", declared_sign=-1)
    panel = synthetic_panel()
    for period in PERIODS:
        panel.scores_by_period[period] = panel.scores_by_period[period].rename(columns={"cand": "negative"})
    scored = score_periods(panel, ["negative"]).dropna(subset=["fit_r"])
    assert (scored["signed_r"] == -scored["fit_r"]).all()


def growth_panel():
    """Synthetic panel with benchmark scores added."""
    core.register_benchmarks()
    return core.add_naive_benchmarks(synthetic_panel(seed=3))


def test_persistence_is_previous_period_growth():
    panel = growth_panel()
    assert panel.scores_by_period["2003_2004"]["persistence"].tolist() == panel.growth["2002_2003"].tolist()
    assert panel.scores_by_period["2000_2001"]["persistence"].isna().all()


def test_trailing_trend_needs_three_of_five():
    panel = growth_panel()
    expected = panel.growth[[f"{year}_{year + 1}" for year in range(2000, 2005)]].mean(axis=1)
    assert panel.scores_by_period["2005_2006"]["trailing_trend"].to_numpy() == pytest.approx(expected.to_numpy())
    assert panel.scores_by_period["2001_2002"]["trailing_trend"].isna().all()  # one prior period
    assert panel.scores_by_period["2002_2003"]["trailing_trend"].isna().all()  # two prior periods
    assert panel.scores_by_period["2003_2004"]["trailing_trend"].notna().all()  # three prior periods


def unemployment_series():
    rng = np.random.default_rng(11)
    return pd.Series(rng.normal(size=len(PERIODS)), index=PERIODS)


def test_no_benchmark_reads_its_own_period():
    core.register_benchmarks()
    unemployment = unemployment_series()
    base = core.add_cyclical_beta(core.add_naive_benchmarks(synthetic_panel(seed=3)), unemployment)
    changed_input = synthetic_panel(seed=3)
    changed_input.growth["2007_2008"] = changed_input.growth["2007_2008"] + 99.0
    changed = core.add_cyclical_beta(core.add_naive_benchmarks(changed_input), unemployment)
    for column in ("persistence", "trailing_trend", "cyclical_beta"):
        pd.testing.assert_series_equal(base.scores_by_period["2007_2008"][column], changed.scores_by_period["2007_2008"][column])


def test_constant_share_scores_zero_r2():
    panel = growth_panel()
    scored = score_periods(panel, [core.CONSTANT_SHARE]).set_index("period")
    assert scored.loc["2008_2009", "oos_r2"] == 0
    assert np.isnan(scored.loc["2008_2009", "fit_r"])
    assert scored.loc["2008_2009", "n_units"] == len(UNITS)


def test_cyclical_beta_uses_only_earlier_periods():
    core.register_benchmarks()
    unemployment = unemployment_series()
    panel = core.add_cyclical_beta(synthetic_panel(seed=3), unemployment)
    base = synthetic_panel(seed=3)
    training = [p for p in PERIODS if p != EXCLUDED and int(p[-4:]) <= 2007]
    change = unemployment[training].to_numpy()
    unit = "u2"
    demeaned = []
    for period in training:
        growth = base.growth[period]
        demeaned.append(growth[unit] - weighted_mean(growth, base.start_employment[period]))
    beta = np.polyfit(change, np.array(demeaned), 1)[0]
    score = panel.scores_by_period["2007_2008"].loc[unit, "cyclical_beta"]
    assert score == pytest.approx(beta * unemployment["2007_2008"])
    assert panel.scores_by_period["2004_2005"]["cyclical_beta"].isna().all()  # fewer than five periods


def test_cyclical_beta_skipped_without_unemployment():
    panel = synthetic_panel()
    with pytest.warns(UserWarning):
        result = core.add_cyclical_beta(panel, None)
    assert "cyclical_beta" not in result.scores_by_period["2005_2006"].columns


# ---- Task 3: summaries ----


def summary_rows(candidate, oos_values, signed_values=None, kind="static", coverage=1.0, level="oews_sector"):
    periods = [f"{2000 + position}_{2001 + position}" for position in range(len(oos_values))]
    signed_values = signed_values if signed_values is not None else [0.3] * len(periods)
    return pd.DataFrame(
        {
            "level": level,
            "candidate": candidate,
            "period": periods,
            "era": "pre_ai",
            "is_excluded": False,
            "n_units": 8,
            "coverage_share": coverage,
            "fit_r": signed_values,
            "fit_r_unweighted": signed_values,
            "fit_p": 0.5,
            "signed_r": signed_values,
            "oos_r2": oos_values,
            "oos_slope": 1.0,
            "n_training_periods": 5,
            "is_covid": False,
        }
    )


def register_kind(name, kind="static"):
    core.register(Candidate(name, name.upper(), "test", 1, kind))


def all_era(ranking_df):
    return ranking_df[ranking_df["era"] == "all"].set_index("candidate")


def test_mean_signed_r_is_fisher_z_average():
    register_kind("a")
    signed = [0.1, 0.5, 0.9, -0.2]
    ranking_df = core.rank_candidates(summary_rows("a", [0.1] * 4, signed))
    assert all_era(ranking_df).loc["a", "mean_signed_r"] == pytest.approx(np.tanh(np.arctanh(signed).mean()))


def test_perfect_signed_r_stays_finite():
    register_kind("a")
    ranking_df = core.rank_candidates(summary_rows("a", [0.1] * 4, [1.0] * 4))
    assert np.isfinite(all_era(ranking_df).loc["a", "mean_signed_r"])


def test_rank_orders_by_mean_oos_r2_within_level_and_era():
    for name in ("a", "b", "c"):
        register_kind(name)
    score_df = pd.concat(
        [summary_rows("a", [0.1] * 6), summary_rows("b", [0.3] * 6), summary_rows("c", [0.2] * 6)]
        + [summary_rows("a", [0.9] * 6, level="cps_group"), summary_rows("b", [0.0] * 6, level="cps_group")]
    )
    ranking_df = core.rank_candidates(score_df)
    sector = all_era(ranking_df[ranking_df["level"] == "oews_sector"])
    assert sector["rank"].to_dict() == {"b": 1, "c": 2, "a": 3}
    group = all_era(ranking_df[ranking_df["level"] == "cps_group"])
    assert group["rank"].to_dict() == {"a": 1, "b": 2}


def test_low_coverage_candidate_is_reported_but_unranked():
    for name in ("a", "b", "c"):
        register_kind(name)
    score_df = pd.concat([summary_rows("a", [0.5] * 6, coverage=0.6), summary_rows("b", [0.3] * 6), summary_rows("c", [0.2] * 6)])
    sector = all_era(core.rank_candidates(score_df))
    assert not sector.loc["a", "ranked"]
    assert np.isnan(sector.loc["a", "rank"])
    assert sector.loc["a", "coverage_share"] == pytest.approx(0.6)
    assert sector.loc["b", "rank"] == 1
    assert sector.loc["c", "rank"] == 2


def test_macro_kind_is_never_ranked():
    register_kind("a")
    register_kind("macro_one", kind="macro")
    score_df = pd.concat([summary_rows("a", [0.1] * 6), summary_rows("macro_one", [0.9] * 6)])
    sector = all_era(core.rank_candidates(score_df))
    assert not sector.loc["macro_one", "ranked"]
    assert np.isnan(sector.loc["macro_one", "rank"])
    assert sector.loc["a", "rank"] == 1


def test_excluded_periods_are_dropped_from_summaries():
    register_kind("a")
    score_df = summary_rows("a", [0.2, 0.2, 0.2, 99.0])
    score_df.loc[3, "is_excluded"] = True
    row = all_era(core.rank_candidates(score_df)).loc["a"]
    assert row["n_periods_oos"] == 3
    assert row["mean_oos_r2"] == pytest.approx(0.2)


def test_ai_era_has_no_interval():
    register_kind("a")
    score_df = summary_rows("a", [0.2, 0.3, 0.1, 0.4])
    score_df["era"] = ["pre_ai", "pre_ai", "ai", "ai"]
    ranking_df = core.rank_candidates(score_df).set_index("era")
    assert np.isnan(ranking_df.loc["ai", "oos_r2_low"])
    assert np.isfinite(ranking_df.loc["pre_ai", "oos_r2_low"])
    assert np.isfinite(ranking_df.loc["all", "oos_r2_low"])


def test_bootstrap_is_deterministic_and_brackets_mean():
    series = np.array([0.1, 0.4, 0.2, 0.5, 0.3, 0.0, 0.6, 0.2, 0.35, 0.15])
    first = core.block_bootstrap_means(series)
    second = core.block_bootstrap_means(series)
    assert len(first) == 2000
    assert np.array_equal(first, second)
    low, high = np.percentile(first, [5, 95])
    assert low <= series.mean() <= high


def test_paired_uses_common_periods_only():
    register_kind("net_employment_change")
    register_kind("a")
    reference = summary_rows("net_employment_change", [0.1] * 8, [0.2] * 8)
    candidate = summary_rows("a", [0.3] * 8, [0.4] * 8)
    candidate = candidate[candidate["period"] != "2003_2004"]
    paired_df = core.paired_comparisons(pd.concat([reference, candidate]))
    assert set(paired_df["candidate"]) == {"a"}
    oos_row = paired_df[paired_df["metric"] == "oos_r2"].iloc[0]
    assert oos_row["n_periods"] == 7
    assert oos_row["mean_difference"] == pytest.approx(0.2)
    z_row = paired_df[paired_df["metric"] == "fisher_z_signed_r"].iloc[0]
    assert z_row["mean_difference"] == pytest.approx(np.arctanh(0.4) - np.arctanh(0.2))


def test_paired_never_pits_a_macro_candidate_against_the_references():
    register_kind("net_employment_change")
    register_kind("a")
    register_kind("macro_candidate", kind="macro")
    period_scores_df = pd.concat(
        [
            summary_rows("net_employment_change", [0.1] * 8, [0.2] * 8),
            summary_rows("a", [0.3] * 8, [0.4] * 8),
            summary_rows("macro_candidate", [0.5] * 8, [0.6] * 8, kind="macro"),
        ]
    )
    paired_df = core.paired_comparisons(period_scores_df)
    assert "macro_candidate" not in set(paired_df["candidate"])
    assert set(paired_df["candidate"]) == {"a"}


def test_collinearity_is_symmetric_with_unit_diagonal_omitted():
    for name in ("a", "b", "c"):
        register_kind(name)
    panel = synthetic_panel()
    rng = np.random.default_rng(3)
    panel = core.replace(
        panel,
        scores_by_period={
            period: pd.DataFrame(rng.normal(size=(len(UNITS), 3)), index=pd.Index(UNITS), columns=["a", "b", "c"]) for period in PERIODS
        },
    )
    collinearity_df = core.collinearity(panel, ["a", "b", "c"])
    assert len(collinearity_df) == 3
    assert (collinearity_df["candidate_a"] != collinearity_df["candidate_b"]).all()
    last = panel.scores_by_period[PERIODS[-1]]
    weights = panel.start_employment[PERIODS[-1]]
    forward = weighted_pearson(last["a"], last["b"], weights).r
    backward = weighted_pearson(last["b"], last["a"], weights).r
    assert forward == pytest.approx(backward)
    stored = collinearity_df[(collinearity_df["candidate_a"] == "a") & (collinearity_df["candidate_b"] == "b")]
    assert stored["weighted_r"].iloc[0] == pytest.approx(forward)


def test_coverage_share_reflects_missing_scores():
    register()
    panel = synthetic_panel()
    assert np.allclose(score_periods(panel, ["cand"])["coverage_share"], 1.0)
    gapped_scores = {period: frame.copy() for period, frame in panel.scores_by_period.items()}
    gapped_scores["2002_2003"].loc["u0", "cand"] = np.nan
    gapped = score_periods(core.replace(panel, scores_by_period=gapped_scores), ["cand"])
    by_period = gapped.set_index("period")["coverage_share"]
    assert by_period["2002_2003"] < 1.0
    assert by_period["2001_2002"] == pytest.approx(1.0)
