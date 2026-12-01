# Eloundou Theoretical Exposure: Sector-Level Employment Validation

**File:** `eloundou_sector_level_employment_validation.png`

![Eloundou Sector-Level Employment Validation](images/eloundou_sector_level_employment_validation.png)

## What this chart shows

Each bubble is one BLS major occupational group. The x-axis is the sector's employment-weighted mean Eloundou theoretical exposure score (`eloundou_exposure_mid`) — an estimate of the fraction of the sector's tasks that *could* be performed or accelerated by an LLM, based on human and model judgments from Eloundou et al. (2024). The y-axis is the sector's total-employment growth for the given period, from the OEWS major-group summary row (`bls_sector_trends.csv`). Bubble size scales with total sector employment.

This is the sector-level employment analog of the `theoretical_vs_rebound_adjusted_exposure.png` occupation-level scatter.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.163 | 0.469 |
| 2023→2024 | −0.215 | 0.336 |
| 2024→2025 | −0.202 | 0.368 |
| Composite | −0.212 | 0.344 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: +0.168, −0.140, −0.032, +0.018.

## Key observations

**No significant employment signal across any period.** The theoretical exposure model — which estimates AI task capability without conditioning on whether AI is actually being used — does not predict sector-level employment growth in any year. Weighted, the correlations are weakly negative in every period (−0.163 to −0.215), the hypothesised sign, but all well below significance (smallest p = 0.336).

**The composite is weak.** r = −0.212 (p = 0.344); unweighted it was +0.018. No meaningful aggregate signal either way.

**The x-axis structure is distinctive from the other models.** Eloundou scores are compressed in the 30–65% range — most sectors cluster in the middle of the x-axis with no clear left tail. This is because the theoretical exposure measure doesn't distinguish between Bounded and Unbounded demand types: a healthcare task and a clerical task receive similar LLM-capability scores if both are "doable by an LLM," regardless of whether actual demand will rise or fall. The result is that sectors spread horizontally but don't separate strongly on the x-axis.

## Comparison to other models

| Model | Emp composite r | Emp 2023→24 r |
|-------|----------------|---------------|
| Eloundou theoretical | −0.212 | −0.215 |
| Anthropic observed | −0.401 † | −0.416 † |
| Rebound-adjusted | −0.552 ** | −0.522 * |
| Dynamic equilibrium | +0.715 *** | +0.681 *** |

(† p<0.10, * p<0.05, ** p<0.01, *** p<0.001; the rebound-adjusted and observed rows rest on Office and Administrative Support, see `sector_level_employment_validation.md`)

The Eloundou model has the weakest employment signal of the four.
