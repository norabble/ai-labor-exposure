"""Model comparison: the `compare` pipeline stage, a horse race of share-change models.

Purpose: score every registered model of year-over-year employment-share change — the
project's four own scores, published task, automation and AI exposure indices, naive
benchmarks and a cyclical macro benchmark — at four levels (OEWS sector, OEWS
occupation, the ten CPS groups, CPS detailed occupations), and rank them by mean
out-of-sample R-squared. Levels are reported side by side and never pooled.

Order: build the external candidate tables → build the four level panels → check each
panel reproduces its existing era table (a mismatch raises `ValueError`) → withhold
the detailed level if gate G4 failed → add the naive and cyclical benchmarks → score
every period → rank, pair and measure collinearity → write → plot.

Inputs (all written by earlier stages, read-only here):
  • data/output/occupation_composition_model_report.csv, occupation_dynamic_model_report.csv,
    bls_trends.csv, bls_sector_trends.csv, bls_harmonized_trends.csv,
    soc_harmonization_units.csv, cps_group_trends.csv, occ1990dd_bridge_check.csv
  • the four era tables composition_model_era_comparison{,_occupation,_cps,_cps_detailed}.csv
  • seeds/cps_detailed_occupation_panel.csv, the occ1990dd bridge seeds, and the external
    index files read by competing_models.build_candidate_tables
  • the BLS unemployment rate (LNS14000000), fetched through
    composition_era_validation.unemployment_change_by_period
Outputs:
  • data/output/model_comparison_period_scores.csv, model_comparison_ranking.csv,
    model_comparison_paired.csv, model_comparison_collinearity_<level>.csv,
    model_comparison_predictors_<level>.csv
  • data/output/visualizations/model_comparison_ranking.png,
    model_comparison_period_r_oews_occupation.png, model_comparison_period_r_cps_detailed.png
"""

import os
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

import composition_era_validation as era_validation
import model_comparison_core as core
import model_comparison_levels as levels
from chart_manifest import save_figure
from competing_models import build_candidate_tables

OUTPUT_DATA_DIR = "data/output"
LEVELS = ["oews_sector", "oews_occupation", "cps_group", "cps_detailed"]
LEVEL_TITLES = {
    "oews_sector": "OEWS sector (22 SOC major groups)",
    "oews_occupation": "OEWS occupation (harmonized SOC units)",
    "cps_group": "CPS occupation group (ten groups)",
    "cps_detailed": "CPS detailed occupation (occ1990dd)",
}
EXISTING_ERA_TABLES = {
    "oews_sector": (era_validation.OUTPUT_PATH, None),
    "oews_occupation": (era_validation.OCCUPATION_OUTPUT_PATH, None),
    "cps_group": ("data/output/composition_model_era_comparison_cps.csv", None),
    "cps_detailed": ("data/output/composition_model_era_comparison_cps_detailed.csv", "headline"),
}
BRIDGE_CHECK_PATH = "data/output/occ1990dd_bridge_check.csv"
PREDICTOR_KEY_COLUMNS = ["level", "period", "unit"]

RANKING_CHART = "model_comparison_ranking.png"
PERIOD_CHART_LEVELS = {
    "oews_occupation": "model_comparison_period_r_oews_occupation.png",
    "cps_detailed": "model_comparison_period_r_cps_detailed.png",
}

# Reference palette (dataviz skill): categorical slots 1-3 validate all-pairs; macro is a neutral ink.
CATEGORICAL_SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
GROUP_COLORS = {
    "Project score": CATEGORICAL_SLOTS[0],
    "Published index": CATEGORICAL_SLOTS[1],
    "Naive benchmark": CATEGORICAL_SLOTS[2],
    "Macro benchmark": "#666666",
}
TEXT_SECONDARY = "#666666"
GRID_COLOR = "#e5e5e5"
OOS_R2_AXIS_FLOOR = -1.0
FAMILY_TITLES = {
    "taxonomy": "Demand-type taxonomy",
    "ai": "AI exposure",
    "routine": "Routine task content",
    "offshoring": "Offshorability",
    "automation": "Automation",
    "skills": "Skills (wage level)",
    "naive": "Naive benchmarks",
    "macro": "Macro benchmark",
}


