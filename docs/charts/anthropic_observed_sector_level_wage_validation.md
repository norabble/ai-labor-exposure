# Anthropic Observed Exposure: Sector-Level Wage Validation

**File:** `anthropic_observed_sector_level_wage_validation.png`

![Anthropic Observed Sector-Level Wage Validation](images/anthropic_observed_sector_level_wage_validation.png)

## What this chart shows

Same layout as `anthropic_observed_sector_level_employment_validation.png` but with the growth of each major group's median wage (from `bls_sector_trends.csv`) on the y-axis. Four panels: 2022→23, 2023→24, 2024→25, composite.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.293 | 0.186 |
| 2023→2024 | −0.499 | 0.018 |
| 2024→2025 | −0.069 | 0.761 |
| Composite | −0.476 | 0.025 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: −0.442 (p = 0.040), −0.484 (p = 0.022), +0.190, −0.502 (p = 0.017).

## Sectors with high observed coverage had the weakest median-wage growth

Measured against each major group's own median wage, this is the strongest sector-level wage result in the pipeline, and it is weaker than it looked unweighted. The composite r = −0.476 (p = 0.025) stays negative when any single sector is dropped (−0.406 to −0.739), but 3 of the 22 deletions take it above p = 0.05 — Business and Financial Operations (p = 0.068), Sales and Related (p = 0.065) and Food Preparation (p = 0.054) — and only one of the three annual periods, 2023→24, is significant on its own. The direction is the hypothesised one for a gross coverage measure.

The sectors with the highest observed coverage — Computer and Mathematical (35%), Office and Administrative Support (34%), Business and Financial (29%), Sales (27%), Legal (21%), Arts and Media (18%), Education (18%) — all posted composite median-wage growth of 5% to 16% over 2022→25, against 16% to 19% for Construction, Production, Installation and Repair, Food Preparation, Management, and Architecture and Engineering.

## How much of this is the post-COVID recovery

Plausibly much of it. The sectors with the lowest coverage are physical and care occupations that were wage-suppressed during COVID and recovered first, and the 2022→23 period carries that catch-up. Excluding the six most obvious recovery sectors (Construction, Production, Personal Care, Food Preparation, Installation and Repair, Healthcare Support), chosen by hand, weakens the composite to r = −0.261 (p = 0.33 at n = 16, where r ≈ 0.50 is needed) and the 2022→23 correlation to +0.071 (p = 0.79). Part of the lost significance is lost power, and the recovery is a plausible explanation rather than a measured one; this page no longer reads the remainder as a relationship the recovery story fails to explain.

An earlier version of this page gave −0.421 and −0.322 for the same exclusion, unweighted. Recomputed unweighted on the current data with the sector scores and growth the chart uses, the exclusion gives −0.327 and −0.194; the earlier figures could not be reproduced, so they are not carried forward. Measured 2026-12-01.

## The Eloundou measure does not share this result

| Period | Eloundou wage r | Anthropic observed wage r |
|--------|----------------|--------------------------|
| 2022→2023 | −0.308 | −0.293 |
| 2023→2024 | −0.425 * | −0.499 * |
| 2024→2025 | +0.055 | −0.069 |
| Composite | −0.416 † | −0.476 * |

(† p<0.10, * p<0.05)

Weighted, the two measures now give nearly the same result: both are significant in 2023→24 only, the composite differs by 0.06, and with the six recovery sectors excluded neither is significant (−0.099 for Eloundou, −0.261 for observed coverage). Both assign low scores to physical sectors and so both pick up the recovery confound. The earlier reading — that only observed coverage carries a signal beyond it — does not survive weighting. See `eloundou_sector_level_wage_validation.md`.

## What this means for the wage validation

Neither demand-type model has a sector-level wage signal (`sector_level_wage_validation.md`, `dynamic_sector_level_wage_validation.md`). The coverage measures' weak one may be mostly the post-COVID recovery, so it is not clear evidence that the demand-type discount throws away wage information. Whether any AI-driven coverage–wage relationship remains beneath the recovery cannot be settled at n = 22.
