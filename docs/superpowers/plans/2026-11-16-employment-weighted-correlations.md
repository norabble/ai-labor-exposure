# Employment-Weighted Correlations Implementation Plan

**Status:** complete — results prose re-measured in #45 (code in #44).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every correlation and fitted slope whose units are sectors, occupation groups or occupations weights each unit by its employment, so a 1.3M-worker sector no longer counts the same as an 18M-worker one.

**Architecture:** One new module, `weighted_stats.py`, owns the weighted Pearson correlation, the weighted least-squares line, and the rule for which employment column a growth period is weighted by. Every existing `stats.pearsonr` / `stats.linregress` call over employment-bearing units is replaced by a call to it; the unweighted value is kept beside the weighted one in each output file that reports a correlation. No model score changes.

**Tech Stack:** Python 3, pandas, numpy, scipy (`stats.t`), matplotlib/seaborn via `chart_manifest.save_figure`, pytest.

**Spec:** No separate spec. The design was agreed in conversation on 2026-11-16 and is restated in full under Global Constraints; the motivating measurement (OEWS and CPS sector growth agree at r = 0.41 unweighted and 0.61 employment-weighted over 2022→25, because the two surveys disagree most in the smallest sectors) was exploratory and is not yet in the docs.

## Global Constraints

- **Weight = start-of-period employment from the same table the growth comes from.** For a growth column `…_growth_<start>_<end>` the weight column is `TOT_EMP_<start>`. For `…_growth_composite` it is `TOT_EMP_<analyze_bls.COMPOSITE_ANCHOR_YEAR>`. For `hist_emp_growth_pre_ai_<start>_2022` it is `TOT_EMP_<start>`. Wage-growth columns use the same employment weight as the matching employment period.
- **Sector-level sites take the weight from the table that supplied sector growth** (`bls_sector_trends.csv` or `cps_major_rollup_trends.csv`). Only when that table is absent (the survivor-mean fallback) is the weight the sum of the scored occupations' employment.
- **CPS tests are weighted by CPS employment, OEWS tests by OEWS employment.** Never cross.
- **p-value:** two-sided t-test on `t = r·sqrt((n − 2)/(1 − r²))` with `n − 2` degrees of freedom, where `n` is the number of units. With equal weights this equals `scipy.stats.pearsonr`.
- **The unweighted figure is kept** as a second column, suffixed `_unweighted`, in every output CSV column that reports a correlation or a Stage 1 slope. Derived regressions (cycle decomposition, forecast Stage 2) are refitted on the weighted inputs and get no second column.
- **Left unweighted, deliberately:**
  - correlations whose units are years (`composition_era_validation.displacement_rate_time_trend`, `correlate_with_displacement_rate`);
  - the crosswalk gate G4 (`occ1990dd_soc_bridge.bridge_check`);
  - every Spearman rank correlation;
  - the Displaced Worker Supplement **share** measure and its group-size benchmark, because a share already scales with group size (the rate measure is weighted);
  - `validate_bls.py`'s observed-versus-rebound-adjusted score comparison, which correlates two scores and tests no growth.
- **Composites:** any sector or group value built from occupations is an employment-weighted mean of its components. Audit every aggregation; a plain `mean` over occupations is a defect to fix in the task that owns the file.
- **Chart fit lines match the reported statistic:** where a chart annotates a weighted r, the drawn line is the weighted least-squares line.
- Coding standards: no generic abbreviations (`df`, `res`, `tmp`, `val`), domain names, module docstring on every new file (ruff `D100`).
- Every chart is saved through `chart_manifest.save_figure`. Output changes update `docs/outputs.md` in the same commit.
- Measured figures in docs are written with the `record-measured-result` skill and checked by the `claims-auditor` agent before commit; interpretation changes are checked by `inference-reviewer`.
- Run Python as `uv run …`; if `uv` cannot write its cache in a sandbox, `.venv/bin/python …` is equivalent.
- Tick each task's boxes in this file in the same commit as that task's code; record any departure in the Deviations log.

