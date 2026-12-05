"""Tests for cps_detailed_validation.py — the detailed-level and 22-major-rollup era tests, on synthetic panels."""

import os

import numpy as np
import pandas as pd
import pytest

import composition_era_validation
from cps_detailed_measurement import build_detailed_trends
from cps_detailed_validation import (
    MINIMUM_ROLLUP_MAJORS,
    build_rollup_trends,
    corrected_correlation,
    detailed_multi_year_correlations,
    detailed_period_correlations,
    labeled_units,
    major_period_correlations,
    major_scores,
    oews_major_agreement,
    oews_start_employment,
    published_ten_group_agreement,
    rollup_to_majors,
    run_major_level,
    run_views,
)
from weighted_stats import weighted_pearson


def panel_rows(cells):
    return pd.DataFrame(
        [
            {
                "year": year,
                "occ1990dd": code,
                "universe": "all_employed",
                "employed_thousands": employed,
                "person_months": 100,
                "distinct_households": 40.0,
                "months_observed": 12,
                "sampling_variance": variance,
            }
            for year, code, employed, variance in cells
        ]
    )


def synthetic_inputs(years=(2021, 2022, 2023), unit_count=30, slope=0.05, variance=0.01, unlabeled_units=()):
    """Growth rises with the score, plus a small deterministic wobble, so r is positive but below 1."""
    cells, score_rows = [], []
    for unit in range(1, unit_count + 1):
        score = unit / unit_count
        level = 1000.0
        for year in years:
            cells.append((year, unit, level, variance))
            level *= 1 + slope * score + 0.002 * ((unit * 7) % 5)
        score_rows.append({"occ1990dd": unit, "composition_net_change": score, "labeled_share": 0.5 if unit in unlabeled_units else 1.0})
    return panel_rows(cells), pd.DataFrame(score_rows)


class TestCorrectedCorrelation:
    @pytest.mark.parametrize(
        ("raw_r", "reliability", "expected"),
        [(0.3, 0.25, 0.6), (0.3, 0.0, np.nan), (0.3, np.nan, np.nan), (0.9, 0.5, np.nan)],  # last: |corrected| >= 1 is undefined
    )
    def test_rule(self, raw_r, reliability, expected):
        result = corrected_correlation(raw_r, reliability)
        assert (np.isnan(result) and np.isnan(expected)) or result == pytest.approx(expected)


class TestDetailedPeriodCorrelations:
    def test_one_row_per_period_and_score_with_a_positive_fit(self):
        panel_df, unit_scores_df = synthetic_inputs()
        period_df = detailed_period_correlations(
            unit_scores_df, build_detailed_trends(panel_df), panel_df, ["composition_net_change"], labeled_units(unit_scores_df)
        )
        assert set(period_df["period"]) == {"2021_2022", "2022_2023"}
        assert (period_df["fit_r"] > 0.5).all()
        assert period_df.set_index("period").loc["2022_2023", "era"] == "ai"

    def test_detailed_fit_is_weighted_by_start_employment_and_keeps_the_unweighted_r(self):
        panel_df, unit_scores_df = synthetic_inputs()
        # Make unit 1 enormous and send it against the trend: the weighted r must fall below the unweighted one.
        big = (panel_df["occ1990dd"] == 1) & (panel_df["year"] == 2022)
        panel_df.loc[big, "employed_thousands"] = 1e7
        panel_df.loc[(panel_df["occ1990dd"] == 1) & (panel_df["year"] == 2023), "employed_thousands"] = 3e7
        trends_df = build_detailed_trends(panel_df)
        period_df = detailed_period_correlations(
            unit_scores_df, trends_df, panel_df, ["composition_net_change"], pd.Index(range(1, 31)), cutoff=None
        )
        row = period_df[period_df["period"] == "2022_2023"].iloc[0]
        indexed_trends_df = trends_df.set_index("occ1990dd")
        expected = weighted_pearson(
            unit_scores_df.set_index("occ1990dd")["composition_net_change"],
            indexed_trends_df["emp_growth_2022_2023"],
            indexed_trends_df["TOT_EMP_2022"],
        )
        assert row["fit_r"] == pytest.approx(expected.r)
        assert row["fit_r_unweighted"] == pytest.approx(expected.unweighted_r)
        assert row["fit_r"] < row["fit_r_unweighted"]

    def test_units_below_the_labeled_share_floor_are_excluded(self):
        panel_df, unit_scores_df = synthetic_inputs(unlabeled_units=range(1, 6))
        period_df = detailed_period_correlations(
            unit_scores_df, build_detailed_trends(panel_df), panel_df, ["composition_net_change"], labeled_units(unit_scores_df)
        )
        assert (period_df["n_units"] == 25).all()

    def test_seam_periods_are_flagged(self):
        panel_df, unit_scores_df = synthetic_inputs(years=(2010, 2011, 2022, 2024, 2025))
        period_df = detailed_period_correlations(
            unit_scores_df, build_detailed_trends(panel_df), panel_df, ["composition_net_change"], labeled_units(unit_scores_df)
        )
        assert period_df.set_index("period")["is_seam"].to_dict() == {
            "2010_2011": True,
            "2011_2022": False,
            "2022_2024": False,
            "2024_2025": True,
        }


