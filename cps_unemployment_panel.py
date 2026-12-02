"""
cps_unemployment_panel.py
─────────────────────────
Monthly CPS occupational unemployment rate panel (22 SOC major groups, 2020-01
onward) and leading-indicator validation against model scores.

Purpose:
  Unemployment rate by occupation (BLS LN series LNU04034019..033 and
  LNU04032220..228) is a faster-moving labor-slack indicator than employment
  headcount, and because a rate is a ratio, CPS January population-control
  jumps largely cancel out. Measures matched-calendar-month 12-month trailing
  rate changes (percentage points) to smooth monthly sampling noise while
  handling absent months (e.g., October 2025) without interpolation.

Inputs:
  • seeds/cps_unemployment_panel.csv              (committed history)
  • data/raw/cps/unemployment_api_history.csv     (optional, from download_cps_unemployment.py)
  • data/output/cps_a19_panel.csv                 (for baseline employment weights)
  • data/output/occupation_dynamic_model_report.csv / exposure_volume_by_group.csv
Outputs:
  • data/output/cps_unemployment_panel.csv
  • data/output/cps_unemployment_validation.csv
  • data/output/visualizations/cps_unemployment_rate_changes.png
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from chart_manifest import save_figure
from cps_panel import OCCUPATION_BY_SOC_MAJOR
from plot_constants import DEMAND_PALETTE, SOC_MAJOR_GROUPS
from weighted_stats import weighted_linear_fit, weighted_pearson

SEED_UNEMPLOYMENT_PANEL_PATH = "seeds/cps_unemployment_panel.csv"
API_UNEMPLOYMENT_HISTORY_PATH = "data/raw/cps/unemployment_api_history.csv"
OUTPUT_UNEMPLOYMENT_PANEL_PATH = "data/output/cps_unemployment_panel.csv"
VALIDATION_OUTPUT_PATH = "data/output/cps_unemployment_validation.csv"
CHART_FILENAME = "cps_unemployment_rate_changes.png"

PANEL_COLUMNS = ["month", "soc_major", "occupation", "unemployment_rate", "source_reference_month"]
PANEL_DTYPES = {"month": str, "soc_major": str, "source_reference_month": str}

# Verified against api.bls.gov catalog on 2026-12-02:
# 11–39 sit in LNU04034019..LNU04034033; 41–53 sit in LNU04032220..LNU04032228.
UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR: dict[str, str] = {
    **{
        soc_major: f"LNU04034{19 + offset:03d}"
        for offset, soc_major in enumerate(["11", "13", "15", "17", "19", "21", "23", "25", "27", "29", "31", "33", "35", "37", "39"])
    },
    "41": "LNU04032220",
    "43": "LNU04032221",
    "45": "LNU04032223",
    "47": "LNU04032224",
    "49": "LNU04032225",
    "51": "LNU04032227",
    "53": "LNU04032228",
}

VALIDATION_COLUMNS = [
    "window",
    "end_month",
    "baseline_end_month",
    "matched_calendar_months",
    "score",
    "expected_sign",
    "pearson_r",
    "pearson_r_unweighted",
    "p_value",
    "n_groups",
]


def _normalize_panel(panel_df: pd.DataFrame) -> pd.DataFrame:
    normalized_df = panel_df.copy()
    normalized_df["month"] = normalized_df["month"].astype(str)
    normalized_df["soc_major"] = normalized_df["soc_major"].astype(str).str.zfill(2)
    normalized_df["unemployment_rate"] = pd.to_numeric(normalized_df["unemployment_rate"], errors="coerce")
    normalized_df["source_reference_month"] = normalized_df["source_reference_month"].astype(str)
    return normalized_df.dropna(subset=["unemployment_rate"])[PANEL_COLUMNS]


def merge_unemployment_panels(base_df: pd.DataFrame, overlay_df: pd.DataFrame) -> pd.DataFrame:
    """Combine panels by (month, soc_major); overlay_df wins on collisions."""
    if base_df.empty:
        return _normalize_panel(overlay_df).sort_values(["month", "soc_major"]).reset_index(drop=True)
    if overlay_df.empty:
        return _normalize_panel(base_df).sort_values(["month", "soc_major"]).reset_index(drop=True)
    combined_df = pd.concat([_normalize_panel(base_df), _normalize_panel(overlay_df)], ignore_index=True)
    combined_df = combined_df.drop_duplicates(subset=["month", "soc_major"], keep="last")
    return combined_df.sort_values(["month", "soc_major"]).reset_index(drop=True)


def load_unemployment_panel(
    seed_path: str = SEED_UNEMPLOYMENT_PANEL_PATH,
    api_history_path: str = API_UNEMPLOYMENT_HISTORY_PATH,
    output_path: str | None = OUTPUT_UNEMPLOYMENT_PANEL_PATH,
) -> pd.DataFrame | None:
    """Load and merge seed + API unemployment rate histories; write output CSV when path is given."""
    frames = []
    for path in (seed_path, api_history_path):
        if path and os.path.exists(path):
            frames.append(_normalize_panel(pd.read_csv(path, dtype=PANEL_DTYPES)))
    if not frames:
        return None
    merged_df = frames[0]
    for frame in frames[1:]:
        merged_df = merge_unemployment_panels(merged_df, frame)
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        merged_df.to_csv(output_path, index=False)
    return merged_df


def trailing_unemployment_change(
    unemployment_panel_df: pd.DataFrame,
    end_month: str,
    baseline_end_month: str | None = None,
    window_months: int = 12,
) -> pd.DataFrame:
    """Matched-calendar-month trailing average unemployment rate change (percentage points)."""
    rates_by_month_df = unemployment_panel_df.pivot_table(index="soc_major", columns="month", values="unemployment_rate", aggfunc="last")
    end_period = pd.Period(end_month, freq="M")
    baseline_period = pd.Period(baseline_end_month, freq="M") if baseline_end_month is not None else end_period - 12

    current_candidates = [str(month) for month in pd.period_range(end_period - (window_months - 1), end_period, freq="M")]
    baseline_candidates = [str(month) for month in pd.period_range(baseline_period - (window_months - 1), baseline_period, freq="M")]
    available_months = set(rates_by_month_df.columns)
    current_by_cal = {month[5:7]: month for month in current_candidates if month in available_months}
    baseline_by_cal = {month[5:7]: month for month in baseline_candidates if month in available_months}
    matched_calendar_months = sorted(set(current_by_cal) & set(baseline_by_cal))
    if not matched_calendar_months:
        raise ValueError(f"No matched calendar months between {baseline_period} and {end_period}.")

    current_months = [current_by_cal[cal_month] for cal_month in matched_calendar_months]
    baseline_months = [baseline_by_cal[cal_month] for cal_month in matched_calendar_months]
    baseline_rate = rates_by_month_df[baseline_months].mean(axis=1)
    current_rate = rates_by_month_df[current_months].mean(axis=1)

    occupation_by_major = (
        unemployment_panel_df.sort_values("month").groupby("soc_major")["occupation"].last().reindex(rates_by_month_df.index)
    )
    fallback_occupations = pd.Series(
        [OCCUPATION_BY_SOC_MAJOR.get(code, code) for code in rates_by_month_df.index],
        index=rates_by_month_df.index,
    )
    change_df = pd.DataFrame(
        {
            "soc_major": rates_by_month_df.index,
            "occupation": occupation_by_major.fillna(fallback_occupations).to_numpy(),
            "baseline_rate": baseline_rate.to_numpy(float),
            "current_rate": current_rate.to_numpy(float),
            "rate_change_pp": (current_rate - baseline_rate).to_numpy(float),
            "matched_calendar_months": len(matched_calendar_months),
        }
    )
    return change_df.dropna(subset=["rate_change_pp"]).reset_index(drop=True)


def _baseline_cps_weights(
    cps_a19_panel_df: pd.DataFrame,
    baseline_end_month: str,
    window_months: int = 12,
) -> pd.Series:
    """Mean CPS A-19 employment over the baseline trailing window (weights CPS rates by CPS employment)."""
    baseline_period = pd.Period(baseline_end_month, freq="M")
    window_labels = [str(month) for month in pd.period_range(baseline_period - (window_months - 1), baseline_period, freq="M")]
    window_df = cps_a19_panel_df[cps_a19_panel_df["month"].isin(window_labels)]
    if window_df.empty:
        return cps_a19_panel_df.groupby("soc_major")["employed_thousands"].mean()
    return window_df.groupby("soc_major")["employed_thousands"].mean()


def _sector_model_scores(
    dynamic_report_df: pd.DataFrame,
    anthropic_exp_df: pd.DataFrame | None = None,
) -> dict[str, pd.Series]:
    """Employment-weighted mean model scores per SOC major group."""
    emp_columns = sorted(column for column in dynamic_report_df.columns if column.startswith("TOT_EMP_"))
    if not emp_columns:
        return {}
    emp_column = emp_columns[-1]
    base_df = dynamic_report_df.copy()
    base_df["soc_major"] = base_df["OCC_CODE"].astype(str).str[:2]
    if anthropic_exp_df is not None and "observed_exposure" in anthropic_exp_df.columns:
        code_column = "occ_code" if "occ_code" in anthropic_exp_df.columns else "OCC_CODE"
        observed_df = anthropic_exp_df[[code_column, "observed_exposure"]].rename(columns={code_column: "OCC_CODE"})
        base_df = base_df.merge(observed_df, on="OCC_CODE", how="left")

    scores_by_name: dict[str, pd.Series] = {}
    for score_column in ("occupation_exposure", "net_employment_change", "observed_exposure"):
        if score_column not in base_df.columns:
            continue
        valid_df = base_df.dropna(subset=[score_column, emp_column])
        if valid_df.empty:
            continue
        weighted_sum = (valid_df[score_column] * valid_df[emp_column]).groupby(valid_df["soc_major"]).sum()
        scores_by_name[score_column] = weighted_sum / valid_df.groupby("soc_major")[emp_column].sum()
    return scores_by_name


def unemployment_validation_summary(
    unemployment_panel_df: pd.DataFrame,
    cps_a19_panel_df: pd.DataFrame,
    dynamic_report_df: pd.DataFrame,
    anthropic_exp_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Correlate trailing occupational unemployment-rate changes (pp) against model scores."""
    latest_month = str(unemployment_panel_df["month"].max())
    latest_yago = str(pd.Period(latest_month, freq="M") - 12)
    candidate_windows: list[tuple[str, str, str]] = [
        ("2022_to_2023", "2023-12", "2022-12"),
        ("2023_to_2024", "2024-12", "2023-12"),
        ("2024_to_2025", "2025-12", "2024-12"),
        ("latest_12m_yoy", latest_month, latest_yago),
        ("2022_to_latest", latest_month, "2022-12"),
    ]
    scores_by_name = _sector_model_scores(dynamic_report_df, anthropic_exp_df)
    expected_sign_by_score = {
        "occupation_exposure": "+",
        "net_employment_change": "-",
        "observed_exposure": "+",
    }

    available_months = set(unemployment_panel_df["month"].astype(str).unique())
    summary_rows = []
    for window_label, end_month, baseline_end_month in candidate_windows:
        if window_label not in ("latest_12m_yoy", "2022_to_latest") and (
            end_month not in available_months or baseline_end_month not in available_months
        ):
            continue
        try:
            change_df = trailing_unemployment_change(unemployment_panel_df, end_month, baseline_end_month)
        except ValueError:
            continue
        baseline_weights = _baseline_cps_weights(cps_a19_panel_df, baseline_end_month)
        change_df["baseline_weight"] = change_df["soc_major"].map(baseline_weights)
        matched_count = int(change_df["matched_calendar_months"].iloc[0])

        for score_column, score_series in scores_by_name.items():
            paired_df = change_df.assign(score=change_df["soc_major"].map(score_series)).dropna(
                subset=["score", "rate_change_pp", "baseline_weight"]
            )
            paired_df = paired_df[paired_df["baseline_weight"] > 0]
            if len(paired_df) < 5 or paired_df["score"].nunique() < 2 or paired_df["rate_change_pp"].nunique() < 2:
                continue
            fit = weighted_pearson(paired_df["score"], paired_df["rate_change_pp"], paired_df["baseline_weight"])
            summary_rows.append(
                {
                    "window": window_label,
                    "end_month": end_month,
                    "baseline_end_month": baseline_end_month,
                    "matched_calendar_months": matched_count,
                    "score": score_column,
                    "expected_sign": expected_sign_by_score[score_column],
                    "pearson_r": float(fit.r),
                    "pearson_r_unweighted": float(fit.unweighted_r),
                    "p_value": float(fit.p),
                    "n_groups": fit.n,
                }
            )
    return pd.DataFrame(summary_rows, columns=VALIDATION_COLUMNS)