## Review Focus

1. **A unit with missing, zero or negative employment** (OEWS suppresses some counts) — expected: the unit is dropped from that correlation and `n` reflects it; never a NaN result or a crash. *(Test: Task 1 `test_weighted_pearson_drops_unusable_weights`.)*
2. **A growth column whose name the weight rule does not recognise** — expected: `ValueError` naming the column, never a silent fall back to unweighted. *(Test: Task 1 `test_start_employment_column_rejects_unknown`.)*
3. **Sector codes are strings in one table and integers in another** — expected: a sector-level site that matches weights for fewer sectors than it has scores raises, so a type mismatch cannot silently shrink n. *(Test: Task 2 `test_sector_weights_raise_on_unmatched_sector`.)*
4. **Equal weights must reproduce the old result exactly** — expected: with constant weights every site returns the same r and p as `scipy.stats.pearsonr`, and Stage 1 the same slope and standard error as `scipy.stats.linregress`. *(Test: Task 1 `test_weighted_pearson_equal_weights_matches_scipy`, `test_weighted_linear_fit_equal_weights_matches_linregress`.)*
5. **The partial latest CPS year** — expected: a period whose start-year employment column is absent is skipped, as it is today when the growth column is absent. *(Test: Task 4 `test_cps_group_correlation_skips_period_without_start_employment`.)*

---

### Task 1: `weighted_stats.py`

**Files:**
- Create: `weighted_stats.py`
- Test: `tests/test_weighted_stats.py`

**Interfaces:**
- Produces:
  - `WeightedCorrelation` — frozen dataclass: `r: float, p: float, n: int, unweighted_r: float, unweighted_p: float`.
  - `weighted_pearson(x_values, y_values, weights) -> WeightedCorrelation` — array-likes of equal length. Rows with NaN in any of the three, or weight ≤ 0, are dropped. Raises `ValueError` if fewer than 3 rows remain or either variable has zero weighted variance.
  - `WeightedLinearFit` — frozen dataclass: `slope, intercept, std_error, residual_sd, unweighted_slope: float`.
  - `weighted_linear_fit(x_values, y_values, weights) -> WeightedLinearFit` — weighted least squares. `std_error = sqrt((Σw·e²/(n−2)) / Σw·(x−x̄_w)²)`; `residual_sd = sqrt((Σw·e²/Σw)·n/(n−2))`. Same row-dropping and `ValueError` rule.
  - `start_employment_column(growth_column: str) -> str` — the rule in Global Constraints. Accepts the prefixes `hist_emp_growth_`, `emp_growth_`, `hist_wage_growth_`, `wage_growth_`, `ss_emp_growth_`, `ss_wage_growth_`.

- [x] **Step 1: Write the failing tests** — `tests/test_weighted_stats.py`:
  - `test_weighted_pearson_equal_weights_matches_scipy`: random x, y (n = 22, seeded); r and p equal `stats.pearsonr` to 1e-12; `unweighted_r` equals `r`.
  - `test_weighted_pearson_is_scale_invariant_in_weights`: weights × 1000 gives the same r and p.
  - `test_weighted_pearson_weights_change_result`: x = [0,1,2,3], y = [0,1,2,-3], weights [1,1,1,0.01] gives r > 0.9 while `unweighted_r` < 0.
  - `test_weighted_pearson_drops_unusable_weights`: five rows, one weight NaN, one weight 0 → `n == 3`.
  - `test_weighted_pearson_raises_when_too_few_or_constant`: 2 usable rows raises; constant x raises.
  - `test_weighted_linear_fit_equal_weights_matches_linregress`: slope, intercept, std_error equal `stats.linregress` to 1e-10.
  - `test_start_employment_column`: `hist_emp_growth_2018_2019 → TOT_EMP_2018`, `emp_growth_2023_2024 → TOT_EMP_2023`, `wage_growth_2022_2023 → TOT_EMP_2022`, `emp_growth_composite → TOT_EMP_2022`, `hist_emp_growth_pre_ai_1999_2022 → TOT_EMP_1999`, `ss_emp_growth_2022_2023 → TOT_EMP_2022`.
  - `test_start_employment_column_rejects_unknown`: `"occupation_exposure"` raises `ValueError`.