class TestDetailedMultiYearCorrelations:
    def test_computes_rolling_three_and_four_year_windows_across_universes(self):
        years = tuple(range(2019, 2027))
        all_employed_df, unit_scores_df = synthetic_inputs(years=years, unit_count=30, slope=0.05, variance=1.0)
        wage_salary_df = all_employed_df.assign(universe="wage_salary", employed_thousands=all_employed_df["employed_thousands"] * 0.9)
        panel_df = pd.concat([all_employed_df, wage_salary_df], ignore_index=True)

        multi_year_df = detailed_multi_year_correlations(
            unit_scores_df, panel_df, ["composition_net_change"], labeled_units(unit_scores_df)
        )
        expected_windows = {
            "2019_2022",
            "2020_2023",
            "2021_2024",
            "2022_2025",
            "2023_2026",
            "2019_2023",
            "2020_2024",
            "2021_2025",
            "2022_2026",
        }
        assert set(multi_year_df["universe"]) == {"all_employed", "wage_salary"}
        assert set(multi_year_df["window"]) == expected_windows
        assert (multi_year_df["fit_r"] > 0.7).all()
        assert (multi_year_df["reliability"] > 0.5).all()

        by_window = multi_year_df[multi_year_df["universe"] == "wage_salary"].set_index("window")
        assert bool(by_window.loc["2019_2022", "spans_covid"])
        assert bool(by_window.loc["2019_2022", "spans_seam"])
        assert by_window.loc["2019_2022", "era"] == "pre_ai"
        assert by_window.loc["2019_2023", "era"] == "mixed"
        assert not bool(by_window.loc["2022_2025", "spans_covid"])
        assert bool(by_window.loc["2022_2025", "spans_seam"])  # spans 2024_2025
        assert by_window.loc["2022_2025", "era"] == "ai"
        assert by_window.loc["2022_2026", "horizon_years"] == 4


class TestRunViews:
    def test_headline_drops_seams_and_corrected_swaps_in_corrected_r(self):
        period_df = pd.DataFrame(
            {
                "period": ["2010_2011", "2012_2013"],
                "score": ["composition_net_change"] * 2,
                "fit_r": [0.1, 0.2],
                "fit_p": [0.5, 0.4],
                "n_units": [100, 100],
                "era": ["pre_ai"] * 2,
                "is_covid": [False, False],
                "is_seam": [True, False],
                "reliability": [0.25, 0.25],
                "fit_r_corrected": [0.2, 0.4],
            }
        )
        views = run_views(period_df, period_df, None)
        assert views["headline"]["period"].tolist() == ["2012_2013"]
        assert views["noise_corrected"]["fit_r"].tolist() == [0.4]
        assert views["seams_included"]["period"].tolist() == ["2010_2011", "2012_2013"]
        assert "direct_scores_diagnostic" not in views


class TestChartLevels:
    @pytest.mark.parametrize(
        ("level", "chart_name"),
        [
            ("cps_detailed", composition_era_validation.CPS_DETAILED_CHART_NAME),
            ("cps_major", composition_era_validation.CPS_MAJOR_CHART_NAME),
        ],
    )
    def test_new_levels_write_their_own_chart(self, tmp_path, level, chart_name):
        period_df = pd.DataFrame(
            {
                "period": ["2020_2021", "2021_2022", "2022_2023"],
                "score": ["composition_net_change"] * 3,
                "fit_r": [0.1, 0.2, 0.15],
                "fit_p": [0.3, 0.01, 0.2],
                "n_units": [250, 260, 255],
                "era": ["pre_ai", "pre_ai", "ai"],
                "is_covid": [True, False, False],
            }
        )
        composition_era_validation.plot_signal_over_time(period_df, str(tmp_path), level=level)
        assert os.path.exists(tmp_path / chart_name)