def candidate_group(candidate: str) -> str:
    """Display group of a candidate: project score, published index, naive or macro benchmark."""
    if candidate in levels.OWN_SCORES:
        return "Project score"
    kind = core.CANDIDATES[candidate].kind if candidate in core.CANDIDATES else ""
    return {"naive": "Naive benchmark", "macro": "Macro benchmark"}.get(kind, "Published index")


def panel_candidates(panel: core.LevelPanel) -> list[str]:
    """Registered candidates the panel carries as a score column, in registry order."""
    present = set()
    for scores_df in panel.scores_by_period.values():
        present.update(scores_df.columns)
    return [candidate for candidate in core.CANDIDATES if candidate in present]


def last_scored_period(panel: core.LevelPanel) -> str | None:
    """The last non-excluded period that has a score frame."""
    scored = [period for period in panel.periods if period not in panel.excluded_periods and period in panel.scores_by_period]
    return scored[-1] if scored else None


def predictors_frame(panel: core.LevelPanel, candidates: list[str]) -> pd.DataFrame:
    """Every candidate's score in the last non-excluded period, one row per eligible unit."""
    period = last_scored_period(panel)
    columns = PREDICTOR_KEY_COLUMNS + candidates
    if period is None:
        return pd.DataFrame(columns=columns)
    eligible = panel.eligible_units.get(period, pd.Index([]))
    scores_df = panel.scores_by_period[period].reindex(index=eligible, columns=candidates)
    predictors_df = scores_df.rename_axis("unit").reset_index()
    predictors_df.insert(0, "period", period)
    predictors_df.insert(0, "level", panel.level)
    return predictors_df[columns]


def write_outputs(
    period_scores_df: pd.DataFrame,
    ranking_df: pd.DataFrame,
    paired_df: pd.DataFrame,
    collinearity_by_level: dict[str, pd.DataFrame],
    predictors_by_level: dict[str, pd.DataFrame],
    output_data_dir: str = OUTPUT_DATA_DIR,
) -> list[str]:
    """Write the comparison tables and return the paths written."""
    os.makedirs(output_data_dir, exist_ok=True)
    tables = {
        "model_comparison_period_scores.csv": period_scores_df[core.PERIOD_SCORE_COLUMNS],
        "model_comparison_ranking.csv": ranking_df[core.RANKING_COLUMNS],
        "model_comparison_paired.csv": paired_df[core.PAIRED_COLUMNS],
    }
    for level, collinearity_df in collinearity_by_level.items():
        tables[f"model_comparison_collinearity_{level}.csv"] = collinearity_df[core.COLLINEARITY_COLUMNS]
    for level, predictors_df in predictors_by_level.items():
        tables[f"model_comparison_predictors_{level}.csv"] = predictors_df
    written = []
    for filename, table_df in tables.items():
        output_path = os.path.join(output_data_dir, filename)
        table_df.to_csv(output_path, index=False)
        written.append(output_path)
    return written


def detailed_level_g4_passed(bridge_check_path: str = BRIDGE_CHECK_PATH) -> bool:
    """Gate G4 for the detailed level, as cps_detailed_validation decides it.

    This process's verdict wins when cps_detailed_validation.run() set one; otherwise the
    latest bridge check on disk is read. No verdict either way counts as a failure.
    """
    import cps_detailed_validation
    from occ1990dd_soc_bridge import g4_passed

    if cps_detailed_validation.LAST_RUN_G4_PASSED is not None:
        return bool(cps_detailed_validation.LAST_RUN_G4_PASSED)
    if not os.path.exists(bridge_check_path):
        return False
    return g4_passed(pd.read_csv(bridge_check_path))


