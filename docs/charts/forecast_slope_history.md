# Composition Projection: Slope History

**File:** `forecast_slope_history.png`

![Composition projection slope history](images/forecast_slope_history.png)

## What this chart shows

Each point is one year's **slope**: across the 22 SOC major sectors, how much a sector's employment share grew, relative to total employment, per unit of its dynamic-model score (`net_employment_change`, employment-weighted to sector), fitted by least squares weighted by each sector's start-year employment. Error bars are 95% confidence intervals. A positive slope means sectors the model scores as absorbing labor gained share that year.

Grey crosses mark periods left out of the decomposition: COVID (2019→20, 2020→21), the two OEWS SOC-revision level breaks (2009→10, 2018→19), and CPS's classification/redesign breaks (`2002→03` Census 2002 occupation classification seam; `2024→25` Jan 2025 NAICS-2022 industry classification, Vintage 2024 population controls, and 2025 sample redesign break) plus the partial terminal year `2025→26` (2026 averages 8 months). The remaining earlier CPS seams (1991→92, 1993→94, 2010→11) are **not** excluded. The orange line is the Stage 2 fit, `β_structural + β_cycle·ΔU + β_AI·A`, evaluated at each year's unemployment change and AI adoption. A is zero before 2023, so the AI term only shapes the fitted points from 2023 onward.

The left panel is estimated from OEWS sector totals (1999–2025). The right panel uses the CPS 22-sector rollup (1983–2025). That is the CPS instrument's *estimation* history; its projection starts from CPS Table A-19.

## Reading

Measured 2026-12-05 from `forecast_slope_decomposition.csv` (main specification, with Bartlett-kernel Newey-West HAC SEs at `max_lags = 2`) and `forecast_period_slopes.csv`, Stage 1 slopes weighted by start-year sector employment.

| Instrument | β_structural | β_cycle | β_AI (std SE / p; HAC SE / p) | n | R² |
|---|---|---|---|---:|---:|
| OEWS | +0.0569 (p < 0.0001) | +0.0045 (p = 0.64) | +1.0577 (0.2105 / 0.0001; HAC 0.1825 / < 0.0001) | 22 | 0.604 |
| CPS | +0.0793 (p < 0.0001) | −0.0092 (p = 0.52) | +0.3647 (0.6450 / 0.58; HAC 0.3240 / 0.27) | 38 | 0.018 |

The figures published before weighting (measured 2026-10-02, unweighted slopes) were: OEWS β_cycle +0.0523 (p < 0.0001), β_AI +0.6666 (p = 0.0016); CPS β_AI −1.0684 (p = 0.039).

**The instruments agree on the structural term — and now agree in sign on `β_AI` once CPS's `2002→03` and `2024→25` breaks are excluded.** Both structural terms are positive and significant, and neither has a significant cycle term.

**Only OEWS shows a statistically significant AI increment, and a pre-AI secular trend accounts for most of it.** When `2024→25` (the Jan 2025 NAICS-2022 / Vintage-2024 control / sample redesign break) is reinstated (`with_excluded_periods`, n = 41), CPS `β_AI` flips to `−0.3642` (p = 0.12; `p_hac = 0.0056`). Excluding the two breaks leaves CPS `β_AI = +0.3647` (p = 0.58, HAC p = 0.27; `wage_salary` universe `+0.5561`, p = 0.38, HAC p = 0.14) — positive like OEWS, but identified on just two clean AI-era years (`2022→23`, `2023→24`). Meanwhile, adding a linear calendar-year trend (`with_time_trend`) to OEWS raises `R²` from `0.604` to `0.860` (`trend = +0.0057/yr`, p < 0.0001; HAC p = 0.0001), cuts pre-AI rolling-origin OOS RMSE from `0.0440` to `0.0289` (`forecast_stage2_oos_backtest.csv`), and reduces OEWS `β_AI` from `+1.0577` to `+0.2824` (p = 0.15; HAC p = 0.10). Dropping the 68%-leverage sector Office and Administrative Support (`without_soc_43`) also halves OEWS `β_AI` to `+0.5601` (p = 0.20; HAC p = 0.046).

In the raw slopes:
- **OEWS:** the AI-era periods are 0.165, 0.186 and 0.176, against a pre-2023 mean of 0.055 over 19 periods.
- **CPS:** the two included AI-era periods are 0.141 (`2022→23`) and 0.062 (`2023→24`), against a pre-2023 mean of 0.088 over 36 included periods (`2002→03` is −0.481 and `2024→25` is −0.104, both excluded).
- **Both:** the 2022→23 period overlaps post-COVID rehiring.

See `docs/framework.md` § Composition Forecast.

## Limitations

- Only 2–3 AI-era periods identify `β_AI` (3 on OEWS, 2 on CPS after excluding `2024→25`).
- OEWS's 6-panel / 3-year pooling creates strong serial correlation (`ρ₁ = +0.935` on `β_t`), and omitting its `+0.0057/yr` pre-AI trend inflates `β_AI` nearly fourfold.
- The CPS rollup reaches SOC sectors through a crosswalk split (`occ1990dd_soc_bridge.py`), so its sector growth is not directly comparable to OEWS major-group totals (though the `wage_salary` universe agrees in sign and raises `β_AI` to `+0.5561`). The two instruments are never spliced.
