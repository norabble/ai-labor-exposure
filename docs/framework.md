# Conceptual Framework

This document defines the terminology and model assumptions for the AI labor
exposure analysis. It is the authoritative reference for how key terms are used
across the codebase, documentation, and outputs.

## Project Goal

This project produces two complementary model outputs:

1. **Structural exposure score** (`occupation_exposure`) — a cross-sectional
   snapshot of which occupations are most exposed to AI-driven demand change,
   stratified by demand type. It is *not* a displacement prediction.

2. **Dynamic net employment change** (`net_employment_change`) — a macro-level
   redistribution model that holds total employment constant and routes displaced
   labor into occupations with Unbounded or Adversarial capacity. Produces a signed score per
   occupation summing to zero economy-wide.

The distinction between exposure and prediction matters:

- A **structural exposure score** describes the economic character of an
  occupation's AI-exposed work right now. It does not assert that employment
  will fall by a specific amount or on a specific timeline.
- A **displacement prediction** would require a much stronger model: one that
  accounts for adoption rates, complementary skill adjustments, wage
  equilibration, policy responses, and macroeconomic context.

Both models are tested against BLS employment data as ongoing confidence
checks. A null result at the occupation level is expected and not damaging —
the effects of AI on labor markets may not yet be detectable in annual
occupation-level data. The dynamic model does show a significant sector-level
employment signal (employment-weighted r = +0.604, +0.681 and +0.691, each
p ≤ 0.003, in 2022→23, 2023→24 and 2024→25; n = 22 sectors, measured
2026-12-01), which constitutes evidence that the sector-level demand-type
composition is tracking something real. That signal rests heavily on one
sector — see [Leave-one-sector-out jackknife](#leave-one-sector-out-jackknife).

## Exposure Type Taxonomy

Three distinct types of AI exposure appear in this project. They differ in what
they are grounded in, their temporal orientation, and their known limitations.

### Theoretical Exposure

**Definition:** An estimate of whether a task *could theoretically* be
accomplished or accelerated by 50% or more using an LLM, based on human or LLM
judgment.

**Example:** Eloundou et al. (2024), *GPTs are GPTs*
([Science](https://www.science.org/doi/10.1126/science.adj0998)).

**Properties:**
- Grounded in capability judgment, not direct demonstration
- Not tied to a specific time period — could reflect past, present, or future
  capability; likely influenced by current capabilities even when estimating
  future potential
- An informed guess, not an observation

**Limitations:**
- Guesses are shaped by the imagination of the rater, which is anchored to
  current capabilities even when explicitly asked to consider future ones
- Different raters, prompts, or models produce different estimates

### Observed Exposure

**Definition:** An empirically measured fraction of an occupation's O\*NET tasks
that appear in actual AI usage logs (e.g., Claude conversation data).

**Example:** Anthropic's task penetration dataset (`anthropic_task_penetration.csv`).

**Properties:**
- Grounded in demonstrated behavior, not capability estimates
- Tied to a specific observation window — becomes outdated as capabilities and
  usage patterns change
- Reflects where AI adoption has already occurred

**Limitations:**
- **Time-bound:** A snapshot; does not reflect future adoption or capability
- **Depth-unquantified:** A task appearing in logs could mean 5% of instances
  are AI-assisted or 95%; the penetration score doesn't distinguish
- **No rebound signal:** Demonstrates feasibility and current usage; says
  nothing about whether demand for the task's output will expand to absorb the
  productivity gain
- **Granularity:** An O\*NET task statement may bundle sub-tasks where only some
  are exposed, or the exposed portion is not the economically load-bearing one

### Rebound-Adjusted Exposure

**Definition:** Observed exposure discounted by the demand type's expected
rebound fraction:

```
rebound_adjusted_exposure = observed_penetration × (1 − rebound_fraction)
```

This is the primary output of the static model (`occupation_exposure` in the
codebase).

**Properties:**
- Addresses the *rebound signal* gap in observed exposure by applying a
  structural prior about whether demand will absorb the productivity gain
- Inherits the time-bound and depth limitations of its observed exposure input
- The rebound fractions are structural priors, not empirically estimated; they
  should be treated as research parameters subject to future calibration

**Relationship to elasticity:** Demand elasticity (estimated from historical
price/demand data) and rebound target the same underlying mechanism — how much
does demand respond to productivity changes? The key difference is that
elasticity is backward-looking through pre-AI data, while rebound is a
structural prior designed for a post-regime-change scenario. Historical
elasticity can serve as a validation signal and eventual calibration source for
rebound fractions, but cannot be the primary input because the rules of demand
are changing. See the OpenAI AI Jobs Transition Framework for an elasticity-
based approach to the same problem.

## Demand Type Definitions

Tasks are classified into three demand types. The classification is a judgment
about how the task's demand responds to AI-driven productivity changes.

### Bounded

**Definition:** The task's own productivity gain does not feed back into demand
for that task. Completing the task faster or cheaper does not generate more of
the same task.

**Economic character:** Near-zero demand elasticity with respect to own
productivity. Demand for the task is set by external factors, not by the task's
cost or speed.

**Example:** Ordering office supplies. If AI enables faster ordering, you don't
order more supplies. The number of offices (an external factor) determines
demand. If more offices open — driven by factors unrelated to supply-ordering
efficiency — demand rises, but that is a side effect of another variable, not a
feedback from the task's own productivity.

**Rebound expectation:** Low. Most of the productivity gain translates to
reduced human labor demand for that task, since demand doesn't expand to absorb
it.

### Unbounded

**Definition:** The task's productivity gain does feed back into demand for that
task, and the resulting demand growth is non-zero-sum. Cheaper or faster
execution generates more of the same work; the total value created by that work
grows.

**Economic character:** Positive demand elasticity with respect to own
productivity. Falling cost or rising speed expands how much of the work gets
done.

**Example:** Writing summaries. If AI makes summarization cheap, more documents
get summarized, and there is always more to summarize. The demand for summaries
expands with the supply of cheap summarization.

**Rebound expectation:** High. Much of the productivity gain is absorbed by
expanding demand.

### Adversarial

**Definition:** A subset of Unbounded in which demand growth is zero-sum. A
counterparty responds to any capability gain by escalating, so the work volume
expands but the net value created is neutral — it is an arms race, not net
expansion.

**Relationship to Unbounded:** Adversarial is not a third parallel category; it
is a carve-out from Unbounded. The demand-growth mechanism is the same
(productivity feeds back into demand), but the escalation dynamic means the
expansion cancels itself out.

**Example:** Fraud detection. Better fraud detection → more sophisticated fraud
→ more fraud detection needed. Employment in fraud detection holds or grows, but
the net social value of the additional work is approximately zero — it is
restoring a status quo disrupted by the adversary's response.

**Rebound expectation:** Very high. The zero-sum escalation means nearly all of
the productivity gain is absorbed by the arms race.

## Classifier Note

The Bounded/Unbounded/Adversarial classification is applied to one-sentence
O\*NET task descriptions by an LLM (Gemini via Vertex AI). This requires the
classifier to reason about the demand structure of a task's output — whether
its productivity feeds back into demand — from minimal text context. Classifier
reliability has not been formally validated.

A proposed validation path: compare classifications against historical demand
elasticity data. In tasks where AI has not yet significantly disrupted demand
dynamics, we would expect Bounded tasks to show low historical elasticity and
Unbounded/Adversarial tasks to show high elasticity. Outliers would split into
two interpretable types: classification errors, or genuine regime changes where
the pre-AI demand dynamics are no longer informative.

## Rebound Fractions

Current values (tunable in `synthesize_impacts.py`):

| Demand Type | Rebound | Net exposure fraction |
|-------------|--------:|----------------------:|
| Bounded | 0.1 | 0.9 |
| Unbounded | 0.7 | 0.3 |
| Adversarial | 0.9 | 0.1 |

These are structural priors set by judgment. They represent the fraction of
observed penetration expected to be absorbed by demand rebound, leaving the
remainder as persistent structural exposure. They are intentionally exposed as
tunable research parameters and should be calibrated against elasticity data
when that becomes available.

## How correlations are weighted

Every correlation in this project whose units are sectors, occupation groups or
occupations weights each unit by its employment. An unweighted correlation over
22 sectors counts Life, Physical, and Social Science (about 1.3M workers) the
same as Office and Administrative Support (about 18M), and the smallest units
are also the ones a survey measures least precisely. Weighting makes each figure
describe the typical worker's sector or occupation rather than the typical
sector or occupation.

The rule, implemented once in `weighted_stats.py`:

- **The weight is start-of-period employment.** For growth from year *a* to year
  *b* the weight is employment in year *a*; for the composite it is 2022. A unit
  is never weighted by its own outcome.
- **The weight comes from the same table as the growth.** OEWS tests are weighted
  by OEWS employment and CPS tests by CPS employment; the two are never crossed.
  At sector level the weight is the major-group total that also supplies the
  growth, not the sum of the scored occupations.
- **The p-value** is the two-sided t-test on r·√((n − 2)/(1 − r²)) with n − 2
  degrees of freedom, n being the number of units. With equal weights it equals
  the ordinary Pearson p-value. It does not adjust for the weights concentrating
  the result in fewer units, so read it with the leave-one-out ranges.
- **The unweighted value is kept.** Each output file that reports a correlation
  carries it in a column suffixed `_unweighted`.
- **Fitted slopes follow the same rule.** The forecast's yearly slope (Stage 1) is
  a least-squares fit weighted by start-year sector employment, and chart fit
  lines are the weighted line.
- **Composites are employment-weighted means of their components** — a sector
  score from its occupations, a demand type's mean growth from its occupations.
  The one exception is collapsing several O\*NET occupations into one SOC code,
  where no employment exists below the SOC code and the mean is unweighted.

Left unweighted, deliberately:

- correlations whose units are years (fit strength against the displacement
  rate or against calendar year), where there is no employment to weight by;
- the crosswalk quality gate G4, which compares two score vectors and tests no
  growth;
- every Spearman rank correlation;
- the Displaced Worker Supplement **share** measure and its group-size
  benchmark: a share already scales with group size, so weighting by employment
  would count size twice. The **rate** measure is weighted.

Weighting raises the leverage of the largest units. Office and Administrative
Support is both the largest sector and the one with the most extreme dynamic
score, so the leave-one-sector-out range matters more under weighting, not less.

## Dynamic Labor Equilibrium Model

The dynamic model is a second output layer that builds on the rebound-adjusted
exposure inputs to model economy-wide labor redistribution.

### What conservation is for — and what it is not

The naive exposure models this project is arguing against share an implicit
assumption: that AI capability over a task removes the labor doing it, full
stop. Displaced work simply disappears from the accounting, and no equilibrating
response is modeled. That is not a neutral baseline — it is the strong claim
that the reabsorption rate is exactly zero.

The dynamic model's conservation constraint is the device for stating the
opposite: displaced labor goes *somewhere*, and where it goes is a function of
which occupations have demand that can expand to receive it. Holding total
employment fixed is the simplest way to write that down. It is a normalization
that makes the redistribution question askable, not an empirical claim.

**In particular, the model does not assert that total employment is constant,
that headcount is conserved economy-wide, or that occupational employment
fractions are fixed.** Any of those would be a strong and probably false claim
about the labor market. What the model asserts is weaker and more defensible:
*some* equilibrating response exists, and its direction is toward Unbounded
capacity.

The distinction matters because the results turn out to be insensitive to the
constraint holding exactly — see [Robustness to the equilibration
rate](#robustness-to-the-equilibration-rate) below. The conservation constraint
picks one defensible point on a wide plateau, and the finding survives anywhere
on it. Reading conservation as a load-bearing assumption overstates what the
model needs.

### Redistribution rule

Displaced labor is routed into occupations whose demand can expand to receive
it, in proportion to each occupation's share of total economy-wide
capacity-weighted employment. **Absorption capacity** is the share of an
occupation's task importance that is Unbounded *or* Adversarial. Adversarial is
a carve-out from Unbounded — the productivity-to-demand feedback is the same,
only the expansion is zero-sum — so it receives displaced labor on the same
footing. Treating Adversarial as pure displacement with no capacity, as an
earlier version of the model did, contradicted the taxonomy above and scored
Legal and Sales and Related as net losers while both grew.

### Computation

For each occupation *o*, the rebound-adjusted exposure contributions are already
decomposed by demand type:

```
gross_displacement_o = bounded_exposure_contribution_o
                     + adversarial_exposure_contribution_o

total_displaced = Σ_o(employment_o × gross_displacement_o) / Σ_o(employment_o)

absorption_capacity_o = pct_unbounded_o + pct_adversarial_o

absorption_o = (absorption_capacity_o / economy_weighted_avg_absorption_capacity)
             × total_displaced

net_employment_change_o = absorption_o − gross_displacement_o
```

The employment-weighted sum of `net_employment_change` is zero by construction
(verified by assertion at runtime). Occupations with above-average absorption
capacity gain workers; Bounded-heavy occupations lose them.

Because `total_displaced`, `total_employment`, and the capacity total are all
economy-wide scalars, the absorption step collapses to a single global constant
— the **absorption scalar** — times each occupation's `absorption_capacity`:

```
absorption_o = absorption_scalar × absorption_capacity_o

  where absorption_scalar = Σ_o(employment_o × gross_displacement_o)
                          / Σ_o(employment_o × absorption_capacity_o)

net_employment_change_o = absorption_scalar × absorption_capacity_o
                        − gross_displacement_o
```

This is an identity, not an approximation (asserted in `tests/test_pipeline.py`).
It is what makes the robustness check below possible: the absorption scalar is
the model's entire equilibration assumption reduced to one number, so varying it
sweeps the model across equilibration rates. At the current parameters the
conservation-pinned value is **0.1578**.

### Robustness to the equilibration rate

`compute_equilibration_sensitivity` in `synthesize_dynamic.py` re-runs the
sector-level employment validation with the absorption scalar scaled to
fractions and multiples of its conservation-pinned value. Multiplier 0 is the
no-equilibrium model — displaced labor vanishes and the score is pure
displacement pressure. Large multipliers approach the opposite limit, where
reabsorption dominates and the score is pure absorption-capacity composition.

Sector-level Pearson r against composite BLS employment growth, weighted by each
sector's 2022 employment, n = 22 sectors. Measured 2026-12-01 from
`equilibration_sensitivity.csv`; the unweighted r is kept beside it.

| × conservation value | absorption scalar | sector r | p | unweighted r |
|---------------------:|------------------:|---------:|------:|------:|
| 0 (no equilibrium) | 0.0000 | +0.600 | 0.0031 | +0.351 |
| 0.10 | 0.0158 | +0.626 | 0.0018 | +0.389 |
| 0.25 | 0.0395 | +0.657 | 0.0009 | +0.435 |
| 0.50 | 0.0789 | +0.692 | 0.0004 | +0.483 |
| 0.75 | 0.1184 | +0.710 | 0.0002 | +0.503 |
| **1.00 (conservation-pinned)** | **0.1578** | **+0.715** | **0.0002** | **+0.509** |
| 1.50 | 0.2367 | +0.708 | 0.0002 | +0.504 |
| 2.00 | 0.3156 | +0.691 | 0.0004 | +0.492 |
| 5.00 | 0.7890 | +0.607 | 0.0027 | +0.448 |
| 10.00 | 1.5781 | +0.556 | 0.0072 | +0.425 |
| 100.00 | 15.7805 | +0.497 | 0.0185 | +0.401 |

Sector growth here and in every other sector-level test is the change in each
major group's total employment from the OEWS file's own summary row
(`bls_sector_trends.csv`), not the mean growth of the scored occupations — see
`docs/charts/model_signal_over_time.md` § How sector growth is measured.

Three things follow.

**The result does not depend on conservation holding exactly.** All 14
equilibration rates in the file, from no equilibrium to 100× the
conservation-pinned value, clear p < 0.05 (largest p = 0.0185, at 100×). The
finding sits on a broad plateau rather than a knife-edge, so a reader who
rejects strict labor conservation — reasonably — does not thereby lose the
result.

**No equilibrium is not the worst point, and not distinguishably worse than
conservation.** At multiplier 0 — displaced labor simply disappears — r = +0.600
(p = 0.0031), below every rate from 0.05× to 5× and below the pinned +0.715. The
pure-composition end of the curve is lower still: +0.556 at 10× and +0.497 at
100×. Unweighted, multiplier 0 was the lowest point on the curve (+0.351,
p = 0.109), one of four rates that were not significant (0×, 0.05×, 0.10× and 100×); weighted, every rate is. Even the
widest gap on the curve fails Steiger's test (below), and the gap at multiplier 0
is smaller, so this sweep neither refutes the no-equilibrium assumption nor shows
it fits worse. The plateau, with both extremes keeping the signal, is the
finding.

**Conservation lands at the optimum, but not meaningfully so.** The curve peaks
at r = +0.715 at the pinned value. That is a favorable coincidence rather than
evidence: the difference between +0.715 and the +0.497 at 100× is not
statistically distinguishable (Steiger's test on the dependent correlations,
computed on the weighted r's with n = 22: Z = 1.60, p = 0.11; measured
2026-12-01, the two sector score vectors correlate at r = +0.679). Like every
p-value here it takes n as the 22 sectors and does not adjust for the weights
concentrating the result in fewer of them. The plateau is the finding; its peak
is not.

Written to `data/output/equilibration_sensitivity.csv` and printed during
`validate`.

### Leave-one-sector-out jackknife

A Pearson r over 22 sector means can be carried by a single sector far from the
others. `compute_sector_jackknife` in `synthesize_dynamic.py` drops each sector
in turn and recomputes the composite employment correlation. Written to
`data/output/sector_jackknife.csv` and summarised during `validate`.

Measured 2026-12-01 from `sector_jackknife.csv`, weighted by 2022 employment,
n = 21 sectors per row:

| Dropped sector | sector r | p | unweighted r |
|---|---:|---:|---:|
| Office and Administrative Support | +0.435 | 0.0485 | +0.344 |
| Management | +0.700 | 0.0004 | +0.502 |
| Community and Social Service | +0.705 | 0.0004 | +0.462 |
| *(18 others)* | +0.71 to +0.75 | ≤ 0.0003 | |
| Healthcare Support | +0.746 | 0.0001 | +0.546 |

No single sector's removal takes the result above nominal p = 0.05, but Office
and Administrative Support reaches the boundary (p = 0.0485, a weighted r at
n = 21 whose p does not adjust for the weighting; unweighted, that row is +0.344,
p = 0.126), and it is the only removal that
moves r by more than 0.04: without it r falls from +0.715 to +0.435, and every
other deletion leaves r between +0.700 and +0.746. It sits alone in the
lower-left of the scatter: the most negative sector score by a wide margin, the
largest employment weight, and the steepest composite decline of any large
sector (−4.9%; Production, the only other large sector to shrink, fell 2.0%).
Weighting by employment makes the result lean on it more, not less:
removing it costs 0.280 of r weighted against 0.165 unweighted, because the
sector that carries the result is also the largest. It should be read as the core of the finding rather than as
an outlier — clerical work is where the model's mechanism (high penetration,
almost entirely Bounded, employment falling since 2016) is most visible — but
the headline r should always be quoted with its jackknife range, +0.435 to
+0.746, beside it.

### Relationship to the rebound-adjusted model

The two models are complementary:

| Property | Rebound-adjusted | Dynamic |
|----------|-----------------|---------|
| Output range | ≥ 0 (structural pressure) | signed (redistribution) |
| Unbounded treatment | Small positive exposure (0.3×penetration) | Absorption sink |
| Adversarial treatment | Near-zero exposure (0.1×penetration) | Absorption sink alongside Unbounded; its 0.1×penetration still counts as displacement |
| Conservation | None | Sums to zero — a normalization, not an assumption |
| Sector-level employment correlation (weighted, n = 22) | nominally significant in every AI-era period and the composite (r = −0.495 to −0.552, p ≤ 0.019), but only through Office and Administrative Support: without it the composite is −0.013 (p = 0.96) | nominally significant in every AI-era period and the composite (r = +0.604 to +0.715, p ≤ 0.0029); jackknife range +0.435 to +0.746 |

The rebound-adjusted model identifies *which occupations are under structural
pressure*; the dynamic model identifies *where net labor flows* under a
conservation constraint.

### Scope and limitations

**Scope:** The model operates on the ~770 BLS-matched occupations. Conservation
holds within this subset, not the full labor force — which is a statement about
the normalization, not a limitation of the result, since the sector-level
finding holds across two orders of magnitude of equilibration rate (see
[Robustness to the equilibration rate](#robustness-to-the-equilibration-rate)).

**Absorption proportional to headcount, not skill adjacency.** The current
absorption formula routes displaced workers to all Unbounded and Adversarial
occupations proportionally to `absorption_capacity × employment`. This means a
displaced medical records specialist is modeled as partially flowing into
Cardiologists — occupations with high absorption capacity and large employment. This is
economically incoherent over any near-to-medium-term horizon: workers cannot
retrain into high-credential professions in a single market cycle.

The model is better understood as identifying *which sectors absorb displaced
labor* (the sector-level signal is real) than as predicting *occupation-specific
flows* (the within-sector signal is not detectable in current BLS data). Weighted
by employment, the occupation-level composite correlation is +0.344 (p < 0.0001,
n = 770 occupations), but against sector-adjusted growth — each occupation's
growth relative to its own sector — it falls to +0.062 (p = 0.087); almost all of
the occupation-level signal is the between-sector one. Measured 2026-12-01 from
the validate stage. A
future version of the model would weight absorption by occupational adjacency or
retraining feasibility, which would shift predicted gains from high-credential
Unbounded occupations (Surgeons, Cardiologists) toward lower-credential Unbounded
occupations that are more accessible to displaced workers.

**Static penetration data.** The `bounded_exposure_contribution` inputs come
from time-averaged AI penetration scores. They capture the accumulated state of
AI adoption rather than a real-time flow signal, limiting the model's ability to
predict near-term occupation-specific dynamics.

## Demand Composition Model (experimental)

A third model output, added to test whether the Bounded/Unbounded/Adversarial
taxonomy is a *general* theory of how productivity shocks route into labor
demand, rather than an AI-specific one.

`docs/model_vs_observed_exposure.md` § "Confound: pre-existing sector
composition" records that the dynamic model's sector-level correlation was
already positive before AI — weighted by employment, significant in 6 of 21
pre-2022 periods at +0.437 to +0.581, from 2007→08 to 2017→18 — and files that
as a threat to AI attribution. If the taxonomy describes a general mechanism, that is instead the
expected result. This model makes the question testable by removing AI data from
the predictor entirely.

### Computation

```
gross_displacement_o  = D · [(1 − BOUNDED_REBOUND)·pct_bounded_o
                           + (1 − ADVERSARIAL_REBOUND)·pct_adversarial_o]
absorption_capacity_o = pct_unbounded_o + pct_adversarial_o
K                     = Σ E·gross_displacement / Σ E·absorption_capacity
net_employment_change_o = K·absorption_capacity_o − gross_displacement_o
```

This is the dynamic model with the per-task penetration score `p_t` replaced by a
single economy-wide displacement rate `D`. The rebound constants are unchanged,
so the Adversarial residual-displacement term survives. The predictor contains no
technology-exposure information of any kind, which makes it a strictly harder
test than the AI model faces.

`D` comes from `historical_displacement.py`, primarily from the BLS Displaced
Worker Supplement — the only candidate that isolates structural displacement by
definition rather than by statistical purging, because its "position or shift
abolished" category separates technological and organisational displacement from
plant closings and insufficient work at the survey instrument. That category is
44.4% of long-tenured displacement in the January 2026 release, the largest of
the three reasons. Alternatives were measured and rejected: CPS permanent job
losers correlate 0.944 with the unemployment rate, BED gross job losses 0.860
with its change, and labor productivity growth is negative in 2 of 20 years,
which would invert the model's sign.

### Why D cancels, and why that matters

Because `K = D·κ` where `κ` is a pure composition constant, `net_o = D·(κ·c_o −
g_o)`: the whole score vector scales with `D`, and Pearson r is scale-invariant.
So **D drops out of every cross-sectional correlation.**

This is what makes the design non-circular. The obvious hazard in measuring
displacement from employment data and then validating against employment growth
is that the model predicts its own input. A single economy-wide scalar cannot
manufacture a cross-sectional pattern across 22 sectors or 770 occupations: `D`
sets the amplitude, the taxonomy sets the shape, and only the shape is tested.
`tests/test_composition_model.py` asserts the invariance directly, so it fails
loudly if `D` ever begins carrying cross-sectional information.

`D` therefore governs two things only: the model's amplitude in worker counts,
and its time variation.

### Result: the signal is general, cyclical, and AI adds to it

Sector-level Pearson r against year-over-year employment growth, each period's r
weighted by start-of-period sector employment, n = 22 sectors, averaged in
Fisher-z space, COVID periods excluded. Measured 2026-12-01 from
`composition_model_era_comparison.csv`; the last column is the unweighted
difference this table replaced.

| Model | pre-2022 (21 periods) | AI era (3 periods) | difference | Welch p | unweighted difference (p) |
|---|---:|---:|---:|---:|---:|
| Demand composition only | +0.235 | +0.450 | +0.215 | 0.014 | +0.142 (0.010) |
| Dynamic, AI penetration | +0.278 | +0.660 | +0.382 | 0.0001 | +0.256 (0.033) |
| Rebound-adjusted | −0.197 | −0.508 | −0.310 | < 0.0001 | −0.245 (0.132) |
| Observed AI coverage | −0.093 | −0.367 | −0.275 | 0.0001 | −0.288 (0.100) |

Individually significant periods (p < 0.05), pre-2022 and AI era: composition
only 3 of 21 and 2 of 3; dynamic 6 of 21 and 3 of 3; rebound-adjusted 5 of 21
and 3 of 3; observed coverage 0 of 21 and 0 of 3. All four era differences now
clear p < 0.05, but with three autocorrelated AI-era periods the Welch test is
descriptive; the cycle decomposition below carries the inference.

The composition-only model has a pre-AI signal, close to the full AI model's in
size (+0.235 against +0.278 pre-2022; the difference is not tested). Its
strongest periods are 2006→07, 2007→08 and 2008→09 (+0.595, +0.672, +0.575, all
individually significant), which is the financial crisis. Weighted, the two
redistribution scores fit different pre-AI years: the dynamic model's six
significant pre-2022 periods are 2007→08 and five years of the 2010s recovery
(2010→11, 2011→12, 2014→15, 2015→16, 2017→18, at +0.437 to +0.581), in none of
which composition-only is significant. Unweighted, both had peaked in the
financial crisis.

That concentration is the confound the era comparison cannot settle on its own: a
pre-AI signal could mean the taxonomy describes a general mechanism, or it could
mean it is picking up cyclical sorting, since Bounded and clerical work is shed
in downturns and rehired in recoveries. `decompose_fit_strength` separates them
by regressing Fisher-z fit strength on the change in unemployment plus an AI-era
indicator (n = 24 periods, COVID excluded). Measured 2026-12-01 from
`composition_cycle_decomposition.csv`, fit strength from the weighted period
r's; the unweighted coefficients this replaced are in the last column pair.

| Term | Composition only | Dynamic, AI penetration | unweighted: composition / dynamic |
|---|---|---|---|
| intercept (signal at zero cyclical movement) | **+0.254, p < 0.0001** | **+0.281, p < 0.0001** | +0.224 / +0.208 |
| change in unemployment | **+0.136, p = 0.0018** | −0.047, p = 0.252 | +0.137 / +0.057 |
| AI era | +0.204, p = 0.089 | **+0.522, p = 0.0003** | +0.112 / +0.272 |
| R² | 0.454 | 0.478 | 0.403 / 0.417 |

Three findings follow.

**The taxonomy has a general, non-cyclical baseline.** The intercept is +0.254
(nominal p < 0.0001) — a positive sector-level signal at zero cyclical movement,
from a predictor containing no technology data at all. It is the strongest
evidence here that the Bounded/Unbounded/Adversarial framework applies before
AI, though the nominal p treats 24 autocorrelated periods, all scored against
one fixed predicted vector, as independent and so overstates its precision.

**Its strength is strongly cyclical.** Each percentage
point of rising unemployment adds +0.136 to composition-only fit strength
(p = 0.0018). This confirms, as a measurement, the hypothesis recorded under
[Future investigation: the business cycle](#future-investigation-the-business-cycle):
the composition fits sector growth best when unemployment is rising. The
mechanism is plausible — labor-saving reorganisation is implemented under
pressure, and recoveries return Bounded jobs the model assumes do not come back.
The AI-penetration model's cyclical term is not significant (−0.047,
p = 0.252; unweighted +0.057, p = 0.062), so its cycle dependence is
undetermined. Its significant pre-AI periods fall mostly in recovery years,
which this term neither confirms nor rules out.

**AI penetration's AI-era term is significant; composition alone's is not.**
Once the cycle is controlled, the AI-penetration model's AI-era term is +0.522
(nominal p = 0.0003, n = 24) and composition-only's is +0.204, positive but not
significant (p = 0.089). Unweighted, composition-only's term was near zero
(+0.112, p = 0.349); weighted, it can no longer be read as clearly absent, only
as not established. The difference between the two terms is not tested, and
both rest on the same three AI-era periods, one of which (2022→23) overlaps
post-COVID rehiring.

So the evidence is consistent with penetration data carrying information beyond
composition after 2022, and with the framework being general with AI as an
instance of it, but it does not establish the AI-specific increment, and the
pre-existing-composition confound stays open until more post-2022 periods
exist.

### Two further tests

**Predicted displacement against measured displacement.** The growth-based tests
above score `net_employment_change`, which is `K·absorption_capacity −
gross_displacement` — both halves at once, so a failure cannot be attributed.
`composition_displacement_validation.py` tests the displacement half alone, against
Displaced Worker Supplement Table 5's count of workers who actually lost a job by
occupation group. Employment growth never enters, so circularity is structurally
impossible rather than merely avoided.

The result is null at n = 10: composition Pearson +0.220 (p = 0.541), Spearman
+0.600 (p = 0.067); the AI model +0.261 and +0.491. Both point the right way.
These share correlations stay unweighted by design, and a group's employment
share alone predicts its displacement share better (median benchmark +0.752
against composition's +0.387 across the ten surveys;
`composition_model_displacement_size_benchmark.csv`), so this share test mostly
measures group size; the size-free rate measure at the Dorn partition (below) is
the informative one. The
per-group misses are systematic and more informative than the correlation — the
composition model under-predicts management and professional displacement by 17.8
and 9.9 percentage points while over-predicting service by 15.7, and the AI model
places 49% of all displacement in Office and administrative support against a
measured 9.6%.

Two things bound it. The DWS publishes no occupation × reason cross-tab, so the
test runs on all-reasons displacement, of which only 44.4% is "position or shift
abolished"; the rest is plant closings and insufficient work, which fall heavily
on management and professional staff and plausibly explain much of the largest
miss. And n = 10 groups. This comparison uses the single newest survey as its
headline, but the panel now holds ten biennial surveys (2008–2026), and the same
comparison repeated against every one of them
(`composition_model_displacement_validation_panel.csv`) gives composition
Pearson +0.220 to +0.645 (median +0.387) and dynamic +0.261 to +0.618 (median
+0.567) — ten of ten positive for both models, only 1/10 individually
significant at n=10. That uniform sign is not ten independent confirmations: the
predicted vector is identical across every survey (it is 2025-derived), only the
observed side varies, and consecutive biennial releases share overlapping
three-year recall windows, so a sign test or an averaged r would be bogus. The
consistent direction is noted as suggestive, not pooled into a claim of
significance — this remains a null result under this project's asymmetric
reading rule. See `docs/charts/dws_observed_vs_predicted_displacement.md`.

**Does fit strength track the displacement rate itself?** The cycle decomposition
uses the change in unemployment; the more direct question is whether periods of
greater economy-wide displacement show stronger demand-type sorting. Three D
sources now have enough annual variation to test this
(`historical_displacement.DISPLACEMENT_SOURCES`), and `correlate_with_displacement_rate`
in `composition_era_validation.py` is parameterised over all three rather than
hardcoded to one:

This table is at sector level; `correlate_with_displacement_rate` is run at all
three levels (sector, occupation, and the CPS instrument's ten groups), and each
source is fetched from its own coverage floor — 1997 for `productivity` (widened
past its 1947 start, for the centered-window reason given further below) and
`DEFAULT_START_YEAR` (1981) for the other two, so `mlr_long_tenured`'s own
1981–2000 coverage is never truncated (see the note after the table for why this
matters and what an earlier version of this function got wrong).

Measured 2026-12-01 from the composition stage's console output (`Does fit
strength track the economy-wide displacement rate?`, sector level). The
correlation is across years and so is unweighted, as every year-unit correlation
is; the fit-strength series it correlates is each period's employment-weighted
sector r.

| Source | Coverage | `composition_net_change` fit strength |
|---|---|---|
| `productivity` | 1947–2025 (smoothed) | +0.138, p = 0.521, n = 24 (unweighted fit strength: +0.298, p = 0.158) |
| `dws_long_tenured` | 2005–2025 (annual, from the ten-survey DWS panel) | +0.643, p = 0.003, n = 19 (unweighted fit strength: +0.629, p = 0.004) |
| `mlr_long_tenured` | 1981–2000 (MLR articles' economy-wide rate) | skipped at sector and occupation level — only 1-2 usable periods overlap the OEWS-derived series, which starts in 1999; see below for the CPS level, where seventeen periods overlap |

`dws_long_tenured` is significant at the sector level, and three of the four
model scores move with it: `occupation_exposure` +0.759 (p < 0.001) and
`observed_exposure` +0.852 (p < 0.001) beside the composition score's +0.643,
while `net_employment_change` runs the other way and is not significant
(−0.336, p = 0.160; unweighted it was +0.226, p = 0.353). That agreement does
not strengthen the finding — it undermines it. `observed_exposure` is raw
Anthropic AI task coverage: it carries no demand-composition content at all, and
it produces the *strongest* correlation of the four (+0.852, ahead of the
composition score's own +0.643). If displacement sorting by demand type were
driving this, the composition score should lead a measure that has no
demand-type information in it, not trail it. Unrelated scores moving together
points to a shared confound in the test, not to displacement driving
demand-type sorting — and `displacement_rate_time_trend`
(`composition_era_validation.py`, printed by `correlate_with_displacement_rate`
for every source) measures two confounds large enough to be that shared cause:

- **The regressor has only 10 distinct values across the 21 years it spans.**
  `dws_long_tenured` repeats each survey's rate across its whole 2-3-year window,
  so the reported `n = 19` periods carry roughly 10 independent readings, not 19 —
  the p-values above are correspondingly overstated versus what an effective n of
  roughly 10 would justify. That is a direction, not a multiplier: a Pearson
  p-value is a nonlinear function of n, so "overstated" does not mean overstated
  by any fixed factor.
- **`dws_long_tenured` is itself substantially a declining time trend.** Correlated
  against calendar year alone: r = −0.684 (p = 0.0006) over 2005–2025, r = −0.772
  (p = 0.0002) restricted to 2008–2025. A source this collinear with time cannot be
  distinguished, by this test alone, from any other quantity that also moved over
  2005–2025 — including each score's own fit strength, whatever drives it.
- **The AI era sits in the low part of D's range, adjacent to its minimum.** From
  `composition_model_era_comparison.csv`, `occupation_exposure`'s mean sector-level
  fit strength goes −0.197 (pre-2022) to −0.508 (AI era) and `observed_exposure`'s
  goes −0.093 to −0.367 — both turn more negative in the AI era. `dws_long_tenured`'s
  value for every AI-era period (2023–2025, one repeated survey window) is 0.69%,
  the 4th-lowest of the source's 10 distinct values; the series' true minimum,
  0.56%, falls in 2021–2022, the last pre-AI period immediately before it. D is
  low precisely where these two scores' fit strength is also at its lowest (most
  negative), so a positive D-tracking correlation for `occupation_exposure` and
  `observed_exposure` substantially re-expresses the AI-era fall documented
  elsewhere in this section, rather than being independent evidence that
  displacement drives sorting strength.

Put together: the correlation is real as computed, but between the collinearity
with calendar year and the effective n of roughly 10, this test cannot currently
distinguish "fit strength tracks displacement" from "fit strength changed over
2005–2025 for some other reason, and displacement happens to have moved over the
same span." It is reported, with these confounds attached, as a hypothesis check
that the data on hand cannot settle — not as evidence for or against the
displacement mechanism specifically.

`mlr_long_tenured` cannot be tested at the sector or occupation level at all: it
ends in 2000, a year before those OEWS-derived YoY series begin (1999→2000 is
the first period, mapping to displacement year 2000, so at most one or two
periods overlap — below the 5-period floor `correlate_with_displacement_rate`
requires before reporting a source). That skip is a genuine coverage gap at
those two levels, not evidence either way.

At CPS level, where the ten occupation groups reach back to 1983, it is not a
coverage gap: seventeen periods overlap `mlr_long_tenured`'s 1981–2000 coverage,
comfortably above the 5-period floor. The result is a clean null (measured
2026-12-01, fit strength from each period's weighted ten-group r):
`composition_net_change` Pearson −0.217 (p = 0.402, n = 17),
`net_employment_change` −0.238 (p = 0.357), `occupation_exposure` +0.174
(p = 0.503), `observed_exposure` +0.118 (p = 0.652) — nothing reaches
significance in either direction, as it did not unweighted (−0.170, −0.212,
+0.138, +0.060). Per this project's asymmetric reading rule
this is uninformative, not disconfirming, in exactly the same way the
sector-level `productivity` null above is. `mlr_long_tenured` also carries only
6 distinct annual values across the 20 years it spans — thinner even than
`dws_long_tenured`'s 10-in-21 — and is itself a declining time trend against
calendar year (r = −0.490, p = 0.0283): the same two confounds discussed above
for `dws_long_tenured` apply here too, for the same reason, so this null is
additionally uninformative rather than a clean rejection.

An earlier version of `correlate_with_displacement_rate` hardcoded
`start_year=1997` for every source regardless of level. Since 1997 postdates
`mlr_long_tenured`'s own 1981 floor, that genuinely truncated its usable range to
four years at every level — not merely insufficient overlap — so the CPS-level
result above was never computed rather than computed and found small; an earlier
version of this document also described the skip as a coverage gap without
qualifying it as sector/occupation-specific. Both corrected 2026-09-15.

### Limitations

**2025 labels applied backwards.** The demand-type classifications come from
2025 O\*NET task statements. Occupational task content genuinely changed over
2005–2025, so earlier periods carry more anachronism; reaching further back buys
power at the cost of construct validity.

**The era test is under-powered.** Three AI-era periods against 21 pre-AI,
autocorrelated. The Welch comparison is descriptive; the cycle decomposition,
with 24 periods and a continuous regressor, is the stronger of the two and should
carry the interpretation.

**Uniform technology exposure.** The model asserts that technology touches every
task equally, which is false — 1990s software hit routine tasks hardest. It is
the minimal assumption that keeps the test clean. Where it shows: scores are a
function of composition alone, so 239 of 770 occupations are exactly 100% Bounded
and tie on one floor value. Drywall and Ceiling Tile Installers and Procurement
Clerks score identically, because the model cannot know software reaches the
second and not the first. Any claim from this model about a specific occupation
is really a claim about its composition class. Relaxing this — plausibly by
weighting with a Routine Task Intensity index built from the O\*NET data already
on disk — is the first thing to try next.

**The DWS panel reaches 2008 as counts, not the spec's 1984 floor — extended back
to 1981-82 as rates.** An earlier note here claimed BLS published no archive of
prior Displaced Worker Supplement releases, so the panel held only the single
January 2026 survey; that claim was wrong — see the correction in `docs/seeds.md`
under `seeds/dws_displacement_panel.csv` — and the panel now holds ten biennial
surveys, 2008–2026, as counts. The archive itself is the hard floor for that
route: no BLS news-release archive exists for 2000–2006, so 2008 is as far back
as counted releases go. Pre-2008 history instead comes from the Displaced Worker
Supplement results BLS published in *Monthly Labor Review* articles rather than
news releases — as displacement *rates* on the 1980-census occupational
taxonomy, not counts, crosswalked to the ten modern DWS groups
(`seeds/mlr_occupation_crosswalk.csv`, `mlr_displacement.py`). Two crosswalk rows
sit below `high` confidence: `Handlers, equipment cleaners, helpers, and
laborers` is flagged low-confidence because it genuinely splits across the
modern production and transportation/material-moving groups, and the crosswalk
sends the whole 1980-census bucket to one side as a judgement call, not a fact;
`Other precision production occupations` is flagged medium-confidence for the
same kind of reason, less severely — the 1980-census precision-production
bucket does not map cleanly onto one modern group either. Combined coverage is 1981-82
through 2023-25, with a hole at 2001-04: BLS published neither a news-release
archive nor an MLR article for the 2002 or 2004 surveys. Because rates cannot be
summed with counts, the two bases are kept distinguishable in the panel
(`measurement_basis`, `source` columns) rather than blended, and every consumer
that aggregates `displaced_thousands` filters to counts only — so this extension
adds history without changing any existing correlation.

That panel extension folds MLR rates in at the occupation level
(`mlr_rows_for_panel`), but the panel itself was not, on its own, a route to a
new *economy-wide* D: `dws_displacement_rate` filters to `measurement_basis ==
"count_thousands"` and so never reads those rate rows. `historical_displacement.py`
now reaches D back to 1981 by a second, independent path: `mlr_long_tenured`
parses Table 2's own economy-wide "Total, 20 years and older" row directly out of
the three MLR article PDFs (`mlr_displacement.parse_total_displacement_rate`,
`historical_displacement.mlr_displacement_rate`) rather than going through the
panel at all. Its annual values run 1.20%–1.95% over 1981–2000 — higher than
`dws_long_tenured`'s 0.56–1.69%, because the two divide by different
denominators (long-tenured workers *employed* for the MLR rate, versus *total*
employment for the count-derived rate) and are two different quantities that
happen to share units, not one series with a level break. `mlr_long_tenured` is
therefore its own entry in `DISPLACEMENT_SOURCES`, never spliced onto
`dws_long_tenured` or `dws_structural_long_tenured` — the same rule the project
already applies to CPS-versus-OEWS employment. `DEFAULT_START_YEAR` moved from
1984 to 1981 to match: `mlr_long_tenured` is now the binding floor on how far
back D's time variation reaches, not the DWS count panel. The cross-sectional
correlations remain invariant to which `D` source is chosen either way, since D
is a scalar that cancels out of them; only D's amplitude and time variation
differ by source.

### Future investigation: the business cycle

Recorded so the observation is not lost; the first half of it is now measured by
`decompose_fit_strength` (see [Result: the signal is general, cyclical, and AI
adds to it](#result-the-signal-is-general-cyclical-and-ai-adds-to-it) above), and
the within-sector premium below remains untested. Pairing each 1999→2025
period with the change in national unemployment suggests the demand-type
composition fits sector growth best when unemployment is *rising* and worst in
recoveries (2010→13, 2020→22), when cyclical rehiring returns Bounded jobs the
model assumes do not come back. Within sector, the Unbounded growth premium is
counter-cyclical (large in downturns, near zero in recoveries) while the
Adversarial premium is roughly steady through the cycle and persists in
recoveries. A plausible mechanism is that Adversarial spending — sales, legal,
security — is defensive within the firm and needs no capital investment,
whereas labor-saving adoption does. This now rests on nine rising-unemployment
periods — the 2001 recession contributes 2000→01, 2001→02 and 2002→03, tripling
the cyclical identification the earlier 2005-start series allowed — but still on
2025 task labels applied backwards, so it remains a hypothesis.
The crosswalk harmonization in `harmonize_soc.py` covers exactly this kind
of code churn for 1999→2025 at occupation level. 1999 is a hard floor for OEWS:
the 1997 and 1998 files use the pre-SOC five-digit OES coding system, and before
1997 the survey was industry-based with no wage data. Reaching further back means
switching instrument to the CPS — see
`docs/superpowers/specs/2026-09-13-deep-history-extension-design.md`, which works
the question through to a 1983 floor and records why 1960 is not defensible:
per-year task reclassification against the occupational definitions of that era
would still be required, and the decennial-only data before 1962 cannot support
year-over-year periods at all.

### A second instrument: CPS, 1983→2026

The OEWS floor above has since been worked around, not lifted: `cps_historical_panel.py`
adds annual CPS occupation-group employment — the ten `LNU0203220x` series fetched
directly from the BLS historical timeseries API, the same underlying classification
Table A-19 also draws from, but not the Table A-19 page itself, which this project
already uses for a different, more recent chart (see `docs/cps_data_expansion.md`) —
as a second, independent employment instrument covering ten occupation groups from
1983 to 2026 — 43 year-over-year periods, more than double OEWS's 1999→2025 span. It
is a separate instrument from OEWS, drawn as a separate series and never spliced onto
it: CPS is a
household survey that counts the self-employed and agriculture, so its totals
(~101M in 1983 rising to ~163M in 2025) legitimately run above OEWS's 127–130M
for the same years. Over the years both instruments cover, they agree only
moderately (260 paired group-periods, Pearson r = 0.547, mean |difference| =
0.0215) — enough to say the pre-1999 CPS-only stretch is not contradicted by
the one check available, not enough to call it validated to OEWS precision. Ten
groups also means less power than 22 sectors: significance needs |r| ≈ 0.63
here against ≈ 0.42 at sector level, so figures at the two levels are not
comparable in magnitude.

Run through the same era comparison and cycle decomposition as the sector-level
result above, `composition_net_change` on the CPS instrument is a null
(measured 2026-12-05, each period's r weighted by CPS start-of-period group
employment): the AI-era mean r (+0.298, n=4 periods) is not distinguishable
from the pre-2022 mean (+0.535, n=37 periods; Welch p = 0.350), and the cycle
decomposition's `ai_era` term is negative and non-significant (−0.289,
p = 0.310, n=41 periods, R² = 0.028). Unweighted these read +0.259, +0.425,
p = 0.451 and R² = 0.023. Under
this project's anachronism rule — 2025 O\*NET labels are strong evidence when
they still produce a positive result, but uninformative rather than
disconfirming when they do not — this null says nothing against the taxonomy.
One divergence is worth flagging rather than burying: the business-cycle term
is significant at sector level (+0.136, p = 0.0018) and essentially zero at CPS
level (−0.002, p = 0.986). The fit-strength r behind it is computed at n = 22 at
sector level and n = 10 at CPS level, so the sizes are not comparable, and the
noisier n = 10 r is itself a candidate explanation alongside ten-group
aggregation, genuinely different pre-1999 cyclical behaviour, and instrument
differences; the data on hand do not distinguish between them. Full numbers, the two internal
comparability breaks the CPS series carries, and the composition-stability
sensitivity check are in `docs/charts/composition_model_signal_over_time_cps.md`.

### Detailed occupations (deep history, Phase 2)

The CPS instrument above runs at ten occupation groups. Phase 2 raises the
cross-sectional n by tabulating IPUMS CPS microdata directly, rather than the
published ten-series route above, onto two finer grains — **333 `occ1990dd`
occupations** (Autor and Dorn's time-consistent spine, chosen because Phase 1
already pinned it and because a detailed 1983–2002 Census→SOC crosswalk does
not exist published), excluding the unclassified code 999, and a
**22-SOC-major rollup**, both 1983–2026 — plus a Displaced Worker Supplement
validation at the coarser **Dorn partition, ~25 occupation groups per
survey**, the finest resolution DWS cell sizes can support. The
published-crosswalk chain (below) reaches only **328 of the 333** codes; the
remaining five exist solely in pre-2010 Census vintages with no route to a
modern SOC code at all. Of the 328 the chain reaches, only **307 meet the 0.8
labeled-share floor** with the model's real scores (measured 2026-09-23) —
the rest are diluted below that floor by unlabeled SOC constituents. Neither
grain replaces the ten-group CPS instrument above; each level
writes its own files (`cps_detailed_*`, `occ1990dd_*`, `cps_major_*`,
`dws_detailed_*`), and none carries a `level` column. CI never tabulates this
level; `cps_detailed_panel.py` and `dws_detailed_panel.py` run only locally,
against IPUMS microdata, and write committed aggregate seeds — see the
README's IPUMS section for the rebuild procedure.

**The label bridge is a published crosswalk chain, with its own error
measured.** Demand-type labels live on SOC 2018 codes; the panel lives on
`occ1990dd`. `occ1990dd_soc_bridge.py` chains each `occ1990dd` code through
Dorn's own occ2010 crosswalk to a 2010 Census code, then through the
Census/BLS code list to SOC 2010, then through `seeds/soc_crosswalks` to SOC
2018 — anchored on 2010 because that is the newest vintage Dorn's crosswalks
reach. Where one `occ1990dd` code splits across several SOC codes, 2022 OEWS
employment sets the split weights, the same anchor the harmonized SOC units
already use. A unit's score is the weighted mean over its *labeled* SOC
constituents only (`labeled_share` records how much weight those carry), and
`dominant_demand` is re-derived after aggregation rather than carried, per the
Chief Executives failure mode documented in `CLAUDE.md`. Gate **G4** checks
this chain's fitness for 2003–2026 by scoring each `occ1990dd` code a second,
direct way — straight from the raw CPS `OCC` code for that year's vintage to
SOC, bypassing the chain entirely — and requiring the two score vectors to
correlate at r ≥ 0.8 in every coding block (2003–10, 2011–19, 2020–26). Below
that, the bridge is unfit: no detailed-level or rollup result file is written,
and the design returns for review. **This measured error is a lower bound for
1983–2002 only** — no direct route exists from the 1980 or 1990 Census
occupation vintages to SOC, so the compounded error in exactly the stretch
Phase 2 buys (the 1983–2002 span, spanning the 1990–91 downturn) cannot itself
be measured and is not claimed to be bounded by the 2003+ figure.

**Every build-time and pipeline-time gate, and what promotes a seed.** A
seed is written only if every gate its build's gate record depends on
passed — `promote_rebuilt` in `cps_detailed_panel.py` and
`dws_detailed_panel.py` refuses to promote otherwise:

| Gate | Check | Threshold | Runs in |
|---|---|---|---|
| **G1** | Microdata mapped to Phase 1's ten CPS groups through raw `OCC`, bypassing the bridge, against Phase 1's published series | Within 1% per group-year, `COMPWT`, gated from 2003 onward (`G1_TOLERANCE = 0.01`, `G1_FIRST_GATED_YEAR = 2003`); reported only before 2003 | Build (`cps_detailed_panel.py`) |
| **G2** | Economy-wide civilian employment against the published CPS annual mean (`LNU02000000`) | Within 1% from 1998 (`G2_TOLERANCE = 0.01`), `COMPWT`; reported only before 1998 | Build (`cps_detailed_panel.py`) |
| **G3** | Long-tenured displacement by Phase 1's ten groups against published Table 5 rows | Within 3% of the published figure or half a published thousand, whichever is looser (`G3_TOLERANCE = 0.03`, `G3_ROUNDING_THOUSANDS = 0.5`) | Build (`dws_detailed_panel.py`) |
| **G4** | Chained vs. direct `occ1990dd` scores, correlated across units | r ≥ 0.8 in every coding block (`G4_MINIMUM_R = 0.8`); below it, no detailed-level or rollup result file is written and the design returns for review | Pipeline (`occ1990dd_soc_bridge.py`, from the committed crosstab seed) |
| **G5** | Every `occ1990dd` code carrying employment falls in exactly one Dorn group | Structural — the partition must be exhaustive and non-overlapping | Build (`cps_detailed_panel.py`) and test |
| **G6** | Civilian employment carrying an `OCC1990` code Dorn's table cannot map to any `occ1990dd` code | At most 1% of civilian employment, every year (`G6_MAXIMUM_UNMAPPED_SHARE = 0.01`) — added by the implementation plan, beyond the original design's gate list | Build (`cps_detailed_panel.py`) |
| **G6D** | Lost-job weight in the DWS supplement reaching no `occ1990dd` code | At most 1% of lost-job weight, every survey (`G6D_MAXIMUM_UNMAPPED_SHARE = 0.01`) — added by the implementation plan | Build (`dws_detailed_panel.py`) |

G1, G2, G5 and G6 gate `cps_detailed_panel.py`'s promotion
(`REQUIRED_GATES = ("G1", "G2", "G5", "G6")`); G3 and G6D gate
`dws_detailed_panel.py`'s (`REQUIRED_GATES = ("G3", "G6D")`) — two separate
gate records, since the two builds promote independently. G4 alone runs in
the pipeline rather than the build, because it needs the model's current
scores, which change with every re-synthesis; it is checked fresh on every
`main.py composition` run rather than once at build time.

**Year-over-year noise at this grain is accepted by decision, not corrected.**
A median-size `occ1990dd` occupation (~90k workers) carries a level relative
standard error near 15%, so its year-over-year growth carries a standard error
of roughly 15–20% against genuine cross-occupation growth differences of only
a few percent — estimated reliability **~0.1–0.2**, measured per period in
`cps_detailed_reliability.csv`. Multi-year growth windows would fix this by
letting real change accumulate while endpoint noise stays fixed, and were
considered; they were declined because they would cut the detailed test from
37 usable periods to roughly 9–12, and the decision was to run year-over-year
and see how it turns out. The only noise handling is therefore a bracket:
`reliability = 1 − mean(sampling variance of growth) / variance(observed
growth)`, and `r_corrected = r_raw / sqrt(reliability)` where reliability is
positive. Raw r is biased toward zero; the household-cluster bootstrap behind
the sampling-variance estimate treats adjacent years as independent when half
the sample actually carries over, which overstates growth noise and biases
corrected r away from zero. The two bracket the true value rather than pinning
it — and where measured reliability is near the low end of the estimated
range, the two can diverge widely. If a result later motivates a move to
multi-year windows, that move is recorded as a named deviation, not a quiet
change.

**Eligibility is chosen per period, and the fixed alternative is a
sensitivity only.** A code enters a given year-over-year period's test if its
employment relative standard error is ≤ 20% in *both* endpoint years — not a
single set of codes held fixed across the whole span. A fixed set would drop
every occupation that was small at either end of 1983–2026: typists, word
processors, and telephone operators on the way down; computer occupations on
the way up. Those are exactly the occupations that changed most, so a fixed
set selects on the outcome and hides the strongest cases. Per-period
eligibility keeps a code until it is genuinely unmeasurable, at the cost that
eras compare somewhat different occupation mixes — bounded by reporting each
period's eligible count and employment share, and by the fixed-set and
10%/20%/30%/no-cutoff sweep in `cps_detailed_eligibility_sweep.csv`. Four
known seam periods (1991→92, 1993→94, 2002→03, 2010→11 — coding-vintage and
survey-design breaks, not method artifacts) are excluded from the headline the
same way Phase 1 excludes COVID periods, and measured, not patched, in
`cps_detailed_seam_breaks.csv`.

**The asymmetric reading rule applies here more strongly than at any other
grain.** A positive result at detailed occupation level is strong evidence,
because 2025 O\*NET demand-type labels applied to 1990-vintage occupation
categories across 1983–2026 is the hardest test this project runs — if the
taxonomy still shows through that much anachronism and that much sampling
noise, it is not an artifact of convenient aggregation. A null result proves
nothing: task content drifts more for an individual occupation than for a
sector aggregate, `occ1990dd` forces modern occupations into categories built
for 1990, and estimated reliability of ~0.1–0.2 means most of a null's
variance could be sampling noise rather than absence of signal. The
composition-stability proxy from the ten-group CPS instrument
(`sector_composition_stability.csv`) is recomputed at this grain, so the
least-stable occupations can be named directly rather than inferred from
sector shares.

**Pre-written readings, in the spec's own terms, before any result was
seen:**

- Expected magnitude: the harmonized-SOC occupation-level composition r
  averages +0.123 pre-AI; CPS sampling noise attenuates further, so per-period
  raw r in roughly **+0.05 to +0.15**, possibly lower, is an expectation, not
  a threshold.
- A positive, significant intercept in the detailed cycle decomposition across
  1983–2026 (three downturns) means the general mechanism holds at occupation
  grain, not only at sector aggregation.
- A detailed-level null alongside a positive 22-major rollup result, from the
  *same* microdata, would mean the signal is between-sector composition
  rather than within-sector occupational sorting — informative despite the
  reliability caveats, because anachronism alone cannot explain a gap between
  two grains built from identical source data.
- An era difference whose sign flips between raw and corrected r is
  attributed to noise, not reported as an era effect.
- The AI era contributes only 4 periods at this grain (2022→23 through
  2025→26); no AI-specific claim is made from it, whatever the result.
- At the Dorn partition (n≈25), a per-survey displacement correlation above
  roughly r = 0.40 is individually significant. As with the ten-group DWS
  panel, a uniform sign across surveys is noted but never pooled into a
  significance claim — the predicted vector is identical across surveys, so a
  sign test or averaged r would be bogus.

One resolution choice narrowed after the original design: the 1990 Census
occupational subheadings sensitivity for the DWS validation is not run,
because no such code list exists in the Census documentation directory the
plan checked — the Dorn ~25-group partition is the DWS headline with no
finer-grained sensitivity available.

#### Results

Measured against the pre-written readings above, from the first local IPUMS
build (2026-09-24); every correlation, reliability and era figure below was
re-measured employment-weighted on 2026-12-01 from the same build, with the
earlier unweighted figure given beside it where the reading changed. Every deviation made while building this — the DWS
self-employment and recall-rule fixes, the redefined G6D, and the
rate-measure-leads-share-measure interpretation decision — is recorded with
its reasoning and commit in the Deviations log of
`docs/superpowers/plans/2026-09-23-deep-history-phase-2.md`; the numbers below
are computed under those corrected definitions, not the ones the plan started
with.

**Gate G4 passed in every coding block**
(`occ1990dd_bridge_check.csv`): chained-vs-direct score correlation is
r = 0.993 (2003–2010, n=315 codes), r = 0.994 (2011–2019, n=315), and
r = 0.997 (2020–2026, n=293) — all comfortably above the 0.8 threshold, so
every detailed-level and rollup file below was written. **This is a lower
bound on the chain's error for 1983–2002 only**: no direct CPS-to-SOC route
exists for the 1980/1990 Census occupation vintages, so the bridge's fitness
for the 1983–2002 span — which is exactly the stretch this phase exists to
reach, including the 1990–91 downturn — is unmeasured, not merely
unfavorable.

**Detailed occupations (`occ1990dd`, 333 codes, 1983–2026).** The cycle
decomposition (`composition_cycle_decomposition_cps_detailed.csv`, `run ==
"headline"`, n=36 periods after excluding the five non-COVID seam periods including `2024_2025`; measured 2026-12-02, each period's r weighted by
the occupations' start-of-period CPS employment) gives `composition_net_change`
an intercept of +0.133 (p < 0.0001), `unemployment_change` +0.035
(p = 0.029, significant), and `ai_era` −0.043 (p = 0.407, not significant),
R² = 0.146. Unweighted these were +0.078, +0.022 (p = 0.148) and +0.001
(p = 0.984). Per the spec's pre-written reading, **a positive, significant
intercept (nominal p, over autocorrelated periods) across 1983–2026 means the general demand-type mechanism holds at
occupation grain, across the three downturns this span covers, not only at
sector or ten-group aggregation** — with the reliability caveat below
attached to how much confidence that intercept can carry. Weighted, the
cyclical term also clears significance at this grain, in the same direction
as at sector level (+0.136 there); the AI-era term does not.

The era comparison (`composition_model_era_comparison_cps_detailed.csv`,
`run == "headline"`, `composition_net_change`): pre-AI mean r = +0.125
(n=33 periods, 19 individually significant), AI-era mean r = +0.094 (n=3
periods, 2 significant), difference −0.031, Welch p = 0.604 — not
distinguishable from zero. The pre-AI mean falls in the upper part of the
spec's expected +0.05 to +0.15 range (unweighted it was +0.073, at the
bottom). The `noise_corrected` view turns slightly positive (+0.337 pre-AI over 29 periods against +0.377 over 2 AI-era periods, difference +0.040, Welch p = 0.609), and both differences are indistinguishable from zero. The AI-era result is still
read as the spec requires: **3 clean periods (4 total including the `2024_2025` break), no AI-specific claim at this level,
whatever the sign.**

Neither grain returned the null the "detailed null, rollup positive" reading
anticipates — the detailed intercept above is itself significant and
positive — so that specific contingency does not apply here; instead both
grains agree in direction, which is a milder form of the same result
(below).

**22-major rollup, same microdata, 1983–2026.** Cycle decomposition
(`composition_cycle_decomposition_cps_major.csv`, n=41 periods, weighted by
the rollup's start-of-period employment):
`composition_net_change` intercept +0.361 (p < 0.0001), `unemployment_change`
+0.021 (p = 0.686), `ai_era` −0.136 (p = 0.377). Era comparison
(`composition_model_era_comparison_cps_major.csv`): pre-AI mean r = +0.342
(n=37, 14 significant), AI-era mean r = +0.224 (n=4, 1 significant),
difference −0.118, Welch p = 0.472 — again not distinguishable from zero.
Unweighted: intercept +0.277, era means +0.271 and +0.142, Welch p = 0.346.
The rollup's intercept is larger than the detailed intercept (+0.361 vs.
+0.133), built from the *same* microdata and the same demand-type labels; the
two grains differ in n, so the sizes are not compared beyond direction —
consistent with `docs/charts/composition_model_signal_over_time_occupation.md`'s
already-documented pattern that sector- or group-level aggregation raises r
by averaging away occupation-level idiosyncratic noise rather than by adding
information. Read the two intercepts as confirming the same mechanism at two
resolutions, not as a contradiction.

**Reliability, weighted the same way as the fit, matches the spec's own
estimate.** Median reliability across all 43 periods is **0.206**
(`cps_detailed_reliability.csv`, `reliability`, employment-weighted to match
the weighted fit), just above the top of the spec's pre-written estimate of
~0.1–0.2, and 3 of the 43 periods are at or below zero. Each corrected r uses
the reliability of the units in its own correlation rather than this all-units
figure, and `r_corrected = r_raw / sqrt(reliability)` is undefined where that
is ≤ 0 or the result reaches ±1: 17 of the 172 period/score rows in the full
(`seams_included`) view have no corrected r — 16 in four periods (1987→88,
1988→89, 1996→97, 2025→26) whose units' reliability is at or below zero, and
one (2016→17, `composition_net_change`) whose corrected value would exceed 1.
The raw/corrected bracket the spec named as the only noise handling is
therefore available for 155 of 172 rows. Unweighted, median reliability was
**0.005** and the bracket covered only 83 of 172 rows: the sampling noise sits
mostly in the small occupations, which an unweighted reliability counts as
heavily as large ones. About four-fifths of the employment-weighted
year-over-year growth variance is still sampling noise, so the 1-year bracket stays
wide. **Rolling 3- and 4-year cumulative windows (`cps_detailed_multi_year_correlations.csv`, measured 2026-12-02)** directly resolve that noise across *all* decades without changing the 1-year headline:
- **3-year windows:** clean pre-AI median reliability rises to **0.684** (`all_employed`, n = 23 windows; `composition_net_change` median r = +0.233, `net_employment_change` +0.171) and **0.676** (`wage_salary`, n = 23; median r = +0.267 and +0.184). Over `2022→2025`, `wage_salary` reliability is **0.712**, with `composition_net_change` r = +0.177 (p = 0.006, n = 239) and `net_employment_change` r = +0.164 (p = 0.011).
- **4-year windows:** clean pre-AI median reliability reaches **0.785** (`all_employed`, n = 19; median r = +0.288 and +0.175) and **0.773** (`wage_salary`, n = 19; median r = +0.306 and +0.201). Over `2022→2026`, `wage_salary` reliability is **0.740**, with `composition_net_change` r = +0.148 (p = 0.026, n = 225) and `net_employment_change` r = +0.133 (p = 0.046).

The eligibility-cutoff sweep (`cps_detailed_eligibility_sweep.csv`,
`composition_net_change`, pre-AI mean r) ranges from **+0.122** (no cutoff)
to **+0.139** (10% RSE cutoff), with the headline 20% cutoff at +0.125 and
the fixed-set sensitivity at +0.132 — all inside the spec's expected +0.05
to +0.15 band, and none reversing sign. Unweighted the range was +0.053 to
+0.112; weighting narrows it, because the cutoff mostly admits or removes
small occupations that the weights already discount.

**Seams.** Of the five non-COVID excluded seam periods
(`cps_detailed_seam_breaks.csv`), two show score-blind anomalies: the `2002→2003` classification-change seam
carries a median |growth| of 0.169 (`observed_growth_variance = 17.25`) against an ordinary-period median of
0.067 (`0.0155` variance), and `2024→2025` carries a median |growth| of 0.080 with `observed_growth_variance = 0.0621` (4.0× the 43-period median and >2× COVID, reflecting Jan 2025 NAICS-2022 industry coding, Vintage 2024 population controls, and the 2025 sample redesign). The remaining three (`1991→92` at 0.065, `1993→94` at 0.065, and `2010→11` at 0.070) stay excluded per the pre-pinned choice.

**Displaced Worker Supplement at the Dorn partition (~25 groups, 21 surveys,
1984–2024).** Per the user's decision, interpretation leads with the
size-free rate measure rather than the share measure
(`composition_model_displacement_validation_detailed.csv`,
`tenure_class == "all_tenures"`, `measure == "rate"`; measured 2026-12-01,
each survey's r weighted by group employment, n = 24–25 groups per survey):
the composition model's per-survey Pearson r has a median of **+0.494** (range
+0.357 to +0.639), positive in all 21 surveys, and 18 of 21 clear the spec's
equal-weight n≈25 threshold of r ≈ 0.40. Unweighted only 1 of 21 did, so the
result rests on how weight is spread across the largest groups, which the
nominal p does not adjust for; no leave-one-group-out range has been computed
for the rate measure. The dynamic
model's rate correlation has a median of **+0.006** (range −0.299 to +0.223),
positive in 12 of 21 surveys and significant in none. Unweighted, composition's
median was +0.319 with 1 of 21 significant, and the dynamic model's −0.036 with
7 of 21 positive. Per the spec's rule, the surveys repeat one fixed predicted
vector against overlapping recall windows, so the tally is noted, not pooled —
it is not cumulative evidence.

The share measure tells a different story once checked against a
group-size-only benchmark added during execution (see the Deviations log):
composition's share correlation (median r = +0.899) is essentially
indistinguishable from the benchmark of a group's plain employment share
alone predicting its displacement share (median r = +0.905) — **the share
test at this partition mostly measures group size, not the demand-type
model.** The same comparison at the coarser ten-group DWS partition
(`composition_model_displacement_size_benchmark.csv`) shows the model
trailing the size benchmark by more here (composition 0.387 vs 0.752) than
at the Dorn partition above (0.899 vs 0.905), which is why the rate measure,
where the benchmark does not apply, is the informative test here rather than
the share result.

One definitional break is disclosed rather than patched: the DWRECALL
recall-expectation exclusion (added to fix gate G3) does not exist before the
1994 survey, so the 1992→1994 boundary carries a method change that cannot be
applied before 1994. It is sized for the first two surveys with DWRECALL:
`measure_recall_rule_impact` shows the rule removes 4.24% of recall-included
all-tenures weight in 1994 and 4.66% in 1996, about 2.5x the all-tenures
total's sampling RSE (~1.7–1.8%, computed from `seeds/dws_detailed_panel.csv`).
The removal concentrates in construction, farming and production (see the
Deviations log in `docs/superpowers/plans/2026-09-23-deep-history-phase-2.md`),
so pre-1994 surveys' group mix is not strictly comparable. Per-survey
correlations are never pooled, which limits the effect but does not remove
it.

**Composition-stability proxy at this grain** is in
`occ1990dd_composition_stability.csv`, following the same method as the
ten-group instrument's `sector_composition_stability.csv`, naming the
`occ1990dd` codes where carrying 2025 O\*NET labels back to 1983 is least
defensible directly, rather than inferring it from sector shares. 41 of the
328 mapped codes carry a `stable_share` of exactly zero — none of their 2022
OEWS-anchored SOC weight sits in a detailed occupation OEWS already
published in 1999. The measure joins SOC 2018 codes against the 1999 file,
so a zero means the code did not survive the SOC revisions, not necessarily
that the work is new — it flags both genuinely new occupations and
long-standing ones that were renumbered or split. Examples include computer
occupations (`occ1990dd` 64 — database administrators, computer systems
analysts, web developers, and the other titles the ~3% SOC-2018
computer-code renumbering survivorship figure above already documents
independently), physicians and surgeons (84), registered nurses and nurse
practitioners (95), and dentists (85) — the same
occupations flagged as least stable at sector grain (SOC 15 Computer and
Mathematical, SOC 29 Healthcare Practitioners and Technical), now named
individually rather than only bounded by sector share.

**Bottom line, read against the asymmetric rule strengthened for this grain:**
the detailed-occupation cycle decomposition returns a significant, positive
intercept across three downturns and 43 years of the most anachronism- and
noise-exposed test this project runs, with a significant cyclical term
alongside it — read as evidence the general mechanism is not an artifact of
sector aggregation, at a measured reliability (median 0.206) that leaves most
year-over-year variance as noise. The era and AI-specific results at both
detailed and rollup grain are null (Welch p = 0.30 and 0.47), which under this
project's asymmetric rule is uninformative, not disconfirming — at n=4 AI-era
periods, no result at this grain could have supported an AI-specific claim
regardless of sign. The displacement validation, led by the rate measure,
shows a uniformly positive composition signal that clears the equal-weight
threshold in 18 of 21 surveys once weighted (median +0.494; 1 of 21
unweighted, and with no leave-one-group-out range) against a dynamic-model
signal centred on zero (median +0.006, none significant); the difference
between the two models is not tested. The share measure at the same partition
is shown to mostly recover group size rather than the model. Because the
predicted vector is the same model score applied to every survey year, and
consecutive surveys share overlapping recall windows, the 21 surveys are not
21 independent tests of the model, and the tally cannot be pooled into a
stronger significance claim than any single survey already carries.

## Composition Forecast (conditional projection to 2030)

**Read this first.**
- **Both instruments now agree in sign once CPS's `2002→03` and `2024→25` breaks are excluded, though only OEWS's `β_AI` is significant.** OEWS estimates `β_AI = +1.058` (`p = 0.0001`, HAC `p < 0.0001`); CPS estimates `+0.365` (`p = 0.58`, HAC `p = 0.27`), an honest null identified on just two clean AI-era periods (`2022→23`, `2023→24`).
- **OEWS's `β_AI` leans heavily on an unmodeled pre-AI secular trend and one 68%-leverage sector.** Adding a linear time trend (`+0.0057/yr`, HAC `p = 0.0001`) cuts pre-AI rolling-origin OOS RMSE by 34% (`0.0440 → 0.0289`) and reduces OEWS `β_AI` to `+0.282` (`p = 0.15`, HAC `p = 0.10`). Dropping Office and Administrative Support (`without_soc_43`) halves OEWS `β_AI` to `+0.560` (`p = 0.20`, HAC `p = 0.046`).
- **The AI term is an extrapolation on both.** It is applied at about four times the highest adoption it was estimated on, and the projected OEWS 2030 slope (`0.51` to `0.65`) lies above every historical year (`0.186` max).

`forecast_composition.py` projects how the sector composition of employment would shift to 2030 under three assumptions. The score's historical structural and cyclical sorting continues. The AI-era change in that sorting, estimated from three OEWS periods and two clean CPS periods, keeps scaling linearly with BTOS adoption. And the stated unemployment and adoption scenarios hold.

It is a **conditional projection, not a displacement prediction**:
- The dynamic model is used unchanged.
- Total employment is held at its start level, so only shares move.
- Occupation figures are an allocation of sector change.

Design: `docs/superpowers/specs/2026-10-02-decomposed-slope-forecast-design.md`.

### Why a slope, not a correlation

The sector-level evidence above is a correlation. A correlation says the score and employment growth line up, but not *how much* growth a unit of score buys, which is what a projection needs. The projection therefore rewrites the cycle decomposition of [Result: the signal is general, cyclical, and AI adds to it](#result-the-signal-is-general-cyclical-and-ai-adds-to-it) in slope units.

### Method

1. **Stage 1, per year.** Across the 22 SOC major sectors, regress `relative_growth_s,t = growth_s,t − total_growth_t` on the sector score (the employment-weighted mean of `net_employment_change`), weighting each sector by its start-year employment. The slope `β_t` is that year's share growth per unit of score.
2. **Stage 2, across years.** Weighted least squares (weights `1/se²`) of `β_t = β_structural + β_cycle·ΔU_t + β_AI·A_t`, reporting both standard WLS inference and Bartlett-kernel Newey-West HAC inference (`max_lags = 2`, matching OEWS's 6-panel / 3-year overlap).
   - `ΔU_t` is the change in the annual unemployment rate (`LNS14000000`).
   - `A_t` is AI adoption from the Census Business Trends and Outlook Survey (the logistic fit's annual mean), and is zero for periods ending in 2022 or earlier.
   - COVID periods are excluded, as in `decompose_fit_strength`. So are the two OEWS SOC-revision level breaks (`2009→10`, `2018→19`), CPS's `2002→03` occupation classification break and `2024→25` break (Jan 2025 NAICS-2022 industry classification, Vintage 2024 population controls, and 2025 sample redesign), and CPS's partial terminal year (`2025→26`), all reinstated in the `with_excluded_periods` sensitivity row. Earlier minor CPS seams (`1991→92`, `1993→94`, `2010→11`) remain included.
   - Sensitivity specifications also fit `(1, ΔU_t, end_year − 2000, A_t)` (`with_time_trend`), drop the 68%-leverage sector `43` (`without_soc_43`), and evaluate CPS on its OEWS-comparable `wage_salary` rollup (`cps_major_rollup_trends_wage_salary.csv`).
   - `forecast_stage2_oos_backtest.csv` runs an expanding-window pre-AI (`end_year <= 2022`) 1-step-ahead OOS backtest comparing `flat`, `trend`, and `naive_lag1`.
3. **Stage 3, scenarios.** `β_y` for each future year under two unemployment paths, each combined with every accepted adoption fit:
   - steady (ΔU = 0);
   - mild recession (+1.5 pp in 2027, then −0.75 pp in each of 2028 and 2029).
4. **Stage 4, projection.** `share_s(y+1) = share_s(y)·(1 + β_y·score_s)`, renormalised.

Each instrument is estimated on its own history and drives its own projection; the two are never spliced:
- **OEWS:** sector totals 1999–2025, projected from May 2025.
- **CPS:** estimated on the 22-sector rollup 1983–2025, projected from the CPS A-19 monthly panel (November 2026). A-19 is a different CPS product from the rollup. Their 2025 sector shares (the mean of the panel's eleven 2025 months, October absent, against the rollup's 2025 annual average) differ by 0.10 pp on average and by at most 0.37 pp (Computer and Mathematical), n = 22 sectors. Measured 2026-12-05 from `cps_a19_panel.csv` and `cps_major_rollup_trends.csv`. The CPS rollup's partial-year exclusion (the 2025→26 period, "2026 averages 8 months") comes from the IPUMS detailed panel, which holds eight 2026 months, not from A-19, which holds eleven.

### Stage 2 result: same-sign AI terms once CPS breaks are excluded, with secular trend explaining most of OEWS's gap

Measured 2026-12-02 from `forecast_slope_decomposition.csv`, main specification, logistic adoption backfill, Stage 1 slopes weighted by start-year sector employment:

| Instrument | β_structural | β_cycle | β_AI (std SE / p; HAC SE / p) | n periods | R² |
|---|---|---|---|---:|---:|
| OEWS 1999–2025 | +0.0569 (p < 0.0001) | +0.0045 (p = 0.64) | **+1.0577** (0.2105 / 0.0001; HAC 0.1825 / < 0.0001) | 22 | 0.604 |
| CPS rollup 1983–2025 | +0.0793 (p < 0.0001) | −0.0092 (p = 0.52) | +0.3647 (0.6450 / 0.58; HAC 0.3240 / 0.27) | 38 | 0.018 |

The figures published before weighting (measured 2026-10-02, unweighted Stage 1 slopes) were: OEWS β_cycle +0.0523 (p < 0.0001) and β_AI +0.6666 (p = 0.0016); CPS β_AI −1.0684 (p = 0.039).

Sensitivity of β_AI (same file):

| Instrument | Specification | β_AI | p | p (HAC) | R² |
|---|---|---:|---:|---:|---:|
| OEWS | excluded periods included (n = 24) | +1.0491 | 0.0001 | < 0.0001 | 0.564 |
| OEWS | `with_time_trend` (`trend = +0.0057/yr`, HAC p = 0.0001) | +0.2824 | 0.15 | 0.10 | 0.860 |
| OEWS | `without_soc_43` (drops Office/Admin) | +0.5601 | 0.20 | 0.046 | 0.738 |
| OEWS | linear adoption backfill | +0.9505 | 0.0001 | < 0.0001 | 0.589 |
| OEWS | Gompertz adoption backfill | +1.0252 | 0.0001 | < 0.0001 | 0.597 |
| CPS | excluded periods included (n = 41, incl. `2002→03`, `2024→25`, `2025→26`) | −0.3642 | 0.12 | 0.0056 | 0.085 |
| CPS | `with_time_trend` (`trend = +0.0014/yr`, HAC p = 0.041) | −0.1048 | 0.88 | 0.74 | 0.107 |
| CPS | `without_soc_43` (drops Office/Admin) | −0.4101 | 0.80 | 0.37 | 0.073 |
| CPS | `wage_salary` universe (n = 38) | +0.5561 | 0.38 | 0.14 | 0.042 |
| CPS | linear adoption backfill | +0.2578 | 0.68 | 0.40 | 0.014 |
| CPS | Gompertz adoption backfill | +0.3375 | 0.61 | 0.31 | 0.017 |

Pre-AI rolling-origin OOS backtest (`forecast_stage2_oos_backtest.csv`, 1-step-ahead):
- **OEWS (`2011–2022`, n = 9):** `flat` RMSE `0.0440` vs. `trend` RMSE `0.0289` (−34%) vs. `naive_lag1` RMSE `0.0253`.
- **CPS (`1994–2022`, n = 26):** `flat` RMSE `0.0690` vs. `trend` RMSE `0.0683` vs. `naive_lag1` RMSE `0.0879`.

Raw slopes from `forecast_period_slopes.csv`, COVID and excluded periods left out:
- **OEWS:** the mean slope is 0.055 over 19 pre-2023 periods and 0.175 over 3 AI-era periods (0.165, 0.186, 0.176).
- **CPS:** the mean slope is 0.088 over 36 pre-2023 included periods and 0.102 over 2 clean AI-era periods (`2022→23` at `0.141`, `2023→24` at `0.062`; `2024→25` is `−0.104`, excluded).

What follows from these numbers:

- **The structural term is positive and significant on both instruments.** In ordinary years, sectors the model scores as absorbing labor gain share. This agrees with the composition model's non-cyclical baseline.
- **The cycle term is significant on neither instrument** in `main`, though it becomes positive and significant on OEWS once the time trend or SOC-43 exclusion is accounted for (`with_time_trend` `β_cycle = +0.0249`, `p = 0.0019`, HAC `p = 0.0005`).
- **Excluding the `2024→25` CPS break resolves the apparent opposite-sign puzzle.** Reinstating `2024→25` pulls CPS `β_AI` negative (`−0.3642`), whereas excluding it leaves CPS `β_AI` positive (`+0.3647` `all_employed`, `+0.5561` `wage_salary`) and statistically indistinguishable from zero.
- **Most of OEWS's `β_AI` reflects a pre-AI secular upward trend** (`+0.0057/yr`) already present from 2000 to 2022 (`R²` jumps from `0.604` to `0.860`, and pre-AI OOS RMSE falls 34%). Neither instrument can yet isolate a sharp AI-era acceleration cleanly on 2–3 years of data.

### Adoption driver

`btos_adoption.py` combines BTOS Question 7 across the two wordings, using a fitted multiplicative splice. No period carries both wordings: the old series ends 2025-08-10 and the new one begins 2025-11-16 (`btos_ai_use.csv`). The splice is therefore identified only by each growth form's continuity across that gap, and the multiplier's spread across forms (0.560 to 0.631) shows how much it depends on the form. This matters because the 2023–2025 values of `A_t`, which alone identify β_AI, come from the rescaled old-wording points. Measured 2026-10-02 from `btos_adoption_fits.csv`:

| Fit | Splice multiplier | 2025-12 | 2030-12 | Status |
|---|---:|---:|---:|---|
| Linear | 0.560 | 17.9% | 45.5% | accepted |
| Logistic | 0.631 | 17.0% | 58.1% | accepted |
| Gompertz | 0.613 | 17.3% | 56.4% | accepted (ceiling at its 100% bound) |
| Exponential | 0.630 | — | 159% | rejected |

The Stage 2 estimation periods reach an annual adoption of 0.14 at most (2025). On 2030 annual means, the accepted fits reach 0.43 (linear), 0.53 (Gompertz) and 0.56 (logistic), which is 3.05 to 3.95 times higher. On December 2030 values, it is 3.2 to 4.1 times higher.

So the projected steady-scenario 2030 slope (from `slope_path`, measured 2026-12-02) is:
- **OEWS:** 0.51 to 0.65, above every included historical year (maximum 0.186, 2023→24; pre-AI maximum 0.122, 2008→09).
- **CPS:** 0.24 to 0.28, also above every included historical CPS year (pre-AI maximum 0.216 in 2008→09).

Both `main` projections run above the historical range of slopes they were estimated from.

### Projected 2030 shifts

Measured 2026-12-05 from `forecast_sector_paths.csv` and `forecast_sector_stability.csv`. Reference scenario: steady unemployment, logistic adoption. n = 22 sectors.
- **Band:** the 5th–95th percentile over 2,000 bootstrap resamples of Stage 2 periods. Replicates that could not identify β_AI were skipped (95 OEWS, 257 CPS), which narrows the band.
- **LOO:** the range across leave-one-period-out refits.

| Sector | OEWS change (band; LOO) | CPS change, raw start (band; LOO) | CPS change, seasonally adjusted start |
|---|---|---|---:|
| Office and Administrative Support | −4.47 (−7.17, −3.78; −6.07 to −4.12) | −1.78 (−4.34, +0.40; −4.00 to −0.11) | −1.79 |
| Healthcare Practitioners and Technical | +1.44 (+1.18, +2.70; +1.31 to +2.13) | +0.55 (−0.11, +1.52; +0.03 to +1.37) | +0.56 |
| Management | +0.99 (+0.82, +1.74; +0.90 to +1.41) | +0.64 (−0.14, +1.68; +0.04 to +1.53) | +0.64 |
| Sales and Related | −0.61 (−1.24, −0.49; −0.95 to −0.55) | −0.31 (−0.89, +0.06; −0.80 to −0.02) | −0.31 |

All values are percentage points. OEWS runs May 2025 → May 2030 and CPS runs November 2026 → December 2030. The CPS raw start is the primary result; the seasonally adjusted start divides each sector's November 2026 share by its November seasonal factor (`cps_seasonal_factors.csv`) and renormalises. Bands and LOO ranges are given for the raw start only. The comparison bounds the seasonal effect on the start level; it is not a robustness test, because only the start shares change and the slopes are fitted before either start exists, so similar projected changes follow by construction. Across the 22 sectors the largest absolute raw-versus-adjusted gap in projected change is 0.009 pp (Office and Administrative Support, −1.780 raw against −1.788 adjusted) and the median is 0.001 pp. The 2030 share gap is larger, up to 0.161 pp (Education, Training, and Library), because it carries the start-share adjustment through almost unchanged (see `docs/charts/forecast_cps_start_basis.md`). Measured 2026-12-05 from `forecast_sector_paths.csv` (`instrument == "cps"`, steady, logistic, `as_of` 2026-11 and 2030-12, both `start_basis` values, n = 22 sectors). Because the horizons, employment bases and sector mapping differ, **only the signs are comparable across instruments, not the magnitudes.**

- **The bands describe one result, not 22.** Every sector's projection is the same slope path multiplied by its fixed score, then renormalised. On OEWS the band excludes zero for 20 of 22 sectors; the exceptions are Farming, Fishing, and Forestry (projected change +0.0003 pp) and Business and Financial Operations (+0.047 pp, band −0.039 to +0.051), whose scores sit near the employment-weighted mean. On CPS (raw start) it excludes zero for 0 of 22, honestly reflecting that CPS `β_AI` (`p = 0.58`) is not established.
- **Leave-one-period-out keeps each sector's sign on OEWS for 21 of 22 sectors and on CPS for 22 of 22 sectors.** The OEWS exception is Farming, Fishing, and Forestry (range −0.0018 to +0.0006 pp, around a point estimate of +0.0003). On CPS, dropping any single period leaves Office and Administrative Support negative (−4.00 to −0.11 pp around −1.78 pp), because the positive structural baseline (`+0.079`) keeps the projected slope positive across LOO refits even when `β_AI` varies.
- **Scenario choice moves sizes, not signs.** Across the six scenario combinations, Office and Administrative Support changes by −3.83 to −4.47 pp on OEWS and −1.55 to −1.78 pp on CPS (raw start). The recession scenario barely moves the 2030 end-point because its unemployment changes sum to zero over 2027–2029.

Allocated to occupations (OEWS only, 770 occupations), the share of scored employment in Bounded-dominant occupations is 66.93%, 66.45% or 66.25% by May 2030 (linear, Gompertz, logistic), against 70.44% in May 2025. This happens because Bounded-dominant occupations are concentrated in sectors the OEWS projection shrinks. The allocation shows no movement of workers between occupations.

**Reading.**
- **Under OEWS's `main` estimate,** the projection lowers Office and Administrative Support's employment share by about 4.5 points by 2030, with total employment held fixed.
- **Under CPS's `main` estimate,** it moves every sector in the **same direction** (lowering Office and Administrative Support by ~1.8 points), though the 90% bootstrap band crosses zero for all 22 sectors because `β_AI` rests on two clean AI-era years.

Both outcomes remain conditional on `β_AI` being linear in BTOS adoption and extrapolated 3–4× beyond its estimation range, and OEWS's large `β_AI` shrinks sharply when its pre-AI secular trend (`+0.0057/yr`) is controlled for (`+1.058 → +0.282`).

### Limitations

- **β_AI rests on 2–3 AI-era periods per instrument** (3 on OEWS, 2 on CPS after excluding `2024→25`). On both instruments one of them (`2022→23`) overlaps post-COVID rehiring. The AI effect is assumed linear in adoption.
- **Adoption is extrapolated** three to four times beyond its estimation range, and both `main` projected 2030 slopes lie above their historical ranges.
- **OEWS's 6-panel / 3-year pooling** creates strong serial correlation (`ρ₁ = +0.935` on `β_t`); the `with_time_trend` sensitivity shows most of OEWS's apparent AI jump fits a pre-AI secular trend.
- **Scores are fixed** at the 2025 penetration pattern.
- **Occupation figures are an allocation** of sector change. While rolling 3–4 year CPS windows (`cps_detailed_multi_year_correlations.csv`) do show a modest positive occupation-level correlation (`r = +0.13` to `+0.18`), no annual BLS occupation-level signal is strong enough to forecast individual occupations directly.

## Share-Change Model Comparison

**Read this first.**
- **No static index predicts much of occupational share change out of sample.** The top static candidates reach a mean out-of-sample R² of +0.0145 on OEWS occupations (`routine_task_intensity`; its paired difference from the composition model spans zero, and its interval overlaps Frey–Osborne's) and +0.0131 on CPS detailed occupations (`composition_net_change`). The two instruments are read separately. Measured 2026-12-07 from `model_comparison_ranking.csv` and `model_comparison_paired.csv`.
- **The two occupation levels do not agree on a best single model.** On OEWS occupations, a unit's own previous-year growth (`persistence`, +0.1786) beats every static index by an order of magnitude. Persistence re-reads each unit's own history every period and is scored on a slightly smaller set of units (coverage 90.5%, against 93.3–94.7% for the static indices), so this does not say any index's ordering is wrong. On CPS detailed occupations, `persistence` ranks last (−0.0281) and the composition model ranks first. Among static indices, Autor–Dorn routine task intensity, Frey–Osborne computerisation and the composition model sit close together at both levels. On OEWS occupations their paired intervals against the composition model all span zero; on CPS detailed occupations, on this history, the composition model leads Frey–Osborne on both metrics and RTI on signed r only.
- **As orderings, the composition score and routine task intensity are only partly collinear.** In one period's units their weighted correlation is −0.349 on OEWS occupations and −0.328 on CPS detailed occupations (the partial-year `2025→26`, 232 units), about 11–12% shared variance. That describes how the orderings relate, not what they predict. Whether the taxonomy carries predictive information RTI does not is untested until the layered stage; on OEWS occupations the two are not separable in the paired test.

`model_comparison.py` (the `compare` stage) ranks models of year-over-year change in employment share at four levels:
- 22 OEWS sectors;
- about 690 harmonized OEWS occupations;
- the ten CPS occupation groups;
- about 275 CPS detailed (`occ1990dd`) occupations.

Each candidate is scored on the same target, periods, weights and exclusions the project already uses for its own scores. The levels are reported side by side and never pooled. Design: `docs/superpowers/specs/2026-12-07-share-change-model-comparison-design.md`. This is the first of two stages. The second (approach B in the design) layers the models in one multivariate regression per period. Only that stage can say whether one model's signal survives another's.

The stage reproduces the existing era tables exactly as one row of its own output, and it raises an error if a reproduction fails. For example, at sector level the dynamic model's mean signed r is +0.278 pre-2022 (21 periods) and +0.660 in the AI era (3 periods). The composition model's is +0.235 and +0.450. These are the values in `composition_model_era_comparison.csv` ([Result: the signal is general, cyclical, and AI adds to it](#result-the-signal-is-general-cyclical-and-ai-adds-to-it)). Measured 2026-12-07 from `model_comparison_ranking.csv`. The sector-level dynamic signal rests heavily on one sector, Office and Administrative Support; see [Leave-one-sector-out jackknife](#leave-one-sector-out-jackknife).

### Method

- **Target.** Within each period, a unit's growth minus the employment-weighted mean growth of the units scored. This is the change in share among those units. The score is demeaned the same way, which leaves the weighted r unchanged.
- **Mean out-of-sample R² (the ranking metric).** For each period, one weighted least-squares slope through the origin is fitted on all earlier non-excluded periods, with at least five required, and used to predict that period's target. R² is `1 − Σw(y − b·x)² / Σw y²`, with w the start-of-period employment. Zero is the constant-share benchmark, which predicts no change. A negative value means the past slope did worse than no change.
- **The out-of-sample slope is fitted freely, so this metric ignores the declared sign.** A wrong-signed index that is consistently wrong-signed still earns a positive R², because the slope learns the sign. Mean signed r (Fisher-z average of declared sign × weighted r) is shown beside it for that reason. A candidate's declared sign was fixed in code before scoring.
- **Intervals.** 90% moving-block bootstrap (block length 3, 2,000 draws) over the chronological vector of per-period values. They describe how stable a candidate's predictive power is from year to year, given its fixed score vector. They do not cover uncertainty in the scores themselves, such as the LLM classification behind the project's own models.
- **Exclusions.** COVID periods (`2019→20`, `2020→21`) are excluded at every level. At CPS detailed, the coding seams `1991→92`, `1993→94`, `2002→03`, `2010→11` and `2024→25` are also excluded. Excluded periods are neither scored nor used to train.
- **Seams that are scored.** At the OEWS levels the SOC revision seams `2009→10` and `2018→19` are scored, not excluded. Share change there includes reclassification, which also enters the next period's `persistence` and `trailing_trend` predictors. The CPS groups span the series' two comparability breaks, January 2000 and January 2003 (see `docs/charts/composition_model_signal_over_time_cps.md`).
- **Era split.** The pre-AI and AI eras follow `composition_era_validation.is_ai_era`. The AI era has 3 periods at OEWS levels and CPS detailed and 4 at the CPS groups. CPS detailed's three are `2022→23`, `2023→24` and the partial-year `2025→26` (eight months, 232 units). The CPS groups keep `2024→25`, which the forecast section excludes as a classification break.

### Candidates, and what is missing

- **Own scores:** the dynamic model (`net_employment_change`, +), the composition model (`composition_net_change`, +), rebound-adjusted exposure (`occupation_exposure`, −) and observed AI coverage (`observed_exposure`, −).
- **Published indices:**
  - Autor–Dorn routine task intensity (RTI, −), abstract task content (+) and offshorability (−);
  - Frey–Osborne (2017) probability of computerisation (−);
  - Felten–Raj–Seamans AI occupational exposure (AIOE, −);
  - Eloundou et al. GPT exposure (−);
  - the log 2022 OEWS median wage (+).
- **Webb (2020) software and robot exposure could not be obtained.** The author's site offers the scores only through a mailing-list sign-up, and no public copy was found (searched 2026-12-07). The two candidates are registered but absent from every table below. Robot exposure in particular is a missing automation benchmark.
- **Naive benchmarks:**
  - `persistence`: a unit's own growth in the previous period;
  - `trailing_trend`: its mean growth over the previous five;
  - `constant_share`: R² = 0 by construction, and no r.
- **Persistence and trailing trend are not the same kind of model as the static indices.** They re-read each unit's own recent history every period, so they can capture anything that carries over from one year to the next. That includes real momentum, survey-design carry-over and reclassification drift. A static index is one fixed vector, so it can explain only the part of share change that lines up with a single cross-occupation ordering. A benchmark beating an index therefore says that recent history predicts next year better than a fixed ordering does. It does not say the index's ordering is wrong, and the two can be complements, which is a stage-2 question.
- **`cyclical_beta` is a macro benchmark that is not ranked or paired.** It multiplies each unit's historical sensitivity to unemployment by the period's *realised* change in unemployment, which no static score knows in advance. It is shown below the divider on the ranking chart.
- **Coverage (`coverage_share`) is unit-level, and an external index's coverage is not comparable across levels.** It is the share of the level's eligible start employment held by units with a score in that period, averaged over scored periods. A unit counts as scored when at least one of its members has a value, because a unit's score is renormalised over its scored members; it is not the share of member occupations an index scores.
  - At the OEWS levels, SOC indices are left-joined onto the occupations the model reports carry, so their coverage is bounded by that set. At OEWS occupation level, every static candidate covers 93.3% to 94.7% of eligible start employment, Frey–Osborne lowest.
  - At CPS detailed, they are outer-joined onto the SOC scores before the `occ1990dd` bridge, and every static candidate scores 100% of the eligible, labelled units. That does not mean every member occupation is scored. Measured 2026-12-07 as the share of 2022 OEWS employment (`bls_trends.csv` `TOT_EMP_2022`, 830 codes) held by SOC codes with a non-null value in the SOC candidate table, the SOC-keyed external indices score 91.1% (Frey–Osborne, 763 codes), 92.8% (GPT exposure, 771) and 92.9% (AIOE, 771); the remaining members drop out of their units' renormalised means.
  - Every static candidate clears the 80% coverage gate at every level. The benchmarks' lower figures come mostly from warm-up, not missing units: they cannot exist until enough prior periods have passed, and those early periods enter the average at zero coverage. `trailing_trend` (82.0% at OEWS occupation level) clears the gate narrowly on that average; it has 3 warm-up periods of 24, and its mean over the 21 periods it scores is 93.7%. `cyclical_beta` would fail the gate at OEWS occupation level (73.4%) and OEWS sector level (79.2%), but it is unranked in any case; it has 5 warm-up periods of 24, and over the 19 it scores its mean is 92.8% and 100% respectively. Measured 2026-12-07 from `model_comparison_period_scores.csv` (non-excluded periods).

### Ranking (all eras)

Measured 2026-12-07 from `model_comparison_ranking.csv` (`era == "all"`).
- **n:** for the static candidates, out-of-sample R² is averaged over 19 periods at both OEWS levels, 31 at CPS detailed and 36 at the CPS groups (`n_periods_oos`), and signed r over 24, 24, 36 and 41 periods (`n_periods_r`). The benchmarks need history first, so they have fewer, in the same level order (OOS / r): `persistence` 18/23, 18/23, 30/35, 35/40; `trailing_trend` 16/21, 16/21, 28/33, 33/38; `cyclical_beta` 14/19, 14/19, 26/31, 31/36.
- **Coverage:** the mean share of the level's eligible start employment the candidate scores.
- **Intervals:** 90% block-bootstrap intervals.

**OEWS occupations** (harmonized SOC, about 690 units, `1999→2000` to `2024→25`):

| Rank | Candidate | Mean OOS R² (90% interval) | Mean signed r | Coverage |
|---:|---|---|---:|---:|
| 1 | `persistence` | +0.1786 (+0.1321, +0.2311) | +0.452 | 90.5% |
| 2 | `trailing_trend` | +0.0342 (−0.0900, +0.1396) | +0.364 | 82.0% |
| 3 | `routine_task_intensity` | +0.0145 (+0.0070, +0.0208) | +0.115 | 94.3% |
| 4 | `computerisation_probability` | +0.0120 (+0.0011, +0.0199) | +0.115 | 93.3% |
| 5 | `composition_net_change` | +0.0118 (−0.0071, +0.0266) | +0.120 | 94.7% |
| 6 | `abstract_task_content` | +0.0096 (+0.0043, +0.0146) | +0.100 | 94.3% |
| 7 | `net_employment_change` | +0.0057 (−0.0020, +0.0120) | +0.090 | 94.7% |
| 8 | `offshorability` | +0.0044 (−0.0017, +0.0084) | +0.073 | 94.3% |
| 9 | `constant_share` | 0 | — | 94.7% |
| 10 | `log_median_wage_2022` | −0.0003 (−0.0096, +0.0060) | +0.065 | 94.6% |
| 11 | `gpt_exposure` | −0.0044 (−0.0119, +0.0029) | −0.004 | 94.7% |
| 12 | `observed_exposure` | −0.0050 (−0.0118, +0.0014) | −0.003 | 94.4% |
| 13 | `ai_occupational_exposure` | −0.0052 (−0.0215, +0.0110) | −0.047 | 94.6% |
| 14 | `occupation_exposure` | −0.0075 (−0.0117, −0.0034) | +0.033 | 94.7% |
| — | `cyclical_beta` (macro: unranked, not comparable; uses the period's realised unemployment change) | +0.0115 (+0.0058, +0.0211) | +0.147 | 73.4% (below the 80% gate) |

**CPS detailed occupations** (`occ1990dd`, a median of 275 units, `1983→84` to `2025→26`):

| Rank | Candidate | Mean OOS R² (90% interval) | Mean signed r | Coverage |
|---:|---|---|---:|---:|
| 1 | `composition_net_change` | +0.0131 (+0.0087, +0.0196) | +0.123 | 100.0% |
| 2 | `routine_task_intensity` | +0.0089 (+0.0056, +0.0124) | +0.095 | 100.0% |
| 3 | `computerisation_probability` | +0.0082 (+0.0036, +0.0152) | +0.103 | 100.0% |
| 4 | `net_employment_change` | +0.0077 (+0.0057, +0.0106) | +0.087 | 100.0% |
| 5 | `abstract_task_content` | +0.0049 (−0.0004, +0.0113) | +0.092 | 100.0% |
| 6 | `log_median_wage_2022` | +0.0045 (−0.0007, +0.0116) | +0.090 | 100.0% |
| 7 | `offshorability` | +0.0022 (+0.0003, +0.0047) | +0.052 | 100.0% |
| 8 | `ai_occupational_exposure` | +0.0019 (−0.0021, +0.0061) | −0.061 | 100.0% |
| 9 | `constant_share` | 0 | — | 100.0% |
| 10 | `occupation_exposure` | −0.0001 (−0.0005, +0.0003) | +0.014 | 100.0% |
| 11 | `gpt_exposure` | −0.0004 (−0.0034, +0.0023) | −0.036 | 100.0% |
| 12 | `observed_exposure` | −0.0010 (−0.0034, +0.0011) | −0.020 | 100.0% |
| 13 | `trailing_trend` | −0.0265 (−0.0547, +0.0005) | +0.039 | 91.7% |
| 14 | `persistence` | −0.0281 (−0.0755, +0.0001) | −0.039 | 97.2% |
| — | `cyclical_beta` (macro: unranked, not comparable; uses the period's realised unemployment change) | +0.0034 (+0.0006, +0.0081) | +0.049 | 86.1% |

**OEWS sectors** (22 units), listed in `mean_oos_r2` order. The `rank` column in the CSV is not shown: at 22 units rank order is not informative, and the design reports sector results only with their uncertainty, never as a league table:

| Candidate | Mean OOS R² (90% interval) | Mean signed r | Coverage |
|---|---|---:|---:|
| `persistence` | +0.3579 (+0.1602, +0.5157) | +0.742 | 95.8% |
| `net_employment_change` | +0.1271 (+0.0771, +0.1666) | +0.336 | 100.0% |
| `routine_task_intensity` | +0.0962 (+0.0484, +0.1356) | +0.288 | 100.0% |
| `computerisation_probability` | +0.0469 (−0.0212, +0.0912) | +0.255 | 100.0% |
| `composition_net_change` | +0.0347 (−0.0628, +0.1081) | +0.264 | 100.0% |
| `trailing_trend` | +0.0323 (−0.1995, +0.1987) | +0.537 | 87.5% |
| `occupation_exposure` | +0.0320 (−0.0076, +0.0675) | +0.240 | 100.0% |
| `abstract_task_content` | +0.0272 (+0.0097, +0.0441) | +0.187 | 100.0% |
| `offshorability` | +0.0081 (−0.0043, +0.0157) | +0.069 | 100.0% |
| `constant_share` | 0 | — | 100.0% |
| `observed_exposure` | −0.0171 (−0.0597, +0.0138) | +0.129 | 100.0% |
| `log_median_wage_2022` | −0.0189 (−0.0739, +0.0142) | +0.101 | 100.0% |
| `gpt_exposure` | −0.0372 (−0.0979, +0.0113) | +0.032 | 100.0% |
| `ai_occupational_exposure` | −0.0483 (−0.1282, +0.0136) | −0.021 | 100.0% |
| `cyclical_beta` (macro: unranked, not comparable; uses the period's realised unemployment change) | +0.0210 (−0.0161, +0.0630) | +0.249 | 79.2% (below the 80% gate) |

The `net_employment_change` row rests heavily on one sector, Office and Administrative Support; see [Leave-one-sector-out jackknife](#leave-one-sector-out-jackknife).

**CPS occupation groups** (10 units), listed in `mean_oos_r2` order, rank not shown for the same reason, more strongly:

| Candidate | Mean OOS R² (90% interval) | Mean signed r | Coverage |
|---|---|---:|---:|
| `computerisation_probability` | +0.2006 (+0.1234, +0.2910) | +0.501 | 100.0% |
| `composition_net_change` | +0.1835 (+0.0871, +0.2808) | +0.515 | 100.0% |
| `abstract_task_content` | +0.1382 (+0.0506, +0.2269) | +0.466 | 100.0% |
| `net_employment_change` | +0.1380 (+0.0969, +0.1991) | +0.383 | 100.0% |
| `routine_task_intensity` | +0.1342 (+0.0972, +0.1925) | +0.380 | 100.0% |
| `log_median_wage_2022` | +0.1304 (+0.0507, +0.2167) | +0.433 | 100.0% |
| `trailing_trend` | +0.0963 (−0.0066, +0.2308) | +0.452 | 92.7% |
| `persistence` | +0.0348 (−0.0774, +0.1572) | +0.400 | 97.6% |
| `ai_occupational_exposure` | +0.0286 (−0.0239, +0.0637) | −0.271 | 100.0% |
| `offshorability` | +0.0187 (+0.0040, +0.0447) | +0.153 | 100.0% |
| `occupation_exposure` | +0.0086 (−0.0062, +0.0285) | +0.129 | 100.0% |
| `constant_share` | 0 | — | 100.0% |
| `gpt_exposure` | −0.0038 (−0.0348, +0.0138) | −0.170 | 100.0% |
| `observed_exposure` | −0.0176 (−0.0315, −0.0090) | −0.012 | 100.0% |
| `cyclical_beta` (macro: unranked, not comparable; uses the period's realised unemployment change) | −0.0675 (−0.1769, +0.0206) | +0.145 | 87.8% |

The headline candidates' individually significant periods (nominal p < 0.05 on the weighted r) are counted below. Measured 2026-12-07 from `model_comparison_period_scores.csv`, non-excluded periods. At about 690 units a period, r ≈ 0.075 clears p < 0.05; at about 275, r ≈ 0.12.

| Candidate | OEWS occupations: significant (positive signed) / periods | CPS detailed: significant (positive signed) / periods |
|---|---|---|
| `composition_net_change` | 13 (13) / 24 | 21 (21) / 36 |
| `net_employment_change` | 14 (11) / 24 | 10 (10) / 36 |
| `routine_task_intensity` | 18 (17) / 24 | 11 (10) / 36 |
| `computerisation_probability` | 14 (13) / 24 | 18 (17) / 36 |
| `persistence` | 23 (23) / 23 | 7 (1) / 35 |

These are counts of nominal tests, and the tests are not independent. Each period scores the same fixed vector, and consecutive periods share employment levels, so the counts cannot be pooled into a stronger claim than a single period's test carries.

### Where the ranking and mean r disagree

Rank by mean OOS R² and rank by mean signed r agree closely overall. The Spearman correlation of the two, over the 13 ranked candidates with an r, is 0.940 (OEWS occupations), 0.857 (CPS detailed), 0.923 (OEWS sectors) and 0.846 (CPS groups). The places where they part, measured 2026-12-07 from `model_comparison_ranking.csv` (`era == "all"`):

- **OEWS occupations.** The composition model has the highest mean signed r of any static index (+0.120), but it ranks fifth by OOS R² (+0.0118), behind RTI (+0.0145, r +0.115) and Frey–Osborne (+0.0120, r +0.115). The design anticipated this. At sector level the composition model's fit strength is cyclical (see [Result: the signal is general, cyclical, and AI adds to it](#result-the-signal-is-general-cyclical-and-ai-adds-to-it)). If the same holds at occupation level, a slope learned from earlier years would under- or over-shoot in a different phase of the cycle; that is a possible reason, not a measured one. `occupation_exposure` is right-signed on average (+0.033) yet ranks last (−0.0075).
- **CPS detailed occupations.** Frey–Osborne has the second-highest r (+0.103) but ranks third, behind RTI (+0.095). `net_employment_change` ranks fourth by R² but sixth by r. `trailing_trend` is right-signed (+0.039) but has a negative R² (−0.0265).
- **OEWS sectors.** `trailing_trend` has the second-highest r (+0.537) but a mean OOS R² of only +0.0323, with an interval of −0.1995 to +0.1987.
- **CPS groups.** The composition model has the highest r (+0.515); Frey–Osborne has the higher R² (+0.2006 against +0.1835, intervals overlapping). `net_employment_change` and RTI sit fourth and fifth by R² but seventh and eighth by r. At 10 units these orderings are not informative.
- **A wrong-signed index can earn a positive R² because the slope learns the sign.** AIOE's mean signed r is negative at every level: small at the three larger levels (−0.047 OEWS occupations, −0.061 CPS detailed, −0.021 OEWS sectors) and −0.271 at the 10 CPS groups, where orderings are not informative; none of these is tested. Its positive OOS R² at CPS detailed (+0.0019, above constant share) and at the CPS groups (+0.0286) reflects that opposite-signed relationship, not support for the index as declared.

### Era split

Pre-AI against AI era, measured 2026-12-07 from `model_comparison_ranking.csv` (`era == "pre_ai"` and `era == "ai"`). **The AI era has 3 periods at both occupation levels, so its mean OOS R² carries no bootstrap interval (the file leaves it empty).** A block bootstrap over three values says nothing useful. The AI-era column is descriptive, and its rank order is not a result.

**OEWS occupations** (pre-AI 16 OOS periods and 21 r periods; AI era `2022→23` to `2024→25`, 3 periods):

| Candidate | pre-AI OOS R² (rank) | pre-AI signed r | AI-era OOS R² (rank) | AI-era signed r |
|---|---|---:|---|---:|
| `persistence` | +0.1851 (1) | +0.462 | +0.1459 (1) | +0.383 |
| `trailing_trend` | +0.0987 (2) | +0.388 | −0.2451 (14) | +0.214 |
| `routine_task_intensity` | +0.0102 (3) | +0.094 | +0.0373 (3) | +0.259 |
| `abstract_task_content` | +0.0074 (4) | +0.092 | +0.0217 (6) | +0.161 |
| `computerisation_probability` | +0.0074 (5) | +0.098 | +0.0365 (4) | +0.230 |
| `composition_net_change` | +0.0070 (6) | +0.106 | +0.0375 (2) | +0.220 |
| `offshorability` | +0.0016 (7) | +0.057 | +0.0189 (7) | +0.184 |
| `net_employment_change` | +0.0005 (8) | +0.061 | +0.0332 (5) | +0.288 |
| `log_median_wage_2022` | −0.0030 (10) | +0.052 | +0.0144 (8) | +0.151 |
| `occupation_exposure` | −0.0095 (14) | +0.007 | +0.0036 (9) | +0.212 |

**CPS detailed occupations** (pre-AI 28 OOS periods and 33 r periods; AI era `2022→23`, `2023→24`, `2025→26`, 3 periods):

| Candidate | pre-AI OOS R² (rank) | pre-AI signed r | AI-era OOS R² (rank) | AI-era signed r |
|---|---|---:|---|---:|
| `composition_net_change` | +0.0136 (1) | +0.125 | +0.0081 (2) | +0.094 |
| `computerisation_probability` | +0.0086 (2) | +0.106 | +0.0040 (4) | +0.071 |
| `routine_task_intensity` | +0.0085 (3) | +0.093 | +0.0125 (1) | +0.119 |
| `net_employment_change` | +0.0078 (4) | +0.087 | +0.0067 (3) | +0.083 |
| `abstract_task_content` | +0.0053 (5) | +0.096 | +0.0012 (7) | +0.052 |
| `log_median_wage_2022` | +0.0050 (6) | +0.094 | −0.0008 (13) | +0.042 |
| `persistence` | −0.0312 (14) | −0.037 | −0.0000 (11) | −0.068 |

What the era split shows:
- **On OEWS occupations most static indices, AI-free ones included, score higher in the AI era than before it.** The composition model rises from +0.0070 to +0.0375, the dynamic model from +0.0005 to +0.0332 and RTI from +0.0102 to +0.0373. Signed r rises with them; the dynamic model goes from +0.061 to +0.288. Frey–Osborne rises from +0.0074 to +0.0365. This is largely one shared movement counted many times; with that caveat, 10 of 11 static indices have a higher mean OOS R² over the three AI-era periods (`observed_exposure` is the exception, −0.0049 to −0.0058). Three autocorrelated periods, one of them (`2022→23`) overlapping post-COVID rehiring, can neither attribute that rise to AI nor rule AI out, and this stage has no cycle decomposition, so the AI-era column stays descriptive.
- **On CPS detailed occupations there is no common AI-era rise.** 5 of 11 static indices score higher in the AI era and 6 lower. RTI rises (+0.0085 to +0.0125); the composition model falls (+0.0136 to +0.0081), and its signed r in `2025→26` is −0.005 (`p = 0.94`, n = 232, `model_comparison_period_scores.csv`). That period averages eight months. These are means over three periods, moving in both directions, at a median reliability of 0.206 across the 43 CPS detailed periods (`cps_detailed_reliability.csv`, measured 2026-12-07) and with no noise-corrected sign check in this stage, so none of these era differences counts. Under the project's anachronism rule a lower AI-era value for the composition model is uninformative, not disconfirming.
- **The AI-era near-zero for `persistence` at CPS detailed (−0.0000) reflects a slope, not a fit.** Its slope learned from history is about +0.0002, close to zero, so its predictions are close to "no change".
- **At sector level the pattern repeats the existing era table.** The AI-era means are +0.2940 for the dynamic model, +0.2697 for RTI and +0.1579 for the composition model. Persistence is +0.5351 over the same 3 periods. The sector-level dynamic signal rests heavily on Office and Administrative Support (see [Leave-one-sector-out jackknife](#leave-one-sector-out-jackknife)).
- **At the CPS groups the AI era has 4 periods, including the `2024→25` classification break.** The composition model's AI-era R² is −0.0028 against +0.2067 pre-AI. Over four periods, one of them a classification break, this is uninformative rather than disconfirming; no result at this grain could support an AI-specific claim of either sign.

### Paired comparisons against the two own models

Each candidate's per-period value is differenced against the dynamic model and against the composition model. The difference is candidate minus reference, so positive means the candidate did better. Both series are resampled with the same blocks (block length 3, 2,000 draws), and the result is reported as a mean difference with a 90% interval and no p-value. `cyclical_beta` is never paired.

Measured 2026-12-07 from `model_comparison_paired.csv`. The OOS R² differences are over 19 periods (OEWS occupations) and 31 (CPS detailed), and the Fisher-z signed-r differences over 24 and 36. `persistence` has one period fewer (18 and 30 OOS, 23 and 35 r) and `trailing_trend` three fewer (16 and 28 OOS, 21 and 33 r).

**OEWS occupations:**

| Candidate | − dynamic: OOS R² | − dynamic: Fisher z | − composition: OOS R² | − composition: Fisher z |
|---|---|---|---|---|
| `composition_net_change` | +0.0062 (−0.0118, +0.0250) | +0.030 (−0.019, +0.084) | — | — |
| `routine_task_intensity` | +0.0088 (+0.0066, +0.0118) | +0.025 (+0.003, +0.050) | +0.0027 (−0.0166, +0.0221) | −0.005 (−0.067, +0.053) |
| `computerisation_probability` | +0.0063 (−0.0010, +0.0130) | +0.025 (−0.018, +0.074) | +0.0002 (−0.0143, +0.0137) | −0.005 (−0.038, +0.027) |
| `abstract_task_content` | +0.0040 (−0.0011, +0.0113) | +0.010 (−0.027, +0.055) | −0.0022 (−0.0144, +0.0128) | −0.020 (−0.045, +0.009) |
| `log_median_wage_2022` | −0.0059 (−0.0099, −0.0017) | −0.026 (−0.054, +0.006) | −0.0121 (−0.0332, +0.0086) | −0.056 (−0.102, −0.005) |
| `persistence` | +0.1719 (+0.1242, +0.2280) | +0.390 (+0.305, +0.502) | +0.1663 (+0.1140, +0.2327) | +0.363 (+0.283, +0.482) |

**CPS detailed occupations:**

| Candidate | − dynamic: OOS R² | − dynamic: Fisher z | − composition: OOS R² | − composition: Fisher z |
|---|---|---|---|---|
| `composition_net_change` | +0.0054 (+0.0018, +0.0101) | +0.036 (+0.019, +0.054) | — | — |
| `routine_task_intensity` | +0.0012 (−0.0019, +0.0041) | +0.008 (−0.008, +0.023) | −0.0042 (−0.0101, +0.0007) | −0.028 (−0.051, −0.007) |
| `computerisation_probability` | +0.0005 (−0.0034, +0.0060) | +0.016 (−0.003, +0.037) | −0.0049 (−0.0065, −0.0030) | −0.020 (−0.027, −0.012) |
| `abstract_task_content` | −0.0028 (−0.0079, +0.0026) | +0.005 (−0.022, +0.029) | −0.0082 (−0.0117, −0.0058) | −0.031 (−0.047, −0.020) |
| `log_median_wage_2022` | −0.0032 (−0.0084, +0.0029) | +0.003 (−0.025, +0.028) | −0.0086 (−0.0136, −0.0046) | −0.033 (−0.054, −0.019) |
| `persistence` | −0.0359 (−0.0837, −0.0082) | −0.128 (−0.162, −0.107) | −0.0412 (−0.0871, −0.0154) | −0.165 (−0.196, −0.144) |

Counted over all 13 candidates paired on OOS R² (12 on Fisher z, which has no `constant_share`), with "above" and "below" meaning the 90% interval excludes zero on that side:

| Level | vs dynamic, OOS R²: above / straddle / below | vs composition, OOS R²: above / straddle / below |
|---|---|---|
| OEWS occupations | 2 / 9 / 2 (above: `persistence`, `routine_task_intensity`) | 1 / 8 / 4 (above: `persistence`) |
| CPS detailed | 1 / 4 / 8 (above: `composition_net_change`) | 0 / 1 / 12 (straddle: `routine_task_intensity`) |
| OEWS sectors | 1 / 2 / 10 (above: `persistence`) | 1 / 10 / 2 (above: `persistence`) |
| CPS groups | 1 / 5 / 7 (above: `computerisation_probability`) | 0 / 4 / 9 |

What the paired results show:
- **On OEWS occupations the static indices are not separable from the composition model.** RTI, Frey–Osborne and abstract content all have intervals that span zero against it. Against the dynamic model, RTI is ahead on both metrics (+0.0088 R², +0.025 z), and every other static index's interval spans zero or lies below.
- **On CPS detailed occupations the composition model leads every other candidate on signed r (12 of 12 intervals below zero).** It leads 12 of 13 on OOS R²; RTI is the exception, at −0.0042 (−0.0101, +0.0007). It also leads the dynamic model on both metrics.
- **The comparison is between fixed vectors on one history.** At CPS detailed that history is 36 autocorrelated periods, and the block bootstrap handles only short-range dependence. Read it as "on this history, the composition ordering lined up with share change more often". It is not evidence that the ordering would keep winning on new data.

### Is the taxonomy routine-task intensity by another name?

Each level's correlations come from its last non-excluded period, over eligible units with both scores. That is `2024→25` at OEWS occupations and `2025→26` at CPS detailed. RTI reaches OEWS occupations through the `occ1990dd` bridge. Measured 2026-12-07 from `model_comparison_collinearity_oews_occupation.csv` and `model_comparison_collinearity_cps_detailed.csv` (raw weighted r between scores, not sign-adjusted):

| Pair | OEWS occupations: r (n) | CPS detailed: r (n = 232) |
|---|---|---|
| RTI ↔ `composition_net_change` | −0.349 (661) | −0.328 |
| RTI ↔ `net_employment_change` | −0.514 (661) | −0.457 |
| `composition_net_change` ↔ `computerisation_probability` | −0.712 (685) | −0.701 |
| `composition_net_change` ↔ `log_median_wage_2022` | +0.719 (689) | +0.713 |
| `composition_net_change` ↔ `abstract_task_content` | +0.665 (661) | +0.649 |
| `composition_net_change` ↔ `net_employment_change` | +0.629 (696) | +0.676 |

What these correlations show:
- **The direction agrees.** Routine-intensive occupations get lower scores from both models, which predict them to lose share, just as the routine-task literature predicts.
- **The overlap is partial.** RTI accounts for 12.2% (OEWS) and 10.7% (CPS detailed) of the weighted cross-occupation variance in the composition score (r²). For the dynamic score the figures are 26.4% and 20.9%. As orderings, then, the composition score and RTI are only partly collinear, in one period's units (at CPS detailed the partial-year `2025→26`). That says how the orderings relate, not whether they carry the same predictive information.
- **The composition score correlates more with other indices than with RTI.** In this one period's units it correlates more strongly with Frey–Osborne computerisation, the 2022 wage level and abstract task content (|r| 0.65–0.72 at both levels) than with RTI. The indices reach each level through different crosswalks (RTI reaches OEWS occupations through the `occ1990dd` bridge; the SOC indices reach CPS detailed through it in reverse), and crosswalk differences can shift these magnitudes. These are descriptive correlations and say nothing about mechanism.

They do not settle the question in the heading. A low score correlation does not mean the two indices carry different *predictive* information about share change: the parts they share could be exactly the parts that predict. On OEWS occupations RTI and the composition model are not separable in the paired test. On CPS detailed occupations the composition model leads RTI on signed r, but the R² interval spans zero. Whether the taxonomy adds anything once RTI, Frey–Osborne and wage are held fixed needs the multivariate per-period regression of the layered stage (approach B), and that stage is where it is tested.

### Reading

- **The best single model depends on the instrument, so there is no defensible single winner.**
  - On OEWS occupations, a unit's previous-year growth is far the best predictor. The OEWS estimates pool six survey panels over three years, so consecutive years share much of their sample; that is a plausible source of the strong persistence, but it is not measured here. On CPS detailed, `persistence` has a slightly negative mean signed r (−0.039) and ranks last. Sampling noise alone produces negative year-to-year carry-over in growth (median reliability 0.206), so this is not evidence of real mean reversion.
  - Among fixed orderings, RTI, Frey–Osborne and the composition model are close on both occupation levels.
- **The composition model holds up against published indices at the occupation levels.** At CPS detailed it has the highest mean OOS R², +0.0131 (+0.0087, +0.0196), and leads every other candidate on signed r in the paired test, on this history. On OEWS occupations it sits in a cluster with RTI and Frey–Osborne that the paired test does not separate. It does this without containing any technology data. This agrees with the general, pre-AI baseline found in the era tests. It does not show that the taxonomy measures something the routine-task literature does not. At 22 sectors and 10 groups the rank order is not informative.
- **The project's AI-specific scores do not improve on the AI-free ones at the occupation levels.** The paired test separates the composition model from the dynamic model only at CPS detailed (composition minus dynamic OOS R² +0.0054 (+0.0018, +0.0101)); on OEWS occupations the interval spans zero (+0.0062 (−0.0118, +0.0250)). The AI exposure indices (`observed_exposure`, `gpt_exposure`, AIOE, `occupation_exposure`) rank at or below constant share at both occupation levels; the one above it, AIOE at CPS detailed, is wrong-signed. This is a statement about predicting annual share change since 1983 or 1999, which these indices were not built to do. It is not a statement about their validity as exposure measures.
- **The magnitudes are small at the occupation levels, and are read per instrument.** The static candidates whose mean OOS R² interval lies wholly above zero are read the same way: as small positive out-of-sample results on this history. The lists are complete. On OEWS occupations, 3 of 11 static candidates: RTI +0.0145 (+0.0070, +0.0208), Frey–Osborne +0.0120 (+0.0011, +0.0199) and abstract task content +0.0097 (+0.0043, +0.0146); the composition model's +0.0118 (−0.0071, +0.0266) spans zero. On CPS detailed, 5 of 11: the composition model +0.0131 (+0.0087, +0.0196), RTI +0.0089 (+0.0056, +0.0124), Frey–Osborne +0.0082 (+0.0036, +0.0152), the dynamic model (`net_employment_change`) +0.0077 (+0.0057, +0.0106) and offshorability +0.0022 (+0.0003, +0.0047). Measured 2026-12-07 from `model_comparison_ranking.csv` (`era == "all"`, ranked static candidates, `oos_r2_low > 0`). At CPS detailed annual growth is mostly sampling noise (median reliability 0.206), which caps what any ordering can predict; OEWS occupation reliability is not measured here. The project's asymmetric reading — a null from its own anachronistic 2025 labels is uninformative rather than disconfirming — applies to its own scores. It does not transfer wholesale to RTI or Frey–Osborne, which are not judged against an anachronism; their positive results above stand on the same footing as the composition model's.

### Limitations

- **Webb (2020) software and robot exposure are missing.** The automation family is represented only by Frey–Osborne and Autor–Dorn.
- **The AI era has 3–4 periods per level.** No AI-era interval is reported, and one of the periods (`2022→23`) overlaps post-COVID rehiring. At CPS detailed one of the three is a partial year. At the CPS groups one is the `2024→25` classification break.
- **All intervals treat a fixed score vector as known.** The project's own scores come from one LLM classification run. Their uncertainty, like that of every published index, is outside these intervals.
- **Periods are autocorrelated.** Block bootstrapping (length 3) addresses short-range dependence only. The significance counts are nominal and overstate precision.
- **Coverage and joins differ by level.** An external index's coverage at OEWS levels and at CPS detailed is not comparable (see above), and the `occ1990dd` bridge carries crosswalk error both ways.
- **This stage measures; it does not layer.** Nothing here says how much of one model's signal survives another's. That is the layered stage's question.
- **No result here is causal.**

## Phase 2: Post-OEWS CPS Rationalization (2A + 2B)

Because OEWS ends at May 2025 while monthly CPS A-19 continues into 2026 (spanning a January 2025 population-control break and the January 2026 update, the absent October 2025 shutdown month, and high single-month household sampling noise), Phase 2 adds three complementary diagnostics without splicing CPS levels onto OEWS:

1. **Post-Jan-2025 matched-month trailing YoY (`cps_panel.build_trailing_year_over_year_growth`):** Restricts both the baseline (January–September and November 2025) and current (the same months of 2026) windows to identical calendar months strictly after the January 2025 break (10 matched months ending `2026-11`, dropping missing `2025-10`). This averages over single-month CPS endpoint noise (the dynamic model ranges from `−0.021` to `+0.635` across the May–Nov 2026 single-month endpoints, nominally significant only at November); only one value of the trailing series exists so far, so its stability across endpoints is not yet shown, and its two sides still straddle the January 2026 population-control update. It yields non-significant 10-month trailing correlations (`r = +0.025`, `p = 0.913` for rebound exposure; `r = +0.271`, `p = 0.222` for dynamic net change; `r = +0.124`, `p = 0.582` for observed AI coverage; overlaid as filled diamonds on `model_signal_over_time.png`).
2. **LOO-calibrated OEWS-scale `2025→2026` nowcast (`cps_oews_nowcast.py`):** Evaluates leave-one-year-out out-of-sample predictions of OEWS sector-share growth across 11 overlapping historical years (`242` sector-periods, `cps_oews_nowcast_backtest.csv`):
   - `raw_cps`: `OOS r = +0.517`, `RMSE = 2.56 pp`, `MAE = 1.93 pp`
   - `cps_3y_ma`: `OOS r = +0.572`, `RMSE = 1.75 pp`, `MAE = 1.24 pp`
   - `oews_lag1`: `OOS r = +0.605`, `RMSE = 1.73 pp`, `MAE = 1.12 pp`
   - `blend_oews_lag1_raw_cps`: `OOS r = +0.672`, `RMSE = 1.49 pp`, `MAE = 1.02 pp` (full-history pooled weights: `0.566 × oews_lag1 + 0.279 × raw_cps + 0.0014`)
   - `blend_oews_lag1_cps_3y_ma`: `OOS r = +0.618`, `RMSE = 1.59 pp`, `MAE = 1.05 pp`
   Applying the `blend_oews_lag1_raw_cps` calibration to `2024→2025` OEWS and post-break trailing YoY CPS growth (`cps_oews_nowcast_2026.csv`) yields a `2025→2026` OEWS-scale nowcast with `r = +0.739` (`p = 0.0001`) against the dynamic score and `r = −0.457` (`p = 0.0324`) against the rebound score. **Caveat:** Because `blend_oews_lag1_raw_cps` puts `0.566` weight on lagged OEWS (`oews_lag1`), it inherits OEWS's 3-year moving-average inertia and prior-period AI alignment; it is a variance-minimizing OEWS-scale nowcast rather than an independent `2025→2026` test of AI displacement.
3. **CPS occupational unemployment rate validation (`cps_unemployment_panel.py`):** Uses monthly experienced-worker unemployment rates (`LNU04034019`–`033` and `LNU04032220`–`228`, `82` months `2020-01` → `2026-11`, `2025-10` absent) as a ratio-based indicator in which January population-control level revisions largely cancel out (`cps_unemployment_validation.csv`, `cps_unemployment_rate_changes.png`). Over the latest 11 matched months ending `2026-11` (`latest_12m_yoy`), trailing unemployment-rate changes correlate positively with observed AI coverage (`r = +0.364`, unweighted `+0.382`, `p = 0.096`) — not significant at `n = 22`. Rebound exposure is non-significant (`r = +0.278`, `p = 0.210`, expected `+`) and dynamic net change is near zero and wrong-signed (`r = +0.131`, `p = 0.562`, expected `−`); both are nulls, not evidence against either model. That the January population-control revisions largely cancel in the ratio is expected, not measured. See `docs/charts/cps_unemployment_rate_changes.md` for all five windows and occupation-group movers.
