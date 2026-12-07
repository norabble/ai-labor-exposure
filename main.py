"""
main.py
───────
Pipeline entry point for the AI Labor Exposure analysis.

Stages (run in order after classification):
  analyze    — Process BLS OEWS zip files → data/output/bls_trends.csv
  synthesize — Match classified tasks to AI penetration → data/output/occupation_exposure_report.csv
  plot       — Generate visualizations → data/output/visualizations/
  validate   — Correlate model predictions with actual BLS employment/wage trends
  forecast   — Project sector composition to 2030 → data/output/forecast_*.csv
  compare    — Rank models of year-over-year employment-share change → data/output/model_comparison_*.csv

The classify stage (make classify) is kept separate because it is expensive
and slow (~19k LLM calls). Run it once; resume is supported via checkpoint.
"""

import argparse

from analyze_bls import main as analyze_bls
from forecast_composition import run_stage as forecast_composition
from generate_plots import main as generate_plots
from model_comparison import run_stage as compare_models
from synthesize_composition import run_stage as synthesize_composition
from synthesize_impacts import synthesize
from validate_bls import main as validate_bls

# composition runs after validate: its era comparison scores the demand composition
# model beside the AI dynamic model, whose report the validate stage writes.
# forecast reads the dynamic report and composition's CPS rollup.
# compare runs last: it reproduces the era tables composition writes and reads every level's trends.
STAGES = ["analyze", "synthesize", "plot", "validate", "composition", "forecast", "compare"]


def run_pipeline(stages: list[str]) -> None:
    runners = {
        "analyze": ("Analyzing BLS Data", analyze_bls),
        "synthesize": ("Synthesizing Task Impacts", synthesize),
        "plot": ("Generating Plots", generate_plots),
        "validate": ("Validating Against BLS Trends", validate_bls),
        "composition": ("Demand Composition Model (experimental)", synthesize_composition),
        "forecast": ("Composition Forecast to 2030", forecast_composition),
        "compare": ("Model Comparison (share-change horse race)", compare_models),
    }
    total = len(stages)
    for i, stage in enumerate(stages, 1):
        label, fn = runners[stage]
        print(f"\n{'=' * 60}")
        print(f"  Stage {i}/{total}: {label}")
        print(f"{'=' * 60}")
        fn()


def main():
    parser = argparse.ArgumentParser(
        description="AI Labor Exposure pipeline runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
stages:
  analyze    Process BLS OEWS zip files into bls_trends.csv
  synthesize Merge classifications with AI penetration data
  plot       Generate all visualizations
  validate   Correlate predictions with actual BLS trends
  composition Demand composition model — the experimental pre-AI generality test
  forecast    Decomposed-slope composition forecast to 2030
  compare     Model comparison — rank share-change models out of sample at four levels

examples:
  uv run main.py                     # run all stages
  uv run main.py synthesize plot     # run two stages
  uv run main.py validate            # re-run validation only
        """,
    )
    parser.add_argument(
        "stages",
        nargs="*",
        default=[],
        metavar="stage",
        help=f"stages to run: {{{', '.join(STAGES)}, all}} (default: all)",
    )
    args = parser.parse_args()

    unknown = [s for s in args.stages if s not in STAGES and s != "all"]
    if unknown:
        parser.error(f"invalid stage(s): {unknown}. Choose from: {STAGES + ['all']}")

    stages_to_run = STAGES if not args.stages or "all" in args.stages else args.stages

    run_pipeline(stages_to_run)


if __name__ == "__main__":
    main()