def build_panels(soc_candidates_df: pd.DataFrame, occ1990dd_candidates_df: pd.DataFrame) -> dict[str, core.LevelPanel]:
    """Build every level's panel; a level whose builder returns None is skipped with a warning."""
    built = {
        "oews_sector": levels.build_oews_sector_panel(soc_candidates_df),
        "oews_occupation": levels.build_oews_occupation_panel(soc_candidates_df),
        "cps_group": levels.build_cps_group_panel(soc_candidates_df),
        "cps_detailed": levels.build_cps_detailed_panel(soc_candidates_df, occ1990dd_candidates_df),
    }
    panels = {}
    for level, panel in built.items():
        if panel is None:
            warnings.warn(f"{level} level skipped: its panel could not be built", UserWarning, stacklevel=2)
        else:
            panels[level] = panel
    return panels


def warn_missing_sector_periods(panel: core.LevelPanel) -> None:
    """Warn naming every sector-level period bls_sector_trends.csv has no growth for."""
    missing = [period for period in panel.periods if panel.growth[period].isna().all()]
    if missing:
        warnings.warn(
            f"oews_sector periods absent from {era_validation.SECTOR_TRENDS_PATH} are left unscored: {missing}",
            UserWarning,
            stacklevel=2,
        )


def check_reproduction(panels: dict[str, core.LevelPanel]) -> dict[str, core.LevelPanel]:
    """The panels whose own scores reproduce their existing era table.

    A mismatch raises ValueError. A level whose era table is absent (the stage that
    writes it skipped that level) is dropped with a warning, since it cannot be checked.
    """
    checked = {}
    for level, panel in panels.items():
        era_table_path, run = EXISTING_ERA_TABLES[level]
        if not os.path.exists(era_table_path):
            warnings.warn(
                f"{level} level skipped: its era table {era_table_path} is absent, so reproduction cannot be checked",
                UserWarning,
                stacklevel=2,
            )
            continue
        mismatches_df = levels.reproduction_mismatches(panel, era_table_path, run=run)
        if not mismatches_df.empty:
            raise ValueError(f"{level} does not reproduce {era_table_path}:\n{mismatches_df.to_string(index=False)}")
        print(f"  ✓ {level}: own scores reproduce {era_table_path}")
        checked[level] = panel
    return checked


def print_rankings(ranking_df: pd.DataFrame) -> None:
    """Print the all-era ranking of each level to the console."""
    all_era_df = ranking_df[ranking_df["era"] == "all"]
    for level in [level for level in LEVELS if level in set(all_era_df["level"])]:
        level_df = ordered_for_display(all_era_df[all_era_df["level"] == level])
        print(f"\n  {LEVEL_TITLES[level]} — all eras")
        print(f"  {'rank':>4}  {'candidate':<30} {'mean OOS R²':>11} {'90% interval':>19} {'signed r':>9} {'coverage':>8}")
        for _, row in level_df.iterrows():
            rank_text = f"{int(row['rank'])}" if row["ranked"] else "—"
            interval_text = f"[{row['oos_r2_low']:+.3f}, {row['oos_r2_high']:+.3f}]" if np.isfinite(row["oos_r2_low"]) else "n/a"
            print(
                f"  {rank_text:>4}  {row['candidate']:<30} {_format_signed(row['mean_oos_r2'], 11)} {interval_text:>19} "
                f"{_format_signed(row['mean_signed_r'], 9)} {row['coverage_share']:>8.2f}"
            )


def ordered_for_display(level_ranking_df: pd.DataFrame) -> pd.DataFrame:
    """Ranked candidates by rank, then unranked non-macro by mean OOS R², then macro."""
    is_macro = level_ranking_df["kind"] == "macro"
    ranked_df = level_ranking_df[level_ranking_df["ranked"]].sort_values("rank")
    unranked_df = level_ranking_df[~level_ranking_df["ranked"] & ~is_macro].sort_values("mean_oos_r2", ascending=False, na_position="last")
    return pd.concat([ranked_df, unranked_df, level_ranking_df[is_macro]])


def ranking_label(row: pd.Series) -> str:
    """Y-axis label: rank and name, or a dash for an unranked candidate, with its coverage if that is why."""
    if row["ranked"]:
        return f"{int(row['rank'])}. {row['label']}"
    if row["kind"] != "macro" and row["coverage_share"] < core.MINIMUM_COVERAGE_SHARE:
        return f"–  {row['label']} (covers {row['coverage_share']:.0%})"
    return f"–  {row['label']}"