class TestRollupToMajors:
    def test_detailed_employment_is_split_by_bridge_weight(self):
        panel_df = panel_rows([(2010, 4, 100.0, 1.0)])
        bridge_weights_df = pd.DataFrame(
            {"occ1990dd": [4, 4, 4], "soc_2018_code": ["11-1011", "11-1021", "13-1011"], "weight": [0.5, 0.25, 0.25]}
        )
        rollup_df = rollup_to_majors(panel_df, bridge_weights_df).set_index("soc_major")
        assert rollup_df.loc["11", "employed_thousands"] == pytest.approx(75.0)
        assert rollup_df.loc["13", "employed_thousands"] == pytest.approx(25.0)

    def test_the_trend_table_carries_the_shared_growth_columns(self):
        rollup_df = pd.DataFrame({"year": [2021, 2022, 2023], "soc_major": ["11"] * 3, "employed_thousands": [100.0, 110.0, 121.0]})
        trends_df = build_rollup_trends(rollup_df)
        assert trends_df.loc[0, "emp_growth_2022_2023"] == pytest.approx(0.10)


def _major_inputs(slope):
    majors = [f"{code:02d}" for code in range(11, 55, 2)]  # 22 two-digit majors
    scored_df = pd.DataFrame(
        {"OCC_CODE": [f"{major}-1011" for major in majors], "composition_net_change": np.linspace(0, 1, 22), "TOT_EMP_2025": 1000.0}
    )
    rollup_df = pd.DataFrame(
        [
            {"year": year, "soc_major": major, "employed_thousands": 100.0 * (1 + slope * score + 0.003 * (index % 3)) ** (year - 2021)}
            for index, (major, score) in enumerate(zip(majors, np.linspace(0, 1, 22)))
            for year in (2021, 2022, 2023)
        ]
    )
    return scored_df, build_rollup_trends(rollup_df)


