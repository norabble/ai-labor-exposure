# Model vs. CPS Employment Growth — Major Group Level

Two charts, same layout, different model scores:

- **`cps_rebound_model_vs_actual.png`** — x-axis: employment-weighted mean `occupation_exposure` (rebound-adjusted, gross ≥ 0; correct sign is **negative**)
- **`cps_dynamic_model_vs_actual.png`** — x-axis: employment-weighted mean `net_employment_change` (dynamic model, signed; correct sign is **positive**)

![Rebound-adjusted vs. CPS](images/cps_rebound_model_vs_actual.png)

![Dynamic model vs. CPS](images/cps_dynamic_model_vs_actual.png)

## What these charts show

Each dot is one SOC major occupation group (n = 22). The x-axis is the model's aggregated prediction for that group. The y-axis is actual employment growth from BLS CPS Table A-19 (monthly household survey, not BLS OEWS) over the **since-OEWS** window — currently May 2025 → Nov 2026, the stretch OEWS does not yet cover.

The **year-over-year** window (when the year-earlier month exists; currently `Nov 2025 → Nov 2026`; an October endpoint has none because October 2025 was not collected during the federal shutdown) and the **post-break matched trailing YoY** (`10m` matched calendar months from January 2025 onward, currently January–September and November of 2025 against the same months of 2026, skipping the missing October) are reported in each chart's subtitle. Both windows are discussed alongside [cps_2026_direction.md](cps_2026_direction.md).

## How group scores are computed

For each major group:

```
group_score = Σ(model_score × BLS_employment) / Σ(BLS_employment)
```

Employment weights come from the most recent OEWS annual data (the latest `TOT_EMP_*` column, currently `TOT_EMP_2025`).

## Current results

Data: CPS A-19 monthly panel through November 2026; model scores from the current pipeline run.

| Model | Window | r | p | n | Correct sign? |
|-------|--------|--:|--:|--:|:-------------:|
| Rebound-adjusted | Since OEWS (May 2025 → Nov 2026) | +0.031 | 0.890 | 22 | No |
| Rebound-adjusted | Year-over-year (Nov 2025 → Nov 2026) | −0.359 | 0.101 | 22 | Yes (negative, expected negative) |
| Rebound-adjusted | Post-break trailing YoY (10m matched, Jan–Sep + Nov 2025 → same months 2026) | +0.025 | 0.913 | 22 | No |
| Dynamic net change | Since OEWS (May 2025 → Nov 2026) | +0.427 | 0.048 | 22 | Yes (positive, expected positive) |
| Dynamic net change | Year-over-year (Nov 2025 → Nov 2026) | +0.635 | 0.0015 | 22 | Yes (positive, expected positive) |
| Dynamic net change | Post-break trailing YoY (10m matched, Jan–Sep + Nov 2025 → same months 2026) | +0.271 | 0.222 | 22 | Yes (positive, expected positive) |

Measured 2026-12-05 from the validate stage's console output (`CPS cps_rebound_model_vs_actual.png`, `CPS cps_dynamic_model_vs_actual.png`; n = 22 major groups; each group weighted by its CPS employment at the window's start month; `p` is the two-sided test on the weighted r). Unweighted, the Since-OEWS (`May 2025 → Nov 2026`) rows read +0.145 (rebound) and +0.472 (dynamic), the `Nov 2025 → Nov 2026` single-month YoY rows read −0.185 and +0.237, and the post-Jan-2025 matched trailing YoY rows read +0.142 (rebound) and +0.261 (dynamic).

**Two of six results are nominally significant, both on the dynamic model's single endpoints, and the smoothed series is not** (threshold |r| ≈ 0.42 at n = 22). The dynamic model's r is +0.427 (p = 0.048) since OEWS (`May 2025 → Nov 2026`) and +0.635 (p = 0.0015) on the latest single-month year-over-year pair (`Nov 2025 → Nov 2026`), but +0.271 (p = 0.222) on the 10-month post-break matched trailing YoY, the series built to average over single-month endpoint noise. Both p values treat the 22 groups as equal units and do not adjust for the employment weights concentrating the result in fewer of them (`framework.md` § How correlations are weighted); no leave-one-out range has been computed for these CPS correlations, and the since-OEWS value sits at the n = 22 threshold. Three things limit what the two significant values can carry:

- **They are single endpoints of a series that has swung widely month to month.** The same single-month YoY statistic read +0.362 (p = 0.098) at September 2026 and −0.021 at May 2026 (see [model_signal_over_time.md](model_signal_over_time.md)); November is one more endpoint of that series, not a new test.
- **The YoY value rests on the employment weights.** Unweighted it is +0.237, so the weighted figure depends on the largest groups more than on the 22 as a whole. Which groups drive it has not been measured: Management (`+6.1%` YoY) and Office and Administrative Support (`−7.8%` YoY) are among the largest groups and moved most, but no leave-one-out has been run.
- **The two windows are not independent.** The year-over-year window is nested inside the since-OEWS window, and neither is seasonally adjusted.

All three dynamic-model results are the correct sign, but they share one predicted vector and the November 2026 endpoint, so that is one observation, not three. These data are consistent with a positive relationship on the dynamic model but do not establish one on CPS; the matched trailing series, the steadier measure, remains non-significant.

This is a material change from the previous model version. Before Adversarial share was counted as absorption capacity (it was scored as pure displacement, contradicting the framework's definition of Adversarial as a carve-out from Unbounded — see `framework.md` § Redistribution rule), the since-OEWS row read r = +0.482 (p = 0.023) and was cited as a cross-survey replication of the OEWS sector result. The change improved the OEWS fit at the time (composite r +0.528 → +0.542, unweighted; measured on major-group totals and weighted by employment the composite now reads +0.715) and removed the CPS one. The sectors that move most under the change — Legal, Sales and Related, Protective Service, Management — are the Adversarial-heavy ones. Whether their 2025→2026 CPS growth fits their changed scores has not been re-measured at the November 2026 endpoint, where Management's `+6.1%` YoY is among the large moves behind the positive weighted r. The since-OEWS value was lost after the change and is nominally significant again at +0.427 (p = 0.048); each reading is one endpoint of a household survey at n = 22, and the earlier significant value moved by 0.1 on a two-month shift in endpoints, so the gain, the loss and the return are all endpoint movements, not changes in the evidence. Treat the cross-survey replication as an open question rather than a settled one.

**The rebound-adjusted model has no support here.** Its correct sign is negative; the since-OEWS window returns a near-zero positive correlation (+0.031, p = 0.89), the post-break trailing YoY another (+0.025, p = 0.91), and the November year-over-year pair a moderate negative one (−0.359, p = 0.10). None is significant, so this is best read as no signal rather than as evidence for or against.

## Why the results are weak

**n = 22 has very low statistical power.** A true effect of |r| ≈ 0.2 is undetectable with 22 groups at conventional thresholds (need |r| ≈ 0.42 for p < 0.05). Adding CPS months does not help: n is the number of major groups, not the number of observations.

**Group-level aggregation dilutes the signal.** Bounded and Unbounded occupations with opposing trajectories pool within the same major group. "Computer and Mathematical" contains both fast-growing Unbounded roles and shrinking Bounded ones; the aggregate averages them out.

**CPS monthly data has high sampling variance.** Smaller groups (Farming, Legal, Life Science) carry margins of error that can exceed the measured change itself.

**Neither window is seasonally adjusted, and both cross the January 2026 population-control update.** Only the since-OEWS window also spans different calendar months (May→Nov). Farming, Fishing, and Forestry reads +3.3% over that window against +26.4% year-over-year (both measured 2026-12-05 from `cps_a19_panel.csv`); a gap that size in a small, seasonal group is a reminder that single-month CPS changes are noisy, and its cause is not tested here. The two dynamic-model r values (+0.427 and +0.635) are partly mechanical, since the year-over-year window is nested inside the since-OEWS window; they are not two independent confirmations.

**The window is short.** Major-group employment over a window of one to one-and-a-half years is driven by sector-specific confounders (interest rates, post-pandemic normalization, policy changes) that can swamp any structural-exposure relationship.

## Comparison with occupation-level and OEWS sector-level results

The occupation-level rebound-adjusted validation (n = 397 penetrated occupations, 2024→2025 OEWS, employment-weighted) finds r = −0.296 (p < 0.001) — significant because of the larger sample. The dynamic model's sector-level OEWS validation finds r = +0.715 (p = 0.0002) at n = 22 sectors. That is a different instrument and window (four years of OEWS data, against one short CPS window), so the two are not compared in level.

These charts are best read as a descriptive extension of the time series — showing the broad direction by group since OEWS ends — rather than as a validation. The OEWS-based charts ([dynamic_sector_level_employment_validation.md](dynamic_sector_level_employment_validation.md), [sector_level_employment_validation.md](sector_level_employment_validation.md)) remain the more reliable test.