def _format_signed(number: float, width: int) -> str:
    return f"{number:>+{width}.3f}" if np.isfinite(number) else f"{'n/a':>{width}}"


def _style_axis(axis) -> None:
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axis.spines[side].set_color(GRID_COLOR)
    axis.tick_params(colors=TEXT_SECONDARY, labelsize=8)
    axis.grid(axis="x", color=GRID_COLOR, linewidth=0.8)
    axis.set_axisbelow(True)


def plot_ranking(ranking_df: pd.DataFrame, output_dir: str) -> None:
    """One row of panels per level: mean OOS R² with its 90% interval, and mean signed r."""
    all_era_df = ranking_df[ranking_df["era"] == "all"]
    plotted_levels = [level for level in LEVELS if level in set(all_era_df["level"])]
    if not plotted_levels:
        return
    ordered_by_level = {level: ordered_for_display(all_era_df[all_era_df["level"] == level]) for level in plotted_levels}
    figure, axes = plt.subplots(
        len(plotted_levels),
        2,
        figsize=(13, 1.2 + 0.3 * sum(len(ordered_df) + 2 for ordered_df in ordered_by_level.values())),
        gridspec_kw={"width_ratios": [1.6, 1], "height_ratios": [len(ordered_df) + 2 for ordered_df in ordered_by_level.values()]},
        squeeze=False,
    )
    for row_axes, level in zip(axes, plotted_levels):
        ordered_df = ordered_by_level[level].reset_index(drop=True)
        positions = np.arange(len(ordered_df))
        oos_axis, signed_axis = row_axes
        for axis in row_axes:
            _style_axis(axis)
            axis.axvline(0, color=TEXT_SECONDARY, linewidth=0.8)
        macro_positions = positions[(ordered_df["kind"] == "macro").to_numpy()]
        if len(macro_positions):
            for axis in row_axes:
                axis.axhline(macro_positions[0] - 0.5, color=TEXT_SECONDARY, linewidth=0.8, linestyle=":")
        for position, row in ordered_df.iterrows():
            color = GROUP_COLORS[candidate_group(row["candidate"])]
            facecolor = color if row["ranked"] else "white"
            mean_oos_r2 = row["mean_oos_r2"]
            if np.isfinite(row["oos_r2_low"]):
                oos_axis.plot(
                    [max(row["oos_r2_low"], OOS_R2_AXIS_FLOOR), row["oos_r2_high"]], [position, position], color=color, linewidth=2
                )
            if np.isfinite(mean_oos_r2):
                oos_axis.scatter(
                    [max(mean_oos_r2, OOS_R2_AXIS_FLOOR)],
                    [position],
                    s=55,
                    facecolors=facecolor,
                    edgecolors=color,
                    linewidths=1.6,
                    zorder=3,
                )
                if mean_oos_r2 < OOS_R2_AXIS_FLOOR:
                    oos_axis.annotate(
                        f"{mean_oos_r2:+.2f} ◂",
                        (OOS_R2_AXIS_FLOOR, position),
                        xytext=(-4, 0),
                        textcoords="offset points",
                        ha="right",
                        va="center",
                        fontsize=7,
                        color=TEXT_SECONDARY,
                        annotation_clip=False,
                    )
            if np.isfinite(row["mean_signed_r"]):
                signed_axis.scatter(
                    [row["mean_signed_r"]], [position], s=55, marker="D", facecolors=facecolor, edgecolors=color, linewidths=1.6, zorder=3
                )
        labels = [ranking_label(row) for _, row in ordered_df.iterrows()]
        oos_axis.set_yticks(positions)
        oos_axis.set_yticklabels(labels, fontsize=8, color="#191919")
        signed_axis.set_yticks(positions)
        signed_axis.set_yticklabels([])
        for axis in row_axes:
            axis.set_ylim(len(ordered_df) - 0.5, -0.5)
        oos_axis.set_xlim(left=OOS_R2_AXIS_FLOOR - 0.05 if (ordered_df["mean_oos_r2"] < OOS_R2_AXIS_FLOOR).any() else None)
        oos_axis.set_title(LEVEL_TITLES[level], loc="left", fontsize=10, color="#191919")
        oos_axis.set_xlabel("Mean out-of-sample R² (90% block-bootstrap interval)", fontsize=8, color=TEXT_SECONDARY)
        signed_axis.set_xlabel("Mean signed r (Fisher-z average)", fontsize=8, color=TEXT_SECONDARY)
    legend_handles = [
        Line2D([], [], marker="o", linestyle="", markersize=7, markerfacecolor=color, markeredgecolor=color, label=group)
        for group, color in GROUP_COLORS.items()
    ] + [Line2D([], [], marker="o", linestyle="", markersize=7, markerfacecolor="white", markeredgecolor=TEXT_SECONDARY, label="Unranked")]
    figure.legend(handles=legend_handles, loc="upper center", ncol=5, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 1.0))
    figure.suptitle(
        "Which model predicts year-over-year employment-share change? All eras, COVID and seam periods excluded",
        fontsize=11,
        y=1.0 + 0.6 / figure.get_figheight(),
    )
    figure.text(
        0.5,
        -0.5 / figure.get_figheight(),
        "Ranked by mean out-of-sample R² within each level; levels are never pooled. Hollow markers are unranked: "
        f"coverage under {core.MINIMUM_COVERAGE_SHARE:.0%} of eligible employment, or no out-of-sample R². "
        "The macro benchmark (below the dotted line) uses each period's realised unemployment change and is never ranked. "
        f"Out-of-sample R² below {OOS_R2_AXIS_FLOOR:+.0f} is drawn at the axis floor with its value.",
        ha="center",
        fontsize=7.5,
        style="italic",
        color=TEXT_SECONDARY,
        wrap=True,
    )
    figure.tight_layout()
    save_figure(figure, os.path.join(output_dir, RANKING_CHART), dpi=150, bbox_inches="tight")
    plt.close(figure)