class TestMajorPeriodCorrelations:
    def test_positive_fit_at_n_22(self):
        scored_df, trends_df = _major_inputs(slope=0.05)
        period_df = major_period_correlations(
            major_scores(scored_df, "TOT_EMP_2025", ["composition_net_change"]), trends_df, ["composition_net_change"]
        )
        assert (period_df["n_units"] == 22).all()
        assert (period_df["fit_r"] > 0.5).all()

    def test_majors_are_weighted_by_rollup_start_employment(self):
        scored_df, trends_df = _major_inputs(slope=0.05)
        trends_df.loc[0, "emp_growth_2022_2023"] = 3.0
        trends_df.loc[0, "TOT_EMP_2022"] = 1e9
        scores_df = major_scores(scored_df, "TOT_EMP_2025", ["composition_net_change"])
        period_df = major_period_correlations(scores_df, trends_df, ["composition_net_change"])
        row = period_df[period_df["period"] == "2022_2023"].iloc[0]
        expected = weighted_pearson(scores_df["composition_net_change"], trends_df["emp_growth_2022_2023"], trends_df["TOT_EMP_2022"])
        assert row["fit_r"] == pytest.approx(expected.r)
        assert row["fit_r_unweighted"] == pytest.approx(expected.unweighted_r)
        assert abs(row["fit_r"] - row["fit_r_unweighted"]) > 0.01

    def test_fewer_than_twenty_majors_gives_no_row(self):
        scored_df, trends_df = _major_inputs(slope=0.05)
        thin_scores_df = major_scores(scored_df.head(MINIMUM_ROLLUP_MAJORS - 1), "TOT_EMP_2025", ["composition_net_change"])
        assert major_period_correlations(thin_scores_df, trends_df, ["composition_net_change"]).empty

    def test_run_major_level_writes_wage_salary_rollup(self, tmp_path, monkeypatch):
        majors = [f"{code:02d}" for code in range(11, 55, 2)]
        scored_df = pd.DataFrame(
            {"OCC_CODE": [f"{major}-1011" for major in majors], "composition_net_change": np.linspace(0, 1, 22), "TOT_EMP_2025": 1000.0}
        )
        bridge_weights_df = pd.DataFrame(
            {"occ1990dd": list(range(1, 23)), "soc_2018_code": [f"{major}-1011" for major in majors], "weight": 1.0}
        )
        panel_rows_list = []
        for year in (2021, 2022, 2023):
            for index, _ in enumerate(majors, start=1):
                for universe, scale in (("all_employed", 1.0), ("wage_salary", 0.85)):
                    panel_rows_list.append(
                        {
                            "year": year,
                            "occ1990dd": index,
                            "universe": universe,
                            "employed_thousands": scale * (100.0 + index * (year - 2020)),
                            "person_months": 100,
                            "distinct_households": 40.0,
                            "months_observed": 12,
                            "sampling_variance": 1.0,
                        }
                    )
        panel_df = pd.DataFrame(panel_rows_list)
        published_path = tmp_path / "published_10.csv"
        pd.DataFrame({"year": [2021, 2022, 2023], "cps_group": ["sales and related occupations"] * 3, "employed_thousands": 100.0}).to_csv(
            published_path, index=False
        )
        wage_salary_out = tmp_path / "wage_salary_rollup.csv"
        monkeypatch.setattr(cps_detailed_validation, "ROLLUP_TRENDS_OUTPUT_PATH", str(tmp_path / "rollup.csv"))
        monkeypatch.setattr(cps_detailed_validation, "WAGE_SALARY_ROLLUP_TRENDS_OUTPUT_PATH", str(wage_salary_out))
        monkeypatch.setattr(cps_detailed_validation, "MAJOR_ERA_OUTPUT_PATH", str(tmp_path / "major_era.csv"))
        monkeypatch.setattr(cps_detailed_validation, "MAJOR_CYCLE_OUTPUT_PATH", str(tmp_path / "major_cycle.csv"))
        monkeypatch.setattr(cps_detailed_validation, "PUBLISHED_AGREEMENT_OUTPUT_PATH", str(tmp_path / "pub_agree.csv"))
        monkeypatch.setattr(cps_detailed_validation, "PUBLISHED_TEN_GROUP_PANEL_PATH", str(published_path))
        monkeypatch.setattr(cps_detailed_validation, "SECTOR_TRENDS_PATH", str(tmp_path / "absent_oews.csv"))
        monkeypatch.setattr(
            cps_detailed_validation.era_validation,
            "load_scored_occupations",
            lambda: (scored_df, "TOT_EMP_2025", "unused", ["composition_net_change"]),
        )
        monkeypatch.setattr(cps_detailed_validation.era_validation, "unemployment_change_by_period", lambda periods: None)
        monkeypatch.setattr(cps_detailed_validation.era_validation, "plot_signal_over_time", lambda *args, **kwargs: None)

        run_major_level(panel_df, bridge_weights_df, str(tmp_path))
        assert wage_salary_out.exists()
        written_df = pd.read_csv(wage_salary_out)
        assert len(written_df) == 22
        assert "TOT_EMP_2022" in written_df.columns
        assert "emp_growth_2022_2023" in written_df.columns


class TestAgreementReports:
    def test_oews_agreement_pairs_each_major_with_itself(self):
        wage_salary_trends_df = build_rollup_trends(
            pd.DataFrame({"year": [2021, 2022], "soc_major": ["11", "11"], "employed_thousands": [100.0, 110.0]})
        )
        sector_trends_df = pd.DataFrame({"soc_major": ["11"], "TOT_EMP_2021": [200.0], "TOT_EMP_2022": [210.0]})
        agreement_df = oews_major_agreement(wage_salary_trends_df, sector_trends_df)
        assert agreement_df.loc[0, "soc_major"] == "11"
        assert agreement_df.loc[0, "oews_growth"] == pytest.approx(0.05)
        assert agreement_df.loc[0, "cps_growth"] == pytest.approx(0.10)
        assert oews_start_employment(agreement_df, sector_trends_df).tolist() == [200.0]

    def test_published_agreement_labels_the_reconstruction_segments(self):
        rollup_df = pd.DataFrame({"year": [1990, 2001, 2010], "soc_major": ["41"] * 3, "employed_thousands": [110.0, 100.0, 99.0]})
        published_df = pd.DataFrame(
            {"year": [1990, 2001, 2010], "cps_group": ["sales and related occupations"] * 3, "employed_thousands": [100.0, 100.0, 100.0]}
        )
        agreement_df = published_ten_group_agreement(rollup_df, published_df).set_index("year")
        assert agreement_df.loc[1990, "segment"] == "reconstruction_1983_1999"
        assert agreement_df.loc[2001, "segment"] == "bridge_2000_2002"
        assert agreement_df.loc[2010, "segment"] == "published_2003_on"
        assert agreement_df.loc[1990, "relative_difference"] == pytest.approx(0.10)


