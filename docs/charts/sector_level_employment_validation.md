# Sector-Level Employment Validation (Per Year)

**File:** `sector_level_employment_validation.png`

![Sector-Level Employment Validation by Period](images/sector_level_employment_validation.png)

## What this chart shows

Each bubble is one BLS major occupational group. The x-axis is the sector's employment-weighted mean rebound-adjusted exposure score; the y-axis is that sector's total-employment growth for the given period, from the OEWS major-group summary row (`bls_sector_trends.csv`). Bubble size scales with total sector employment. The four panels show each BLS year-over-year period plus the composite.

This is the per-period expansion of the composite panel in `sector_level_validation.png`.

## Correlation by period

| Period | r | p | without Office and Administrative Support (n = 21) |
|--------|---|---|---|
| 2022→2023 | −0.495 | 0.019 | +0.035 (p = 0.88) |
| 2023→2024 | −0.522 | 0.013 | −0.113 (p = 0.62) |
| 2024→2025 | −0.505 | 0.017 | +0.055 (p = 0.81) |
| Composite | −0.552 | 0.0077 | −0.013 (p = 0.96) |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted, the four rows read −0.089, −0.428, −0.288 and −0.290, with only 2023→24 significant.

## Key observations

**Significant in every period, at the expected sign.** Higher displacement exposure goes with weaker employment growth in all four panels (r = −0.495 to −0.552, p ≤ 0.019). Unweighted, 2022→23 looked flat and only 2023→24 cleared α = 0.05; weighting by employment gives Office and Administrative Support, the largest sector, the influence its size implies.

**All of it is one sector.** Dropping Office and Administrative Support takes every period to between −0.113 and +0.055, none significant. Among the other 21 sectors, rebound-adjusted exposure shows no detectable relationship with employment growth. The sector-level result is the model identifying clerical work, which had both the highest Bounded exposure score and falling employment.

## The Office and Administrative Support outlier

The large red bubble (Office and Administrative Support) consistently sits in the right portion of the x-axis (high Bounded exposure) while its y-axis position varies by period. It is the single most influential data point in all four panels, and the table above tests what the earlier version of this page asked for: with it excluded, the signal is gone in every period. Quote the rebound model's sector-level employment result only with that beside it.

## Comparison to the dynamic model

The rebound model's sector employment correlations are significant in every period but rest on one sector. The comparable dynamic model chart (`dynamic_sector_level_employment_validation.png`) shows r = +0.604 to +0.715 in all four periods, each nominally significant, and keeps r = +0.435 on the composite without Office and Administrative Support, at the nominal p = 0.05 boundary (0.0485, unadjusted for weighting). The two models point in opposite directions at the sector level — the rebound model says high-exposure sectors grew slightly less; the dynamic model says Unbounded-dominant sectors grew more. Both narratives are consistent with the BLS data, because they emphasize different contrasts: the rebound model contrasts Bounded-heavy sectors against others; the dynamic model contrasts Unbounded-heavy sectors against others.
