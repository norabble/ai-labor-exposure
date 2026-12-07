"""Tests for model_comparison: the compare stage's file outputs on a synthetic panel."""

import numpy as np
import pandas as pd
import pytest

import model_comparison
from model_comparison_core import (
    COLLINEARITY_COLUMNS,
    PAIRED_COLUMNS,
    PERIOD_SCORE_COLUMNS,
    RANKING_COLUMNS,
    LevelPanel,
    add_naive_benchmarks,
    collinearity,
    paired_comparisons,
    rank_candidates,
    score_periods,
)

PERIODS = [f"{year}_{year + 1}" for year in range(2000, 2012)]
UNITS = [f"u{index}" for index in range(8)]


def synthetic_panel(level: str) -> LevelPanel:
    """Two own scores that stay fixed across periods, random growth and employment."""
    rng = np.random.default_rng(3)
    units = pd.Index(UNITS)
    unit_scores_df = pd.DataFrame(
        {"composition_net_change": rng.normal(size=len(UNITS)), "occupation_exposure": rng.normal(size=len(UNITS))}, index=units
    )
    return LevelPanel(
        level=level,
        periods=list(PERIODS),
        growth=pd.DataFrame({period: rng.normal(scale=0.03, size=len(UNITS)) for period in PERIODS}, index=units),
        start_employment=pd.DataFrame({period: rng.uniform(100, 1000, size=len(UNITS)) for period in PERIODS}, index=units),
        scores_by_period={period: unit_scores_df for period in PERIODS},
        eligible_units={period: units for period in PERIODS},
        excluded_periods=frozenset({"2005_2006", "2011_2012"}),
        minimum_units=5,
    )


def test_write_outputs_writes_every_file_with_declared_columns(tmp_path):
    panels = {level: add_naive_benchmarks(synthetic_panel(level)) for level in ("oews_sector", "cps_detailed")}
    candidates = ["composition_net_change", "occupation_exposure", "persistence", "trailing_trend", "constant_share"]
    period_scores_df = pd.concat([score_periods(panel, candidates) for panel in panels.values()], ignore_index=True)
    collinearity_by_level = {level: collinearity(panel, candidates) for level, panel in panels.items()}
    predictors_by_level = {level: model_comparison.predictors_frame(panel, candidates) for level, panel in panels.items()}

    written = model_comparison.write_outputs(
        period_scores_df,
        rank_candidates(period_scores_df),
        paired_comparisons(period_scores_df),
        collinearity_by_level,
        predictors_by_level,
        output_data_dir=str(tmp_path),
    )

    expected_columns = {
        "model_comparison_period_scores.csv": PERIOD_SCORE_COLUMNS,
        "model_comparison_ranking.csv": RANKING_COLUMNS,
        "model_comparison_paired.csv": PAIRED_COLUMNS,
        "model_comparison_collinearity_oews_sector.csv": COLLINEARITY_COLUMNS,
        "model_comparison_collinearity_cps_detailed.csv": COLLINEARITY_COLUMNS,
        "model_comparison_predictors_oews_sector.csv": ["level", "period", "unit"] + candidates,
        "model_comparison_predictors_cps_detailed.csv": ["level", "period", "unit"] + candidates,
    }
    assert sorted(written) == sorted(str(tmp_path / name) for name in expected_columns)
    for name, columns in expected_columns.items():
        written_df = pd.read_csv(tmp_path / name)
        assert list(written_df.columns) == columns, name
        assert not written_df.empty, name
    predictors_df = pd.read_csv(tmp_path / "model_comparison_predictors_oews_sector.csv")
    assert set(predictors_df["period"]) == {"2010_2011"}
    assert len(predictors_df) == len(UNITS)


def test_level_without_era_table_is_skipped_with_warning(tmp_path, monkeypatch):
    monkeypatch.setitem(model_comparison.EXISTING_ERA_TABLES, "oews_sector", (str(tmp_path / "absent.csv"), None))
    with pytest.warns(UserWarning, match="oews_sector level skipped"):
        checked = model_comparison.check_reproduction({"oews_sector": synthetic_panel("oews_sector")})
    assert checked == {}


def test_g4_verdict_from_this_run_wins_over_the_file_on_disk(tmp_path, monkeypatch):
    import cps_detailed_validation

    monkeypatch.setattr(cps_detailed_validation, "LAST_RUN_G4_PASSED", False)
    assert model_comparison.detailed_level_g4_passed(str(tmp_path / "absent.csv")) is False
    monkeypatch.setattr(cps_detailed_validation, "LAST_RUN_G4_PASSED", None)
    assert model_comparison.detailed_level_g4_passed(str(tmp_path / "absent.csv")) is False
    monkeypatch.setattr(cps_detailed_validation, "LAST_RUN_G4_PASSED", True)
    assert model_comparison.detailed_level_g4_passed(str(tmp_path / "absent.csv")) is True
