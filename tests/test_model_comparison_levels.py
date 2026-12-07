"""Tests for model_comparison_levels: level panels built from small fixtures, and the reproduction gate."""

import numpy as np
import pandas as pd
import pytest

import model_comparison_levels as levels
from composition_era_validation import COVID_PERIODS, summarise_eras
from cps_detailed_measurement import HEADLINE_EXCLUDED_SEAM_PERIODS, build_detailed_trends, eligible_for_period, relative_standard_errors
from cps_detailed_validation import RSE_CUTOFF, labeled_units
from model_comparison_core import LevelPanel
from occ1990dd_soc_bridge import score_units
from synthesize_dynamic import _sector_weighted_means
from validate_bls import build_unit_scores
from weighted_stats import weighted_pearson

COMPOSITION = "composition_net_change"


def _sector_fixture():
    """Six sectors of three occupations; one occupation per sector lacks growth in the second period."""
    rng = np.random.default_rng(1)
    occupation_rows = []
    sector_rows = []
    for sector_index in range(6):
        soc_major = f"{11 + 2 * sector_index}"
        for suffix in range(3):
            occupation_rows.append(
                {
                    "OCC_CODE": f"{soc_major}-10{suffix}0",
                    "soc_major": soc_major,
                    COMPOSITION: rng.normal(),
                    "TOT_EMP_2025": rng.uniform(100, 1000),
                    "hist_emp_growth_2000_2001": rng.normal(scale=0.05),
                    "hist_emp_growth_2001_2002": np.nan if suffix == 0 else rng.normal(scale=0.05),
                }
            )
        sector_rows.append(
            {
                "soc_major": soc_major,
                "TOT_EMP_2000": rng.uniform(1e5, 1e6),
                "TOT_EMP_2001": rng.uniform(1e5, 1e6),
                "hist_emp_growth_2000_2001": rng.normal(scale=0.05),
                "hist_emp_growth_2001_2002": rng.normal(scale=0.05),
            }
        )
    return pd.DataFrame(occupation_rows), pd.DataFrame(sector_rows).set_index("soc_major")


def test_sector_panel_scores_vary_by_period_with_survivors():
    scored_df, sector_growth_df = _sector_fixture()
    panel = levels.assemble_sector_panel(scored_df, "TOT_EMP_2025", sector_growth_df, [COMPOSITION])

    assert panel.periods == ["2000_2001", "2001_2002"]
    assert panel.minimum_units == 5
    for period in panel.periods:
        growth_col = f"hist_emp_growth_{period}"
        subset_df = scored_df[[COMPOSITION, growth_col, "soc_major", "TOT_EMP_2025"]].dropna()
        expected = _sector_weighted_means(subset_df, COMPOSITION, growth_col, "TOT_EMP_2025", "soc_major", sector_growth_df)
        pd.testing.assert_series_equal(
            panel.scores_by_period[period][COMPOSITION].reindex(expected.index),
            expected["sector_score"],
            check_names=False,
        )
        pd.testing.assert_series_equal(panel.growth[period].reindex(expected.index), expected["sector_growth"], check_names=False)
        pd.testing.assert_series_equal(
            panel.start_employment[period].reindex(expected.index), expected["sector_employment"], check_names=False
        )
    first, second = (panel.scores_by_period[period][COMPOSITION] for period in panel.periods)
    assert not np.allclose(first, second)
    assert set(COVID_PERIODS) <= panel.excluded_periods


def test_sector_panel_skips_score_with_too_few_occupations():
    scored_df, sector_growth_df = _sector_fixture()
    scored_df["thin_index"] = np.nan
    scored_df.loc[:8, "thin_index"] = 1.0 + np.arange(9)
    panel = levels.assemble_sector_panel(scored_df, "TOT_EMP_2025", sector_growth_df, [COMPOSITION, "thin_index"])
    assert panel.scores_by_period["2000_2001"]["thin_index"].isna().all()