- [x] **Step 2:** Run `pytest tests/test_weighted_stats.py -q` — expect import failure.
- [x] **Step 3:** Implement the module.
- [x] **Step 4:** Run the tests — expect pass. Run `ruff check weighted_stats.py tests/test_weighted_stats.py && ruff format --check .`.
- [x] **Step 5:** Commit.

### Task 2: OEWS sector-level sites

**Files:**
- Modify: `synthesize_dynamic.py` (`_sector_weighted_means`, `compute_equilibration_sensitivity`, `compute_sector_jackknife`, the sector validation chart), `validate_bls.py` (sector grids near lines 255–300 and 1985–2015, the signal-over-time sector helper near 400–425, the wage-censoring sensitivity sector branch near 1240–1265)
- Test: `tests/test_pipeline.py`, `tests/test_validation.py`

**Interfaces:**
- Consumes: `weighted_pearson`, `start_employment_column` from Task 1.
- Produces: `synthesize_dynamic._sector_weighted_means` returns an extra `sector_employment` column — the growth table's `TOT_EMP_<start>` for each sector when that table is used, else the summed occupation employment. It raises `ValueError` if the growth table is used and any scored sector has no employment row. `equilibration_sensitivity.csv` and `sector_jackknife.csv` gain `sector_r_unweighted`; the jackknife also gains `full_sample_r_unweighted`.

- [x] **Step 1:** Update the four `tests/test_pipeline.py` expectations that compare against `stats.pearsonr` (near lines 289, 305, 438, 460) to compare against `weighted_pearson` with the fixture's start-year employment, and add `test_sector_weights_raise_on_unmatched_sector` (growth table indexed by integers, scores by strings → `ValueError`). Add `test_equilibration_sensitivity_reports_unweighted_column`.
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Replace each sector-level `stats.pearsonr` in the two files with `weighted_pearson(…, weights=sector_employment)`; write the `_unweighted` columns; annotate charts with the weighted r.
- [x] **Step 4:** `pytest tests/test_pipeline.py tests/test_validation.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 3: OEWS occupation-level sites

**Files:**
- Modify: `validate_bls.py` (`_correlations`, the occupation scatter grid near 150–190, `_occupation_r` near 725–732, the wage-censoring occupation branch, the raw-versus-shift-share table near 1455–1470)
- Test: `tests/test_validation.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: `_correlations(clean_df, growth_col)` keeps its 4-tuple return, now weighted by `clean_df[start_employment_column(growth_col)]`. Harmonized-unit correlations weight by the harmonized table's own `TOT_EMP_<start>`.

- [x] **Step 1:** Update `tests/test_validation.py` expectations near lines 122–123 to the weighted value; add `test_correlations_weight_by_start_employment` (a large occupation that follows the trend plus small ones that oppose it flips the sign relative to `stats.pearsonr`).
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Replace the calls. `sns.regplot` lines on these charts become the weighted line from `weighted_linear_fit` (Global Constraints).
- [x] **Step 4:** `pytest tests/test_validation.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 4: Era validation (sector, harmonized unit, CPS ten-group, A-19)

**Files:**
- Modify: `composition_era_validation.py` (`sector_correlation`, the harmonized-unit correlation near 240–268, `cps_group_correlation` near 350–392, `summarise_eras`), `validate_bls.py` (the two CPS A-19 sites near 462–483 and 1000–1026)
- Test: `tests/test_composition_era_validation.py`, `tests/test_cps.py`

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces: each of the three correlation functions returns `(r, p, n, unweighted_r)` — a fourth element added. Period-correlation frames gain `fit_r_unweighted`. `summarise_eras` adds `mean_r_unweighted` to its output (Fisher-z mean of `fit_r_unweighted`), written to every `composition_model_era_comparison*.csv`. CPS ten-group weights are `cps_group_trends.csv`'s `TOT_EMP_<start>`; A-19 weights are the panel's `employed_thousands` at the window's start month.

- [x] **Step 1:** Update existing expectations; add `test_cps_group_correlation_skips_period_without_start_employment` and `test_summarise_eras_reports_unweighted_mean`.
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Implement. Callers that unpack three values are updated in the same commit.
- [x] **Step 4:** `pytest tests/test_composition_era_validation.py tests/test_cps.py tests/test_composition_model.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 5: CPS detailed occupations and the 22-sector rollup

