# Share-Change Model Comparison ("horse race") — Design

**Date:** 2026-12-07
**Status:** draft, awaiting approval

## Intent

Find which model best explains the year-over-year change in each sector's or
occupation's share of US employment, and where the project's two redistribution
scores — the dynamic model (`net_employment_change`) and the demand composition
model (`composition_net_change`) — rank among them. Candidate models are not
restricted to AI: any published or naive model that predicts which parts of the
occupational structure grow or shrink is eligible.

This is the first of two stages the user agreed on. The second (approach B in
the conversation, *not* in scope here) layers the models: one multivariate
cross-sectional regression per period, with each model's time-varying loading
decomposed into baseline, unemployment-cycle and AI-era terms, to show models as
components of a fuller explanation. This stage is built so that stage 2 can
reuse its predictor table and scoring code unchanged. The user's ranking of
outcomes: a fuller layered explanation would be best; a defensible "best single
model" is useful on its own.

## Goals

1. A single predictor table: every candidate model's score on a common unit,
   for each scoring level below.
2. A ranking of all candidates on the same target, periods, weights and metric
   the project already uses for its own scores, so the existing figures for the
   dynamic and composition models are reproduced exactly as one row of it.
3. Paired comparisons of each candidate against the dynamic and composition
   models, with an honest treatment of period autocorrelation.
4. Era split (pre-2022 vs AI era, COVID excluded) for every candidate, so a model
   that only explains the 2000s, or only the 2020s, is visible as such.
5. A pairwise correlation matrix of the candidates' scores at each level — the
   collinearity map stage 2 needs, and the first evidence on whether Bounded
   share is routine task intensity by another name.

## Non-goals

- Layering / multivariate decomposition (stage 2).
- Between-industry vs within-industry decomposition (approach C; needs the
  OEWS industry × occupation matrix).
- Industry-level theories (Baumol / Ngai–Pissarides productivity, China trade
  shock, interest-rate sensitivity). They need an industry → occupation mapping
  and arrive with stage 2 or C.
- BLS Employment Projections vintages. The archive of past projections is not a
  single download and the evaluation pages are 10-year, not annual; deferred to a
  follow-up once the scoring harness exists.
- Changing either model. This stage measures; it does not tune rebound constants.

## Anti-goals (a failure even if it runs)

- **Leakage.** Any candidate built from employment outcomes (persistence, trend,
  cyclical beta) that uses data from inside or after the period it is scored on.
  Every time-varying predictor for period *t→t+1* uses only data ending at *t*.
- **Sign-fishing.** Rewarding a static index for a correlation in whichever
  direction it happens to land. Each static candidate carries a sign declared in
  code before scoring, from its literature (e.g. routine intensity → shrinks).
  The ranking uses the signed r; a model that is strongly wrong-signed ranks
  last, and that fact is reported, not silently flipped.
- **Ranking noise at n = 22.** The sector level is reported but the headline
  ranking comes from the occupation levels, where there is power to separate
  models; sector ranks are shown with their uncertainty, never as a league table.
- **A results claim that outruns the test** — see the inference rules applied by
  the `inference-reviewer` agent; all results prose goes through it and through
  `claims-auditor`.

## Constraints from the project

- Target and weighting follow `docs/framework.md` § How correlations are
  weighted: employment-weighted Pearson through `weighted_stats.py`, weight =
  start-of-period employment from the same table as the growth, unweighted kept
  in a `_unweighted` column. Weighted correlation against unit growth equals
  correlation against share change (share change = unit growth − aggregate growth,
  a per-period constant), so the existing growth columns are the target as-is.
- Periods, COVID exclusion and AI-era definition come from
  `composition_era_validation.py` (`discover_period_columns`, `is_ai_era`,
  `summarise_eras`), not re-implemented.
- Sector growth comes from `bls_sector_trends.csv` via `sector_growth_series`.
- Coding standards: no generic abbreviations, module docstrings, outputs
  registered in `docs/outputs.md` in the same commit, charts via
  `chart_manifest.save_figure`.
- External data downloaded by `download_data.py` into `data/raw/`; the release
  workflow must be able to fetch it (or it goes in `seeds/` if the host blocks CI).

## Scoring levels

| Level | Units | Periods | Growth source | Native code |
|---|---|---|---|---|
| OEWS sectors | 22 major groups | 1999→2025 annual | `bls_sector_trends.csv` | SOC major |
| OEWS occupations | ~740 harmonized | OEWS annual | `bls_harmonized_trends.csv` | SOC 2018 (harmonized) |
| CPS detailed | ~327 occ1990dd | 1983→2026 annual | `cps_detailed_trends.csv` | occ1990dd |
| CPS groups | 10 groups | 1983→2026 | existing CPS rollup | CPS group |

The two occupation levels carry the headline, **reported side by side and never
pooled** (builder-check call: their periods, units and native candidates differ,
so a pooled number would hide which instrument drives it). Where they disagree,
the disagreement is the finding. CPS detailed is the longest
history and the native unit of the routine-task literature; OEWS occupations are
the native unit of the AI indices.

## Candidates (round 1)

Static indices (fixed vector, declared sign):