def _occupation_fixture():
    rng = np.random.default_rng(2)
    membership_rows, scored_rows, trend_rows = [], [], []
    for unit_index in range(25):
        unit_id = f"unit{unit_index:02d}"
        for member in range(2):
            code = f"{11 + unit_index % 10}-{unit_index:02d}{member}0"
            membership_rows.append({"unit_id": unit_id, "oews_code": code, "year": "2022"})
            scored_rows.append({"OCC_CODE": code, COMPOSITION: rng.normal(), "TOT_EMP_2025": rng.uniform(100, 1000)})
        trend_rows.append({"unit_id": unit_id, "TOT_EMP_2023": rng.uniform(1e3, 1e4), "emp_growth_2023_2024": rng.normal(scale=0.05)})
    return pd.DataFrame(scored_rows), pd.DataFrame(membership_rows), pd.DataFrame(trend_rows)


def test_occupation_panel_uses_build_unit_scores():
    scored_df, membership_df, trends_df = _occupation_fixture()
    panel = levels.assemble_occupation_panel(scored_df, "TOT_EMP_2025", trends_df, membership_df, [COMPOSITION])

    expected = build_unit_scores(scored_df, membership_df, "TOT_EMP_2025", [COMPOSITION]).set_index("unit_id")[COMPOSITION]
    assert panel.periods == ["2023_2024"]
    assert panel.minimum_units == 20
    pd.testing.assert_series_equal(panel.scores_by_period["2023_2024"][COMPOSITION].reindex(expected.index), expected, check_names=False)
    pd.testing.assert_series_equal(
        panel.start_employment["2023_2024"].reindex(trends_df["unit_id"]),
        trends_df.set_index("unit_id")["TOT_EMP_2023"],
        check_names=False,
    )


def _detailed_fixture():
    """Thirty occ1990dd units over 2009-2023, with sampling variance that makes some cells ineligible."""
    rng = np.random.default_rng(3)
    panel_rows = []
    for unit in range(30):
        base = rng.uniform(50, 500)
        for year in range(2009, 2024):
            employed = base * (1 + rng.normal(scale=0.05))
            relative_error = 0.3 if (unit % 7 == 0 and year == 2015) else 0.05
            panel_rows.append(
                {
                    "occ1990dd": 100 + unit,
                    "universe": "all_employed",
                    "year": year,
                    "employed_thousands": employed,
                    "sampling_variance": (relative_error * employed) ** 2,
                }
            )
    panel_df = pd.DataFrame(panel_rows)
    unit_scores_df = pd.DataFrame(
        {
            "occ1990dd": 100 + np.arange(30),
            "labeled_share": np.where(np.arange(30) % 5 == 0, 0.5, 1.0),
            COMPOSITION: rng.normal(size=30),
        }
    )
    return panel_df, unit_scores_df


def test_cps_detailed_panel_applies_eligibility_labeling_and_seams():
    panel_df, unit_scores_df = _detailed_fixture()
    panel = levels.assemble_cps_detailed_panel(unit_scores_df, panel_df, [COMPOSITION])

    rse_df = relative_standard_errors(panel_df)
    labeled = labeled_units(unit_scores_df)
    for period in panel.periods:
        start_year, end_year = (int(part) for part in period.split("_"))
        expected = eligible_for_period(rse_df, start_year, end_year, RSE_CUTOFF).intersection(labeled)
        assert sorted(panel.eligible_units[period]) == sorted(expected)
    assert sorted(panel.eligible_units["2014_2015"]) != sorted(panel.eligible_units["2012_2013"])
    assert set(COVID_PERIODS) <= panel.excluded_periods
    assert set(HEADLINE_EXCLUDED_SEAM_PERIODS) <= panel.excluded_periods
    trends_df = build_detailed_trends(panel_df).set_index("occ1990dd")
    pd.testing.assert_series_equal(panel.growth["2012_2013"], trends_df["hist_emp_growth_2012_2013"], check_names=False)