**Files:**
- Modify: `cps_detailed_validation.py` (`build_period_correlations` near 120–165, `reliability_for_units`, `major_period_correlations`, `oews_major_agreement` and its printed r)
- Test: `tests/test_cps_detailed_validation.py`, `tests/test_cps_detailed_measurement.py`

**Interfaces:**
- Consumes: Tasks 1, 4.
- Produces: `fit_r` weighted by the trends table's `TOT_EMP_<start>`; `fit_r_unweighted` added. `reliability_for_units` takes the same weights and returns `1 − weighted mean(sampling variance of growth) / weighted variance(observed growth)`, so `fit_r_corrected` stays consistent with the weighted `fit_r`. The OEWS agreement r is weighted by OEWS start-year employment and the unweighted value printed beside it.

- [x] **Step 1:** Update expectations; add `test_reliability_uses_same_weights_as_fit` (constant weights reproduce the current reliability).
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Implement.
- [x] **Step 4:** `pytest tests/test_cps_detailed_validation.py tests/test_cps_detailed_measurement.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 6: Displaced Worker Supplement rate measure

**Files:**
- Modify: `dws_detailed_validation.py` (`_rate_correlation`), `composition_displacement_validation.py` (rate columns only, if a Pearson is computed on them)
- Test: `tests/test_dws_detailed_validation.py`

**Interfaces:**
- Produces: `_rate_correlation` returns `pearson_r` weighted by `employment_by_group`, plus `pearson_r_unweighted`. Spearman unchanged. Share-measure functions untouched.

- [x] **Step 1:** Update expectations; add `test_rate_correlation_weights_by_group_employment`.
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Implement; add the column to the detailed validation CSV.
- [x] **Step 4:** `pytest tests/test_dws_detailed_validation.py tests/test_composition_displacement_validation.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 7: Forecast Stage 1

**Files:**
- Modify: `forecast_composition.py` (`estimate_period_slopes`, `PERIOD_SLOPE_COLUMNS`)
- Test: `tests/test_forecast_composition.py`

**Interfaces:**
- Produces: `slope`, `std_error`, `residual_sd` from `weighted_linear_fit` with weights `panel_df[start_year]`; new column `slope_unweighted`. Stage 2 onward is unchanged code reading the new values.

- [x] **Step 1:** Update expectations; add `test_period_slopes_weight_by_start_employment`.
- [x] **Step 2:** Run — expect failures.
- [x] **Step 3:** Implement.
- [x] **Step 4:** `pytest tests/test_forecast_composition.py tests/test_forecast_charts.py -q` — expect pass.
- [x] **Step 5:** Commit.

### Task 8: Composite audit

**Files:**
- Modify: whichever of the pipeline modules the audit finds.

- [x] **Step 1:** `grep -n "\.mean()\|np\.mean\|\.agg(" *.py` and read every hit that aggregates occupations into a sector, group or unit. List each in the Deviations log as "already weighted", "not an occupation aggregate", or "fixed".
- [ ] **Step 2:** For each "fixed", add a test in the owning module's test file that a large component dominates a small one.
- [x] **Step 3:** `make test && make lint` — expect pass.
- [x] **Step 4:** Commit.

### Task 9: Re-run the pipeline and refresh charts

