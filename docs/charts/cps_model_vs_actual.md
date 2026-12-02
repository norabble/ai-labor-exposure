# Model vs. CPS Employment Growth — Major Group Level

Two charts, same layout, different model scores:

- **`cps_rebound_model_vs_actual.png`** — x-axis: employment-weighted mean `occupation_exposure` (rebound-adjusted, gross ≥ 0; correct sign is **negative**)
- **`cps_dynamic_model_vs_actual.png`** — x-axis: employment-weighted mean `net_employment_change` (dynamic model, signed; correct sign is **positive**)

![Rebound-adjusted vs. CPS](images/cps_rebound_model_vs_actual.png)

![Dynamic model vs. CPS](images/cps_dynamic_model_vs_actual.png)

## What these charts show

Each dot is one SOC major occupation group (n = 22). The x-axis is the model's aggregated prediction for that group. The y-axis is actual employment growth from BLS CPS Table A-19 (monthly household survey, not BLS OEWS) over the **since-OEWS** window — currently May 2025 → Oct 2026, the stretch OEWS does not yet cover.

The **year-over-year** window (when the year-earlier month exists; currently unavailable for October 2026 because October 2025 was not collected during the federal shutdown) and the **post-break matched trailing YoY** (`9m` matched calendar months from January 2025 onward, currently `2025-01..2025-09` vs `2026-01..2026-09`) are reported in each chart's subtitle. Both windows are discussed alongside [cps_2026_direction.md](cps_2026_direction.md).

## How group scores are computed

For each major group:

```
group_score = Σ(model_score × BLS_employment) / Σ(BLS_employment)
```

Employment weights come from the most recent OEWS annual data (the latest `TOT_EMP_*` column, currently `TOT_EMP_2025`).

## Current results

Data: CPS A-19 monthly panel through October 2026; model scores from the current pipeline run.

| Model | Window | r | p | n | Correct sign? |
|-------|--------|--:|--:|--:|:-------------:|
| Rebound-adjusted | Since OEWS (May 2025 → Oct 2026) | +0.116 | 0.606 | 22 | No |
| Rebound-adjusted | Year-over-year (Sep 2025 → Sep 2026, latest available YoY month) | −0.068 | 0.764 | 22 | Yes (negative, expected negative) |
| Rebound-adjusted | Post-break trailing YoY (9m matched, Jan–Sep 2025 → Jan–Sep 2026) | +0.129 | 0.566 | 22 | No |
| Dynamic net change | Since OEWS (May 2025 → Oct 2026) | +0.261 | 0.240 | 22 | Yes (positive, expected positive) |
| Dynamic net change | Year-over-year (Sep 2025 → Sep 2026, latest available YoY month) | +0.362 | 0.098 | 22 | Yes (positive, expected positive) |
| Dynamic net change | Post-break trailing YoY (9m matched, Jan–Sep 2025 → Jan–Sep 2026) | +0.136 | 0.547 | 22 | Yes (positive, expected positive) |

Measured 2026-12-02 from the validate stage's console output (`CPS cps_rebound_model_vs_actual.png`, `CPS cps_dynamic_model_vs_actual.png`; n = 22 major groups; each group weighted by its CPS employment at the window's start month; `p` is the two-sided test on the weighted r). Unweighted, the Since-OEWS (`May 2025 → Oct 2026`) rows read +0.114 (rebound) and +0.305 (dynamic), the `Sep 2025 → Sep 2026` single-month YoY rows read +0.038 and +0.190, and the post-Jan-2025 matched trailing YoY rows read +0.210 (rebound) and +0.208 (dynamic). Single-month `Oct 2025 → Oct 2026` YoY is omitted because October 2025 was not collected during the federal shutdown and is never interpolated, so `2026-10` leaves the 9-month post-break matched trailing YoY unchanged (`2025-01..2025-09` vs `2026-01..2026-09`).

