# Composition Projection: Raw vs Seasonally Adjusted CPS Start

**File:** `forecast_cps_start_basis.png`

![CPS projection from a raw and a seasonally adjusted start](images/forecast_cps_start_basis.png)

## What this chart shows

**It bounds how much the latest month's seasonal pattern moves the CPS projection's starting level. The chart has two panels.** Table A-19 is not seasonally adjusted, so the latest month's sector shares carry that month's seasonality into the projection. This is not a robustness test of the projection: only the start shares change, and the fitted slopes were estimated before either start existed (`forecast_slope_decomposition.csv` has no `start_basis` column), so near-identical projected changes follow by construction. It does not test whether seasonality affects the fitted slopes.

**Left panel, "Change to 2030 from each start".** Each sector has two bars: its projected change in employment share, in percentage points, from 2026-10 to 2030-12, under the reference scenario (steady unemployment, logistic AI adoption). The blue bar starts from the raw 2026-10 shares. The orange bar starts from the same shares divided by each sector's October seasonal factor and renormalised to sum to one. Sectors are ordered by the raw projection.

**Reading the factor in each label.** The factor is that sector's October seasonal factor (`cps_seasonal_factors.csv`). Above 1 means October runs seasonally high for the sector, so the adjusted start is lower than the raw one. Factors come from a centred 2×12 moving average; the ratios are taken from 2022 onward (the moving average behind them reaches back into 2021). October 2025 was never collected, so April–December factors rest on 3 years and January–March on 4.

**The raw start stays primary.** The other six forecast charts, and the CPS panel of `forecast_sector_change_2030.png`, use the raw start. This chart is the only place the adjusted start appears.

**Right panel, "2030 share: adjusted − raw".** One bar per sector, in the left panel's order: the adjusted start's projected 2030-12 share minus the raw start's, in percentage points (grey bars either side of a zero line; sign is read from direction, not colour). The left panel compares changes, which hide the seasonal effect because it sits in the start level and cancels out of a change. The right panel compares the levels where it shows.

## Reading

Measured 2026-12-02 from `forecast_sector_paths.csv` (filter `instrument == "cps"`, `unemployment_scenario == "steady"`, `adoption_fit == "logistic"`, n = 22 sectors), with Stage 1 slopes weighted by start-year sector employment. Change = (share at `as_of == "2030-12"` − share at `as_of == "2026-10"`) × 100, per `start_basis`.

- **The two starts give nearly the same projected change, as they must when only the start shares differ.** The absolute raw-versus-adjusted gap in projected change has median 0.003 pp (`0.0027` pp) and mean 0.004 pp (`0.0038` pp) across the 22 sectors.
- **The largest gaps in projected change are:**

| Sector | Raw change (pp) | Adjusted change (pp) | Gap (pp) |
|--------|----------------:|---------------------:|---------:|
| Office and Administrative Support | −1.843 | −1.863 | −0.020 |
| Management | +0.646 | +0.657 | +0.011 |
| Community and Social Service | +0.190 | +0.182 | −0.008 |

- **No sector changes sign** (0 of 22 have raw and adjusted changes of opposite sign), which follows from the shared slope path and is not independent evidence.

**The 2030 share gap is larger than the change gap, and it carries the start-share adjustment through almost unchanged.** Same filter, adjusted minus raw share at `as_of == "2030-12"`, times 100, n = 22 sectors: median absolute gap 0.049 pp, mean 0.058 pp, maximum 0.184 pp. The start column is the same difference at `as_of == "2026-10"`.

| Sector | 2026-10 start-share gap (pp) | 2030-12 share gap (pp) |
|--------|------------------------------:|-----------------------:|
| Production | +0.185 | +0.184 |
| Office and Administrative Support | +0.130 | +0.109 |
| Community and Social Service | −0.087 | −0.095 |
| Management | +0.083 | +0.094 |
| Arts, Design, Entertainment, Sports, and Media | −0.071 | −0.076 |

All 22 sectors have the same sign at start and at 2030 (22 of 22), the correlation between the two columns across sectors is 0.996, and the largest start-to-2030 movement in any sector's gap is 0.020 pp (Office and Administrative Support). The gap is positive for 10 sectors and negative for 12. So the seasonal effect is a level offset of up to about 0.18 pp that the projection does not remove or amplify. Against the raw projected change (same filter, `as_of == "2030-12"` share minus `as_of == "2026-10"` share, times 100), the 2030 gap exceeds the sector's projected change in 5 of 22 sectors (Business and Financial Operations `0.045` vs `−0.020`, Personal Care and Service `0.054` vs `+0.010`, Farming, Fishing, and Forestry `0.004` vs `−0.004`, Construction and Extraction `0.074` vs `−0.045`, and Production `0.184` vs `−0.086`) and exceeds half of it in 9 of 22.

## Limitations

- Each factor rests on 3 or 4 years per calendar month, so a single unusual year moves it. Farming, Fishing, and Forestry has the widest factor range, 0.300 (0.882 in April to 1.182 in July; `cps_seasonal_factors.csv`, max minus min `factor` per `soc_major`; next are Educational Instruction and Library 0.152 and Building and Grounds 0.134).
- The adjustment changes the start shares only; the score and the fitted slopes are not re-estimated, because `forecast_slope_decomposition.csv` is written before either start is built and has no `start_basis` column.
