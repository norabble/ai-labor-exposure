# Model Predictive Value vs. Observed AI Exposure

## What this document is

This compares **three** predictors of BLS employment and wage growth, asking
whether the demand-type machinery in this project adds value over simply knowing
how much AI coverage an occupation already has:

1. **Rebound-adjusted exposure score** (`occupation_exposure`) — the static
   model's demand-type-adjusted score, `penetration × (1 − rebound_fraction)`
   per task, rolled up to occupation level. **Gross, non-negative.**
2. **Observed AI task coverage** — Anthropic's empirical measure of what fraction
   of an occupation's O\*NET tasks appear in actual Claude conversation logs
   (`anthropic_job_exposure.csv`). **Gross, non-negative.**
3. **Dynamic net employment change** (`net_employment_change`) — the dynamic
   labor equilibrium model's signed redistribution score, summing to zero
   economy-wide (see `framework.md` § Dynamic Labor Equilibrium Model). **Signed.**

Every correlation here is weighted by start-of-period employment — 2022 for the
composite — per `framework.md` § How correlations are weighted, so it describes
the typical worker's occupation or sector rather than the typical occupation or
sector. All figures were measured 2026-12-01 from the validate stage; the
occupation-level tables below are computed on the same merge the validate stage
uses, with the validate stage's outlier trim (`_clean`) and `weighted_stats.weighted_pearson`. Where weighting changed a reading,
the unweighted figure is given beside it.

### Read the sign before the magnitude

The three predictors do **not** validate in the same direction, because they do
not mean the same thing:

| Predictor | Output | "Model is correct" means |
|-----------|--------|--------------------------|
| Rebound-adjusted exposure | gross pressure (≥ 0) | **negative** r with growth (more exposure → less growth) |
| Observed coverage | gross coverage (≥ 0) | **negative** r with growth |
| Dynamic net change | signed (gainer/loser) | **positive** r with growth (predicted gainers grow) |

A reader who lines up rebound's −0.27 next to dynamic's +0.34 and concludes they
"disagree" has misread both — both point the *same* way once the sign convention
is applied. The tables below are therefore split by predictor, never pooled into
a single magnitude column.

## Rebound parameters used

- `BOUNDED_REBOUND = 0.1`
- `UNBOUNDED_REBOUND = 0.7`
- `ADVERSARIAL_REBOUND = 0.9`

---

## Occupation level: all three predictors carry an employment signal, almost all of it between sectors

Weighted by employment, every predictor correlates with occupation-level
employment growth at the correct sign and p < 0.01 in every period. Unweighted,
all three were weak (|r| ≤ 0.17 on the composite). Most of that signal is the
sector signal seen at finer grain: against sector-adjusted growth — each
occupation's growth relative to its own sector — the rebound-adjusted composite
falls to −0.061 (p = 0.091) and the dynamic composite to +0.062 (p = 0.087),
n = 770 (see `dynamic_model_growth_validation.md`). The comparison here is about
*relative* strength and about *where* the signal lives, not about occupation-level
prediction within a sector.

### Employment — rebound-adjusted vs. observed coverage

Both are gross measures, so the correct sign is **negative**.

**All occupations (n = 753–754):**

| Period | Rebound-adjusted r | Observed coverage r |
|--------|-------------------:|--------------------:|
| 2022→2023 | **−0.199*** | −0.120*** |
| 2023→2024 | **−0.222*** | −0.179*** |
| 2024→2025 | **−0.200*** | −0.147*** |
| Composite | **−0.268*** | −0.192*** |

**Occupations with non-zero AI penetration only (n = 397):**

| Period | Rebound-adjusted r | Observed coverage r |
|--------|-------------------:|--------------------:|
| 2022→2023 | **−0.274*** | −0.151** |
| 2023→2024 | **−0.284*** | −0.226*** |
| 2024→2025 | **−0.296*** | −0.226*** |
| Composite | **−0.352*** | −0.249*** |

`*` p < 0.05, `**` p < 0.01, `***` p < 0.001

The rebound-adjusted r exceeds observed coverage's in every row, 8 of 8, by
0.058 to 0.123 among penetrated occupations. The rows share predictors and
overlap (the composite spans the periods, the penetrated subset sits inside all
occupations), no dependent-correlation test has been run, and most of the signal
is between-sector, so this suggests rather than establishes that the demand-type
discount helps: an Unbounded or Adversarial occupation with the same raw
coverage as a Bounded one receives a lower exposure score, and those occupations
do not appear to be shedding employment at the same rate. Unweighted, it appeared in 4 of the 8 rows, the 2024→2025 and composite rows (penetrated 2024→2025: −0.219 against −0.175).