**No result is conventionally significant** (0 of 6; smallest p = 0.098, against a threshold of |r| ≈ 0.42 at n = 22). The dynamic model's r is +0.261 since OEWS (`May 2025 → Oct 2026`), +0.362 on the latest single-month year-over-year pair (`Sep 2025 → Sep 2026`), and +0.136 on the post-break matched trailing YoY — all the correct sign and none significant. These data do not distinguish a weak positive relationship from none.

This is a material change from the previous model version. Before Adversarial share was counted as absorption capacity (it was scored as pure displacement, contradicting the framework's definition of Adversarial as a carve-out from Unbounded — see `framework.md` § Redistribution rule), this row read r = +0.482 (p = 0.023) and was cited as a cross-survey replication of the OEWS sector result. The change improved the OEWS fit at the time (composite r +0.528 → +0.542, unweighted; measured on major-group totals and weighted by employment the composite now reads +0.715) and removed the CPS one. The sectors that move most under the change — Legal, Sales and Related, Protective Service, Management — are the Adversarial-heavy ones, and their 2025→2026 CPS growth does not line up with their improved scores the way their 2022→2025 OEWS growth does. Which survey is closer to the truth for those sectors is not determinable from the data on hand; the CPS reading is one endpoint of a household survey at n = 22, and the earlier significant value moved by 0.1 on a two-month shift in endpoints, so neither the old result nor its loss should carry much weight. Treat the cross-survey replication as an open question rather than a settled one.

**The rebound-adjusted model has no support here.** Its correct sign is negative; the since-OEWS window returns a small positive correlation (+0.141) and the year-over-year window a small negative one (−0.068). Neither is anywhere near significant (p = 0.53 and p = 0.76), so this is best read as no signal rather than as evidence for or against.

## Why the results are weak

**n = 22 has very low statistical power.** A true effect of |r| ≈ 0.2 is undetectable with 22 groups at conventional thresholds (need |r| ≳ 0.43 for p < 0.05). Adding CPS months does not help: n is the number of major groups, not the number of observations.

**Group-level aggregation dilutes the signal.** Bounded and Unbounded occupations with opposing trajectories pool within the same major group. "Computer and Mathematical" contains both fast-growing Unbounded roles and shrinking Bounded ones; the aggregate averages them out.

**CPS monthly data has high sampling variance.** Smaller groups (Farming, Legal, Life Science) carry margins of error that can exceed the measured change itself.

**Neither window is seasonally adjusted, and both cross the January 2026 population-control update.** Only the since-OEWS window also spans different calendar months (May→Sep). Farming, Fishing, and Forestry reads +16.6% over that window against +10.7% year-over-year (both measured 2026-10-02 from `cps_a19_panel.csv`), a 5.9 pp gap that part-seasonal agricultural hiring may explain; this is not tested here. This is one reason to weight the year-over-year row over the since-OEWS one. The two dynamic-model r values (+0.253 and +0.362) are partly mechanical, since the year-over-year window is nested inside the since-OEWS window; they are not two independent confirmations.

**The window is short.** Major-group employment is driven by sector-specific confounders (interest rates, post-pandemic normalization, policy changes) that dominate a roughly one-year AI signal.

## Comparison with occupation-level and OEWS sector-level results

The occupation-level rebound-adjusted validation (n = 397 penetrated occupations, 2024→2025 OEWS, employment-weighted) finds r = −0.296 (p < 0.001) — significant because of the larger sample. The dynamic model's sector-level OEWS validation finds r = +0.715 (p = 0.0002) at n = 22 sectors. That is a different instrument and window (four years of OEWS data, against one short CPS window), so the two are not compared in level.

These charts are best read as a descriptive extension of the time series — showing the broad direction by group since OEWS ends — rather than as a validation. The OEWS-based charts ([dynamic_sector_level_employment_validation.md](dynamic_sector_level_employment_validation.md), [sector_level_employment_validation.md](sector_level_employment_validation.md)) remain the more reliable test.