- [x] **Step 1:** `uv run main.py analyze synthesize plot validate composition forecast` (stage names as `main.py` defines them). Record any stage that could not run, and why, in the Deviations log.
- [x] **Step 2:** `uv run check_charts.py`; refresh the committed images and `docs/charts/images/chart_manifest.json` the way the last release PR did.
- [x] **Step 3:** Commit.

### Task 10: Documentation

**Files:**
- Modify: `docs/outputs.md`, `docs/framework.md`, `docs/model_vs_observed_exposure.md`, `docs/charts/*.md`, `README.md`, `CLAUDE.md`

- [x] **Step 1:** `docs/outputs.md` — every row whose file gained an `_unweighted` column, and a one-paragraph note on the weighting rule.
- [x] **Step 2:** `docs/framework.md` — add a short "How correlations are weighted" subsection stating the rule, the exclusions and why; then replace every measured correlation, p-value, range and count with the re-run's value using `record-measured-result`.
- [x] **Step 3:** `docs/charts/*.md`, `docs/model_vs_observed_exposure.md`, `README.md` — the same replacement. Where a significance statement or a reading changes, rewrite the sentence, not just the number.
- [x] **Step 4:** `CLAUDE.md` — one Key Design Decisions paragraph on the weighting rule and `weighted_stats.py`.
- [x] **Step 5:** Run `claims-auditor` over the changed docs and `inference-reviewer` over changed interpretations; fix what they report.
- [x] **Step 6:** `make test && make lint`; commit.

## Deviations log

