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
