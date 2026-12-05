"""
cps_oews_nowcast.py
───────────────────
LOO-calibrated OEWS-scale 2025→2026 sector nowcast from lagged OEWS and CPS.

Purpose:
  OEWS pools six semi-annual survey panels spanning three years, whereas CPS is
  an independent annual/monthly household survey. Directly reading raw CPS
  growth as an OEWS extension under-predicts OEWS inertia and mixes scopes.
  This module evaluates five predictors of annual OEWS sector log-share-growth
  over clean 2004–2025 overlap years via leave-one-year-out (LOO) validation,
  then applies the calibrated blend of lagged OEWS (2024→2025) and post-break
  matched-month CPS A-19 trailing growth to form a 2025→2026 OEWS-scale nowcast.

  Caveat: because the blend carries ~0.59 weight on lagged OEWS, it is a
  nowcast of the upcoming May 2026 OEWS release, NOT an independent real-time
  test of whether AI accelerated in 2026.

Inputs:
  • data/output/bls_sector_trends.csv                    (OEWS 22-sector panel)
  • data/output/cps_major_rollup_trends_wage_salary.csv  (CPS wage-and-salary 22-major rollup)
  • data/output/cps_a19_panel.csv                        (CPS A-19 monthly panel)
  • data/output/occupation_dynamic_model_report.csv      (optional, for model score correlation)
Outputs:
  • data/output/cps_oews_nowcast_backtest.csv
  • data/output/cps_oews_nowcast_2026.csv
"""

import os
import re

import numpy as np
import pandas as pd
from scipy import stats

from cps_panel import POST_BREAK_FIRST_MONTH, build_trailing_year_over_year_growth
from weighted_stats import weighted_pearson

OEWS_SECTOR_TRENDS_PATH = "data/output/bls_sector_trends.csv"
CPS_WAGE_SALARY_TRENDS_PATH = "data/output/cps_major_rollup_trends_wage_salary.csv"
CPS_A19_PANEL_PATH = "data/output/cps_a19_panel.csv"
DYNAMIC_REPORT_PATH = "data/output/occupation_dynamic_model_report.csv"

BACKTEST_OUTPUT_PATH = "data/output/cps_oews_nowcast_backtest.csv"
NOWCAST_OUTPUT_PATH = "data/output/cps_oews_nowcast_2026.csv"

# Excludes CPS 2002→03 break, OEWS 2009→10 and 2018→19 SOC breaks, COVID 2019→21, and CPS 2024→25 break.
EXCLUDED_END_YEARS = frozenset({2003, 2010, 2019, 2020, 2021, 2025})
MINIMUM_BACKTEST_YEAR = 2004
EMPLOYMENT_YEAR_COLUMN = re.compile(r"TOT_EMP_(\d{4})")

BACKTEST_COLUMNS = [
    "model",
    "n_sector_periods",
    "n_years",
    "oos_r",
    "oos_rmse_pp",
    "oos_mae_pp",
    "intercept",
    "weight_oews_lag1",
    "weight_cps",
]
NOWCAST_COLUMNS = [
    "soc_major",
    "sector_title",
    "oews_lag1_share_growth",
    "cps_trailing_share_growth",
    "nowcast_oews_share_growth",
    "oews_latest_employment",
    "cps_matched_months",
    "cps_end_month",
]


def _sector_code(value) -> str:
    return f"{int(float(value)):02d}"


def extract_employment_panel(sector_trends_df: pd.DataFrame) -> pd.DataFrame:
    """Sector × integer-year employment matrix from a TOT_EMP_<year> table."""
    year_by_column = {
        column: int(match.group(1)) for column in sector_trends_df.columns if (match := EMPLOYMENT_YEAR_COLUMN.fullmatch(column))
    }
    employment_df = sector_trends_df[list(year_by_column)].astype(float)
    employment_df.index = sector_trends_df["soc_major"].map(_sector_code)
    employment_df.columns = [year_by_column[column] for column in year_by_column]
    return employment_df.sort_index().sort_index(axis=1)


def log_share_growth_matrix(employment_by_year_df: pd.DataFrame) -> pd.DataFrame:
    """Annual ln(share_{s,t} / share_{s,t-1}) indexed by sector × end_year."""
    shares_df = employment_by_year_df.div(employment_by_year_df.sum(axis=0), axis=1)
    years = sorted(shares_df.columns)
    growth_by_year = {}
    for previous_year, current_year in zip(years, years[1:]):
        if current_year == previous_year + 1:
            growth_by_year[current_year] = np.log(shares_df[current_year] / shares_df[previous_year])
    return pd.DataFrame(growth_by_year, index=shares_df.index)


