# Sector-Adjusted Employment and Wage Growth

**Files:** `sector_adjusted_employment_growth.png`, `sector_adjusted_wage_growth.png`

![Sector-Adjusted Employment Growth](images/sector_adjusted_employment_growth.png)

![Sector-Adjusted Wage Growth](images/sector_adjusted_wage_growth.png)

## What these charts show

These are the same layout as `model_vs_actual_employment_growth.png` and `model_vs_actual_wage_growth.png`, but the y-axis has been adjusted to remove sector-level trends before plotting.

## Why sector adjustment matters

Observed employment and wage growth are driven by three layered forces:

1. **National business cycle** — the whole economy growing or contracting
2. **Sector-level trends** — e.g., healthcare expanding post-pandemic regardless of AI
3. **Occupation-specific effects** — the signal this model is trying to predict

The raw validation charts test the model against (1 + 2 + 3) combined. The sector-adjusted charts strip out the sector component, leaving a residual that is a cleaner test of occupation-specific prediction.

## How the adjustment is computed

For each occupation, the sector mean growth is the employment-weighted average growth of all occupations in the same 2-digit SOC major group (e.g., "Healthcare Practitioners and Technical"). The residual plotted here is:

```
residual = occupation_growth − employment_weighted_sector_mean_growth
```

A positive residual means the occupation outperformed its sector peers; a negative residual means it underperformed. If the model's rebound-adjusted exposure score predicts anything real at the occupation level, it should predict these residuals better than it predicts raw growth.

## Interpreting the correlation statistics

Each subplot shows an employment-weighted Pearson r and p-value for the rebound-adjusted exposure score vs. the growth residual in that period, weighted by start-of-period employment (2022 for the composite). Measured 2026-12-01, n = 755–771 occupations per panel:

| Period | Employment residual r (p) | Wage residual r (p) |
|--------|---------------------------|---------------------|
| 2022→2023 | −0.037 (0.31) | +0.007 (0.86) |
| 2023→2024 | −0.057 (0.11) | +0.078 (0.032) |
| 2024→2025 | −0.023 (0.53) | −0.010 (0.78) |
| Composite | −0.061 (0.091) | +0.035 (0.34) |

Against raw growth the same score reads −0.194 to −0.261 on employment, every period p < 0.0001; the residual keeps 12% to 26% of that by period, and none of it significantly. Unweighted, the employment composite residual was −0.079 (p = 0.028), the one significant cell. A small r (close to zero) with a high p-value means the model's occupation-specific prediction is not showing up in the BLS data. The one significant cell, a positive 2023→2024 wage residual, has the opposite of the hypothesised sign and is not read as a finding.

There are several plausible explanations:

**AI adoption hasn't reached the scale needed to show up in aggregate employment data yet.** The BLS data runs through 2025, and widespread AI-driven workforce restructuring likely takes years to manifest in headcount changes. Employers may be absorbing productivity gains without yet reducing headcount in Bounded occupations.

**Observed AI usage has been concentrated in Unbounded and Adversarial tasks.** The `usage_by_demand_type.png` chart shows that the majority of Claude conversation volume falls in Unbounded occupations (71.5%), with relatively little in Bounded ones (18.7%). If AI is being used mostly in expansion-type work, the displacement signal in Bounded occupations will be minimal — not because displacement won't happen, but because it isn't happening yet at scale.

**The model or data could be wrong.** The demand type classifications rest on assumptions about which tasks are Bounded vs. Unbounded. If those labels are systematically off for large occupations, the model's occupation-level predictions may not reflect reality even in the long run. Similarly, the Eloundou et al. exposure estimates and Anthropic penetration scores are imperfect proxies for actual AI adoption depth.

**Signal lives at the sector level, not the occupation level.** The rebound-adjusted model is significant at the sector level (see `sector_level_validation.md`, composite r = −0.552, p = 0.0077), but only through Office and Administrative Support — without it the composite is −0.013 (p = 0.96). The dynamic equilibrium model — which models where displaced labor flows, not just how much is displaced — finds a larger sector-level employment signal that stays at the nominal significance boundary without that sector (+0.435, p = 0.0485) (r = +0.715, p = 0.0002 for composite; r = +0.604 to +0.691, p ≤ 0.003, in every year; leave-one-sector-out range +0.435 to +0.746). The occupation-level null shown here and the dynamic model's sector-level signal together define the resolution limit of the current approach: sector-level demand type composition is predictive; occupation-specific effects within a sector are not yet detectable in BLS data. See `dynamic_sector_level_employment_validation.md` for the per-year sector results.