def test_soc_candidate_reaches_occ1990dd_without_changing_labeled_share():
    bridge_weights_df = pd.DataFrame(
        {
            "occ1990dd": [1, 1, 2, 2, 3],
            "soc_2018_code": ["11-1011", "11-1021", "11-1021", "13-1011", "15-1211"],
            "weight": [0.6, 0.4, 0.5, 0.5, 1.0],
        }
    )
    soc_scores_df = pd.DataFrame(
        {"OCC_CODE": ["11-1011", "11-1021", "15-1211"], COMPOSITION: [0.1, 0.3, 0.5], "net_employment_change": [1.0, 2.0, 3.0]}
    )
    soc_candidates_df = pd.DataFrame({"OCC_CODE": ["11-1011", "11-1021", "13-1011"], "external_index": [10.0, 20.0, 30.0]})
    occ1990dd_candidates_df = pd.DataFrame({"occ1990dd": [1, 3], "native_index": [7.0, 9.0]})

    with_candidates = levels.detailed_unit_scores(
        bridge_weights_df, soc_scores_df, [COMPOSITION, "net_employment_change"], soc_candidates_df, occ1990dd_candidates_df
    ).set_index("occ1990dd")
    without = score_units(bridge_weights_df, "occ1990dd", soc_scores_df, [COMPOSITION, "net_employment_change"]).set_index("occ1990dd")

    pd.testing.assert_series_equal(with_candidates["labeled_share"], without["labeled_share"])
    pd.testing.assert_series_equal(with_candidates[COMPOSITION], without[COMPOSITION])
    assert with_candidates.loc[1, "external_index"] == pytest.approx(0.6 * 10 + 0.4 * 20)
    assert with_candidates.loc[2, "external_index"] == pytest.approx(25.0)
    assert np.isnan(with_candidates.loc[3, "external_index"])
    assert with_candidates.loc[3, "native_index"] == 9.0
    assert np.isnan(with_candidates.loc[2, "native_index"])


def test_occ1990dd_native_candidate_in_both_tables_uses_its_native_value():
    bridge_weights_df = pd.DataFrame(
        {"occ1990dd": [1, 1, 2], "soc_2018_code": ["11-1011", "11-1021", "11-1021"], "weight": [0.6, 0.4, 1.0]}
    )
    soc_scores_df = pd.DataFrame({"OCC_CODE": ["11-1011", "11-1021"], COMPOSITION: [0.1, 0.3]})
    # the SOC copy of routine_task_intensity is what competing_models carries over the bridge
    soc_candidates_df = pd.DataFrame({"OCC_CODE": ["11-1011", "11-1021"], "routine_task_intensity": [100.0, 200.0]})
    occ1990dd_candidates_df = pd.DataFrame({"occ1990dd": [1, 2], "routine_task_intensity": [1.5, -0.5]})

    unit_scores_df = levels.detailed_unit_scores(
        bridge_weights_df, soc_scores_df, [COMPOSITION], soc_candidates_df, occ1990dd_candidates_df
    ).set_index("occ1990dd")

    assert list(unit_scores_df.columns).count("routine_task_intensity") == 1
    assert unit_scores_df["routine_task_intensity"].tolist() == [1.5, -0.5]


def _reproduction_panel():
    """Twelve periods 2010-2022, eight units, own score with known raw r per period."""
    rng = np.random.default_rng(4)
    periods = [f"{year}_{year + 1}" for year in range(2010, 2024)]
    units = pd.Index([f"u{index}" for index in range(8)])
    growth, employment, scores = {}, {}, {}
    for period in periods:
        score = pd.Series(rng.normal(size=len(units)), index=units)
        growth[period] = 0.4 * score + pd.Series(rng.normal(size=len(units)), index=units) + 0.02
        employment[period] = pd.Series(rng.uniform(100, 1000, size=len(units)), index=units)
        scores[period] = pd.DataFrame({COMPOSITION: score})
    return LevelPanel(
        level="oews_sector",
        periods=periods,
        growth=pd.DataFrame(growth),
        start_employment=pd.DataFrame(employment),
        scores_by_period=scores,
        eligible_units={period: units for period in periods},
        excluded_periods=frozenset(COVID_PERIODS),
        minimum_units=5,
    )