### Employment — dynamic net change

The dynamic score is **signed**, so the correct sign is **positive** (predicted
gainers should grow). Computed on the 770-occupation merge between
`occupation_dynamic_model_report.csv` and `bls_trends.csv`:

| Period | Dynamic r (all, n = 770) | Dynamic r (displaced subset, n = 306) |
|--------|-------------------------:|--------------------------------------:|
| 2022→2023 | +0.250*** | +0.330*** |
| 2023→2024 | +0.287*** | +0.339*** |
| 2024→2025 | +0.276*** | +0.339*** |
| Composite | **+0.344*** | **+0.399*** |

(The displaced subset restricts to occupations with `gross_displacement > 0`,
i.e. those with Bounded/Adversarial exposure that the model actually redistributes.)

The dynamic model is the strongest of the three at the occupation level. But its
sector-adjusted composite is +0.062 (p = 0.087): the model sorts occupations by
sector well and within a sector hardly at all, which is what proportional,
headcount-based absorption predicts (`framework.md` § Scope and limitations).

## The signal is present from 2022→2023; three periods cannot show a trend

Among penetrated occupations, the rebound-adjusted employment correlation is flat
across the AI era:

| Period | Rebound-adjusted r | p-value | unweighted r (p) |
|--------|-------------------:|--------:|-----------------:|
| 2022→2023 | −0.274 | < 0.001 | −0.052 (0.30) |
| 2023→2024 | −0.284 | < 0.001 | −0.082 (0.10) |
| 2024→2025 | −0.296 | < 0.001 | −0.219 (< 0.001) |

Unweighted, the series rose from near zero to −0.219, which an earlier version of
this document read as displacement beginning to appear in 2024–2025. Weighted,
the signal is already at full strength in 2022→2023, so the unweighted rise came
from the smaller occupations that weighting discounts. The data no longer
suggest a strengthening trend over these three periods. The
highest-impact-quartile occupations with the worst 2024→2025 employment drops
include Computer Programmers (−16%), Desktop Publishers (−16%), Statistical
Assistants (−20%), Bioinformatics Technicians (−20%), and Technical Writers (−18%).

---

## Sector level: the dynamic model is strongest, and both demand-type models are significant

Aggregating to the 22 SOC major groups (employment-weighted means, n = 22) is
where the dynamic model's redistribution signal is strongest — the **strongest
employment signal in the entire project**.

### Employment, sector level

| Predictor | Type | Composite r | 2023→24 r |
|-----------|------|------------:|----------:|
| **Dynamic net change** | signed | **+0.715*** | **+0.681*** |
| Rebound-adjusted | gross | **−0.552**\*\* | **−0.522**\* |
| Observed coverage | gross | −0.401† | −0.416† |
| Eloundou theoretical | gross | −0.212 | −0.215 |

`†` p < 0.10, `*` p < 0.05, `**` p < 0.01, `***` p < 0.001 (dynamic: composite
p = 0.0002, 2023→24 p = 0.0005; leave-one-sector-out range +0.435 to +0.746;
rebound-adjusted: composite p = 0.0077, 2023→24 p = 0.0127). Sector growth is the
BLS major-group total, not the mean of scored occupations. Unweighted, the
composite column read +0.509, −0.290, −0.223 and +0.018.

Reading the signs: the dynamic model's **+0.715** is correct for a signed measure
(predicted-gainer sectors grew). The rebound-adjusted **−0.552** and observed
coverage's **−0.401** are correct for gross measures (high-pressure sectors grew
less); Eloundou is weakly negative and not significant. Measured on major-group
totals, the two gross measures keep their expected sign at the sector level — an
earlier version of this table, built on the growth of surviving detailed
occupations, had them flipping to weakly positive, which turned out to be a
survivorship artefact of the SOC code revisions rather than a composition effect.

Cross-references: `dynamic_sector_level_employment_validation.md`,
`sector_level_employment_validation.md`,
`anthropic_observed_sector_level_employment_validation.md`,
`eloundou_sector_level_employment_validation.md`.