| Candidate | Source | Native unit | Declared sign |
|---|---|---|---|
| Dynamic model | existing | SOC / occ1990dd | + |
| Composition model | existing | SOC / occ1990dd | + |
| Rebound-adjusted exposure (`occupation_exposure`) | existing | SOC | − |
| Observed AI coverage (`observed_exposure`) | existing | SOC | − |
| Routine task intensity (RTI = ln routine − ln manual − ln abstract) | Dorn [B1] `occ1990dd_task_alm.zip` | occ1990dd | − |
| Abstract task content | Dorn [B1] | occ1990dd | + |
| Offshorability | Dorn [B2] `occ1990dd_task_offshore.zip` | occ1990dd | − |
| Probability of computerisation | Frey & Osborne (2017) appendix | SOC 2010 | − |
| AI occupational exposure (AIOE) | Felten, Raj & Seamans (2021) | SOC 2010 | − |
| GPT exposure | Eloundou et al. (already in `data/raw/`) | O*NET-SOC | − |
| Software / robot exposure | Webb (2020) | occ1990dd | − |
| Wage level (log 2022 OEWS annual median, fixed) | OEWS, our own | SOC | + (a quadratic polarization test is stage 2) |

Naive benchmarks (time-varying, leakage-safe):

| Candidate | Definition at period *t→t+1* |
|---|---|
| Persistence | unit growth over *t−1→t* |
| Trailing trend | mean annual unit growth over *t−5→t* |
| Constant share | zero share change for every unit — r is undefined; scored on the error metric only (see Metrics) |
| Cyclical beta | slope of unit growth on change in unemployment, fitted on years ≤ *t*, times the realised change in unemployment for *t→t+1* — reported in a separate "uses contemporaneous macro data" block, since it knows the year's cycle |

Mapping to each level: occ1990dd indices reach OEWS occupations and sectors
through the existing `occ1990dd_soc_bridge.py` crosswalk; SOC indices reach
occ1990dd through the same bridge in reverse. Aggregation to sectors and groups
is employment-weighted using the start-of-anchor employment the project already
uses for its own scores. Coverage (share of employment with a score) is reported
per candidate per level; a candidate below 80% employment coverage at a level is
reported but flagged and excluded from that level's ranking.

## Metrics

**Ranking (user's decision):** candidates are ordered by mean out-of-sample R²
(over non-COVID periods with a fitted slope), per level and per era. Mean
signed Fisher-z r is shown beside it in every table and chart, so disagreements
between the two are visible — expected especially for the composition model,
whose fit strength is cyclical and so is penalised by a slope learned from
earlier years. The dot-plot interval is a moving-block bootstrap (block length
3) of each candidate's own mean OOS R²; the paired bootstrap below is a
separate output.

**Target (builder-check call):** within each period, unit growth minus the
period's employment-weighted mean growth across the units scored. This is the
share change exactly for the units in the table (harmonized and survivor units do
not sum to total employment, so subtracting aggregate growth would only
approximate it). It leaves every weighted r unchanged and makes constant share
score R² = 0 exactly.

**Wage level (builder-check call):** a fixed 2022 OEWS vector, like every other
static index, because CPS detailed has no wage data before 1999 and building an
IPUMS wage aggregate is a separate pipeline task.

**Out-of-sample slope (builder-check call):** one weighted least-squares slope
pooled over all observations of the earlier periods, not an average of
per-period slopes, so that stage 2's multivariate version is the same estimator
with more columns.

Per candidate, per level, per period: weighted r (and unweighted), and the
weighted out-of-sample R² of a one-variable fit whose slope is estimated only on
earlier periods (expanding window, minimum 5 periods) — so the constant-share
benchmark can be scored (its R² is 0 by definition) and every candidate is
judged on the same "does it beat assuming nothing" scale.

Per candidate, per level, per era: mean Fisher-z r back-transformed, n significant
periods, mean OOS R² — the existing `summarise_eras` shape plus the R² column.

Paired comparison: for each candidate vs the dynamic model and vs the
composition model, the per-period difference in Fisher z, tested with a
moving-block bootstrap over periods (block length 3) to respect
autocorrelation. Reported as mean difference and a 90% interval; no p-value
headline.

Collinearity: weighted correlation matrix of all static candidate scores at each
level.

## Outputs

- `data/output/model_comparison_predictors_<level>.csv` — the predictor table.
- `data/output/model_comparison_period_scores.csv` — level × candidate × period.
- `data/output/model_comparison_ranking.csv` — level × candidate × era summary.
- `data/output/model_comparison_paired.csv` — paired bootstrap results.
- `data/output/model_comparison_collinearity_<level>.csv`.
- One chart per occupation level: candidates' period r over time (small
  multiples) and a ranking dot-plot with intervals.
- `docs/outputs.md` rows; a new `docs/framework.md` section with measured results
  via the `record-measured-result` skill.

## Placement

New pipeline stage `compare` in `main.py`, after `forecast` (it reads the
outputs of `validate` and `composition`). New modules: `competing_models.py`
(loading and crosswalking the external indices), `model_comparison_core.py`
(level-agnostic scoring), `model_comparison_levels.py` (the four level panels and
the reproduction gate) and `model_comparison.py` (the stage). Downloads added to
`download_data.py`.

## Approaches considered

- **A — ranking per period plus nested regressions.** Cheap, fits the existing
  harness, but layering only on average.
- **B — per-period multivariate regression with time-varying loadings,
  decomposed by cycle and era, scored out of sample.** Chosen as the eventual
  target; it answers "components of a fuller explanation".
- **C — between/within-industry decomposition.** Layers by mechanism; needs a
  new industry × occupation data pipeline. Later phase.

The user chose B, but asked to do the "best single explanation" analysis first.
This design is that first step — A's ranking without the nested regressions,
which stage 2 supersedes — built as B's foundation.

## Left to the builder

- Exact Frey–Osborne, Felten and Webb download URLs and parsing; if a host
  refuses CI fetches, vendor the file into `seeds/` with its citation.
- Whether Webb's measures are published at occ1990dd or need the bridge.
- Chart layout, within the `dataviz` skill's conventions.
