# CPS Occupational Unemployment Rate Changes

**File:** `cps_unemployment_rate_changes.png`

![CPS Occupational Unemployment Rate Changes](images/cps_unemployment_rate_changes.png)

## Data source

BLS Current Population Survey (CPS) monthly occupational unemployment rates for experienced unemployed workers (16 years and over, not seasonally adjusted), fetched via the BLS public API (`download_cps_unemployment.py`) into `seeds/cps_unemployment_panel.csv` and merged at runtime (`cps_unemployment_panel.py`):

- **SOC `11`–`39`:** `LNU04034019`–`LNU04034033`
- **SOC `41`–`53`:** `LNU04032220`, `LNU04032221`, `LNU04032223`, `LNU04032224`, `LNU04032225`, `LNU04032227`, `LNU04032228`

The panel covers **81 months (`2020-01` → `2026-10`)** across all 22 SOC major groups (`2025-10` is absent because CPS was not collected during the federal shutdown and is never interpolated).

## Why add occupational unemployment rates alongside employment counts

CPS Table A-19 employment headcounts jump every January when updated Census population controls are introduced without back-revision (notably the large January 2025 adjustment). Because an occupational unemployment rate is a ratio (`unemployed / experienced labor force`) within the same occupation group, proportional population-control level revisions largely cancel out between numerator and denominator. Comparing **matched-calendar-month 12-month trailing averages** (e.g., excluding `2025-10` cleanly from both numerator and denominator, leaving 11 matched months for `2025→2026`) also damps single-month household sampling noise while avoiding unadjusted seasonal swings.

## Measured results (2026-12-02)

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
| `latest_12m_yoy` | `2025-10` → `2026-10` | 11 | Rebound exposure (`+`) | +0.300 | +0.280 | 0.174 |
| `latest_12m_yoy` | `2025-10` → `2026-10` | 11 | Dynamic net change (`−`) | +0.083 | +0.090 | 0.713 |
| `latest_12m_yoy` | `2025-10` → `2026-10` | 11 | Observed AI coverage (`+`) | +0.416 | +0.404 | 0.054 |
| `2022_to_latest` | `2022-12` → `2026-10` | 12 | Rebound exposure (`+`) | +0.113 | +0.115 | 0.617 |
| `2022_to_latest` | `2022-12` → `2026-10` | 12 | Dynamic net change (`−`) | +0.145 | +0.093 | 0.520 |
| `2022_to_latest` | `2022-12` → `2026-10` | 12 | Observed AI coverage (`+`) | +0.320 | +0.245 | 0.147 |

### Latest 12-month movers (`latest_12m_yoy`, 11 matched months ending `2026-10`)

- **Largest unemployment-rate increases (rising slack):** Healthcare support (`3.96% → 4.39%`, `+0.43 pp`), Construction and extraction (`5.45% → 5.87%`, `+0.42 pp`), Business and financial operations (`2.55% → 2.95%`, `+0.41 pp`), Computer and mathematical (`3.03% → 3.39%`, `+0.36 pp`), Farming, fishing, and forestry (`8.37% → 8.66%`, `+0.29 pp`), Arts, design, entertainment, sports, and media (`5.25% → 5.53%`, `+0.28 pp`).
- **Largest unemployment-rate declines (tightening):** Food preparation and serving (`7.16% → 6.61%`, `−0.55 pp`), Production (`4.19% → 3.83%`, `−0.36 pp`), Transportation and material moving (`5.99% → 5.65%`, `−0.35 pp`), Community and social service (`2.24% → 1.89%`, `−0.35 pp`).

In the most recent 12-month window (`latest_12m_yoy`), white-collar high-exposure groups such as Business and financial operations (`+0.41 pp`) and Computer and mathematical (`+0.36 pp`) experienced rising unemployment while lower-exposure service and blue-collar groups tightened, yielding `r = +0.416` (`p = 0.054`) against observed AI coverage — borderline at `n = 22` and not yet statistically significant at α = 0.05, while dynamic net change stays near zero (`r = +0.083`, `p = 0.713`).

## Honest limitations

- **Experienced workers only:** Occupational unemployment rates in BLS CPS Table A-30 / `LNU040` series cover experienced unemployed persons (those who worked within the last 5 years) classified by last job held, excluding new entrants with no prior occupation.
- **Borderline small-sample power (`n = 22`):** With 22 SOC major groups, a `p = 0.054` correlation (`r = +0.416`) is suggestive rather than confirmatory, and reflects aggregate group-level slack rather than within-group task reallocation.
- **Matched 11-month average where `2025-10` is missing:** `2024_to_2025` and `latest_12m_yoy` drop October from both halves of the comparison so calendar seasonality remains balanced without interpolating the federal shutdown gap.
