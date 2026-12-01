# Dynamic Model: Growth Validation (Raw and Sector-Adjusted)

**Files:**
- `dynamic_model_vs_actual_employment_growth.png`
- `dynamic_model_vs_actual_wage_growth.png`
- `dynamic_model_sector_adjusted_employment_growth.png`
- `dynamic_model_sector_adjusted_wage_growth.png`

![Dynamic Model vs. Actual Employment Growth](images/dynamic_model_vs_actual_employment_growth.png)

![Dynamic Model vs. Actual Wage Growth](images/dynamic_model_vs_actual_wage_growth.png)

![Dynamic Model Sector-Adjusted Employment Growth](images/dynamic_model_sector_adjusted_employment_growth.png)

![Dynamic Model Sector-Adjusted Wage Growth](images/dynamic_model_sector_adjusted_wage_growth.png)

## What these charts show

These four charts are the dynamic model analogs of `model_vs_actual_employment_growth.png` and `sector_adjusted_employment_growth.png`. Each is a 2×2 grid of scatter plots, one panel per BLS period (2022→23, 2023→24, 2024→25, composite). The x-axis in all four is the dynamic model's `net_employment_change`; the y-axis is either raw BLS growth or the sector-adjusted residual.

See `sector_adjusted_growth.md` for an explanation of how sector adjustment is computed.

## Raw employment growth: positive and significant

| Period | r | p | n |
|--------|---|---|---|
| 2022→2023 | +0.250 | < 0.0001 | 770 |
| 2023→2024 | +0.287 | < 0.0001 | 769 |
| 2024→2025 | +0.276 | < 0.0001 | 769 |
| Composite | +0.344 | < 0.0001 | 770 |

Every table on this page is weighted by each occupation's start-of-period employment (2022 for the composite), measured 2026-12-01 from the validate stage. Unweighted, this table read +0.076, +0.149, +0.128 and +0.166.

The dynamic model has a statistically significant positive correlation with actual employment growth in all three year-over-year periods and in the composite. This is a sign flip relative to the rebound-adjusted model, which shows negative correlations (composite r = −0.261, p < 0.0001) — both are the correct sign for what they measure. Higher dynamic net employment change (more absorption relative to displacement) predicts higher actual employment growth in the BLS data.

## Sector-adjusted employment growth: no detectable within-sector signal

| Period | r | p | n |
|--------|---|---|---|
| 2022→2023 | +0.045 | 0.216 | 770 |
| 2023→2024 | +0.053 | 0.139 | 770 |
| 2024→2025 | +0.029 | 0.421 | 770 |
| Composite | +0.062 | 0.087 | 770 |

Once sector-level employment trends are removed, the dynamic model's correlation drops to +0.029 to +0.062 across all periods. None are significant (composite p = 0.087). **Almost all of the dynamic model's positive raw correlation with employment growth is between-sector** — the composite falls from +0.344 to +0.062 — and no within-sector signal is detectable.

Unbounded-dominant sectors (Computer and Mathematical, Healthcare Practitioners, Community and Social Service) grew faster than Bounded-dominant sectors (Office and Administrative, Clerical, Farming) over 2022–2025. The model correctly predicts positive net change for Unbounded sectors and negative net change for Bounded sectors, so it appears predictive in the raw charts. Within a sector, no ability to distinguish fast-growing from slow-growing occupations is detectable; the sector-adjusted null cannot rule out a small one.

## Wage growth: one period, no hypothesis behind it

| Period | Raw r | Sector-adj r | n |
|--------|-------|-------------|---|
| 2022→2023 | −0.031 | −0.020 | 756 |
| 2023→2024 | −0.302 *** | −0.101 ** | 755 |
| 2024→2025 | −0.019 | −0.012 | 755 |
| Composite | −0.197 *** | −0.065 | 760 |

(** p < 0.01, *** p < 0.001.) Unweighted, no cell reached significance (raw composite −0.015). Weighted, 2023→2024 is significantly negative raw and sector-adjusted, and it carries the raw composite; the other two periods are near zero. The dynamic model makes no wage prediction, and a negative sign — predicted gainers' wages growing more slowly — is not one it implies, so this is an open question rather than a finding. One period appearing only once the largest occupations dominate is the pattern to expect from a few large occupations with unusual 2023→24 wage growth; which ones has not been checked. The rebound-adjusted model's composite wage correlation also changes under weighting, from −0.094 to +0.076 (p = 0.037), the a positive sign the model does not predict (it states no wage direction), read as an open question.

## Interpreting the occupation-level null

The collapse of the employment signal after sector adjustment reveals a structural limitation of the dynamic model's absorption mechanism. Because every occupation in a sector absorbs the same rate of displaced labor (proportional to its `absorption_capacity`), all occupations within a sector receive nearly uniform absorption estimates. Any occupation-specific variation in `net_employment_change` within a sector comes only from differences in `bounded_exposure_contribution` — which is a smoothed, time-averaged signal from AI penetration data, not a real-time growth predictor.

The sector-adjusted null does not mean the model is wrong about the direction of long-run labor reallocation. It means the model's current absorption mechanism is too coarse to produce occupation-level predictions that outperform the sector trend alone.

The sector-level charts are where the model's predictive content surfaces. `dynamic_sector_level_validation.md` covers the composite view (r = +0.715, p = 0.0002, jackknife range +0.435 to +0.746); `dynamic_sector_level_employment_validation.md` shows the per-year breakdown, where every panel reaches r = +0.604 to +0.691 (p ≤ 0.003). The raw occupation-level positive correlations documented above exist because the model correctly separates Unbounded-dominant sectors from Bounded-dominant ones — the sector effects that the sector-adjusted charts strip out are the model's actual signal.