def _existing_era_csv(panel: LevelPanel, path) -> pd.DataFrame:
    """The era table the existing harness would write: raw weighted r per period, then summarise_eras."""
    rows = []
    for period in panel.periods:
        fit = weighted_pearson(panel.scores_by_period[period][COMPOSITION], panel.growth[period], panel.start_employment[period])
        rows.append(
            {
                "period": period,
                "score": COMPOSITION,
                "fit_r": fit.r,
                "fit_r_unweighted": fit.unweighted_r,
                "fit_p": fit.p,
                "n_units": fit.n,
                "era": "ai" if int(period.split("_")[0]) >= 2022 else "pre_ai",
                "is_covid": period in COVID_PERIODS,
            }
        )
    era_df = summarise_eras(pd.DataFrame(rows))
    era_df.to_csv(path, index=False)
    return era_df


def test_reproduction_mismatches_empty_when_means_match(tmp_path):
    panel = _reproduction_panel()
    era_path = tmp_path / "era.csv"
    _existing_era_csv(panel, era_path)
    assert levels.reproduction_mismatches(panel, str(era_path)).empty


def test_reproduction_mismatches_reports_row_when_off(tmp_path):
    panel = _reproduction_panel()
    era_path = tmp_path / "era.csv"
    era_df = _existing_era_csv(panel, era_path)
    era_df.loc[era_df["era"] == "ai", "mean_r"] += 1e-6
    era_df.to_csv(era_path, index=False)

    mismatches = levels.reproduction_mismatches(panel, str(era_path))
    assert len(mismatches) == 1
    assert mismatches.iloc[0]["score"] == COMPOSITION
    assert mismatches.iloc[0]["era"] == "ai"


def test_reproduction_mismatches_reports_missing_period(tmp_path):
    panel = _reproduction_panel()
    era_path = tmp_path / "era.csv"
    era_df = _existing_era_csv(panel, era_path)
    era_df.loc[era_df["era"] == "pre_ai", "n_periods"] += 1
    era_df.to_csv(era_path, index=False)
    assert len(levels.reproduction_mismatches(panel, str(era_path))) == 1


def test_reproduction_mismatches_filters_run_and_drops_seam_periods(tmp_path):
    panel = _reproduction_panel()
    seam_period = "2010_2011"
    panel = LevelPanel(**{**panel.__dict__, "excluded_periods": panel.excluded_periods | {seam_period}})
    kept_panel = LevelPanel(**{**panel.__dict__, "periods": [period for period in panel.periods if period != seam_period]})
    headline_df = _existing_era_csv(kept_panel, tmp_path / "headline.csv").assign(run="headline")
    other_df = headline_df.assign(run="seams_included", mean_r=0.0)
    era_path = tmp_path / "era.csv"
    pd.concat([headline_df, other_df]).to_csv(era_path, index=False)
    assert levels.reproduction_mismatches(panel, str(era_path), run="headline").empty


def test_builders_return_none_with_warning_when_inputs_absent(monkeypatch, tmp_path):
    import composition_era_validation as era_validation

    monkeypatch.setattr(era_validation, "COMPOSITION_REPORT_PATH", str(tmp_path / "absent.csv"))
    empty_soc = pd.DataFrame(columns=["OCC_CODE"])
    with pytest.warns(UserWarning, match="absent.csv"):
        assert levels.build_oews_sector_panel(empty_soc) is None