The dynamic model's sector signal is roughly **1.3× the magnitude** of the next
strongest predictor (rebound-adjusted). Both are significant in every AI-era
period: dynamic +0.604, +0.681, +0.691 (p ≤ 0.003) and rebound-adjusted −0.495,
−0.522, −0.505 (p ≤ 0.019); observed coverage is significant in none. Unweighted,
the dynamic model was 1.8× the rebound-adjusted one and the only predictor
significant in every period from 2023 onward. These per-period results share
one predicted vector and overlapping windows, so they are not independent
results, and the gaps between predictors are not tested. One sector carries much
of it: dropping Office and Administrative Support leaves the dynamic model at
r = +0.435, at the nominal p = 0.05 boundary (0.0485, unadjusted for weighting;
unweighted +0.344).
The rebound-adjusted result rests on that sector entirely — without it the
composite is −0.013 (p = 0.96, n = 21) and no AI-era period is significant — so
its sector-level significance says the model identifies clerical work, not that
it ranks the other 21 sectors.

### Confound: pre-existing sector composition

Extending the historical BLS baseline back to 1999 (see `model_signal_over_time.md`)
shows that the dynamic model's sector-level r was already positive **before AI**:
significant in 6 of 21 pre-2022 periods, at +0.437 to +0.581 — once in the
financial crisis (2007→08) and five times in the 2010s recovery (2010→11, 2011→12,
2014→15, 2015→16, 2017→18). Sectors with Unbounded and Adversarial demand —
Computer and Mathematical, Healthcare, Life Sciences, Legal, Management — have
grown faster than Bounded sectors for decades as part of a long-running secular
transition in the labour market. The dynamic model formalises this tendency and is
therefore partly tracking a structural property of the economy, not purely an
AI-era effect.

The AI-era values (+0.604, +0.681, +0.691) are the three highest in the 1999→2025
series, above the pre-AI peak of +0.581 in 2017→18 — though only modestly above
it, and no single-period comparison is tested. Unweighted, the AI-era values sat
inside the pre-AI range. This is not a defect either way: the demand-type
classification is a general theory of how labor-saving disruption shows up in
employment composition, and earlier waves — conventional software,
business-process automation — should produce the same signature. What is
specific to AI is the expectation that it will accelerate the pattern; weighted,
the AI-era readings are consistent with acceleration, and the cycle-controlled
test below finds a nominally significant AI-era term, but three periods cannot
establish it.

**The rebound-adjusted model has a pre-AI analog of the same size.** Its AI-era
signal (−0.495 to −0.522, significant in all three periods) is matched before AI:
it is negative in every period from 2010→11 to 2018→19, at −0.32 to −0.56, and
significant in five of them, peaking at −0.556 in 2017→18 (2018→19 crosses the
SOC 2018 level break, where Office and Administrative Support drops from 21.8M
to 19.5M). The
penetration-weighted displacement term identifies clerical work, and clerical
work was shrinking long before generative AI; the AI-era readings sit inside that
pre-AI range rather than above it. Unweighted, the pre-AI analog looked smaller
(−0.15 to −0.32 in 2016→19) and the AI era larger.

Definitive attribution of either signal to AI specifically would require
OEWS 2025→2026 annual data (not yet available) and, more fundamentally, a
longer post-2022 series against which an acceleration could be measured.

**This confound is now tested directly** — see `docs/framework.md` § Demand
Composition Model. Stripping every trace of AI data from the predictor, leaving
demand-type composition alone, leaves a general non-cyclical signal (intercept
+0.254, p < 0.0001) whose strength is strongly cycle-dependent (+0.136 per
percentage point of rising unemployment, p = 0.0018) and whose AI-era term, once
the cycle is controlled, is positive but not significant (+0.204, p = 0.089). The
AI-penetration model, run through the same decomposition, has a larger and
significant one (+0.522, nominal p = 0.0003); the difference between the two is
not tested. So the pre-existing elevation recorded above is real, and the data
are consistent with an AI-specific increment on top of it, but on three AI-era
periods — one overlapping post-COVID rehiring — that increment is not
established, and the confound stays open.

---

## Wages: weighting reverses the occupation-level reading

### Occupation level

Weighted, the earlier occupation-level wage reading does not survive. Observed
coverage, previously the strongest wage predictor, no longer correlates with wage
growth on the composite, and the rebound-adjusted score turns **positive** —
higher structural exposure, higher wage growth: a sign the model does not
predict (it states no wage direction), read as an open question.