- **Task 2 — when a sector-level site raises.** The plan said a site raises when it "matches weights for fewer sectors than it has scores". Implemented narrower: `sector_start_employment` raises when the growth table lacks the `TOT_EMP_<start>` column, or matches *no* requested sector (the string-versus-integer case). A sector whose growth is missing for one year is still dropped, as before, because that is ordinary for early years. Sectors with growth but no employment are dropped by the existing `dropna`.
- **Task 2 — wage-censoring sensitivity done whole.** Both the sector and the occupation branch of `compute_wage_censoring_sensitivity` were weighted here rather than splitting the function across Tasks 2 and 3. Every scenario is a variant of composite wage growth, so all are weighted by `TOT_EMP_2022` where the frame carries it; `wage_censoring_sensitivity.csv` gains `r_unweighted`.
- **Task 2 Step 1 — test name.** `test_equilibration_sensitivity_reports_unweighted_column` was not written as a separate test; the `sector_r_unweighted` assertion lives in `test_zero_multiplier_is_pure_displacement`.
- **Task 3 — fit lines lose their confidence band.** The occupation scatter grids drew the all-occupations line with `sns.regplot`, which shades a bootstrap confidence band around an unweighted fit. The weighted line is drawn with `weighted_linear_fit` and has no band; a band for the weighted fit was not built.
- **Task 3 — a frame without the start-year column raises.** `period_employment_weights` raises `ValueError` rather than falling back to the latest employment column. To make that hold, `dynamic_validation_df` now carries every `TOT_EMP_<year>` column, and the harmonized-unit frame carries the harmonized table's own.
- **Task 4 — a missing start-year column skips the period at harmonized-unit level too.** The plan named this behaviour only for the CPS ten-group level; `occupation_correlation` follows the same rule, returning `None` when the harmonized table lacks `TOT_EMP_<start>`.
- **Task 4 — `build_year_over_year_growth` gained a column.** `cps_panel.build_year_over_year_growth` now also returns `year_ago_employment`, because the A-19 year-over-year correlation needs CPS employment at the window's start month and the function previously returned growth alone.
- **Task 5 — reliability is switched by a flag, and the reliability table reports both.** `reliability_for_units` lives in `cps_detailed_measurement.py` (the plan named `cps_detailed_validation.py`) and takes `weight_by_employment: bool = False` rather than a weights argument; the weight is the panel's own start-year employment, which `growth_frame` now returns as `start_employment`. `cps_detailed_reliability.csv` gains `reliability_unweighted`, and its `reliability` column is now the weighted figure.
- **Task 5 — OEWS agreement weight.** A small helper, `oews_start_employment`, looks up OEWS `TOT_EMP_<start>` per agreement row; `cps_major_oews_agreement.csv` itself is unchanged.
- **Task 6 — only the detailed (Dorn-partition) rate measure is weighted.** `composition_displacement_validation.py` computes no Pearson on a rate column (its ten-group test is the share measure, which stays unweighted by design), so that file is unchanged. The rate correlation now also returns `None` when every observed rate is identical, which the weighted correlation cannot evaluate.
- **Task 8 — audit result (2026-11-17).** Every `.mean()`, `np.mean`, `"mean"` aggregation and `.agg(` in the pipeline modules was read.
  - *Fixed (occupations averaged into a group with a plain mean):* `validate_bls.py`'s "Dominant Demand Type — Composite Growth" table (now weighted by `TOT_EMP_2022`); `avg_penetration` in `exposure_volume_by_group.csv` and `mean_exposure` in `employment_by_demand_type.csv` (both now weighted by latest employment). All three use the new `weighted_stats.weighted_mean`.
  - *Cannot be weighted:* the O\*NET-SOC → BLS SOC collapse (`validate_bls.py` `aggregated_exposure_df`, `synthesize_composition.py`, and the bubble chart's `pct_bounded`) averages several O\*NET occupations into one SOC code. No employment exists below the SOC code, so the plain mean stays.
  - *Already weighted:* every sector, group and unit score aggregation (`_sector_weighted_means`, `_sector_scores`, `build_unit_scores`, `major_scores`, `score_units`, the CPS and DWS group scores, shift-share residuals).
  - *Not an occupation aggregate:* Fisher-z means across periods, the histogram's mean line in `plot_net_change_distribution`, seasonal factors, reliability noise terms, harmonization diagnostics.
- **Task 8 Step 2 — no per-site tests.** The three fixed sites are inline in `validate_bls.main` and its reporting function; they are covered by `TestWeightedMean` on the shared helper, not by a test at each site. Step 2 stays unticked.
- **Task 8 Step 3 — `make test && make lint` replaced.** `uv` cannot write its cache in this sandbox, so the full suite and ruff were run through `.venv/bin` instead and the result is recorded under Task 9. Step 3 was ticked on 2026-12-01, when `make test && make lint` ran as written after merging `main` (pandas 3.1.1, ruff 0.17.6): 864 passed, 6 skipped, 1 xfailed; lint clean.
- **Found during the audit, not changed:** the high-risk concentration bubble chart in `validate_bls.py` collapses O\*NET occupations with `dominant_demand=("dominant_demand", "first")` while averaging `pct_bounded` — the carried-label pattern `CLAUDE.md` warns about. It is outside this plan's scope and is left for a separate fix.
- **Task 9 — pipeline run (2026-11-17).** All six stages ran: `validate` once on its own, then `analyze synthesize plot validate composition forecast` together, and `composition` and `forecast` once more separately after the combined run appeared to have stopped (it had not; it finished with exit 0). Run through `.venv/bin/python main.py` because `uv` cannot write its cache in the sandbox. No stage was skipped or warned. Full suite: 864 passed, 6 skipped, 1 xfailed; `ruff check` clean.
- **Task 9 — charts refreshed in this branch.** The 53 committed images and `chart_manifest.json` were copied from the local run rather than left to the release PR, because `check_charts.py` compares committed fingerprints with the latest local run and 34 charts changed.
- **Task 10 — results prose not re-measured; Steps 2, 3 and 5 are open.** Done: the `docs/outputs.md` rows and weighting note (Step 1), the `docs/framework.md` § How correlations are weighted subsection (first half of Step 2), and the `CLAUDE.md` paragraph (Step 4). Not done: replacing the roughly 900 measured figures across `docs/framework.md`, `docs/model_vs_observed_exposure.md`, `README.md` and 27 chart docs. Weighting changes several readings, not only numbers (the no-equilibrium point becomes significant, the rebound-adjusted sector result becomes significant, occupation-level wage correlations become significant, the forecast's cycle term on OEWS loses significance), so the rewrite was held for a decision by the project owner. Each affected document carries a dated banner saying its figures predate weighting.
- **Task 10 Steps 2 and 3 — done in the follow-up branch `weighted-results-prose` (2026-12-01).** Every measured figure in `docs/framework.md`, `docs/model_vs_observed_exposure.md`, `README.md` and the chart docs was re-measured after a fresh full pipeline run on the post-#44 dependency set (pandas 3.1.1), and every "predates employment weighting" banner removed. How the figures were measured:
  - Figures with a home in an output CSV were read from it.
  - Per-period correlations that no output file holds (the sector and occupation signal-over-time lines, the per-period validation grids) were captured by wrapping `weighted_stats.weighted_pearson` during a `main.py validate composition forecast` run and logging each call's caller, inputs and weighted and unweighted r and p; each stale figure was matched to its replacement through the unweighted value.
  - One-off figures the docs carried without a pipeline home (the `model_vs_observed_exposure.md` occupation tables, sector leave-one-out ranges and recovery-sector exclusions, the CPS matched-month and 8-group sensitivities, the Steiger test) were recomputed weighted with the project's own functions, each after first reproducing its published unweighted value. Two recovery-sector exclusion figures (observed coverage −0.421, Eloundou −0.210) could not be reproduced unweighted on the current data (−0.327 and −0.009); the docs say so and do not carry them forward.
  - Readings changed, not just numbers, where weighting moved them: the no-equilibrium point is no longer the worst on the sweep; no single sector's removal loses significance; the dynamic model's AI-era sector r is the series high; the rebound-adjusted and observed-coverage sector results rest entirely on Office and Administrative Support; the occupation-level signal is significant but between-sector; detailed-occupation reliability is 0.206 (0.005 unweighted); the DWS detailed rate measure is significant in 18 of 21 surveys; CPS β_AI is no longer significant; occupation-level wage readings reverse.
  - Pre-existing errors corrected on the way, not caused by weighting: "one of three sectors with negative growth" (four), "the only large sector" to shrink (Production also did), the dynamic model "flipping negative" in the financial crisis (it did not), the gross models reading negative in 2019→20 (positive), the era-test period counts in § Limitations (21/24, not 15/18), and the CPS partial-year month count (10, after a data refresh).
  - Found, not changed: `validate_bls.py`'s observed-coverage-versus-rebound-adjusted correlation (r = 0.713, `observed_vs_rebound_adjusted_exposure.md`) uses `stats.pearsonr` over occupations. It compares two score vectors and tests no growth, like the G4 gate, but the exclusion list in `docs/framework.md` does not name it; it is left for a decision.
  - Also in that branch: `dynamic_model_winners_losers.png` went stale under pandas 3.1 with no value changing, because 25 occupations tie at the maximum score and an unstable sort chose 20 of them. `select_winners_losers` now breaks ties by title.
- **Task 10 Step 5 — reviews run on the follow-up branch (2026-12-01).** `inference-reviewer` reported 25 findings and all were applied: weighted p-values are read as nominal where the weights concentrate a result, per-period and per-survey tallies against one predicted vector are no longer offered as cumulative, untested differences between models are marked untested, nulls are read as undetected rather than absent, and the AI-era increment is stated as consistent with the data but not established. `claims-auditor` checked about 420 figures and flagged 15, all corrected: 3 weighted values, 10 earlier unweighted values (four of them in the third decimal), and 2 count words ("only one that lost significance" — four sweep rates were non-significant unweighted, already wrong on `main`; "only in 2024→2025" — 4 of 8 rows). The pre-weighting forecast β values are labelled as the figures published on 2026-10-02, because a refit on today's data reproduces them only approximately.
