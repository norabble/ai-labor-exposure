# Sector-Level Wage Validation (Per Year)

**File:** `sector_level_wage_validation.png`

![Sector-Level Wage Validation by Period](images/sector_level_wage_validation.png)

## What this chart shows

Same layout as `sector_level_employment_validation.png` but with the growth of each major group's median wage (from `bls_sector_trends.csv`) on the y-axis. Four panels: 2022→23, 2023→24, 2024→25, composite.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | +0.010 | 0.964 |
| 2023→2024 | −0.323 | 0.143 |
| 2024→2025 | −0.131 | 0.561 |
| Composite | −0.211 | 0.346 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: −0.108, −0.297, +0.104, −0.218.

## Key observations

**Near zero or weakly negative, never significant.** Measured against each major group's own median wage, higher rebound-adjusted exposure is weakly associated with lower wage growth in three of four rows — the direction a displacement reading would suggest, though the model states no wage direction — but no period comes near significance (smallest p = 0.143). (An earlier version of this chart, built on the mean wage growth of surviving detailed occupations, showed the opposite sign; that was a survivorship artefact, not a finding.)

**The rebound model is not built to predict wage direction.** It measures structural exposure pressure, which could manifest as wage suppression (if supply exceeds demand) or wage growth (if remaining workers capture productivity gains). A null here is the expected result.

## Comparison to the dynamic model and to raw coverage

The dynamic model's sector wage correlations (`dynamic_sector_level_wage_validation.png`) are also non-significant. Neither demand-type model has a detectable sector-level wage signal. Raw observed AI coverage has a weak one — composite r = −0.476 (p = 0.025), for which the post-COVID recovery in physical and care sectors is a plausible, unmeasured explanation (see `anthropic_observed_sector_level_wage_validation.md`) — so it is not clear evidence that the demand-type discount throws wage information away.
