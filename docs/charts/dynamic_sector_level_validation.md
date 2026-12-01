# Dynamic Model: Sector-Level Validation

**File:** `dynamic_sector_level_validation.png`

![Dynamic Model Sector-Level Validation](images/dynamic_sector_level_validation.png)

## What this chart shows

Each bubble is one of the 22 BLS major occupational groups. The x-axis is the sector's employment-weighted mean `net_employment_change` from the dynamic model. The y-axis is the sector's composite employment growth (left panel) or composite median-wage growth (right panel), read from the major-group summary row of each OEWS file (`bls_sector_trends.csv`) — the change in the whole sector's total, not the mean of the scored occupations. Bubble size scales with total sector employment.

This is the direct analog of `sector_level_validation.png` for the dynamic model.

## Composite correlation results

Correlations are weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors throughout.

**Employment (left panel):** r = +0.715, p = 0.0002 (unweighted +0.509, p = 0.015). Leave-one-sector-out range +0.435 to +0.746 — see [Which sector carries it](#which-sector-carries-it).

This is the strongest sector-level validation result in the pipeline. Higher dynamic model net employment change predicts higher actual composite employment growth across BLS major groups, and the relationship is statistically significant. The positive slope is clearly visible in the chart: sectors in the upper-right (high net change, strong growth) are the Unbounded-dominant ones; sectors in the lower-left (negative net change, weaker growth) are Bounded-dominant.

**Wage (right panel):** r = −0.255, p = 0.253.

No detectable sector-level wage relationship. At occupation level, weighted, the composite is −0.197 (p < 0.001), almost all from 2023→24, with no hypothesis behind its sign (see `dynamic_model_growth_validation.md`).

## Per-year breakdown

The composite masks variation across years. See `dynamic_sector_level_employment_validation.png` and `dynamic_sector_level_wage_validation.png` for the full per-period grids.

![Dynamic Sector-Level Employment Validation by Period](images/dynamic_sector_level_employment_validation.png)

![Dynamic Sector-Level Wage Validation by Period](images/dynamic_sector_level_wage_validation.png)

### Employment correlations by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | +0.604 | 0.0029 |
| 2023→2024 | +0.681 | 0.0005 |
| 2024→2025 | +0.691 | 0.0004 |
| Composite | +0.715 | 0.0002 |

The signal is positive and nominally significant in each period and the composite. These share one predicted vector and overlapping windows, so they are not four independent results. It is already strong in 2022→23 and rises only modestly after (+0.604 to +0.691); unweighted, 2022→23 was not significant (+0.343, p = 0.119), which an earlier version of this page read as a strengthening effect. See the confound note below before treating any of it as specifically AI-attributable.

### Wage correlations by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.404 | 0.063 |
| 2023→2024 | −0.118 | 0.602 |
| 2024→2025 | +0.210 | 0.348 |
| Composite | −0.255 | 0.253 |

Small, mixed in sign, and never significant. See `dynamic_sector_level_wage_validation.md` for interpretation.

## Comparison to the rebound-adjusted model

| Period | Rebound emp r | p | Dynamic emp r | p |
|--------|--------------|---|---------------|---|
| 2022→2023 | −0.495 | 0.019 | +0.604 | 0.0029 |
| 2023→2024 | −0.522 | 0.013 | +0.681 | 0.0005 |
| 2024→2025 | −0.505 | 0.017 | +0.691 | 0.0004 |
| Composite | −0.552 | 0.0077 | +0.715 | 0.0002 |

Both models are nominally significant at the correct sign in every period, and the dynamic model's |r| is larger in all four, by 0.11 to 0.19 (the differences are not tested; the rows share one predicted vector per model and overlapping windows). The signs differ because the measures differ: the rebound model predicts that high-exposure sectors (Bounded-dominant) grow less, while the dynamic model predicts that net-gaining sectors (Unbounded-dominant) grow more. The BLS data supports both directions. Unweighted, the rebound model was significant only in 2023→24.

## What drives the positive employment correlation

The key sectors populating the upper-right of the employment panels are:

- **Computer and Mathematical** (large bubble): High `pct_unbounded`, low Bounded displacement → large positive net change; actual growth was among the highest across all periods.
- **Healthcare Practitioners and Technical**: Similar structure. Healthcare grew steadily through the period.
- **Community and Social Service**, **Life, Physical, and Social Science**, **Architecture and Engineering**: All Unbounded-dominant, all showing positive actual growth.

Sectors in the lower-left include:

- **Office and Administrative Support** (large bubble, negative net change): The largest single source of Bounded displacement in the model. Its employment fell 4.9% over 2022→25, the steepest decline of any large sector.
- **Arts, Design, Entertainment, Sports, and Media**: Adversarial-dominant, near-zero net change; mixed actual growth performance.
- **Farming, Fishing, and Forestry**: Bounded, small negative net change; weak actual growth.

**Office and Administrative Support** is not an outlier but the anchor of the result. The model assigns it the most negative sector score in the economy (about −19%), and it is one of four sectors with negative composite employment growth (−4.9%, from 18.67M workers in 2022 to 17.75M in 2025; 21.8M in 2018 before the SOC 2018 revision moved some occupations out of the group). It sits alone in the lower-left, which is what gives the fitted line most of its slope.

## Which sector carries it

`compute_sector_jackknife` drops each sector in turn and recomputes the composite correlation (`data/output/sector_jackknife.csv`):

| Dropped sector | r | p |
|---|---:|---:|
| Office and Administrative Support | +0.435 | 0.0485 |
| Management | +0.700 | 0.0004 |
| Community and Social Service | +0.705 | 0.0004 |
| *(18 others)* | +0.71 to +0.75 | ≤ 0.0003 |
| Healthcare Support | +0.746 | 0.0001 |

No single deletion takes the result above nominal p = 0.05, but removing Office and Administrative Support reaches the boundary (p = 0.0485, unadjusted for weighting; unweighted +0.344, p = 0.126), and it is the only deletion that moves r by more than 0.04 (+0.715 to +0.435). A correlation on 22 points with one point far from the rest is partly a measurement of that point, so the headline r should be quoted with its jackknife range beside it. That said, clerical work is exactly where the model's mechanism is most visible — high penetration, almost entirely Bounded, employment falling since 2016 — so its influence is the finding, not a nuisance.

## Relationship to occupation-level null

The sector-level r = +0.715 coexists with occupation-level sector-adjusted r of +0.029 to +0.062, none significant (see `dynamic_model_growth_validation.md`). This combination means: the model correctly identifies which sectors gained or lost labor, but within any sector it cannot distinguish which specific occupations outperformed their peers. The sector-level signal is real; no within-sector occupation-level signal is detectable.

This is the expected pattern for a model that redistributes labor via sector-level absorption capacity rather than occupation-specific adjacency. Strengthening the occupation-level prediction would require a more granular absorption mechanism that routes displaced workers toward skill-adjacent Unbounded occupations rather than all Unbounded occupations proportionally.

## The result does not rest on the conservation constraint

A natural objection to r = +0.715 is that it is an artifact of assuming total
employment is conserved. It is not. The conservation constraint reduces to a
single scalar multiplying `absorption_capacity`, and re-running this correlation across
a range of equilibration rates shows the result holds at every rate tested, from
zero to a hundred times the conserved value (all p < 0.05, largest p = 0.0185 at
100×). The conserved value is the peak (+0.715). Multiplier 0 — the
no-equilibrium model in which displaced labor vanishes — drops to r = +0.600
(p = 0.0031), below every rate from 0.05× to 5×.

That is the comparison the dynamic model exists to make, so it is worth stating
directly: **the naive no-equilibrium assumption reads lower than letting displaced
labor go somewhere, but not distinguishably so, and it does not lose the
signal** — even the widest gap on the curve, against the pure-composition extreme
(+0.497 at 100×), fails Steiger's test (p = 0.11). Unweighted, multiplier 0 was
the worst point on the curve and one of four rates in the sweep that were not significant. See `framework.md`
§ Robustness to the equilibration rate for the full sweep, and
`data/output/equilibration_sensitivity.csv` for the generated table.

## Confound: pre-existing sector composition

Extending the BLS baseline to 1999 (see `model_signal_over_time.md`) reveals that the dynamic model's sector-level r was already significant in 6 of 21 pre-2022 periods, at +0.437 to +0.581 — 2007→08 and five years of the 2010s recovery, peaking in 2017→18 — well before meaningful AI adoption. Sectors with Unbounded and Adversarial demand — Computer and Mathematical, Healthcare, Life Sciences, Legal, Management — have grown faster than Bounded sectors as part of a long-running secular shift in the economy. The model, which assigns positive `net_employment_change` to those sectors, therefore captures a pre-existing structural tendency.

The AI-era values (+0.604, +0.681, +0.691) are the three highest in the series, modestly above the pre-AI peak (+0.581); unweighted they sat inside the pre-AI range. A pre-AI signal is the expected shape for a general theory of labor-saving disruption — earlier waves of automation should leave the same signature. The cycle decomposition in `framework.md` § Demand Composition Model finds a significant AI-era increment (+0.522, p = 0.0003) on three periods, which is consistent with acceleration but cannot yet establish it.

**The rebound-adjusted model has a pre-AI analog of the same size.** Its r is negative in every period from 2010→11 to 2018→19, at −0.32 to −0.56 and significant in five of them (2018→19 crosses the SOC 2018 level break, where Office and Administrative Support drops from 21.8M to 19.5M), as Office and Administrative Support employment was already falling; its AI-era values (−0.495 to −0.522) sit inside that range. The displacement term identifies clerical work, which was shrinking long before generative AI.
