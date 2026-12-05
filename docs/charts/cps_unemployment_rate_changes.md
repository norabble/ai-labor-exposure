# CPS Occupational Unemployment Rate Changes

**File:** `cps_unemployment_rate_changes.png`

![CPS Occupational Unemployment Rate Changes](images/cps_unemployment_rate_changes.png)

## Data source

BLS Current Population Survey (CPS) monthly occupational unemployment rates for experienced unemployed workers (16 years and over, not seasonally adjusted), fetched via the BLS public API (`download_cps_unemployment.py`) into `seeds/cps_unemployment_panel.csv` and merged at runtime (`cps_unemployment_panel.py`):

- **SOC `11`–`39`:** `LNU04034019`–`LNU04034033`
- **SOC `41`–`53`:** `LNU04032220`, `LNU04032221`, `LNU04032223`, `LNU04032224`, `LNU04032225`, `LNU04032227`, `LNU04032228`

The panel covers **82 months (`2020-01` → `2026-11`)** across all 22 SOC major groups (`2025-10` is absent because CPS was not collected during the federal shutdown and is never interpolated).

## Why add occupational unemployment rates alongside employment counts

CPS Table A-19 employment headcounts jump every January when updated Census population controls are introduced without back-revision (notably the large January 2025 adjustment). Because an occupational unemployment rate is a ratio (`unemployed / experienced labor force`) within the same occupation group, proportional population-control level revisions largely cancel out between numerator and denominator. Comparing **matched-calendar-month 12-month trailing averages** (e.g., excluding `2025-10` cleanly from both numerator and denominator, leaving 11 matched months for `2025→2026`) also damps single-month household sampling noise while avoiding unadjusted seasonal swings.

## Measured results (2026-12-05)

From `data/output/cps_unemployment_validation.csv` (`n = 22` SOC major groups per row; employment-weighted by mean CPS A-19 employment over each window's baseline period; `n = 22` two-sided α = 0.05 significance threshold is `|r| ≈ 0.42`):

| Window | Baseline → End | Matched months | Model score (expected sign) | Weighted r | Unweighted r | p-value |
|--------|----------------|---------------:|-----------------------------|-----------:|-------------:|--------:|
| `2022_to_2023` | `2022-12` → `2023-12` | 12 | Rebound exposure (`+`) | +0.000 | +0.092 | 0.999 |
| `2022_to_2023` | `2022-12` → `2023-12` | 12 | Dynamic net change (`−`) | +0.155 | +0.114 | 0.491 |
| `2022_to_2023` | `2022-12` → `2023-12` | 12 | Observed AI coverage (`+`) | +0.170 | +0.105 | 0.450 |
| `2023_to_2024` | `2023-12` → `2024-12` | 12 | Rebound exposure (`+`) | −0.173 | −0.166 | 0.441 |
| `2023_to_2024` | `2023-12` → `2024-12` | 12 | Dynamic net change (`−`) | +0.134 | −0.025 | 0.553 |
| `2023_to_2024` | `2023-12` → `2024-12` | 12 | Observed AI coverage (`+`) | −0.026 | −0.048 | 0.908 |
| `2024_to_2025` | `2024-12` → `2025-12` | 11 | Rebound exposure (`+`) | +0.206 | +0.163 | 0.358 |
| `2024_to_2025` | `2024-12` → `2025-12` | 11 | Dynamic net change (`−`) | −0.156 | +0.033 | 0.489 |
| `2024_to_2025` | `2024-12` → `2025-12` | 11 | Observed AI coverage (`+`) | +0.163 | +0.179 | 0.470 |
| `latest_12m_yoy` | `2025-11` → `2026-11` | 11 | Rebound exposure (`+`) | +0.278 | +0.311 | 0.210 |
| `latest_12m_yoy` | `2025-11` → `2026-11` | 11 | Dynamic net change (`−`) | +0.131 | +0.168 | 0.562 |
| `latest_12m_yoy` | `2025-11` → `2026-11` | 11 | Observed AI coverage (`+`) | +0.364 | +0.382 | 0.096 |
| `2022_to_latest` | `2022-12` → `2026-11` | 12 | Rebound exposure (`+`) | +0.100 | +0.165 | 0.657 |
| `2022_to_latest` | `2022-12` → `2026-11` | 12 | Dynamic net change (`−`) | +0.183 | +0.161 | 0.416 |
| `2022_to_latest` | `2022-12` → `2026-11` | 12 | Observed AI coverage (`+`) | +0.318 | +0.315 | 0.149 |

### Latest 12-month movers (`latest_12m_yoy`, 11 matched months ending `2026-11`)

Trailing December 2025–November 2026 against December 2024–November 2025, October dropped from both.

- **Largest unemployment-rate increases (rising slack):** Arts, design, entertainment, sports, and media (`5.28% → 5.61%`, `+0.33 pp`), Construction and extraction (`5.44% → 5.75%`, `+0.32 pp`), Business and financial operations (`2.65% → 2.90%`, `+0.25 pp`), Education, training, and library (`2.97% → 3.16%`, `+0.19 pp`), Management (`2.05% → 2.25%`, `+0.19 pp`), Computer and mathematical (`3.16% → 3.29%`, `+0.13 pp`).
- **Largest unemployment-rate declines (tightening):** Farming, fishing, and forestry (`9.22% → 7.75%`, `−1.46 pp`), Food preparation and serving (`7.09% → 6.65%`, `−0.44 pp`), Transportation and material moving (`5.99% → 5.63%`, `−0.36 pp`), Production (`4.17% → 3.84%`, `−0.34 pp`).

In the latest window (`latest_12m_yoy`), unemployment-rate changes correlate `r = +0.364` (`p = 0.096`) with observed AI coverage — suggestive at most at `n = 22`. The largest increases were Arts, design, entertainment, sports, and media (`+0.33 pp`) and Construction and extraction (`+0.32 pp`), followed by Business and financial operations (`+0.25 pp`). The window ending October 2026 read `+0.416` (`p = 0.054`); the two windows share 10 of 11 matched months, so the difference is endpoint movement, not a trend. Dynamic net change stays near zero and the wrong sign (`r = +0.131`, `p = 0.562`).

## Honest limitations

- **Experienced workers only:** Occupational unemployment rates in BLS CPS Table A-30 / `LNU040` series cover experienced unemployed persons (those who worked within the last 5 years) classified by last job held, excluding new entrants with no prior occupation.
- **Borderline small-sample power (`n = 22`):** With 22 SOC major groups, a `p = 0.096` correlation (`r = +0.364`) is suggestive at most, and reflects aggregate group-level slack rather than within-group task reallocation.
- **Matched 11-month average where `2025-10` is missing:** `2024_to_2025` and `latest_12m_yoy` drop October from both halves of the comparison so calendar seasonality remains balanced without interpolating the federal shutdown gap.