def plot_cps_unemployment_validation(
    output_dir: str,
    unemployment_panel_df: pd.DataFrame,
    cps_a19_panel_df: pd.DataFrame,
    dynamic_report_df: pd.DataFrame,
    exposure_group_df: pd.DataFrame,
    anthropic_exp_df: pd.DataFrame | None = None,
    validation_output_path: str = VALIDATION_OUTPUT_PATH,
) -> pd.DataFrame:
    """Write cps_unemployment_validation.csv and draw cps_unemployment_rate_changes.png."""
    validation_df = unemployment_validation_summary(
        unemployment_panel_df, cps_a19_panel_df, dynamic_report_df, anthropic_exp_df=anthropic_exp_df
    )
    os.makedirs(os.path.dirname(validation_output_path), exist_ok=True)
    validation_df.to_csv(validation_output_path, index=False)
    print("\n── CPS Occupational Unemployment Rate Validation (n=22, 12m trailing matched months) ──")
    print(f"  ✓ {validation_output_path}")
    for row in validation_df[validation_df["window"].isin(["latest_12m_yoy", "2022_to_latest"])].itertuples():
        print(
            f"  {row.window:<15} {row.score:<22} (exp {row.expected_sign})  "
            f"r={row.pearson_r:+.3f} (unw={row.pearson_r_unweighted:+.3f}, p={row.p_value:.3f}, {row.matched_calendar_months}m)"
        )

    latest_month = str(unemployment_panel_df["month"].max())
    latest_yago = str(pd.Period(latest_month, freq="M") - 12)
    yoy_df = trailing_unemployment_change(unemployment_panel_df, latest_month, latest_yago)
    cum_df = trailing_unemployment_change(unemployment_panel_df, latest_month, "2022-12")
    baseline_weights = _baseline_cps_weights(cps_a19_panel_df, latest_yago)

    group_demand_df = exposure_group_df[["soc_major", "group_dominant_demand"]].copy()
    group_demand_df["soc_major"] = group_demand_df["soc_major"].astype(str).str.zfill(2)
    scores_by_name = _sector_model_scores(dynamic_report_df, anthropic_exp_df)

    plot_df = yoy_df.merge(
        cum_df[["soc_major", "rate_change_pp"]].rename(columns={"rate_change_pp": "cum_change_pp"}), on="soc_major"
    ).merge(group_demand_df, on="soc_major", how="left")
    plot_df["baseline_weight"] = plot_df["soc_major"].map(baseline_weights)
    plot_df["exposure_score"] = plot_df["soc_major"].map(scores_by_name.get("occupation_exposure", pd.Series(dtype=float)))
    plot_df["short_label"] = plot_df["soc_major"].map(lambda code: SOC_MAJOR_GROUPS.get(code, code)[:34])
    plot_df = plot_df.sort_values("rate_change_pp", ascending=True).reset_index(drop=True)

    figure, (ax_bars, ax_scatter) = plt.subplots(1, 2, figsize=(16, 8.5), gridspec_kw={"width_ratios": [1.15, 1.0]})

    bar_colors = [DEMAND_PALETTE.get(demand, "grey") for demand in plot_df["group_dominant_demand"]]
    positions = np.arange(len(plot_df))
    ax_bars.barh(positions, plot_df["rate_change_pp"], color=bar_colors, edgecolor="white", linewidth=0.5, height=0.68)
    ax_bars.scatter(plot_df["cum_change_pp"], positions, marker="D", s=34, color="#222222", zorder=4, label="2022 → latest (pp)")
    ax_bars.axvline(0.0, color="black", linewidth=0.8)
    ax_bars.set_yticks(positions)
    ax_bars.set_yticklabels(plot_df["short_label"], fontsize=8.5)
    ax_bars.set_xlabel("Unemployment Rate Change (percentage points, trailing 12m avg)", fontsize=9.5)
    matched_m = int(yoy_df["matched_calendar_months"].iloc[0])
    ax_bars.set_title(
        f"Occupational Unemployment Rate Change (ending {latest_month})\n"
        f"Bars: {matched_m}m matched YoY  |  Diamonds: 2022 → {latest_month}",
        fontsize=10.5,
    )
    demand_handles = [Patch(facecolor=color, label=demand) for demand, color in DEMAND_PALETTE.items()]
    demand_handles.append(Line2D([0], [0], marker="D", color="w", markerfacecolor="#222222", markersize=6, label="2022 → latest"))
    ax_bars.legend(handles=demand_handles, fontsize=8, loc="lower right")

    scatter_df = plot_df.dropna(subset=["exposure_score", "rate_change_pp", "baseline_weight"])
    scatter_colors = [DEMAND_PALETTE.get(demand, "grey") for demand in scatter_df["group_dominant_demand"]]
    ax_scatter.scatter(
        scatter_df["exposure_score"],
        scatter_df["rate_change_pp"],
        c=scatter_colors,
        s=85,
        alpha=0.85,
        edgecolors="white",
        linewidths=0.6,
    )
    for row in scatter_df.itertuples():
        ax_scatter.annotate(
            row.short_label[:22], (row.exposure_score, row.rate_change_pp), xytext=(4, 3), textcoords="offset points", fontsize=7
        )

    fit_line = weighted_linear_fit(scatter_df["exposure_score"], scatter_df["rate_change_pp"], scatter_df["baseline_weight"])
    x_grid = np.linspace(scatter_df["exposure_score"].min(), scatter_df["exposure_score"].max(), 100)
    ax_scatter.plot(x_grid, fit_line.intercept + fit_line.slope * x_grid, color="steelblue", linestyle="--", linewidth=1.6)
    ax_scatter.axhline(0.0, color="grey", linestyle="--", linewidth=0.8)

    yoy_exp_row = validation_df[(validation_df["window"] == "latest_12m_yoy") & (validation_df["score"] == "occupation_exposure")]
    yoy_dyn_row = validation_df[(validation_df["window"] == "latest_12m_yoy") & (validation_df["score"] == "net_employment_change")]
    exp_note = (
        f"Rebound exposure: r = {yoy_exp_row['pearson_r'].iloc[0]:+.3f}, p = {yoy_exp_row['p_value'].iloc[0]:.3f} (exp +)"
        if not yoy_exp_row.empty
        else ""
    )
    dyn_note = (
        f"Dynamic score: r = {yoy_dyn_row['pearson_r'].iloc[0]:+.3f}, p = {yoy_dyn_row['p_value'].iloc[0]:.3f} (exp −)"
        if not yoy_dyn_row.empty
        else ""
    )
    ax_scatter.set_xlabel("Employment-Weighted Mean Rebound-Adjusted Exposure Score", fontsize=9.5)
    ax_scatter.set_ylabel("Trailing 12m YoY Unemployment Rate Change (pp)", fontsize=9.5)
    ax_scatter.set_title(f"Model Score vs. Occupational Unemployment Change\n{exp_note}\n{dyn_note}", fontsize=10)

    figure.text(
        0.5,
        0.005,
        "CPS household survey (n=22 SOC major groups, experienced unemployed workers only; excludes new entrants). "
        "Matched calendar months eliminate Oct 2025 gap; rate ratios largely cancel January population-control discontinuities.",
        ha="center",
        fontsize=7.5,
        color="dimgrey",
    )
    plt.tight_layout(rect=[0, 0.03, 1, 1])
    save_figure(figure, os.path.join(output_dir, CHART_FILENAME), dpi=300, bbox_inches="tight")
    plt.close(figure)
    print(f"  Saved {os.path.join(output_dir, CHART_FILENAME)}")
    return validation_df
