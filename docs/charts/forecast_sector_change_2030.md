# Composition Projection: Sector Share Change by 2030

**File:** `forecast_sector_change_2030.png`

![Projected sector share change to 2030](images/forecast_sector_change_2030.png)

## What this chart shows

**The two panels project opposite moves.** OEWS and CPS estimate the AI-era change in the score's slope with opposite signs, so they project the same sectors moving in opposite directions. Only the OEWS term is nominally significant (p = 0.0001, against p = 0.10 for CPS); both are identified by three AI-era periods, so the nominal p overstates the evidence for either. Both apply that AI term at about four times the highest adoption it was estimated on.

This is each sector's projected change in employment share, in percentage points, from the start date to 2030. It uses the reference scenario: steady unemployment and logistic AI adoption. Sectors are ordered by the OEWS projection, and the two panels share that order.

- **OEWS:** May 2025 → May 2030, from OEWS sector totals.
- **CPS:** November 2026 → December 2030, from the CPS A-19 monthly panel, projected from the raw (not seasonally adjusted) November 2026 shares. A-19 is a different CPS product from the 22-sector rollup the CPS slope is estimated on. The seasonally adjusted start is charted in `forecast_cps_start_basis.md`.

Each sector shows:
- **Dot:** the projected change, blue for a gain and red for a loss.
- **Blue band:** the 5th–95th percentile across 2,000 bootstrap resamples of the historical periods. The 95 (OEWS) and 257 (CPS) replicates that could not identify the AI term were skipped, which narrows the band.
- **Grey band:** sector noise, the typical yearly scatter of a sector around the fitted slope, accumulated over the horizon.

It is a conditional projection, not a forecast of employment levels. Total employment is held at its start level, so only shares move.

## Reading

Measured 2026-12-05 from `forecast_sector_paths.csv` (filter `unemployment_scenario == "steady"` and `adoption_fit == "logistic"`, n = 22 sectors) and `forecast_sector_stability.csv`. Under the rationalized CPS `main` specification (`2024_2025` break excluded), CPS and OEWS project the **same sign** on all sectors, though the CPS bootstrap band crosses zero for all 22 sectors because `β_AI` (`p = 0.58`) rests on two clean AI-era years.

| Sector | OEWS change (band; LOO) | CPS change (band; LOO) |
|---|---|---|
| Office and Administrative Support | −4.47 (−7.17, −3.78; −6.07 to −4.12) | −1.78 (−4.34, +0.40; −4.00 to −0.11) |
| Healthcare Practitioners and Technical | +1.44 (+1.18, +2.70; +1.31 to +2.13) | +0.55 (−0.11, +1.52; +0.03 to +1.37) |
| Management | +0.99 (+0.82, +1.74; +0.90 to +1.41) | +0.64 (−0.14, +1.68; +0.04 to +1.53) |
| Sales and Related | −0.61 (−1.24, −0.49; −0.95 to −0.55) | −0.31 (−0.89, +0.06; −0.80 to −0.02) |

LOO is the range across leave-one-period-out refits. CPS rows use the raw start (`start_basis == "raw"`). From the seasonally adjusted start (`2026-11`), the same four sectors read −1.79, +0.56, +0.64 and −0.31; across all 22 sectors the largest raw-versus-adjusted gap in projected change is 0.009 pp. That small gap follows from the shared slope path, since only the start shares differ; it bounds the seasonal effect on the start level and is not a robustness test.

**Only the signs are comparable across the panels, not the magnitudes.** The horizons differ (60 against 49 months), the employment bases differ, and CPS reaches SOC sectors through a crosswalk.

**The bands show one result repeated, not 22 independent ones.** Every sector's projection is the same slope path multiplied by that sector's fixed score. The OEWS band excludes zero for 20 of 22 sectors; the exceptions, Farming, Fishing, and Forestry and Business and Financial Operations, have scores near the employment-weighted mean. The CPS band excludes zero for 0 of 22.

**Leave-one-period-out refits keep the signs on both instruments.** Across all 22 sectors the refits keep the point estimate's sign for 21 of 22 on OEWS (the exception, Farming, Fishing, and Forestry, projects +0.0003 pp) and for 22 of 22 on CPS (`raw` start). On CPS, dropping any single period leaves Office and Administrative Support negative (−4.00 to −0.11 pp around −1.78 pp), because the positive structural baseline keeps the projected slope positive across LOO refits even when `β_AI` varies. Like the bands, this is one slope path repeated across 22 sectors, and it measures stability, not accuracy.

## Limitations

- The AI term rests on three periods per instrument and is extrapolated well beyond its adoption range (see `forecast_btos_adoption.md`). The projected 2030 slope lies above the historical range on OEWS; on CPS it lies below every ordinary year, inside the range only because of the 2002→2003 seam period.
- The bands exclude model-specification uncertainty.
- The CPS slope history crosses the 1991→92, 1993→94, 2002→03 and 2010→11 classification seams, kept in Stage 2 without a sensitivity row. The OEWS history excludes the 2009→10 and 2018→19 SOC level breaks (see `framework.md` § Composition Forecast, Method).
