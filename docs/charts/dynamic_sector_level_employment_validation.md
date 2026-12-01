# Dynamic Model: Sector-Level Employment Validation (Per Year)

**File:** `dynamic_sector_level_employment_validation.png`

![Dynamic Sector-Level Employment Validation by Period](images/dynamic_sector_level_employment_validation.png)

## What this chart shows

Each bubble is one BLS major occupational group. The x-axis is the sector's employment-weighted mean `net_employment_change` from the dynamic equilibrium model; the y-axis is that sector's total-employment growth for the given period, from the OEWS major-group summary row (`bls_sector_trends.csv`). Bubble size scales with total sector employment. The four panels cover each year-over-year period plus the composite.

This is the per-period expansion of the composite panel in `dynamic_sector_level_validation.png`.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | +0.604 | 0.0029 |
| 2023→2024 | +0.681 | 0.0005 |
| 2024→2025 | +0.691 | 0.0004 |
| Composite | +0.715 | 0.0002 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: +0.343 (p = 0.119), +0.530, +0.482, +0.509.

## Key observations

**Consistent positive signal across all periods, nominally significant in each** (one predicted vector and overlapping windows, so not four independent results). The dynamic model predicts that sectors with higher employment-weighted net employment change (more Unbounded absorption than Bounded/Adversarial displacement) grow more. The BLS data supports this at the sector level.

**The signal is strong from the first period and rises modestly.** 2022→23 is already significant (r = +0.604, p = 0.0029), and the next two periods are +0.681 and +0.691. Unweighted, 2022→23 was not significant (+0.343), and an earlier version of this page read the rise to 2023→24 as AI's effect growing over the window; weighted, the rise is 0.09 over three periods, too small on n = 22 to read as a trend.

**Unbounded-dominant sectors drive the upper-right.** Across all four panels, the sectors in the upper-right (positive net change, positive actual growth) are consistently the Unbounded-dominant ones: Computer and Mathematical, Healthcare Practitioners, Community and Social Service, Life/Physical/Social Science. These are the sectors the model assigns the largest absorption benefit and which BLS shows growing the fastest.

**Bounded-dominant sectors cluster in the lower-left.** Farming/Forestry, Construction, Business and Financial Operations, and Office and Administrative Support appear in the left or lower portions of the scatter in most panels.

**Office and Administrative Support: the anchor.** This sector has by far the most negative dynamic net employment change (large Bounded displacement, almost no absorption capacity) and has the steepest composite employment decline of any large sector (−4.9%; Production, the only other large sector to shrink, fell 2.0%). It sits alone in the lower-left of every panel and supplies most of the slope: dropping it from the composite leaves r = +0.435, p = 0.0485 (see `dynamic_sector_level_validation.md` § Which sector carries it) — at the nominal p = 0.05 boundary (unadjusted for weighting; unweighted +0.344), where the rebound model's sector result falls to −0.013.

## Comparison to the rebound model

The rebound model's sector employment correlations are weaker in every period (r = −0.495 to −0.552, significant in all four) and vanish without Office and Administrative Support (composite −0.013). The dynamic model's signal (r = +0.604 to +0.715, p ≤ 0.003) is larger in every period (untested) and stays at the significance boundary without that sector, so it is the better fit to observed sector-level employment outcomes, though less clearly than the full-sample figures suggest. The key difference: the dynamic model explicitly models where displaced workers go (into sectors with Unbounded or Adversarial capacity), while the rebound model only measures displacement pressure. At the sector level, where labor actually flows is observable in BLS data, giving the dynamic model a real advantage.
