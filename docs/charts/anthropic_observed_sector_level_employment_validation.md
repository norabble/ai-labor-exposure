# Anthropic Observed Exposure: Sector-Level Employment Validation

**File:** `anthropic_observed_sector_level_employment_validation.png`

![Anthropic Observed Sector-Level Employment Validation](images/anthropic_observed_sector_level_employment_validation.png)

## What this chart shows

Each bubble is one BLS major occupational group. The x-axis is the sector's employment-weighted mean `observed_exposure` from Anthropic's Economic Index — the fraction of the sector's O\*NET tasks that appear in actual Claude conversation logs. The y-axis is the sector's total-employment growth for the given period, from the OEWS major-group summary row (`bls_sector_trends.csv`).

This measures not what AI *could* do (Eloundou) or what the demand-type model predicts (rebound/dynamic), but what AI is *currently being used for* at the sector level.

## Correlation by period

| Period | r | p |
|--------|---|---|
| 2022→2023 | −0.330 | 0.134 |
| 2023→2024 | −0.416 | 0.054 |
| 2024→2025 | −0.354 | 0.106 |
| Composite | −0.401 | 0.064 |

Weighted by each sector's start-of-period employment (2022 for the composite); measured 2026-12-01 from the validate stage, n = 22 sectors. Unweighted: −0.025, −0.373, −0.226, −0.223.

Observed coverage is a *gross* exposure measure, so a **negative** r is the
hypothesised direction: sectors where AI already covers more tasks should show
weaker employment growth.

## Key observations

**Negative in every period, never significant (r = −0.330 to −0.416, smallest p = 0.054).** Sectors with higher observed AI task coverage grew *slower* in every period, the hypothesised direction for a gross coverage measure, approaching but not reaching significance in 2023→24 and on the composite.

**The x-axis range is narrower than Eloundou's.** Observed coverage is capped by what tasks have actually appeared in Claude conversations — most sectors cluster between 5% and 30%, compared to Eloundou's 30–65% range. This compression limits the statistical leverage of the x-axis.

**The AI-era values do not stand out from the decade before.** Unweighted, 2022→23 read near zero (−0.025) and an earlier version of this page took the later negative values as a signal emerging after 2022. Weighted, 2022→23 is already −0.330, and the measure was already negative in all ten non-COVID periods from 2010→11 to 2021→22 (−0.206 to −0.409, none significant; see `model_signal_over_time.md`). Three AI-era periods cannot establish whether its AI-era values (−0.330 to −0.416) are a new pattern; the era comparison's difference is −0.275 (nominal Welch p = 0.0001, descriptive only).

**Office and Administrative Support is the whole of the slope.** The large Bounded red bubble (observed coverage ~34%) is one of four sectors whose total employment fell over 2022→25, and the largest of them. Without it the composite is −0.046 (p = 0.84, n = 21) and 2023→24 is −0.140 (p = 0.54) — the same one-sector dependence as the rebound-adjusted model.

## Comparison to other employment models

| Model | Emp composite r | Emp 2023→24 r | Correct sign |
|-------|----------------|---------------|--------------|
| Anthropic observed | −0.401 † | −0.416 † | negative |
| Eloundou theoretical | −0.212 | −0.215 | negative |
| Rebound-adjusted | −0.552 ** | −0.522 * | negative |
| Dynamic equilibrium | +0.715 *** | +0.681 *** | positive |

(† p<0.10, * p<0.05, ** p<0.01, *** p<0.001)

**Read the sign column before comparing rows.** The first three are gross
exposure measures, where the hypothesis predicts a negative r. `net_employment_change`
is signed the other way — it is already a predicted *gain* — so for the dynamic
model a positive r is the correct direction. All four rows above therefore point
the same way in meaning; only their raw signs differ.

On that reading, the Anthropic observed model sits between Eloundou (no signal)
and the dynamic model (strong signal). It is in the hypothesised direction and a
little weaker than the rebound-adjusted model, which reaches p < 0.05 where
observed coverage does not; both rest on Office and Administrative Support. The
dynamic model is nominally significant at both horizons and keeps r = +0.435
without that sector, at the p = 0.05 boundary.
