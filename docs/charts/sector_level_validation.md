# Sector-Level Validation

**File:** `sector_level_validation.png`

![Sector-Level Validation](images/sector_level_validation.png)

## What this chart shows

Each bubble is one of the 22 BLS major occupational groups (e.g., "Healthcare Practitioners," "Computer and Mathematical"). The x-axis is the sector's employment-weighted mean rebound-adjusted exposure score; the y-axis is its composite employment or median-wage growth, read from the major-group summary row of each OEWS file (`bls_sector_trends.csv`). Bubble size scales with total employment in the sector.

## Why sector aggregation strengthens the test

Individual occupation-level validation is noisy: a single occupation's growth can swing due to idiosyncratic events (a regulation change, a wave of retirements) that have nothing to do with AI. When 50–300 occupations are averaged together into a sector, most of that noise cancels out and the structural signal becomes clearer.

## Composite correlation statistics

Correlations are weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors.

**Employment panel (left):** r = −0.552, p = 0.0077 (unweighted −0.290, p = 0.191). Higher sector-level rebound-adjusted exposure goes with weaker composite employment growth, the expected sign — but the result is one sector: without Office and Administrative Support it is r = −0.013 (p = 0.96, n = 21).

**Wage panel (right):** r = −0.211, p = 0.346. No statistically significant relationship at the sector level. The sign is in the expected direction (higher displacement impact → weaker wage growth), but the p-value is well above conventional significance thresholds.

## Per-year breakdown

The composite view masks variation across years. See `sector_level_employment_validation.png` and `sector_level_wage_validation.png` for the full per-period grids.

![Sector-Level Employment Validation by Period](images/sector_level_employment_validation.png)

![Sector-Level Wage Validation by Period](images/sector_level_wage_validation.png)

### Employment correlations by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.495 | 0.019 |
| 2023→2024 | −0.522 | 0.013 |
| 2024→2025 | −0.505 | 0.017 |
| Composite | −0.552 | 0.0077 |

Every period reaches significance (unweighted, only 2023→24 did), and in every period Office and Administrative Support is the whole of it — the largest Bounded-exposure sector, and one whose total employment fell. Without it the four rows read +0.035, −0.113, +0.055 and −0.013, none significant.

### Wage correlations by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | +0.010 | 0.964 |
| 2023→2024 | −0.323 | 0.143 |
| 2024→2025 | −0.131 | 0.561 |
| Composite | −0.211 | 0.346 |

Wage correlations are never significant. See `sector_level_wage_validation.md` for interpretation.

## Comparison to the dynamic model

The dynamic equilibrium model produces stronger sector-level employment correlations in every period, and unlike the rebound model's they stay at the nominal significance boundary when Office and Administrative Support is dropped (composite +0.435, p = 0.0485, unadjusted for weighting; unweighted +0.344). See `dynamic_sector_level_validation.md` for the full comparison.

| Period | Rebound emp r | Dynamic emp r |
|--------|--------------|---------------|
| 2022→2023 | −0.495 * | +0.604 ** |
| 2023→2024 | −0.522 * | +0.681 *** |
| 2024→2025 | −0.505 * | +0.691 *** |
| Composite | −0.552 ** | +0.715 *** |

(* p < 0.05, ** p < 0.01, *** p < 0.001)

The sign reversal between models reflects what each model emphasizes: the rebound model scores Bounded sectors highest (displacement pressure), while the dynamic model scores Unbounded and Adversarial sectors highest (absorption gain). Those sectors outgrew Bounded sectors in BLS data, so the dynamic model's positive predictions align better with observed outcomes.

## Interpreting a signal that is one sector

Weighted by employment the rebound model is significant, but only through Office and Administrative Support; among the other 21 sectors there is no relationship. Read that as the model identifying clerical work correctly and nothing beyond it at sector level — not as a broad sector-level signal. For why the rest is flat, there are three honest interpretations:

**AI adoption hasn't reached the scale needed to show up in aggregate employment data yet.** The BLS data runs through 2025, and widespread AI-driven workforce restructuring likely takes years to manifest in headcount changes.

**Observed AI usage has been concentrated in Unbounded and Adversarial tasks.** If AI is being used mostly in expansion-type work, the displacement signal in Bounded sectors will be minimal — not because displacement won't happen, but because it isn't happening yet at scale.

**The model or data could be wrong.** The demand type classifications rest on assumptions about which tasks are Bounded vs. Unbounded. If those labels are systematically off for large sectors, the model's predictions may not reflect reality.
