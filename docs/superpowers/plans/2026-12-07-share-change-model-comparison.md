# Share-Change Model Comparison Implementation Plan

**Status:** complete — #52.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rank every candidate model of year-over-year employment-share change — the project's dynamic and composition models, published task/automation/AI indices, and naive benchmarks — by mean out-of-sample R², with mean signed correlation beside it, at four scoring levels.

**Architecture:** Each scoring level is reduced to one `LevelPanel`: per period, a table of unit growth, start employment and every candidate's score, built by reusing the existing aggregation code so the project's own four scores reproduce the existing era tables exactly (asserted every run). A level-agnostic scorer computes per-period weighted r and expanding-window out-of-sample R², then era summaries, moving-block bootstrap intervals, paired comparisons and a collinearity matrix. External indices are loaded and crosswalked to SOC 2018 and occ1990dd in their own module. A new `compare` pipeline stage runs last.

**Tech Stack:** Python 3, pandas, numpy, scipy, matplotlib via `chart_manifest.save_figure`, pytest. Stata `.dta` files read with `pandas.read_stata`.

**Spec:** `docs/superpowers/specs/2026-12-07-share-change-model-comparison-design.md`

## Global Constraints

- All correlations and fits go through `weighted_stats.py` (`weighted_pearson`, `weighted_linear_fit`, `weighted_mean`); weight = start-of-period employment from the same table the growth comes from (`start_employment_column`). Unweighted r kept as `fit_r_unweighted`.
- Periods, AI era and COVID exclusion come from `composition_era_validation` (`discover_period_columns`, `period_key`, `is_ai_era`, `COVID_PERIODS`, `summarise_eras`); never re-implemented. At `cps_detailed` the headline rules also apply: units = `eligible_for_period(..., RSE_CUTOFF)` ∩ `labeled_units(...)`, and `HEADLINE_EXCLUDED_SEAM_PERIODS` are excluded.
- **Excluded periods** (COVID everywhere; seams at `cps_detailed`) are neither scored nor used as training periods. They *may* supply a persistence/trend input value, which is data known at the period's start.
- **Target:** within each period, unit growth minus the employment-weighted mean growth of the units scored in that period for that candidate. The score is demeaned the same way. r is unchanged by this.
- **Out-of-sample slope:** one weighted least-squares slope through the origin, pooled over every demeaned (score, target) pair of the training periods. A training period for target period `s_e` is any non-excluded period whose end year ≤ `s`. Each training period's weights are rescaled to sum to 1, so every period counts equally (my call: matches the equal-weight averaging of period r's, and stops CPS employment growth over 40 years from favouring late periods). Minimum training periods: `MINIMUM_TRAINING_PERIODS = 5`; below that, `oos_r2` is NaN and not averaged.
- **OOS R²** for a period = `1 − Σw(ỹ − b·x̃)² / Σw ỹ²` over that period's pairs, with w the start employment.
- **Ranking:** candidates ordered by `mean_oos_r2` (era `all`, non-excluded periods), descending; `mean_signed_r` shown beside it. Signed r = declared sign × r. A candidate's declared sign is fixed in the registry before scoring and is never flipped after.
- **Coverage:** a candidate whose scored units hold < 80% (`MINIMUM_COVERAGE_SHARE = 0.80`) of the level's start employment, averaged over scored periods, is reported with `ranked = False` and gets no rank.
- **Bootstrap:** moving-block over the chronological vector of per-period values, block length 3, 2000 draws, `numpy.random.default_rng(20261207)`, 5th/95th percentiles (90% interval). Paired comparisons resample the same block indices for both series.
- The `cyclical_beta` candidate uses each period's realised unemployment change; it is kind `macro` and shown in its own block, never ranked against the others.
- Levels are reported side by side and never pooled.
- Coding standards: no generic abbreviations (`df`, `res`, `tmp`, `val`), domain names, module docstring on every new file (ruff `D100`). Every new output gets a `docs/outputs.md` row in the same commit; every chart goes through `save_figure` and gets a `docs/charts/<name>.md` and a committed image.

## Review Focus

1. **An external index that covers few units at a level** (e.g. Frey–Osborne has no score for SOC 2018 codes created after 2010). Expected: reported with its `coverage_share` and `ranked = False`, never ranked on a biased subset. Test in Task 3.
2. **Early periods with fewer than five training periods.** Expected: `oos_r2` NaN and left out of the mean, never treated as 0. Test in Task 1.
3. **An external index file missing** (download blocked, CI offline). Expected: a warning naming the file, the candidate omitted, the stage completes. Test in Task 5.
4. **Unemployment series unavailable** (`unemployment_change_by_period` returns None). Expected: `cyclical_beta` omitted with a warning, everything else runs. Test in Task 2.
5. **A candidate with no variance across a period's units, or fewer than the level's minimum units.** Expected: that period skipped for that candidate exactly as the existing harness skips it. Test in Task 1.