def plot_period_signed_r(period_scores_df: pd.DataFrame, level: str, output_dir: str) -> None:
    """Small multiples of signed r by period, one panel per candidate family, AI era shaded."""
    level_df = period_scores_df[(period_scores_df["level"] == level) & period_scores_df["signed_r"].notna()]
    if level_df.empty:
        return
    level_df = level_df.assign(end_year=level_df["period"].str.split("_").str[1].astype(int))
    candidates = [candidate for candidate in core.CANDIDATES if candidate in set(level_df["candidate"])]
    present_families = {core.CANDIDATES[candidate].family for candidate in candidates}
    families = [family for family in FAMILY_TITLES if family in present_families] + sorted(present_families - set(FAMILY_TITLES))
    columns = 3
    rows = -(-len(families) // columns)
    figure, axes = plt.subplots(rows, columns, figsize=(15, 3.3 * rows + 0.8), sharex=True, sharey=True, squeeze=False)
    all_periods = sorted(set(level_df["period"]), key=lambda period: int(period.split("_")[1]))
    excluded_periods = sorted(set(level_df.loc[level_df["is_excluded"], "period"]))
    ai_end_years = [int(period.split("_")[1]) for period in all_periods if era_validation.is_ai_era(f"emp_growth_{period}")]
    for axis in axes.flat[len(families) :]:
        axis.set_visible(False)
    for axis, family in zip(axes.flat, families):
        _style_axis(axis)
        axis.grid(axis="y", color=GRID_COLOR, linewidth=0.8)
        axis.axhline(0, color=TEXT_SECONDARY, linewidth=0.8)
        for period in excluded_periods:
            end_year = int(period.split("_")[1])
            band_color = "red" if period in era_validation.COVID_PERIODS else "grey"
            axis.axvspan(end_year - 0.5, end_year + 0.5, alpha=0.12, color=band_color, zorder=0, linewidth=0)
        if ai_end_years:
            axis.axvspan(min(ai_end_years) - 0.5, max(ai_end_years) + 0.5, alpha=0.08, color="royalblue", zorder=0, linewidth=0)
            axis.axvline(min(ai_end_years) - 0.5, color="royalblue", linestyle="--", linewidth=1.2, alpha=0.7)
        family_candidates = [candidate for candidate in candidates if core.CANDIDATES[candidate].family == family]
        for slot, candidate in enumerate(family_candidates):
            candidate_df = level_df[level_df["candidate"] == candidate].set_index("end_year").sort_index()
            signed_r = candidate_df["signed_r"].where(~candidate_df["is_excluded"])
            full_years = pd.RangeIndex(candidate_df.index.min(), candidate_df.index.max() + 1)
            axis.plot(
                full_years,
                signed_r.reindex(full_years),
                color=CATEGORICAL_SLOTS[slot % len(CATEGORICAL_SLOTS)],
                linewidth=1.6,
                marker="o",
                markersize=3,
                label=core.CANDIDATES[candidate].label,
            )
        axis.set_title(FAMILY_TITLES.get(family, family), loc="left", fontsize=10, color="#191919")
        axis.legend(fontsize=7, loc="best", frameon=True, facecolor="white", edgecolor=GRID_COLOR, framealpha=0.9)
    for axis in axes[:, 0]:
        axis.set_ylabel("Signed r (declared sign × r)", fontsize=8, color=TEXT_SECONDARY)
    for axis in axes[-1, :]:
        axis.set_xlabel("Period end year", fontsize=8, color=TEXT_SECONDARY)
    figure.suptitle(f"Signed correlation with employment-share change by period — {LEVEL_TITLES[level]}", fontsize=11)
    figure.text(
        0.5,
        -0.01,
        "Positive signed r means the candidate moved in its declared direction that period. Blue shading is the AI era "
        "(2022→23 onward), red bands are COVID periods and grey bands, where present, are coding seams; excluded periods are left as gaps. "
        "The constant-share benchmark has no correlation and is not drawn.",
        ha="center",
        fontsize=7.5,
        style="italic",
        color=TEXT_SECONDARY,
    )
    figure.tight_layout()
    save_figure(figure, os.path.join(output_dir, PERIOD_CHART_LEVELS[level]), dpi=150, bbox_inches="tight")
    plt.close(figure)


def run_stage(output_dir: str = "data/output/visualizations") -> pd.DataFrame | None:
    """The `compare` pipeline stage; returns the ranking, or None when no level could be built."""
    soc_candidates_df, occ1990dd_candidates_df = build_candidate_tables()
    panels = build_panels(soc_candidates_df, occ1990dd_candidates_df)
    if "oews_sector" in panels:
        warn_missing_sector_periods(panels["oews_sector"])
    panels = check_reproduction(panels)
    if "cps_detailed" in panels and not detailed_level_g4_passed():
        warnings.warn(f"cps_detailed level withheld: gate G4 failed or has no verdict ({BRIDGE_CHECK_PATH})", UserWarning, stacklevel=2)
        del panels["cps_detailed"]
    if not panels:
        warnings.warn("No model-comparison level could be built; compare stage skipped", UserWarning, stacklevel=2)
        return None

    all_periods = sorted({period for panel in panels.values() for period in panel.periods})
    unemployment_change = era_validation.unemployment_change_by_period(all_periods)
    period_frames, collinearity_by_level, predictors_by_level = [], {}, {}
    for level, panel in panels.items():
        panel = core.add_cyclical_beta(core.add_naive_benchmarks(panel), unemployment_change)
        candidates = panel_candidates(panel)
        period_frames.append(core.score_periods(panel, candidates))
        collinearity_by_level[level] = core.collinearity(panel, candidates)
        predictors_by_level[level] = predictors_frame(panel, candidates)
    period_scores_df = pd.concat(period_frames, ignore_index=True)
    ranking_df = core.rank_candidates(period_scores_df)
    paired_df = core.paired_comparisons(period_scores_df)

    for output_path in write_outputs(period_scores_df, ranking_df, paired_df, collinearity_by_level, predictors_by_level):
        print(f"  ✓ {output_path}")
    print_rankings(ranking_df)

    os.makedirs(output_dir, exist_ok=True)
    plot_ranking(ranking_df, output_dir)
    for level in PERIOD_CHART_LEVELS:
        plot_period_signed_r(period_scores_df, level, output_dir)
    return ranking_df