| Metric | Rebound-adjusted r | Observed coverage r | unweighted (rebound / observed) |
|--------|-------------------:|--------------------:|------------------:|
| Wage 2023→2024 (all, n = 741) | +0.149*** | −0.009 | −0.153*** / −0.123*** |
| Wage composite (all, n = 746) | +0.078* | +0.002 | −0.096** / −0.126*** |
| Wage 2022→2023 (penetrated, n = 389) | +0.005 | +0.045 | +0.015 / −0.103* |
| Wage composite (penetrated, n = 393) | +0.177*** | +0.076 | −0.093 / −0.142** |

The **dynamic net change** score now correlates *negatively* with wage growth at
the occupation level (composite −0.197, p < 0.001, n = 760; unweighted −0.015),
almost entirely through one period: 2023→2024 reads −0.302 (p < 0.001), while
2022→2023 and 2024→2025 read −0.031 and −0.019. A single period carrying a sign
the model has no hypothesis for, which appears only once the largest occupations
dominate, is read as an open question rather than a finding; the dynamic model
is not built to predict wages.

### Sector level

The dynamic model shows no wage signal at the sector level (composite r = −0.255,
p = 0.25; no period significant — see `dynamic_sector_level_wage_validation.md`),
and neither does the rebound-adjusted model (composite r = −0.211, p = 0.35).
Measured against each major group's own median wage, **observed coverage does,
weakly**: composite r = −0.476 (p = 0.025), significant in 2023→24 (r = −0.499,
p = 0.018) but not in 2022→23 (r = −0.293, p = 0.19), and negative on every
leave-one-sector-out subsample (−0.406 to −0.739), though 3 of the 22 deletions
take it above p = 0.05 (Business and Financial, p = 0.068; Sales and Related,
p = 0.065; Food Preparation, p = 0.054). Excluding the six post-COVID recovery
sectors (Construction, Production, Personal Care, Food Preparation, Installation
and Repair, Healthcare Support), chosen by hand, weakens it to r = −0.261
(p = 0.33 at n = 16, where r ≈ 0.50 is needed), so the recovery in physical and
care sectors is a plausible explanation for much of it, though not a measured
one. Eloundou's
theoretical measure now shows a similar pattern (2023→24 r = −0.425, p = 0.048;
composite −0.416, p = 0.054). See `anthropic_observed_sector_level_wage_validation.md`.

The demand-type models do not reproduce even this: a sector's median wage growth
tracks, weakly, how much of its work AI covers, not the model's structural
pressure or redistribution score. Conceptually that is expected — wage growth is
shaped by productivity premiums and labor scarcity across all demand types, and
neither model is built to predict it.

---

## Summary: predictive value by outcome × level

The two-axis view is the point of this comparison. The right predictor depends on
both *what* you are predicting and at *what level of aggregation*.

| | Occupation level | Sector level |
|--------------|------------------------------------------|----------------------------------|
| **Employment** | All three significant; dynamic strongest (+0.34 composite), rebound-adjusted above observed in every row (untested); almost all of it between sectors (sector-adjusted p ≈ 0.09) | **Dynamic net change (+0.72)** — strongest signal in the project; one-sector dependent, at the nominal p = 0.05 boundary without it. Rebound-adjusted also significant (−0.55), but only through Office and Administrative Support |
| **Wages** | No predictor at its hypothesised sign: observed coverage null, rebound-adjusted positive | Observed AI task coverage, weakly (composite r = −0.48, p = 0.025; plausibly mostly the post-COVID recovery); demand-type models null |

Takeaways:

- **Demand type looks useful on employment, not wages.** Both the
  rebound-adjusted discount and the dynamic redistribution correlate more
  strongly with employment growth than raw coverage at both levels, though no
  gap is tested; neither helps with wages, and weighted, no occupation-level
  predictor does.
- **Aggregation level decides how to read the model.** At occupation level the
  employment signal is real but is the sector signal at finer grain; within a
  sector none of the three predictors sorts occupations detectably. For *where
  net labor flows across the economy*, the dynamic model at the sector level is
  by far the most informative output the project produces.
- **Sign before magnitude.** The rebound-adjusted and dynamic models look like
  they disagree (negative vs. positive r) only because one is gross pressure and
  the other is signed redistribution. Once read correctly, they tell a consistent
  story: AI-exposed Bounded work is under employment pressure, and the sectors
  with Unbounded or Adversarial absorption capacity are the ones gaining.