---

## File Structure

- Create `model_comparison_core.py` — `LevelPanel`, the candidate registry, per-period scoring, OOS R², naive benchmarks, summaries, bootstrap, paired, collinearity. Pure functions over `LevelPanel`; no file I/O.
- Create `model_comparison_levels.py` — builds the four `LevelPanel`s from `data/output` using the existing aggregation functions; the reproduction gate.
- Create `competing_models.py` — download and load each external index, crosswalk to SOC 2018 and occ1990dd.
- Create `model_comparison.py` — `run_stage()`: assembles panels, scores, writes CSVs, draws charts.
- Modify `composition_era_validation.py` — extract `cps_group_scores` from `cps_group_correlation` (no behaviour change).
- Modify `download_data.py`, `main.py`, `CLAUDE.md`, `docs/outputs.md`, `docs/framework.md`.
- Tests: `tests/test_model_comparison_core.py`, `tests/test_model_comparison_levels.py`, `tests/test_competing_models.py`.

---

### Task 1: LevelPanel and per-period scoring

**Files:**
- Create: `model_comparison_core.py`
- Test: `tests/test_model_comparison_core.py`

**Interfaces:**
- Produces:
  ```python
  @dataclass(frozen=True)
  class LevelPanel:
      level: str                                  # "oews_sector" | "oews_occupation" | "cps_group" | "cps_detailed"
      periods: list[str]                          # chronological period keys, e.g. "1999_2000"
      growth: pd.DataFrame                        # index unit, columns period keys: raw unit growth
      start_employment: pd.DataFrame              # index unit, columns period keys
      scores_by_period: dict[str, pd.DataFrame]   # period → index unit, columns candidate names
      eligible_units: dict[str, pd.Index]         # period → units allowed to be scored
      excluded_periods: frozenset[str]
      minimum_units: int

  @dataclass(frozen=True)
  class Candidate:
      name: str; label: str; family: str; declared_sign: int; kind: str  # kind ∈ {"static", "naive", "macro"}

  CANDIDATES: dict[str, Candidate]    # registry; filled in Tasks 2 and 5
  def period_pairs(panel: LevelPanel, period: str, candidate: str) -> pd.DataFrame | None
      # columns score, target, start_employment (score and target demeaned), index unit; None if too thin/no variance
  def score_periods(panel: LevelPanel, candidates: list[str]) -> pd.DataFrame
      # PERIOD_SCORE_COLUMNS: level, candidate, period, era, is_excluded, n_units, coverage_share,
      # fit_r, fit_r_unweighted, fit_p, signed_r, oos_r2, oos_slope, n_training_periods, is_covid
  ```

- [x] **Step 1: Write failing tests** in `tests/test_model_comparison_core.py` on a synthetic panel (8 units, 10 periods `2000_2001`…`2009_2010`, one excluded period `2005_2006`) built by a `synthetic_panel(...)` fixture:
  - `test_period_pairs_demeans_target_and_score`: weighted means of `score` and `target` are 0 to 1e-12.
  - `test_fit_r_equals_weighted_pearson_on_raw_growth`: `fit_r` equals `weighted_pearson(score, raw growth, start_employment).r`, so demeaning changes nothing.
  - `test_period_pairs_none_when_score_constant` and `test_period_pairs_none_below_minimum_units` (Review Focus 5).
  - `test_oos_r2_nan_before_five_training_periods` (Review Focus 2): the first five scored periods have `oos_r2` NaN; the sixth has `n_training_periods == 5`.
  - `test_excluded_period_neither_scored_nor_trained_on`: `2005_2006` row has `is_excluded` True and NaN `oos_r2`; `n_training_periods` for `2008_2009` is 7, not 8.
  - `test_oos_r2_is_one_for_a_perfect_stable_predictor`: when target = 2 × score every period, `oos_r2` == 1 to 1e-12 and `oos_slope` == 2.
  - `test_oos_r2_negative_when_slope_flips`: training periods with target = +score, test period with target = −score → `oos_r2 < 0`.
  - `test_training_weights_sum_to_one_per_period`: doubling all employment in one training period leaves `oos_slope` unchanged.
  - `test_signed_r_uses_declared_sign`: a candidate registered with `declared_sign = -1` has `signed_r == -fit_r`.

- [x] **Step 2: Run** `uv run pytest tests/test_model_comparison_core.py -v` — expect FAIL (module missing).