import cps_detailed_validation  # noqa: E402


class TestRun:
    def test_a_missing_seed_warns_and_skips(self, tmp_path):
        with pytest.warns(UserWarning, match="IPUMS"):
            assert cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(tmp_path / "absent.csv")) is None

    def test_a_failed_g4_withholds_both_detailed_levels(self, tmp_path, monkeypatch):
        panel_df, unit_scores_df = synthetic_inputs()
        seed_path, crosstab_path = tmp_path / "panel.csv", tmp_path / "crosstab.csv"
        panel_df.to_csv(seed_path, index=False)
        pd.DataFrame({"coding_block": ["2003_2010"], "occ1990dd": [1], "census_code": [10], "employed_thousands": [1.0]}).to_csv(
            crosstab_path, index=False
        )

        for output_name in (
            "PANEL_OUTPUT_PATH",
            "TRENDS_OUTPUT_PATH",
            "RELIABILITY_OUTPUT_PATH",
            "SEAM_BREAKS_OUTPUT_PATH",
            "UNIT_SCORES_OUTPUT_PATH",
            "STABILITY_OUTPUT_PATH",
            "BRIDGE_CHECK_OUTPUT_PATH",
        ):
            monkeypatch.setattr(cps_detailed_validation, output_name, str(tmp_path / f"{output_name}.csv"))
        monkeypatch.setattr(cps_detailed_validation, "COMPOSITION_REPORT_PATH", str(seed_path))  # any existing file
        monkeypatch.setattr(
            cps_detailed_validation, "load_soc_scores", lambda: (pd.DataFrame({"OCC_CODE": []}), ["composition_net_change"])
        )
        monkeypatch.setattr(cps_detailed_validation, "load_anchor_employment", lambda: pd.Series(dtype=float))
        monkeypatch.setattr(cps_detailed_validation, "load_soc_tables", lambda: None)
        monkeypatch.setattr(
            cps_detailed_validation,
            "build_bridge_weights",
            lambda anchor, tables: pd.DataFrame({"occ1990dd": [1], "soc_2018_code": ["A"], "weight": [1.0]}),
        )
        monkeypatch.setattr(cps_detailed_validation, "score_units", lambda *arguments: unit_scores_df)
        monkeypatch.setattr(cps_detailed_validation, "occ1990dd_composition_stability", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(cps_detailed_validation, "OCCUPATION_TRENDS_PATH", str(seed_path))
        monkeypatch.setattr(cps_detailed_validation, "census_scores_by_block", lambda *arguments: {})
        monkeypatch.setattr(cps_detailed_validation, "direct_unit_scores", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(
            cps_detailed_validation,
            "bridge_check",
            lambda *arguments: pd.DataFrame({"coding_block": ["2003_2010"], "block_pearson_r": [0.3], "block_gate_passed": [False]}),
        )

        def must_not_run(*arguments, **keyword_arguments):
            raise AssertionError("a detailed level ran despite a failed G4")

        monkeypatch.setattr(cps_detailed_validation, "run_detailed_level", must_not_run)
        monkeypatch.setattr(cps_detailed_validation, "run_major_level", must_not_run)
        with pytest.warns(UserWarning, match="G4"):
            assert (
                cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(seed_path), crosstab_seed_path=str(crosstab_path))
                is None
            )
        assert os.path.exists(tmp_path / "BRIDGE_CHECK_OUTPUT_PATH.csv")

    def test_missing_seed_sets_g4_verdict_to_false(self, tmp_path):
        cps_detailed_validation.LAST_RUN_G4_PASSED = None
        with pytest.warns(UserWarning, match="IPUMS"):
            cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(tmp_path / "absent.csv"))
        assert cps_detailed_validation.LAST_RUN_G4_PASSED is False

    def test_missing_composition_report_sets_g4_verdict_to_false(self, tmp_path, monkeypatch):
        panel_df, _ = synthetic_inputs()
        seed_path = tmp_path / "panel.csv"
        panel_df.to_csv(seed_path, index=False)
        cps_detailed_validation.LAST_RUN_G4_PASSED = None
        monkeypatch.setattr(cps_detailed_validation, "COMPOSITION_REPORT_PATH", str(tmp_path / "absent_report.csv"))
        with pytest.warns(UserWarning, match="composition stage"):
            cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(seed_path))
        assert cps_detailed_validation.LAST_RUN_G4_PASSED is False

    def test_missing_crosstab_seed_sets_g4_verdict_to_false(self, tmp_path, monkeypatch):
        panel_df, unit_scores_df = synthetic_inputs()
        seed_path = tmp_path / "panel.csv"
        panel_df.to_csv(seed_path, index=False)
        cps_detailed_validation.LAST_RUN_G4_PASSED = None
        monkeypatch.setattr(cps_detailed_validation, "COMPOSITION_REPORT_PATH", str(seed_path))  # any existing file
        monkeypatch.setattr(
            cps_detailed_validation, "load_soc_scores", lambda: (pd.DataFrame({"OCC_CODE": []}), ["composition_net_change"])
        )
        monkeypatch.setattr(cps_detailed_validation, "load_anchor_employment", lambda: pd.Series(dtype=float))
        monkeypatch.setattr(cps_detailed_validation, "load_soc_tables", lambda: None)
        monkeypatch.setattr(
            cps_detailed_validation,
            "build_bridge_weights",
            lambda anchor, tables: pd.DataFrame({"occ1990dd": [1], "soc_2018_code": ["A"], "weight": [1.0]}),
        )
        monkeypatch.setattr(cps_detailed_validation, "score_units", lambda *arguments: unit_scores_df)
        monkeypatch.setattr(cps_detailed_validation, "occ1990dd_composition_stability", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(cps_detailed_validation, "OCCUPATION_TRENDS_PATH", str(seed_path))
        for output_name in (
            "PANEL_OUTPUT_PATH",
            "TRENDS_OUTPUT_PATH",
            "RELIABILITY_OUTPUT_PATH",
            "SEAM_BREAKS_OUTPUT_PATH",
            "UNIT_SCORES_OUTPUT_PATH",
            "STABILITY_OUTPUT_PATH",
        ):
            monkeypatch.setattr(cps_detailed_validation, output_name, str(tmp_path / f"{output_name}.csv"))
        with pytest.warns(UserWarning, match="gate G4 cannot run"):
            cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(seed_path), crosstab_seed_path=str(tmp_path / "absent.csv"))
        assert cps_detailed_validation.LAST_RUN_G4_PASSED is False

    def test_failed_g4_sets_verdict_to_false(self, tmp_path, monkeypatch):
        panel_df, unit_scores_df = synthetic_inputs()
        seed_path, crosstab_path = tmp_path / "panel.csv", tmp_path / "crosstab.csv"
        panel_df.to_csv(seed_path, index=False)
        pd.DataFrame({"coding_block": ["2003_2010"], "occ1990dd": [1], "census_code": [10], "employed_thousands": [1.0]}).to_csv(
            crosstab_path, index=False
        )
        cps_detailed_validation.LAST_RUN_G4_PASSED = None
        for output_name in (
            "PANEL_OUTPUT_PATH",
            "TRENDS_OUTPUT_PATH",
            "RELIABILITY_OUTPUT_PATH",
            "SEAM_BREAKS_OUTPUT_PATH",
            "UNIT_SCORES_OUTPUT_PATH",
            "STABILITY_OUTPUT_PATH",
            "BRIDGE_CHECK_OUTPUT_PATH",
        ):
            monkeypatch.setattr(cps_detailed_validation, output_name, str(tmp_path / f"{output_name}.csv"))
        monkeypatch.setattr(cps_detailed_validation, "COMPOSITION_REPORT_PATH", str(seed_path))
        monkeypatch.setattr(
            cps_detailed_validation, "load_soc_scores", lambda: (pd.DataFrame({"OCC_CODE": []}), ["composition_net_change"])
        )
        monkeypatch.setattr(cps_detailed_validation, "load_anchor_employment", lambda: pd.Series(dtype=float))
        monkeypatch.setattr(cps_detailed_validation, "load_soc_tables", lambda: None)
        monkeypatch.setattr(
            cps_detailed_validation,
            "build_bridge_weights",
            lambda anchor, tables: pd.DataFrame({"occ1990dd": [1], "soc_2018_code": ["A"], "weight": [1.0]}),
        )
        monkeypatch.setattr(cps_detailed_validation, "score_units", lambda *arguments: unit_scores_df)
        monkeypatch.setattr(cps_detailed_validation, "occ1990dd_composition_stability", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(cps_detailed_validation, "OCCUPATION_TRENDS_PATH", str(seed_path))
        monkeypatch.setattr(cps_detailed_validation, "census_scores_by_block", lambda *arguments: {})
        monkeypatch.setattr(cps_detailed_validation, "direct_unit_scores", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(
            cps_detailed_validation,
            "bridge_check",
            lambda *arguments: pd.DataFrame(
                {
                    "coding_block": ["2003_2010", "2011_2019", "2020_2026"],
                    "block_pearson_r": [0.3, 0.3, 0.3],
                    "block_gate_passed": [False, False, False],
                }
            ),
        )
        monkeypatch.setattr(cps_detailed_validation, "run_detailed_level", lambda *args, **kwargs: None)
        monkeypatch.setattr(cps_detailed_validation, "run_major_level", lambda *args, **kwargs: None)
        with pytest.warns(UserWarning, match="G4 failed"):
            cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(seed_path), crosstab_seed_path=str(crosstab_path))
        assert cps_detailed_validation.LAST_RUN_G4_PASSED is False

    def test_passed_g4_sets_verdict_to_true(self, tmp_path, monkeypatch):
        panel_df, unit_scores_df = synthetic_inputs()
        seed_path, crosstab_path = tmp_path / "panel.csv", tmp_path / "crosstab.csv"
        panel_df.to_csv(seed_path, index=False)
        pd.DataFrame({"coding_block": ["2003_2010"], "occ1990dd": [1], "census_code": [10], "employed_thousands": [1.0]}).to_csv(
            crosstab_path, index=False
        )
        cps_detailed_validation.LAST_RUN_G4_PASSED = None
        for output_name in (
            "PANEL_OUTPUT_PATH",
            "TRENDS_OUTPUT_PATH",
            "RELIABILITY_OUTPUT_PATH",
            "SEAM_BREAKS_OUTPUT_PATH",
            "UNIT_SCORES_OUTPUT_PATH",
            "STABILITY_OUTPUT_PATH",
            "BRIDGE_CHECK_OUTPUT_PATH",
        ):
            monkeypatch.setattr(cps_detailed_validation, output_name, str(tmp_path / f"{output_name}.csv"))
        monkeypatch.setattr(cps_detailed_validation, "COMPOSITION_REPORT_PATH", str(seed_path))
        monkeypatch.setattr(
            cps_detailed_validation, "load_soc_scores", lambda: (pd.DataFrame({"OCC_CODE": []}), ["composition_net_change"])
        )
        monkeypatch.setattr(cps_detailed_validation, "load_anchor_employment", lambda: pd.Series(dtype=float))
        monkeypatch.setattr(cps_detailed_validation, "load_soc_tables", lambda: None)
        monkeypatch.setattr(
            cps_detailed_validation,
            "build_bridge_weights",
            lambda anchor, tables: pd.DataFrame({"occ1990dd": [1], "soc_2018_code": ["A"], "weight": [1.0]}),
        )
        monkeypatch.setattr(cps_detailed_validation, "score_units", lambda *arguments: unit_scores_df)
        monkeypatch.setattr(cps_detailed_validation, "occ1990dd_composition_stability", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(cps_detailed_validation, "OCCUPATION_TRENDS_PATH", str(seed_path))
        monkeypatch.setattr(cps_detailed_validation, "census_scores_by_block", lambda *arguments: {})
        monkeypatch.setattr(cps_detailed_validation, "direct_unit_scores", lambda *arguments: pd.DataFrame())
        monkeypatch.setattr(
            cps_detailed_validation,
            "bridge_check",
            lambda *arguments: pd.DataFrame(
                {
                    "coding_block": ["2003_2010", "2011_2019", "2020_2026"],
                    "block_pearson_r": [0.9, 0.9, 0.9],
                    "block_gate_passed": [True, True, True],
                }
            ),
        )
        monkeypatch.setattr(cps_detailed_validation, "run_detailed_level", lambda *args, **kwargs: pd.DataFrame())
        monkeypatch.setattr(cps_detailed_validation, "run_major_level", lambda *args, **kwargs: None)
        cps_detailed_validation.run(output_dir=str(tmp_path), seed_path=str(seed_path), crosstab_seed_path=str(crosstab_path))
        assert cps_detailed_validation.LAST_RUN_G4_PASSED is True
