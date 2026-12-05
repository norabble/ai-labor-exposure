# CPS Employment Direction by Major Group

**File:** `cps_2026_direction.png`

![CPS Employment Direction](images/cps_2026_direction.png)

## Data source

BLS Current Population Survey (CPS), Table A-19: *Employed people by occupation, sex, and age* (household data, not seasonally adjusted). The chart uses the **Total (16 years and over)** column.

The A-19 page is a rolling web table that shows only the latest reference month and the same month one year earlier, and BLS replaces it in place each month. The panel behind this chart therefore does not depend on it: `download_cps_history.py` pulls the same 22 series from the BLS API for every month from 2020-01 (October 2025 is absent, since CPS was not collected during the federal shutdown), and the A-19 page is fetched only to cross-check that history. The panel is `seeds/cps_a19_panel.csv`, and the chart's date range is read from it rather than hardcoded — it advances automatically as new months land.

This is **not** BLS Occupational Employment and Wage Statistics (OEWS). Key differences:

| Dimension | BLS OEWS (pipeline primary) | CPS Table A-19 (this chart) |
|-----------|-----------------------------|-----------------------------|
| Frequency | Annual (May reference month) | Monthly |
| Sample size | ~1.1M employer records | ~60k household interviews |
| Occupation detail | ~830 SOC 6-digit codes | 22 SOC major groups |
| Latest available | May 2025 | November 2026 |
| Seasonally adjusted | n/a (annual) | No |
| Wage data | Yes | No |

## What this chart shows

Each SOC major group gets a pair of bars (when a year-earlier month exists), colored by its dominant demand type (from `exposure_volume_by_group.csv`):

- **Since OEWS** (solid) — from the last panel month at or before the OEWS reference month through the latest CPS month. Currently **May 2025 → Nov 2026**. This is the window the chart exists to show: the stretch of time OEWS does not yet cover.
- **Year-over-year** (hatched) — the latest month against the same month a year earlier, shown when the year-earlier month is present in the panel. For **November 2026** it compares against **November 2025**. The bar is omitted only for an October 2026 endpoint, because **October 2025 was not collected during the federal shutdown** and is never interpolated.

The anchor is deliberately pinned to the OEWS handoff rather than to the earliest month in the panel, so back-filling older CPS history does not change what the solid bars mean. It is May 2025 itself, the OEWS reference month, now that the panel carries that month.

## How to interpret it

Read this as a directional signal — which broad groups are expanding vs. contracting — not as a precise measurement. CPS monthly figures carry sampling error, and changes smaller than ~2% are within the margin of noise for many groups.

**Demand type coloring** reflects whether the group's modeled AI exposure is driven mainly by Bounded (structural displacement), Unbounded (productivity absorption), or Adversarial (arms-race) tasks. If the model is correct, Bounded groups should tend toward contraction and Unbounded/Adversarial groups toward expansion.

**Measured `May 2025 → Nov 2026` movers (`2026-12-05`):** Both bars appear on the current chart (`n = 22` groups from `data/output/cps_a19_panel.csv`). On the solid `Since OEWS` bars, seventeen groups move by more than 2% (`17 = 9 expanding + 8 contracting`; Arts, Design, Entertainment, Sports, and Media is `+2.006%`) and `5` by less. The ±2% band is approximate, and for small groups such as Farming, Legal and Life Science the margin of error is wider: **Expanding (9 above +2.0%):** Life, Physical, and Social Science (`+10.2%`), Computer and Mathematical (`+9.5%`), Architecture and Engineering (`+7.1%`), Healthcare Practitioners and Technical (`+7.1%`), Management (`+6.9%`), Transportation and Material Moving (`+3.4%`), Farming, Fishing, and Forestry (`+3.3%`), Legal (`+2.5%`), and Arts, Design, Entertainment, Sports, and Media (`+2.0%`). **Contracting (8 below −2.0%):** Construction and Extraction (`−12.7%`), Building and Grounds Cleaning and Maintenance (`−8.4%`), Healthcare Support (`−7.2%`), Protective Service (`−5.3%`), Personal Care and Service (`−4.8%`), Installation, Maintenance, and Repair (`−4.1%`), Food Preparation and Serving (`−2.3%`), and Office and Administrative Support (`−2.1%`). **Inside ±2% (5):** Community and Social Service (`+1.7%`), Business and Financial Operations (`+0.5%`), Education, Training, and Library (`+0.4%`), Production (`−0.1%`), and Sales and Related (`−1.0%`). On the hatched `Nov 2025 → Nov 2026` bars, `12` groups sit outside ±2% (`5` expanding, `7` contracting). The largest moves are Farming, Fishing, and Forestry (`+26.4%`), Office and Administrative Support (`−7.8%`), Computer and Mathematical (`+7.5%`), Healthcare Practitioners and Technical (`+7.4%`), Construction and Extraction (`−7.3%`), Management (`+6.1%`), Architecture and Engineering (`+5.9%`) and Community and Social Service (`−5.6%`). The two windows disagree most for Farming, Fishing, and Forestry (`+3.3%` since May 2025 against `+26.4%` year over year), then Life, Physical, and Social Science (`+10.2%` against `+0.9%`) and Community and Social Service (`+1.7%` against `−5.6%`, the one pair of opposite sign); both windows are unadjusted, so no gap is attributed here. Every since-OEWS move crosses the unadjusted May→Nov calendar boundary and the January 2026 population-control update, so read these alongside the post-break matched-month trailing YoY series in [cps_model_vs_actual.md](cps_model_vs_actual.md) rather than in isolation.

## Honest limitations

- **The since-OEWS window is not seasonally adjusted and spans different calendar months.** May→Nov can pick up seasonal hiring patterns that have nothing to do with AI. When present, the year-over-year window compares the same calendar month, which is why both are shown.
- **Both windows cross a January (2026).** CPS introduces updated population controls with each January release and does not revise prior months, so part of any level change across that boundary is a definitional artifact rather than labor-market movement. A-19's own footnote flags this.
- The CPS captures employed persons, not job postings. A group can grow in employment while productivity-per-worker rises — consistent with either displacement (fewer workers, same output) or expansion (more output, same workers). Direction alone doesn't distinguish.
- CPS occupational coding is coarser than OEWS. "Computer and Mathematical Occupations" includes both software engineers (likely Unbounded, growing) and statistical assistants (likely Bounded, declining). The group average masks divergence within it.
- About eighteen months of CPS data (May 2025 → Nov 2026) cannot confirm or refute the model's long-run predictions. It is an early-window directional check only.
- CPS occupation coding changed with the 2018 SOC / 2020 Census update, so these categories are not comparable to pre-2020 CPS data. The panel is back-filled only to 2020-01 for that reason — see [cps_data_expansion.md](../cps_data_expansion.md).
