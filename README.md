# AI Labor Exposure

> A data pipeline designed to move beyond static estimates of "AI observed exposure"—the assumption that if a model can do a task, human labor will proportionally decrease. Instead, this project categorizes O*NET tasks according to their fundamental economic demand rules: **Bounded, Unbounded, and Adversarial**.
>
> By applying dynamic demand classifications against Anthropic's Economic Index and occupational data using LLM-assisted pipelines, this repository seeks to measure not just *where* AI acts as a replacement, but where it acts as a productivity engine (The Infinite Frontier) or fuels zero-sum escalation (The Arms Race).

## Influences & Background

* **[AI Jobs: The Hidden Rules of Demand](https://substack.norabble.com/p/ai-jobs-the-hidden-rules-of-demand)** (`norabble`) - *The core theoretical framework for Bounded, Unbounded, and Adversarial demand dynamics.*
* **[Anthropic's Labor Market Impacts](https://www.anthropic.com/research/labor-market-impacts)** - *The foundational "Observed Exposure" dataset mapping AI capabilities to O\*NET task statements.*

## Demand Type Framework

| Type | Mechanism | Example Roles |
|------|-----------|---------------|
| **Bounded** | Finishing faster reduces workers needed; no new demand is created | Payroll, Data Entry |
| **Unbounded** | Efficiency unlocks a backlog of unmet demand; output expands | Programming, Science, Healthcare |
| **Adversarial** | Zero-sum competition; time saved is reinvested to stay ahead | Law, Sales, Marketing, Cybersecurity |

## Key Findings

The pipeline produces two model outputs and tests both against BLS employment and
wage data (2022–2025). Every correlation over sectors or occupations is weighted
by start-of-period employment, so it describes the typical worker's sector or
occupation (see [docs/framework.md](docs/framework.md) § How correlations are
weighted); figures below were measured 2026-12-01. What the demand-type lens buys
you:

**Sectors with the most Unbounded "absorption capacity" are measurably gaining
employment.** The dynamic equilibrium model's signed `net_employment_change`
score correlates with actual BLS sector employment growth at **r = +0.715
(p = 0.0002)** economy-wide, and **r = +0.604, +0.681 and +0.691 (each
p ≤ 0.003)** in 2022→23, 2023→24 and 2024→25 (n = 22 sectors). The result leans
on one sector: dropping Office and Administrative Support leaves r = +0.435, at
the nominal p = 0.05 boundary (0.0485, unadjusted for weighting), so quote the
leave-one-out range (+0.435 to +0.746) beside the headline. The yearly figures
share one predicted vector, so they are not three independent results. Raw "AI
can do this task" coverage is not significant at sector level (Eloundou
r = −0.212); the difference from the dynamic model is not tested. **Caveat:** extending the historical baseline back to 1999 reveals
that the dynamic model's sector signal was already present pre-2022
(significant in 6 of 21 periods at +0.437 to +0.581, mostly in the 2010s
recovery) — sectors with Unbounded and Adversarial demand have long grown faster,
under earlier waves of automation as well. The AI-era values are the three
highest in the series, modestly above the pre-AI peak (+0.581, 2017→18), and the
cycle-controlled test in [Demand composition](#demand-composition-experimental)
below finds a nominally significant AI-era term — but on three periods, so the
acceleration this is consistent with is not established. The demand-type classification is a general
theory of labor-saving disruption, so a pre-AI analog is expected. Sector growth is
measured from BLS major-group totals, so these correlations do not depend on
which detailed SOC codes survived the 2010 and 2018 code revisions.
Occupation-level history is likewise measured on harmonized crosswalk units
(`bls_harmonized_trends.csv`).

![Dynamic model sector-level employment validation](docs/charts/images/dynamic_sector_level_employment_validation.png)

**Demand type may sharpen the displacement signal on employment.** Among
occupations with measured AI penetration (n = 397), the rebound-adjusted exposure
score's correlation with employment decline exceeds raw coverage's in every
period (composite r = −0.352 vs. −0.249, both p < 0.001), though the rows share
predictors and no dependent-correlation test has been run, and most of it is
between-sector. The signal is already present in 2022→23 (−0.274); three periods
cannot show a trend. The hardest-hit
high-exposure occupations include Computer Programmers (−16%), Technical Writers
(−18%), and Statistical Assistants (−20%).

![Highest-exposure occupations](docs/charts/images/highest_exposure_occupations.png)

**Occupation-level effects are the sector effect at finer grain; the economy-wide
redistribution is where the structure shows up.** Weighted by employment,
occupation-level correlations are significant (dynamic composite +0.344,
rebound-adjusted −0.268, both p < 0.001), but against growth relative to each
occupation's own sector they fall to +0.062 and −0.061 (p ≈ 0.09): almost all of
the signal is between-sector, and no within-sector signal is detectable. Aggregating to sectors, where the
redistribution constraint binds, is where the model earns its keep.

**Wages show no AI signal from the demand-type models.** Neither model predicts
wage growth at its hypothesised sign at either level. Observed AI coverage has a
weak sector-level wage correlation (composite r = −0.476, p = 0.025).
Excluding six hand-picked post-COVID recovery sectors (physical and care sectors
that caught up after pandemic labor shortages) weakens it to r = −0.261 (p = 0.33
at n = 16, where r ≈ 0.50 is needed), so the recovery is a plausible explanation
for much of it, though not a measured one.

### Going deeper

- **[docs/framework.md](docs/framework.md)** — the full conceptual framework:
  exposure-type taxonomy, demand-type definitions, and the dynamic equilibrium
  model derivation.
- **[docs/model_vs_observed_exposure.md](docs/model_vs_observed_exposure.md)** —
  head-to-head: does demand-type classification beat raw AI coverage at
  predicting BLS outcomes? Results keyed by outcome × aggregation level.
- **[docs/charts/](docs/charts/)** — per-figure writeups for all 30+ validation
  charts, each with correlations, caveats, and interpretation.

## Prerequisites

- Python 3.12+ with [uv](https://docs.astral.sh/uv/)
- Node.js (for BLS data download — BLS blocks plain HTTP requests, requiring a headless browser)
- A GCP project with Vertex AI enabled (for the classification stage only)

## Setup

```bash
# Install Python and Node dependencies, set up pre-commit hooks
make setup
```

Create a `.env` file in the project root:

```
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=us-central1
BLS_CONTACT_EMAIL=you@example.com
BLS_API_KEY=your-bls-api-key
```

`BLS_CONTACT_EMAIL` is required only by `download_dws.py`. BLS enforces its bot
policy at the edge and answers 403 to any request whose User-Agent does not carry
a parenthesised contact email. Note that it also refuses any User-Agent
containing the string `github.com`, so a GitHub noreply address
(`12345+you@users.noreply.github.com`) will not work — use a deliverable address
or a provider alias such as `you+bls@gmail.com`. Your own address is what their
policy asks for, and it is deliberately not committed to the repository.

`BLS_API_KEY` is optional and used by `historical_displacement.py` and
`download_cps_history.py` for the BLS time-series API. Requests succeed without one, but a free key registered at
https://data.bls.gov/registrationEngine/ raises the limits from 25 requests/day,
25 series and 10 years per request to 500/day, 50 series and 20 years — enough to
pull 2005–2025 in a single call. It is a different system from the news-release
pages above, so it does not replace `BLS_CONTACT_EMAIL`.

## Running the Pipeline

The pipeline has two phases. Phase 1 (classification) is expensive and slow; it only needs to run once.

### Phase 1 — Classify O\*NET Tasks (one-time, ~19k LLM calls)

```bash
make download-data   # Download O*NET, Anthropic, and BLS source data
make classify        # Classify all tasks via Vertex AI (resumable if interrupted)
```

Output: `data/output/classified_all_tasks.csv`

### Phase 2 — Synthesize and Validate

```bash
make run-pipeline
# or selectively:
uv run main.py synthesize plot
uv run main.py validate
uv run main.py composition   # experimental: the demand composition model
```

Stages:

| Stage | Input | Output |
|-------|-------|--------|
| `analyze` | `data/raw/bls/*.zip` | `data/output/bls_trends.csv` |
| `synthesize` | classified tasks + penetration data | `data/output/occupation_exposure_report.csv` |
| `plot` | occupation exposure report | `data/output/visualizations/*.png` |
| `validate` | exposure report + BLS trends | correlation statistics + validation plots |

## Models

### Rebound-adjusted exposure (static)

The occupation-level exposure score is a task-importance-weighted average of per-task exposures:

```
task_exposure = penetration × (1 − rebound_fraction) × task_importance

Bounded:     rebound = 0.1  →  90% of penetration is structural exposure
Unbounded:   rebound = 0.7  →  30% structural; demand expansion absorbs the rest
Adversarial: rebound = 0.9  →  10% structural; arms-race escalation absorbs the rest
```

Scores are non-negative; higher values indicate greater structural exposure pressure. The rebound fractions in `synthesize_impacts.py` are intentionally exposed as tunable research parameters.

### Dynamic labor equilibrium (macro)

A second model holds total employment constant and redistributes Bounded + Adversarial displacement economy-wide into occupations whose demand can expand to receive it — Unbounded and Adversarial capacity (Adversarial is a carve-out from Unbounded, so it absorbs on the same footing):

```
gross_displacement    = bounded_exposure_contribution + adversarial_exposure_contribution
absorption_capacity   = pct_unbounded + pct_adversarial
absorption            = (absorption_capacity / economy_avg_absorption_capacity) × total_displaced
net_employment_change = absorption − gross_displacement
```

The signed `net_employment_change` sums to zero by construction. Validated against BLS at the sector level (employment-weighted, n = 22): r = +0.715 (p = 0.0002) for composite employment growth, r = +0.681 (p = 0.0005) in 2023→24 and +0.691 (p = 0.0004) in 2024→25; leave-one-sector-out range +0.435 to +0.746.

### Demand composition (experimental)

A third model asks whether the taxonomy is a *general* theory of how productivity shocks route into labor demand, rather than an AI-specific one. It is the dynamic model with every trace of technology-exposure data removed: displacement comes from demand-type composition alone, scaled by a single economy-wide displacement rate `D` drawn primarily from the BLS Displaced Worker Supplement.

```
gross_displacement    = D × [0.9 × pct_bounded + 0.1 × pct_adversarial]
absorption_capacity   = pct_unbounded + pct_adversarial
net_employment_change = K × absorption_capacity − gross_displacement
```

Because `K = D·κ` with `κ` a pure composition constant, the whole score vector scales with `D` and **`D` cancels out of every cross-sectional correlation**. That is what keeps the test non-circular: a single economy-wide scalar cannot manufacture a pattern across 22 sectors or 770 occupations, so `D` sets the amplitude and the taxonomy sets the shape.

Regressing each model's per-period sector-level fit strength on the change in unemployment plus an AI-era indicator (n = 24 periods, COVID excluded) gives:

| Term | Composition only | Dynamic, AI penetration |
|---|---|---|
| general baseline (intercept) | **+0.254, p < 0.0001** | **+0.281, p < 0.0001** |
| change in unemployment | **+0.136, p = 0.0018** | −0.047, p = 0.252 |
| AI era | +0.204, p = 0.089 | **+0.522, p = 0.0003** |

The taxonomy has a positive sector-level baseline before AI, from a predictor carrying no technology data at all (nominal p, over autocorrelated periods), and its strength is strongly cyclical. The AI model's AI-era term is significant and composition alone's is not, but the difference is untested and both rest on three periods, so an AI-specific increment is consistent with the data, not established. See [docs/framework.md](docs/framework.md) § Demand Composition Model.

### Detailed occupations from IPUMS CPS (optional, local only)

The demand composition model above also runs at two finer grains than the 22
BLS sectors: ~330 `occ1990dd` occupations and a 22-SOC-major rollup, both
1983–2026, plus a Dorn-group (~25 groups) Displaced Worker Supplement
validation — all built from IPUMS CPS microdata rather than published BLS
series. CI never builds these; it reads the committed seeds under `seeds/`. To
rebuild them locally:

1. Register for an account at https://cps.ipums.org, then register that
   account for IPUMS CPS specifically at
   https://uma.pop.umn.edu/cps/registration/new — an API key alone is not
   enough; extract requests from a key whose account is not registered for CPS
   fail with "not registered to IPUMS cps." Create the key at
   https://account.ipums.org/api_keys.
2. Add `IPUMS_API_KEY=...` to `.env`.
3. `uv run download_ipums_cps.py basic 1983 2026` and
   `uv run download_ipums_cps.py dws` (hours; resumable).
4. `uv run cps_detailed_panel.py build 1983 2026` and
   `uv run dws_detailed_panel.py build`. Read the gate records in
   `data/output/*_gates_rebuilt.csv`.
5. `uv run cps_detailed_panel.py promote` and
   `uv run dws_detailed_panel.py promote`. Both refuse unless every gate
   passed.

There is no `ipumspy` dependency to install here: `download_ipums_cps.py`
talks to the IPUMS extract API directly with `requests` and receives gzipped
CSV, because `ipumspy` pins `pandas<3`, which this project does not.

IPUMS terms prohibit redistributing microdata; only aggregate tables are
committed. Please cite IPUMS CPS and Autor & Dorn (2013) when using these
outputs.

## Outputs

| File | Description |
|------|-------------|
| `occupation_exposure_report.csv` | Per-occupation rebound-adjusted exposure score, demand type breakdown, penetration metrics, and exposure tier |
| `occupation_dynamic_model_report.csv` | Dynamic equilibrium model — signed `net_employment_change` per occupation; employment-weighted sum = 0 |
| `occupation_composition_model_report.csv` | Demand composition model — the same equilibrium with all AI data stripped from the predictor (experimental) |
| `composition_cycle_decomposition.csv` | Each model's fit strength split into a general baseline, a cyclical component, and an AI-era increment |
| `bls_trends.csv` | BLS employment and wage growth by occupation (2022–2025) |
| `exposure_volume_by_occupation.csv` | Employment-weighted AI exposure by occupation |
| `exposure_volume_by_group.csv` | Same metric rolled up to SOC major group |
| `employment_by_demand_type.csv` | Workers in each demand type bucket with mean exposure scores |

Visualizations (30+ charts) are saved to `data/output/visualizations/`. See [docs/outputs.md](docs/outputs.md#visualizations--dataoutputvisualizations) for the full list with descriptions.

## Development

```bash
make test    # Run unit tests
make lint    # Ruff check + format
```