- [x] **Step 3: Implement** `LevelPanel`, `Candidate`, `CANDIDATES` (empty dict plus a `register(candidate)` helper), `period_pairs`, `score_periods` in `model_comparison_core.py`. `coverage_share` = start employment of units with a score ÷ start employment of all eligible units with growth. `era` from `is_ai_era(f"emp_growth_{period}")`. The OOS slope follows Global Constraints exactly.

- [x] **Step 4: Run** the tests — expect PASS. `uv run ruff check model_comparison_core.py tests/test_model_comparison_core.py`.

- [x] **Step 5: Commit** `git commit -m "Add LevelPanel and per-period out-of-sample scoring for model comparison"` (tick this task's boxes in this plan in the same commit).

### Task 2: Naive and macro benchmarks

**Files:**
- Modify: `model_comparison_core.py`
- Test: `tests/test_model_comparison_core.py`

**Interfaces:**
- Consumes: `LevelPanel`, `register`.
- Produces:
  ```python
  def add_naive_benchmarks(panel: LevelPanel) -> LevelPanel
      # adds columns "persistence", "trailing_trend", "constant_share" to every scores_by_period frame
  def add_cyclical_beta(panel: LevelPanel, unemployment_change: pd.Series | None) -> LevelPanel
      # adds "cyclical_beta"; returns panel unchanged (with warnings.warn) when unemployment_change is None
  ```
  Registered: `persistence` (+1, naive), `trailing_trend` (+1, naive), `constant_share` (+1, naive), `cyclical_beta` (+1, macro).

- [x] **Step 1: Write failing tests:**
  - `test_persistence_is_previous_period_growth`: for period `s_e`, `persistence` = growth of `(s−1)_s`; NaN for the first period.
  - `test_trailing_trend_needs_three_of_five`: mean of the five previous periods' growth; NaN with only two present.
  - `test_no_benchmark_reads_its_own_period`: mutating `growth[period]` leaves that period's `persistence`, `trailing_trend` and `cyclical_beta` unchanged (the leakage guard).
  - `test_constant_share_scores_zero_r2`: `constant_share` (all zeros) yields `oos_r2 == 0` wherever defined and `fit_r` NaN (`period_pairs` returns pairs, but the r is undefined, not skipped: the row exists with `oos_r2 = 0`).
  - `test_cyclical_beta_uses_only_earlier_periods`: a unit's beta for `s_e` is the OLS slope of its demeaned growth on unemployment change over non-excluded periods ending ≤ s, needing ≥ 5; score = beta × unemployment change of `s_e`.
  - `test_cyclical_beta_skipped_without_unemployment` (Review Focus 4): `pytest.warns(UserWarning)` and no `cyclical_beta` column.

- [x] **Step 2: Run** — expect FAIL.
- [x] **Step 3: Implement** both functions. In `period_pairs`, the all-zero `constant_share` is the one case exempt from the no-variance skip; `score_periods` writes `fit_r` NaN and `oos_r2` 0 for it.
- [x] **Step 4: Run** — expect PASS.
- [x] **Step 5: Commit** `"Add leakage-safe naive and cyclical benchmarks to model comparison"`.

### Task 3: Summaries — ranking, bootstrap, paired, collinearity

**Files:**
- Modify: `model_comparison_core.py`
- Test: `tests/test_model_comparison_core.py`

**Interfaces:**
- Consumes: `score_periods` output frame.
- Produces:
  ```python
  def block_bootstrap_means(values: np.ndarray, block_length: int = 3, draws: int = 2000, seed: int = 20261207) -> np.ndarray
  def rank_candidates(period_scores_df: pd.DataFrame) -> pd.DataFrame
      # RANKING_COLUMNS: level, candidate, label, family, kind, era ("all" | "pre_ai" | "ai"),
      # n_periods_r, mean_signed_r, n_periods_oos, mean_oos_r2, oos_r2_low, oos_r2_high, coverage_share, ranked, rank
  def paired_comparisons(period_scores_df: pd.DataFrame, references: tuple[str, ...] = ("net_employment_change", "composition_net_change")) -> pd.DataFrame
      # PAIRED_COLUMNS: level, candidate, reference, metric ("fisher_z_signed_r" | "oos_r2"), n_periods, mean_difference, interval_low, interval_high
  def collinearity(panel: LevelPanel, candidates: list[str]) -> pd.DataFrame
      # long form: level, candidate_a, candidate_b, weighted_r, n_units — from the last non-excluded period's scores
  ```

- [x] **Step 1: Write failing tests:**
  - `test_mean_signed_r_is_fisher_z_average`: `mean_signed_r` = tanh(mean(arctanh(signed_r))).
  - `test_rank_orders_by_mean_oos_r2_within_level_and_era`.
  - `test_low_coverage_candidate_is_reported_but_unranked` (Review Focus 1): coverage 0.6 → row present, `ranked` False, `rank` NaN; the others rank 1..k without a gap.
  - `test_macro_kind_is_never_ranked`.
  - `test_bootstrap_is_deterministic_and_brackets_mean`: same seed → identical draws; the 5th–95th interval contains the sample mean for a fixed series.
  - `test_paired_uses_common_periods_only`: a candidate missing one period is compared with the reference on the remaining periods; `n_periods` reflects that.
  - `test_collinearity_is_symmetric_with_unit_diagonal_omitted`.
- [ ] **Step 2: Run** — expect FAIL.
- [x] **Step 3: Implement.** Excluded periods and NaN values are dropped before every mean and bootstrap. Intervals only for era `all` and `pre_ai`; for `ai` (≤ 4 periods) the interval columns are NaN.
- [x] **Step 4: Run** — expect PASS.
- [x] **Step 5: Commit** `"Add ranking, block bootstrap, paired comparisons and collinearity"`.

### Task 4: Level builders and the reproduction gate

**Files:**
- Create: `model_comparison_levels.py`
- Modify: `composition_era_validation.py` (extract `cps_group_scores`)
- Test: `tests/test_model_comparison_levels.py`, existing `tests/test_composition_era_validation.py`

**Interfaces:**
- Consumes: `LevelPanel`; existing `load_scored_occupations`, `_sector_weighted_means`, `load_harmonized_inputs`, `validate_bls.build_unit_scores`, `cps_detailed_validation.labeled_units`, `cps_detailed_measurement.eligible_for_period` / `relative_standard_errors` / `HEADLINE_EXCLUDED_SEAM_PERIODS` / `load_detailed_panel`, `occ1990dd_soc_bridge.score_units` / `build_bridge_weights` / `load_anchor_employment` / `load_soc_scores`.
- Produces:
  ```python
  # composition_era_validation.py
  def cps_group_scores(scored_df: pd.DataFrame, score_columns: list[str], employment_col: str) -> pd.DataFrame
      # index cps_group, one column per score; cps_group_correlation now calls it
  # model_comparison_levels.py
  OWN_SCORES = ["composition_net_change", "net_employment_change", "occupation_exposure", "observed_exposure"]
  def build_oews_sector_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None
  def build_oews_occupation_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None
  def build_cps_group_panel(soc_candidates_df: pd.DataFrame) -> LevelPanel | None
  def build_cps_detailed_panel(soc_candidates_df: pd.DataFrame, occ1990dd_candidates_df: pd.DataFrame) -> LevelPanel | None
  def reproduction_mismatches(panel: LevelPanel, existing_era_csv: str, run: str | None = None, tolerance: float = 1e-9) -> pd.DataFrame
  ```
  `soc_candidates_df` is keyed `OCC_CODE` (SOC 2018) with one column per external static candidate; `occ1990dd_candidates_df` is keyed `occ1990dd`. Each builder merges the project's own scores itself. Each returns None with a warning when its input files are absent.

- [x] **Step 1: Refactor** `cps_group_correlation` to call a new `cps_group_scores`. Run `uv run pytest tests/test_composition_era_validation.py -q` — expect PASS unchanged.
- [x] **Step 2: Write failing tests** with small fixtures:
  - `test_sector_panel_scores_vary_by_period_with_survivors`: matches `_sector_weighted_means` per period (sector scores are period-specific because they are computed over occupations with growth in that period).
  - `test_occupation_panel_uses_build_unit_scores`.
  - `test_cps_detailed_panel_applies_eligibility_labeling_and_seams`: units = eligible ∩ labeled; seam and COVID periods in `excluded_periods`.
  - `test_soc_candidate_reaches_occ1990dd_without_changing_labeled_share`: SOC-native candidates go through `score_units` with the own scores, and `labeled_share` is identical to a run without them.
  - `test_reproduction_mismatches_empty_when_means_match` and `..._reports_row_when_off`.
- [x] **Step 3: Implement** the builders. `reproduction_mismatches` runs `score_periods` for `OWN_SCORES`, converts to the `summarise_eras` frame shape (`score`, `fit_r`, `fit_p`, `era`, `is_covid`; at `cps_detailed` drop seam periods first, as `run_views` does), and compares `mean_r` with the existing CSV (filtered to `run == "headline"` for `composition_model_era_comparison_cps_detailed.csv`).
- [x] **Step 4: Run** the unit tests — expect PASS. Then the gate on real data:
  ```bash
  uv run python -c "import model_comparison_levels as levels, pandas as pd; e=pd.DataFrame(columns=['OCC_CODE']); o=pd.DataFrame(columns=['occ1990dd']);
  print(levels.reproduction_mismatches(levels.build_oews_sector_panel(e), 'data/output/composition_model_era_comparison.csv'))
  print(levels.reproduction_mismatches(levels.build_oews_occupation_panel(e), 'data/output/composition_model_era_comparison_occupation.csv'))
  print(levels.reproduction_mismatches(levels.build_cps_group_panel(e), 'data/output/composition_model_era_comparison_cps.csv'))
  print(levels.reproduction_mismatches(levels.build_cps_detailed_panel(e, o), 'data/output/composition_model_era_comparison_cps_detailed.csv', run='headline'))"
  ```
  Expected: four empty frames. A mismatch is a bug in the builder — fix the builder, never the tolerance.
- [x] **Step 5: Commit** `"Build model-comparison level panels that reproduce the existing era tables"`.

### Task 5: External static indices

**Files:**
- Create: `competing_models.py`
- Modify: `download_data.py`, `model_comparison_core.py` (registry entries)
- Test: `tests/test_competing_models.py` (fixtures in `tests/fixtures/competing_models/`)

**Interfaces:**
- Consumes: `occ1990dd_soc_bridge.build_bridge_weights`, `load_anchor_employment`; `harmonize_soc.load_soc_2010_to_2018`.
- Produces:
  ```python
  def load_dorn_tasks(path: str = "data/raw/occ1990dd_task_alm.zip") -> pd.DataFrame | None       # occ1990dd, routine_task_intensity, abstract_task_content
  def load_dorn_offshorability(path: str = "data/raw/occ1990dd_task_offshore.zip") -> pd.DataFrame | None  # occ1990dd, offshorability
  def load_webb_exposure(path: str) -> pd.DataFrame | None        # occ1990dd or SOC key, software_exposure, robot_exposure
  def load_frey_osborne(path: str) -> pd.DataFrame | None         # OCC_CODE (SOC 2018), computerisation_probability
  def load_felten_aioe(path: str) -> pd.DataFrame | None          # OCC_CODE (SOC 2018), ai_occupational_exposure
  def load_eloundou() -> pd.DataFrame | None                      # OCC_CODE, gpt_exposure (from occupation_exposure_report.csv eloundou_exposure_mid)
  def load_wage_level(trends_path: str = "data/output/bls_trends.csv") -> pd.DataFrame  # OCC_CODE, log_median_wage_2022
  def soc_2010_to_2018_scores(soc_2010_scores_df: pd.DataFrame, value_columns: list[str]) -> pd.DataFrame
  def occ1990dd_to_soc_scores(occ1990dd_scores_df: pd.DataFrame, bridge_weights_df: pd.DataFrame, value_columns: list[str]) -> pd.DataFrame
  def build_candidate_tables() -> tuple[pd.DataFrame, pd.DataFrame]   # (soc_candidates_df keyed OCC_CODE, occ1990dd_candidates_df keyed occ1990dd)
  ```
  Registered (name, declared sign, family): `routine_task_intensity` (−1, routine), `abstract_task_content` (+1, routine), `offshorability` (−1, offshoring), `computerisation_probability` (−1, automation), `software_exposure` (−1, automation), `robot_exposure` (−1, automation), `ai_occupational_exposure` (−1, ai), `gpt_exposure` (−1, ai), `log_median_wage_2022` (+1, skills); and the own scores `composition_net_change` (+1, taxonomy), `net_employment_change` (+1, taxonomy), `occupation_exposure` (−1, ai), `observed_exposure` (−1, ai).

- [ ] **Step 1: Locate sources and record them.** Dorn [B1] `https://ddorn.net/data/occ1990dd_task_alm.zip` and [B2] `https://ddorn.net/data/occ1990dd_task_offshore.zip`. Frey–Osborne (2017) appendix, Felten–Raj–Seamans (2021) AIOE appendix, and Webb (2020) occupation exposure: find each one's published file and confirm its occupation code system. Put the URL and citation in `competing_models.py`'s module docstring. A source whose host refuses the sandbox or CI goes into `seeds/competing_models/<file>` with its citation and a row in `docs/seeds.md` and CLAUDE.md's Seeds table. Read every vendored file before committing it.
- [x] **Step 2: Write failing tests:**
  - `test_rti_is_log_routine_minus_log_manual_minus_log_abstract`: Autor–Dorn (2013) definition. Task values ≤ 0 are bottom-coded to that task's smallest positive value before logging, and the count bottom-coded is returned in a `warnings.warn` message.
  - `test_soc_2010_split_code_takes_same_score_and_merged_codes_average`: SOC 2010 → 2018: a 2010 code split into two 2018 codes gives both the same score; two 2010 codes merged into one 2018 code give their equal-weight mean.
  - `test_occ1990dd_to_soc_is_bridge_weighted_mean_over_owners`: a SOC code listed under two occ1990dd owners with weights 0.25 and 0.75 gets the bridge-weight-weighted mean of the owners' scores.
  - `test_missing_source_warns_and_omits` (Review Focus 3): a loader pointed at a non-existent path returns None under `pytest.warns(UserWarning)`, and `build_candidate_tables` still returns both tables without that column.
  - `test_wage_level_is_log_of_2022_annual_median_censored_rows_dropped`: rows with `A_MEDIAN_censored_2022` True or withheld are NaN.
- [x] **Step 3: Run** — expect FAIL.
- [x] **Step 4: Implement** the loaders, crosswalks and `build_candidate_tables`. occ1990dd-native candidates go into `occ1990dd_candidates_df` directly and into `soc_candidates_df` via `occ1990dd_to_soc_scores`. SOC-native candidates go into `soc_candidates_df`; Task 4's `build_cps_detailed_panel` carries them to occ1990dd through `score_units`. Add a `download_competing_models()` function to `download_data.py`, called from its `__main__`, that warns and continues on failure (the CI pattern the BLS fetchers use).
- [x] **Step 5: Run** the tests — expect PASS. Run `uv run python download_data.py`, then `uv run python -c "import competing_models as cm; s,o=cm.build_candidate_tables(); print(s.notna().mean(), o.notna().mean())"` and record each candidate's non-null share.
- [x] **Step 6: Commit** `"Load and crosswalk published task, automation and AI exposure indices"`.

### Task 6: Pipeline stage, outputs and charts

**Files:**
- Create: `model_comparison.py`
- Modify: `main.py`, `CLAUDE.md` (stage list, Common Commands), `docs/outputs.md`
- Create: `docs/charts/model_comparison_ranking.md`, `docs/charts/model_comparison_period_r_oews_occupation.md`, `docs/charts/model_comparison_period_r_cps_detailed.md`
- Test: `tests/test_model_comparison_core.py` (one smoke test of `write_outputs` on the synthetic panel, into `tmp_path`)

**Interfaces:**
- Consumes: everything above; `composition_era_validation.unemployment_change_by_period`.
- Produces: `run_stage(output_dir: str = "data/output/visualizations") -> pd.DataFrame | None` (returns the ranking), and the files:
  - `data/output/model_comparison_predictors_<level>.csv` (last non-excluded period's scores, one row per unit)
  - `data/output/model_comparison_period_scores.csv`
  - `data/output/model_comparison_ranking.csv`
  - `data/output/model_comparison_paired.csv`
  - `data/output/model_comparison_collinearity_<level>.csv`
  - charts `model_comparison_ranking.png`, `model_comparison_period_r_oews_occupation.png`, `model_comparison_period_r_cps_detailed.png`

- [x] **Step 1: Write failing smoke test** `test_write_outputs_writes_every_file_with_declared_columns`.
- [ ] **Step 2: Implement `run_stage`.** Order: build candidate tables → build the four panels → for each panel, `reproduction_mismatches` and **raise `ValueError` if any is non-empty** → add naive and cyclical benchmarks → score → summarise → write → plot. Print the `all`-era ranking per level to the console. Read the `dataviz` skill before drawing. Ranking chart: one panel per level, candidates on y ordered by `mean_oos_r2`, a dot with its 90% interval, and `mean_signed_r` as a second marker on a twin axis. Unranked candidates are drawn hollow; the macro block sits below a divider. Period chart: small multiples of signed r over time per family, with AI-era shading matching `plot_signal_over_time`.
- [x] **Step 3: Wire** `"compare"` into `main.py` `STAGES` after `"forecast"`, with label `"Model Comparison (share-change horse race)"`, and update the docstring and epilog. Add the stage to CLAUDE.md's Architecture list as item 7.
- [x] **Step 4: Run** `uv run main.py compare` — expect the four reproduction gates silent, the CSVs written, and three charts saved. Then run `uv run pytest -q` and `uv run check_charts.py` — expect PASS once the docs below exist.
- [x] **Step 5: Docs.** Add a `docs/outputs.md` row for every file above, and a `docs/charts/*.md` description for each chart. These describe the outputs, not results. Commit the chart images and the refreshed `chart_manifest.json`.
- [x] **Step 6: Commit** `"Add compare stage: share-change model comparison outputs and charts"`.

### Task 7: Record results

**Files:**
- Modify: `docs/framework.md` (new section `## Share-Change Model Comparison`, after `## Composition Forecast`), `docs/charts/model_comparison_*.md` (measured readings)

- [x] **Step 1: Use the `record-measured-result` skill** to write the measured section. It must cover:
  - the per-level ranking table (`all` era: `mean_oos_r2` with interval, `mean_signed_r`, coverage);
  - the era split;
  - the paired results against both own models;
  - the RTI ↔ `composition_net_change` and RTI ↔ `net_employment_change` weighted correlations at both occupation levels;
  - any level where the ranking and the mean-r order disagree.

  Every figure is dated (measured 2026-12-…) and names its CSV.
- [ ] **Step 2: Dispatch `claims-auditor`** on the changed prose, then **`inference-reviewer`**. Fix what they report.
- [x] **Step 3: Add** `**Status:** complete` under this plan's title, naming the PR once it is open.
- [x] **Step 4: Commit** `"Record share-change model comparison results"`.

## Deviations log

- Task 3 Step 2 (run tests expecting FAIL) was not run separately: tests and implementation were written together, so the first run was already against the implementation (one test-artifact failure, fixed).
- Task 4: the four own scores are registered in `model_comparison_core.register_own_scores()` (controller ruling R1), not listed in the plan's Task 4 files.
- Task 4: the sector builder takes sector growth only from `bls_sector_trends.csv`; a period that table lacks is left unscored instead of falling back to the survivor-occupation mean `_sector_weighted_means` would use (a `LevelPanel` holds one growth series per period, not one per score). No current period is affected; the reproduction gate would catch one.
- Task 4: at `cps_detailed`, SOC candidates are joined outer onto the own SOC scores before `score_units`, so a code the model reports lack still carries its candidate value; at the OEWS levels they are joined left onto `load_scored_occupations` (report codes with BLS trends), so a candidate's coverage there is bounded by that set.
- Task 4: `build_cps_detailed_panel` does not re-run gate G4; it builds the headline panel whether or not the bridge passes, and leaves the G4 verdict to `cps_detailed_validation.run()`.
- Task 4: beyond the six tests listed, added tests for the sector minimum-occupation gate, a changed `n_periods`, the `run` filter with seam periods dropped, and the absent-input warning.
- Task 5 Step 1: **Webb (2020) could not be obtained.** The author's site (michaelwebb.co) offers the exposure scores only through a mailing-list sign-up form, and no public copy was found (searched 2026-12-07). Per the controller's ruling no values were hand-typed: `load_webb_exposure` reads `seeds/competing_models/webb_2020_occ1990dd.csv` if one is ever committed, and otherwise returns None with a warning, so `software_exposure` and `robot_exposure` are registered but absent from every panel.
- Task 5 Step 1: Frey–Osborne (2017) is published only as a PDF table. It was extracted once (content streams decompressed with the standard library, text rows parsed) and vendored as `seeds/competing_models/frey_osborne_2017_appendix.csv` (rank, probability, label, SOC 2010 code; titles dropped because PDF line-wrapping garbled some). The Oxford host was reachable, so this is vendored for the PDF format, not because the host refused. Checks: 702 rows, ranks 1–702 once each, unique codes, probability monotone in rank, 70 hand labels.
- Task 5 Step 1: Felten–Raj–Seamans AIOE comes from the authors' GitHub repository (`AIOE-Data/AIOE`, `AIOE_DataAppendix.xlsx`, sheet "Appendix A", SOC 2010, 774 rows) and is downloaded by `download_competing_models()`, not vendored.
- Task 5: SOC 2010 sources carry some OEWS aggregate, broad-group and minor-group codes (Frey–Osborne 17, AIOE 1). Before the 2010→2018 crosswalk, `resolve_soc_2010_scores` spreads them to member codes (aggregate-code seed, then minor group `xx-x000`, then broad group `xx-xxx0`), a code's own published score winning. Not in the brief's interface list; added with a test.
- Task 5: `abstract_task_content` is Autor–Dorn's raw `task_abstract` score, not its log.
- Task 5: the brief puts occ1990dd-native candidates in both tables, which `model_comparison_levels.detailed_unit_scores` rejected as a name clash. It now drops the SOC copy of a column that is native at occ1990dd, so the detailed level uses the native value (test added in `tests/test_model_comparison_levels.py`). The registry entries live in `model_comparison_core.register_external_indices()` as the brief's file list says.
- Task 5 Step 1 is unticked because Webb is missing. The Frey–Osborne extraction was verified in the implementer's scratch space. A permission-check outage blocked the implementer's writes under `seeds/`, so the controller read the extracted table and wrote `seeds/competing_models/frey_osborne_2017_appendix.csv` (the first four columns; titles dropped because of wrap glitches) into this task's commit. Step 5 ran with `.venv/bin/python` (not `uv run`, which cannot write its cache in the sandbox), with Frey–Osborne read from the scratch extraction.
- Task 6: the smoke test is in a new `tests/test_model_comparison.py`, not `tests/test_model_comparison_core.py` (controller ruling R2), and `write_outputs(...)` plus a `predictors_frame(panel, candidates)` helper are defined in `model_comparison.py` for it.
- Task 6 Step 2 is unticked because the ranking chart was changed: `mean_signed_r` is drawn in a second panel sharing the candidate axis, not on a twin axis, because the `dataviz` skill forbids dual-axis charts. Everything else in the step ran as written.
- Task 6: the detailed level is withheld, with a warning, when gate G4 failed: `cps_detailed_validation.LAST_RUN_G4_PASSED` if that stage ran in this process, otherwise `g4_passed` on `data/output/occ1990dd_bridge_check.csv`; no verdict counts as a failure (controller ruling R3). A level whose builder returns None is skipped with a warning, and a sector period missing from `bls_sector_trends.csv` is warned about.
- Task 6 Step 4 ran with `.venv/bin/python main.py compare` and `.venv/bin/python check_charts.py` (not `uv run`, which cannot write its cache in the sandbox). Only the three new charts and their manifest entries were copied into `docs/charts/images/`; other charts were not refreshed.
- Task 6: the `docs/outputs.md` rows and chart docs point to `docs/framework.md` § Share-Change Model Comparison, which Task 7 adds.
- Task 6 Step 2: the brief said only "raise `ValueError` if any is non-empty". `check_reproduction` still raises when an era table is present but not reproduced, but when a level's era table is absent (e.g. CI without the IPUMS crosstab, where `cps_detailed_validation` skips the detailed level) it drops that level with a warning, since reproduction cannot be checked. Beyond the brief's one smoke test, two tests were added in `tests/test_model_comparison.py`: `test_level_without_era_table_is_skipped_with_warning` and `test_g4_verdict_from_this_run_wins_over_the_file_on_disk`.
- Task 6 (controller ruling R4): `model_comparison_core.paired_comparisons` now leaves out candidates of kind `macro`, so `cyclical_beta` never appears head to head in `model_comparison_paired.csv`; test `test_paired_never_pits_a_macro_candidate_against_the_references` added in `tests/test_model_comparison_core.py`.
- Task 7 Step 2 is unticked: `claims-auditor` and `inference-reviewer` are run by the controller as this task's review (controller ruling R5), not by the implementer. Step 3 ran when #52 was opened.
- Task 7: `docs/charts/model_comparison_*.md` were left without measured readings. They already defer to `docs/framework.md` § Share-Change Model Comparison, so the figures live in one place.
- Final review: a competing-model download that returns HTTP 200 with a bad body no longer reaches the compare stage. `download_competing_models` checks each payload with `zipfile.is_zipfile` (the Dorn zips, and the AIOE `.xlsx`, which is a zip container; one check covers both rather than a separate PK-magic test) and warns and skips a non-zip body instead of saving it. The Dorn and AIOE loaders now run their parse through `competing_models._parse_or_omit`, which catches `zipfile.BadZipFile`, `StopIteration` (no `.dta` member), `KeyError` (a renamed column) and `ValueError` (an unreadable workbook), warns naming the file, and returns None, as `_source_missing` does for an absent file. The AIOE crosswalk step stays outside the catch so a code bug there still raises. Tests: five in `tests/test_competing_models.py`, three in a new `tests/test_download_data.py` (mocked `requests.get`, no network).
- Final review: `docs/framework.md` § Share-Change Model Comparison prose corrected. The magnitudes bullet now lists every ranked static candidate with a mean OOS R² interval wholly above zero (3 of 11 on OEWS occupations, adding abstract task content; 5 of 11 on CPS detailed, adding the dynamic model and offshorability). The coverage bullet now says `coverage_share` is unit-level (a unit with any scored member counts), gives member-level 2022 OEWS employment coverage of the SOC-keyed external indices (91.1% Frey–Osborne, 92.8% GPT exposure, 92.9% AIOE; denominator all 830 2022 OEWS codes, since at CPS detailed SOC candidates are outer-joined rather than restricted to report codes — restricting to report codes gives 90.6% for Frey–Osborne), and attributes the benchmarks' lower coverage to warm-up periods averaged in at zero. `docs/outputs.md`'s `coverage_share` definition updated to match.
