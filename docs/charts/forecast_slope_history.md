# Composition Projection: Slope History

**File:** `forecast_slope_history.png`

![Composition projection slope history](images/forecast_slope_history.png)

## What this chart shows

Each point is one year's **slope**: across the 22 SOC major sectors, how much a sector's employment share grew, relative to total employment, per unit of its dynamic-model score (`net_employment_change`, employment-weighted to sector), fitted by least squares weighted by each sector's start-year employment. Error bars are 95% confidence intervals. A positive slope means sectors the model scores as absorbing labor gained share that year.

Grey crosses mark periods left out of the decomposition: COVID (2019→20, 2020→21), the two OEWS SOC-revision level breaks (2009→10, 2018→19), and CPS 2025→26, whose 2026 figure averages only January–August. The CPS classification seams (1991→92, 1993→94, 2002→03, 2010→11) are **not** excluded. The orange line is the Stage 2 fit, `β_structural + β_cycle·ΔU + β_AI·A`, evaluated at each year's unemployment change and AI adoption. A is zero before 2023, so the AI term only shapes the last three fitted points.

The left panel is estimated from OEWS sector totals (1999–2025). The right panel uses the CPS 22-sector rollup (1983–2025). That is the CPS instrument's *estimation* history; its projection starts from CPS Table A-19.

## Reading

Measured 2026-12-01 from `forecast_slope_decomposition.csv` (main specification) and `forecast_period_slopes.csv`, Stage 1 slopes weighted by start-year sector employment.

| Instrument | β_structural | β_cycle | β_AI | n | R² |
|---|---|---|---|---:|---:|
| OEWS | +0.0569 (p < 0.0001) | +0.0045 (p = 0.64) | +1.0577 (se 0.2105, p = 0.0001) | 22 | 0.604 |
| CPS | +0.0802 (p < 0.0001) | −0.0085 (p = 0.59) | −0.7158 (se 0.4280, p = 0.10) | 40 | 0.089 |

The figures published before weighting (measured 2026-10-02, unweighted slopes) were: OEWS β_cycle +0.0523 (p < 0.0001), β_AI +0.6666 (p = 0.0016); CPS β_AI −1.0684 (p = 0.039).

**The instruments agree on the structural term.** Both are positive and significant, so in ordinary years the score sorts sector shares in the same direction on both. Neither has a significant cycle term.

**The AI term has opposite signs on the two instruments and is significant on OEWS only. Each is identified by three periods.** The p-values above are computed with n = 22 and 40, so they overstate the evidence for a term that rests on three. The CPS term is not significant in any specification (p = 0.079 to 0.12; with the partial-year 2025→26 period added, β_AI −0.3636, p = 0.12).

In the raw slopes:
- **OEWS:** the AI-era periods are 0.165, 0.186 and 0.176, against a pre-2023 mean of 0.055 over 19 periods.
- **CPS:** they are 0.141, 0.062 and −0.104, against a pre-2023 mean of 0.072 over 37 periods. One period, 2024→25, carries most of the difference.
- **Both:** the 2022→23 period overlaps post-COVID rehiring.

See `docs/framework.md` § Composition Forecast.

## Limitations

- Three AI-era periods identify β_AI on each instrument.
- The CPS rollup reaches SOC sectors through a crosswalk split (`occ1990dd_soc_bridge.py`), so its sector growth is not directly comparable to the OEWS major-group totals. The two instruments are never spliced.
