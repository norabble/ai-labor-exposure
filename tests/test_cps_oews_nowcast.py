"""Tests for cps_oews_nowcast.py — LOO nowcast backtest and OEWS-scale 2025→2026 nowcast."""

import numpy as np
import pandas as pd
import pytest

from cps_oews_nowcast import (
    backtest_nowcast_models,
    build_oews_scale_nowcast,
    log_share_growth_matrix,
    three_year_ma_log_share_growth,
)

SECTORS = [f"{code:02d}" for code in range(11, 55, 2)]  # 22 SOC major codes


def _synthetic_overlap_panels(years=range(1999, 2026), seed: int = 123):
    """True latent share growth follows an AR(1) process; OEWS is a 3y MA + small noise, CPS is noisy annual."""
    rng = np.random.default_rng(seed)
    latent_growth = np.zeros((len(SECTORS), len(years)))
    for year_index in range(1, len(years)):
        latent_growth[:, year_index] = 0.65 * latent_growth[:, year_index - 1] + rng.normal(0.0, 0.015, len(SECTORS))
        latent_growth[:, year_index] -= latent_growth[:, year_index].mean()

    latent_levels = np.ones((len(SECTORS), len(years))) * 1000.0
    for year_index in range(1, len(years)):
        latent_levels[:, year_index] = latent_levels[:, year_index - 1] * np.exp(latent_growth[:, year_index])

    oews_levels = latent_levels.copy()
    for year_index in range(2, len(years)):
        oews_levels[:, year_index] = (
            latent_levels[:, year_index] + latent_levels[:, year_index - 1] + latent_levels[:, year_index - 2]
        ) / 3.0
    cps_levels = latent_levels * np.exp(rng.normal(0.0, 0.025, latent_levels.shape))

    oews_df = pd.DataFrame(oews_levels, index=SECTORS, columns=list(years))
    cps_df = pd.DataFrame(cps_levels, index=SECTORS, columns=list(years))
    return oews_df, cps_df


def test_log_share_growth_matrix_has_zero_sum_mean_approximation():
    years = [2022, 2023, 2024]
    panel_df = pd.DataFrame({2022: [100.0, 100.0], 2023: [120.0, 80.0], 2024: [120.0, 120.0]}, index=["11", "43"])
    growth_df = log_share_growth_matrix(panel_df)
    assert list(growth_df.columns) == [2023, 2024]
    assert growth_df.loc["11", 2023] == pytest.approx(np.log(0.6 / 0.5))
    assert growth_df.loc["43", 2023] == pytest.approx(np.log(0.4 / 0.5))
    ma_df = three_year_ma_log_share_growth(pd.DataFrame({y: [100.0, 100.0] for y in [2020, 2021, *years]}, index=["11", "43"]))
    assert list(ma_df.columns) == [2023, 2024]


def test_backtest_blend_beats_raw_cps_out_of_sample():
    oews_df, cps_df = _synthetic_overlap_panels()
    backtest_df, blend_weights = backtest_nowcast_models(oews_df, cps_df)
    by_model = backtest_df.set_index("model")
    assert by_model.loc["blend_oews_lag1_raw_cps", "oos_rmse_pp"] < by_model.loc["raw_cps", "oos_rmse_pp"]
    assert by_model.loc["blend_oews_lag1_raw_cps", "oos_r"] > by_model.loc["raw_cps", "oos_r"]
    assert blend_weights["weight_oews_lag1"] > 0.0
    assert blend_weights["weight_cps"] > 0.0


def test_build_oews_scale_nowcast_produces_22_centered_rows():
    oews_df, cps_df = _synthetic_overlap_panels()
    _, blend_weights = backtest_nowcast_models(oews_df, cps_df)
    a19_rows = [
        {"month": str(month), "soc_major": sector, "employed_thousands": 1000.0 + index * 20.0}
        for month in pd.period_range("2025-01", "2026-09", freq="M")
        for index, sector in enumerate(SECTORS)
    ]
    a19_df = pd.DataFrame(a19_rows)
    dynamic_df = pd.DataFrame(
        {
            "OCC_CODE": [f"{sector}-1011" for sector in SECTORS],
            "TOT_EMP_2025": [1000.0] * len(SECTORS),
            "net_employment_change": np.linspace(-0.2, 0.2, len(SECTORS)),
            "occupation_exposure": np.linspace(0.4, 0.0, len(SECTORS)),
        }
    )
    sector_titles = pd.Series([f"Sector {sector}" for sector in SECTORS[:-1]], index=SECTORS[:-1])
    nowcast_df, summary = build_oews_scale_nowcast(
        oews_df, a19_df, blend_weights, sector_titles=sector_titles, dynamic_report_df=dynamic_df
    )
    assert len(nowcast_df) == 22
    assert nowcast_df.loc[nowcast_df["soc_major"] == "11", "sector_title"].iloc[0] == "Sector 11"
    assert nowcast_df.loc[nowcast_df["soc_major"] == "53", "sector_title"].iloc[0] == "53"
    assert int(nowcast_df["cps_matched_months"].iloc[0]) == 9
    assert nowcast_df["nowcast_oews_share_growth"].notna().all()
    assert np.average(nowcast_df["nowcast_oews_share_growth"], weights=nowcast_df["oews_latest_employment"]) == pytest.approx(
        0.0, abs=1e-12
    )
    assert "net_employment_change_r" in summary
