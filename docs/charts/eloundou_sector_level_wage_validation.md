# Eloundou Theoretical Exposure: Sector-Level Wage Validation

**File:** `eloundou_sector_level_wage_validation.png`

![Eloundou Sector-Level Wage Validation](images/eloundou_sector_level_wage_validation.png)

## What this chart shows

Same layout as `eloundou_sector_level_employment_validation.png` but with the growth of each major group's median wage (from `bls_sector_trends.csv`) on the y-axis. Four panels: 2022→23, 2023→24, 2024→25, composite.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.308 | 0.163 |
| 2023→2024 | −0.425 | 0.048 |
| 2024→2025 | +0.055 | 0.807 |
| Composite | −0.416 | 0.054 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: −0.394, −0.333, +0.296, −0.345.

## The 2022→23 negative correlation is mostly a post-COVID confound

**r = −0.308, p = 0.163** in 2022→23 is not significant on the major-group series, and most of what is there is post-COVID wage recovery rather than AI-driven wage suppression. (On the earlier survivor-occupation series this period read r = −0.504, p = 0.017; the totals series is the better measure.)

The sectors with the highest median-wage growth in 2022→23 are largely physical and care occupations with low Eloundou scores:

| Sector | Eloundou | Wage 22→23 |
|--------|----------|-----------|
| Construction and Extraction | 9.9% | +10.1% |
| Production | 13.4% | +9.3% |
| Personal Care and Service | 21.3% | +9.3% |
| Food Preparation and Serving | 13.0% | +8.8% |
| Installation, Maintenance, and Repair | 13.7% | +7.7% |
| Healthcare Support | 17.5% | +7.6% |

These sectors experienced severe labor shortages during the COVID pandemic and posted catch-up wage growth in 2022→23 that had nothing to do with AI. Because they are also the sectors with the lowest theoretical AI exposure (physical, site-dependent tasks score low on LLM capability), their wage recovery mechanically produces a negative correlation between Eloundou exposure and wage growth.

**When the six physical and care recovery sectors are excluded, the 2022→23 correlation goes from r = −0.308 to +0.155 (p = 0.57, n = 16), and the composite from −0.416 to −0.099 (p = 0.71).** The relationship is the confound. (An earlier version of this page gave −0.210 for the 2022→23 exclusion, unweighted; recomputed unweighted on the current data it is −0.009, so the earlier figure is not carried forward. Measured 2026-12-01.)

## Implication

There is no detectable AI-driven wage signal from theoretical exposure. One period, 2023→24, is significant (r = −0.425, p = 0.048), and the composite just misses (r = −0.416, p = 0.054), but excluding the six recovery sectors removes both. The Anthropic observed model (`anthropic_observed_sector_level_wage_validation.md`) shares the low-score-for-physical-sectors structure, and weighted the two now give nearly the same result: observed coverage's composite is 0.06 stronger and just significant (p = 0.025), and neither survives the recovery exclusion. Read them as the same result, which is mostly the recovery.