def three_year_ma_log_share_growth(employment_by_year_df: pd.DataFrame) -> pd.DataFrame:
    """3-year trailing mean of sector employment → annual log share growth."""
    years = sorted(employment_by_year_df.columns)
    year_set = set(years)
    ma_levels = {}
    for year in years:
        if (year - 1) in year_set and (year - 2) in year_set:
            ma_levels[year] = (employment_by_year_df[year] + employment_by_year_df[year - 1] + employment_by_year_df[year - 2]) / 3.0
    return log_share_growth_matrix(pd.DataFrame(ma_levels, index=employment_by_year_df.index))


def _fit_blend_ols(target_values: np.ndarray, design_columns: list[np.ndarray]) -> np.ndarray:
    design_matrix = np.column_stack([np.ones(len(target_values)), *design_columns])
    coefficients, *_ = np.linalg.lstsq(design_matrix, target_values, rcond=None)
    return coefficients


def backtest_nowcast_models(
    oews_panel_df: pd.DataFrame,
    cps_ws_panel_df: pd.DataFrame,
    excluded_end_years: frozenset[int] = EXCLUDED_END_YEARS,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Leave-one-year-out backtest predicting OEWS annual log share growth on clean overlap years."""
    common_sectors = oews_panel_df.index.intersection(cps_ws_panel_df.index)
    oews_aligned = oews_panel_df.loc[common_sectors]
    cps_aligned = cps_ws_panel_df.loc[common_sectors]

    oews_growth = log_share_growth_matrix(oews_aligned)
    cps_growth = log_share_growth_matrix(cps_aligned)
    cps_ma3_growth = three_year_ma_log_share_growth(cps_aligned)

    candidate_years = sorted(set(oews_growth.columns) & set(cps_growth.columns) & set(cps_ma3_growth.columns))
    evaluation_years = [
        year
        for year in candidate_years
        if year >= MINIMUM_BACKTEST_YEAR
        and (year - 1) in oews_growth.columns
        and year not in excluded_end_years
        and (year - 1) not in excluded_end_years
        and (year - 2) not in excluded_end_years
    ]
    if len(evaluation_years) < 3:
        raise ValueError(f"Need at least 3 clean overlap years for LOO nowcast backtest, got {len(evaluation_years)}")

    truth_array = np.concatenate([oews_growth[year].to_numpy(float) for year in evaluation_years])
    predictions_by_model: dict[str, list[float]] = {
        "raw_cps": list(np.concatenate([cps_growth[year].to_numpy(float) for year in evaluation_years])),
        "cps_3y_ma": list(np.concatenate([cps_ma3_growth[year].to_numpy(float) for year in evaluation_years])),
        "oews_lag1": list(np.concatenate([oews_growth[year - 1].to_numpy(float) for year in evaluation_years])),
        "blend_oews_lag1_raw_cps": [],
        "blend_oews_lag1_cps_3y_ma": [],
    }

    for held_out_year in evaluation_years:
        train_years = [year for year in evaluation_years if year != held_out_year]
        train_truth = np.concatenate([oews_growth[year].to_numpy(float) for year in train_years])
        train_lag = np.concatenate([oews_growth[year - 1].to_numpy(float) for year in train_years])
        train_cps = np.concatenate([cps_growth[year].to_numpy(float) for year in train_years])
        train_ma3 = np.concatenate([cps_ma3_growth[year].to_numpy(float) for year in train_years])

        raw_coeffs = _fit_blend_ols(train_truth, [train_lag, train_cps])
        ma3_coeffs = _fit_blend_ols(train_truth, [train_lag, train_ma3])

        predictions_by_model["blend_oews_lag1_raw_cps"].extend(
            raw_coeffs[0]
            + raw_coeffs[1] * oews_growth[held_out_year - 1].to_numpy(float)
            + raw_coeffs[2] * cps_growth[held_out_year].to_numpy(float)
        )
        predictions_by_model["blend_oews_lag1_cps_3y_ma"].extend(
            ma3_coeffs[0]
            + ma3_coeffs[1] * oews_growth[held_out_year - 1].to_numpy(float)
            + ma3_coeffs[2] * cps_ma3_growth[held_out_year].to_numpy(float)
        )

    full_lag = np.concatenate([oews_growth[year - 1].to_numpy(float) for year in evaluation_years])
    full_cps = np.concatenate([cps_growth[year].to_numpy(float) for year in evaluation_years])
    full_ma3 = np.concatenate([cps_ma3_growth[year].to_numpy(float) for year in evaluation_years])
    full_raw_coeffs = _fit_blend_ols(truth_array, [full_lag, full_cps])
    full_ma3_coeffs = _fit_blend_ols(truth_array, [full_lag, full_ma3])

    weights_by_model: dict[str, tuple[float, float, float]] = {
        "raw_cps": (0.0, 0.0, 1.0),
        "cps_3y_ma": (0.0, 0.0, 1.0),
        "oews_lag1": (0.0, 1.0, 0.0),
        "blend_oews_lag1_raw_cps": (float(full_raw_coeffs[0]), float(full_raw_coeffs[1]), float(full_raw_coeffs[2])),
        "blend_oews_lag1_cps_3y_ma": (float(full_ma3_coeffs[0]), float(full_ma3_coeffs[1]), float(full_ma3_coeffs[2])),
    }

    summary_rows = []
    for model_name, predicted_values in predictions_by_model.items():
        predicted_array = np.asarray(predicted_values, dtype=float)
        correlation, _ = stats.pearsonr(truth_array, predicted_array)
        intercept, weight_lag, weight_cps = weights_by_model[model_name]
        summary_rows.append(
            {
                "model": model_name,
                "n_sector_periods": len(truth_array),
                "n_years": len(evaluation_years),
                "oos_r": float(correlation),
                "oos_rmse_pp": float(np.sqrt(np.mean((truth_array - predicted_array) ** 2)) * 100.0),
                "oos_mae_pp": float(np.mean(np.abs(truth_array - predicted_array)) * 100.0),
                "intercept": intercept,
                "weight_oews_lag1": weight_lag,
                "weight_cps": weight_cps,
            }
        )

    full_blend_weights = {
        "intercept": float(full_raw_coeffs[0]),
        "weight_oews_lag1": float(full_raw_coeffs[1]),
        "weight_cps": float(full_raw_coeffs[2]),
    }
    return pd.DataFrame(summary_rows, columns=BACKTEST_COLUMNS), full_blend_weights


def build_oews_scale_nowcast(
    oews_panel_df: pd.DataFrame,
    cps_a19_panel_df: pd.DataFrame,
    blend_weights: dict[str, float],
    sector_titles: pd.Series | None = None,
    dynamic_report_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Apply LOO-calibrated weights to lagged OEWS + post-break matched-month CPS A-19 trailing growth."""
    oews_growth = log_share_growth_matrix(oews_panel_df)
    latest_oews_year = max(oews_growth.columns)
    oews_lag1 = oews_growth[latest_oews_year]
    oews_latest_employment = oews_panel_df[latest_oews_year]

    latest_cps_month = str(cps_a19_panel_df["month"].max())
    trailing_df = build_trailing_year_over_year_growth(
        cps_a19_panel_df,
        latest_cps_month,
        window_months=12,
        earliest_start_month=POST_BREAK_FIRST_MONTH,
    ).set_index("soc_major")

    common_sectors = oews_panel_df.index.intersection(trailing_df.index)
    prior_shares = trailing_df.loc[common_sectors, "prior_avg_employment"] / trailing_df.loc[common_sectors, "prior_avg_employment"].sum()
    current_shares = (
        trailing_df.loc[common_sectors, "current_avg_employment"] / trailing_df.loc[common_sectors, "current_avg_employment"].sum()
    )
    cps_log_share_growth = np.log(current_shares / prior_shares)

    raw_nowcast = (
        blend_weights["intercept"]
        + blend_weights["weight_oews_lag1"] * oews_lag1.loc[common_sectors]
        + blend_weights["weight_cps"] * cps_log_share_growth
    )
    # Center so the employment-weighted mean projected share growth is 0.
    weights_latest = oews_latest_employment.loc[common_sectors]
    centered_nowcast = raw_nowcast - float(np.average(raw_nowcast, weights=weights_latest))

    matched_months = int(trailing_df["matched_month_count"].iloc[0])
    nowcast_df = pd.DataFrame(
        {
            "soc_major": common_sectors,
            "sector_title": (
                sector_titles.reindex(common_sectors).fillna(pd.Series(common_sectors, index=common_sectors)).to_numpy()
                if sector_titles is not None
                else common_sectors.to_numpy()
            ),
            "oews_lag1_share_growth": oews_lag1.loc[common_sectors].to_numpy(float),
            "cps_trailing_share_growth": cps_log_share_growth.to_numpy(float),
            "nowcast_oews_share_growth": centered_nowcast.to_numpy(float),
            "oews_latest_employment": weights_latest.to_numpy(float),
            "cps_matched_months": matched_months,
            "cps_end_month": latest_cps_month,
        },
        columns=NOWCAST_COLUMNS,
    )

    summary_metrics: dict[str, float] = {
        "latest_oews_year": float(latest_oews_year),
        "matched_months": float(matched_months),
    }
    if dynamic_report_df is not None and not dynamic_report_df.empty:
        scored_df = dynamic_report_df.dropna(subset=[f"TOT_EMP_{latest_oews_year}"]).copy()
        scored_df["soc_major"] = scored_df["OCC_CODE"].astype(str).str[:2].map(_sector_code)
        emp_col = f"TOT_EMP_{latest_oews_year}"
        for score_column in ("net_employment_change", "occupation_exposure"):
            if score_column not in scored_df.columns:
                continue
            valid_rows = scored_df.dropna(subset=[score_column])
            sector_score = (valid_rows[score_column] * valid_rows[emp_col]).groupby(valid_rows["soc_major"]).sum() / valid_rows.groupby(
                "soc_major"
            )[emp_col].sum()
            aligned_scores = sector_score.reindex(nowcast_df["soc_major"]).to_numpy(float)
            fit = weighted_pearson(aligned_scores, nowcast_df["nowcast_oews_share_growth"], nowcast_df["oews_latest_employment"])
            summary_metrics[f"{score_column}_r"] = float(fit.r)
            summary_metrics[f"{score_column}_p"] = float(fit.p)
    return nowcast_df, summary_metrics


def run_stage() -> None:
    """Write the LOO OEWS-scale nowcast backtest and 2025→2026 nowcast CSVs."""
    required_paths = [OEWS_SECTOR_TRENDS_PATH, CPS_WAGE_SALARY_TRENDS_PATH, CPS_A19_PANEL_PATH]
    missing_paths = [path for path in required_paths if not os.path.exists(path)]
    if missing_paths:
        print(f"  ⚠ Skipping OEWS-scale nowcast — missing input(s): {missing_paths}")
        return

    oews_raw_df = pd.read_csv(OEWS_SECTOR_TRENDS_PATH)
    oews_panel_df = extract_employment_panel(oews_raw_df)
    title_col = "OCC_TITLE_2022" if "OCC_TITLE_2022" in oews_raw_df.columns else None
    sector_titles = (
        oews_raw_df.assign(soc_major=oews_raw_df["soc_major"].map(_sector_code)).set_index("soc_major")[title_col] if title_col else None
    )
    cps_ws_panel_df = extract_employment_panel(pd.read_csv(CPS_WAGE_SALARY_TRENDS_PATH))
    cps_a19_panel_df = pd.read_csv(CPS_A19_PANEL_PATH, dtype={"soc_major": str})
    dynamic_report_df = pd.read_csv(DYNAMIC_REPORT_PATH, dtype={"OCC_CODE": str}) if os.path.exists(DYNAMIC_REPORT_PATH) else None

    backtest_df, blend_weights = backtest_nowcast_models(oews_panel_df, cps_ws_panel_df)
    nowcast_df, summary_metrics = build_oews_scale_nowcast(
        oews_panel_df, cps_a19_panel_df, blend_weights, sector_titles=sector_titles, dynamic_report_df=dynamic_report_df
    )

    os.makedirs(os.path.dirname(BACKTEST_OUTPUT_PATH), exist_ok=True)
    backtest_df.to_csv(BACKTEST_OUTPUT_PATH, index=False)
    nowcast_df.to_csv(NOWCAST_OUTPUT_PATH, index=False)
    print(f"  ✓ {BACKTEST_OUTPUT_PATH}\n  ✓ {NOWCAST_OUTPUT_PATH}")
    print("\n  OEWS-scale 2025→2026 nowcast LOO backtest (note: inherits lagged OEWS 3-year inertia):")
    for row in backtest_df.itertuples():
        print(f"    {row.model:<28} OOS r={row.oos_r:+.3f}  RMSE={row.oos_rmse_pp:.2f}pp  MAE={row.oos_mae_pp:.2f}pp")
    if "net_employment_change_r" in summary_metrics:
        print(
            f"  2025→2026 nowcast vs dynamic score: r={summary_metrics['net_employment_change_r']:+.3f} "
            f"(p={summary_metrics['net_employment_change_p']:.4f}); "
            f"rebound score: r={summary_metrics['occupation_exposure_r']:+.3f} "
            f"(p={summary_metrics['occupation_exposure_p']:.4f})"
        )
