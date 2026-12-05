# Model Signal Over Time: Historical Baseline (1999→2025)

**File:** `model_signal_over_time.png`

![Model Signal Over Time](images/model_signal_over_time.png)

## What this chart shows

Sector-level Pearson r between each model score and YoY BLS employment growth,
plotted as a time series spanning 1999→2025. Each data point is a correlation
across n=22 SOC major sectors (employment-weighted means). Three model lines are
shown:

| Line | Score | Correct sign | Direction |
|------|-------|:------------:|-----------|
| Rebound-adjusted (blue) | `occupation_exposure` (≥ 0) | negative | More structural exposure → less growth |
| Dynamic net change (orange) | `net_employment_change` (signed) | positive | Predicted gainers actually grow |
| Observed AI coverage (green) | `observed_exposure` (≥ 0) | negative | Higher AI task usage → less growth |

Red shading marks COVID-disrupted periods (2019→20, 2020→21); blue shading marks
the AI era (2022→23 onward); significant periods (p < 0.05) are annotated.
Periods before 2005 come from OEWS files with an annual rather than May
reference period before 2003, so the 2002→03 interval is not a clean twelve
months.

A **separate right-hand panel** covers 2025→2026 from BLS CPS Table A-19. It is
not part of the line. See [The CPS panel](#the-cps-panel-2025-2026) below.

## Purpose

This chart answers the primary confound question: **is the AI-era sector signal
pre-existing, or does it emerge post-2022?** A pre-existing structural trend
would show consistent model correlations throughout 1999–2025. An AI-specific
effect would show a weak or absent pre-AI signal and a strengthening post-2022.

## What the chart shows

Every point is weighted by start-of-period sector employment; figures measured
2026-12-01 from the validate stage's per-period sector correlations (n = 22).

**The dynamic model tracks a pre-existing structural trend.** The dynamic
`net_employment_change` score is positive in 19 of the 21 non-COVID pre-AI
periods and significant in 6 of them, at +0.437 to +0.581: 2007→08 (+0.437) and
five periods of the 2010s recovery — 2010→11 (+0.438), 2011→12 (+0.463), 2014→15
(+0.514), 2015→16 (+0.461) and 2017→18 (+0.581, p = 0.005) — well before any AI
adoption. Unweighted, its pre-AI signal sat instead in the financial crisis
(+0.39 to +0.51 in 2006→09). Sectors that the dynamic model predicts to gain workers (high
Unbounded and Adversarial composition) were already growing faster in the pre-AI
economy. This is the long-running secular transition from Bounded
(supply-constrained) work toward demand-elastic work that industrialization and
technology have driven for decades — and it is what the demand-type
classification, as a general theory of labor-saving disruption, should show for
earlier waves of automation too.

**The AI era is the top of the series, modestly.** In 2022→23, 2023→24 and
2024→25 the dynamic model's r is +0.604 (p = 0.0029), +0.681 (p = 0.0005) and
+0.691 (p = 0.0004) — the three highest values in 1999→2025, above the pre-AI
peak of +0.581 in 2017→18. The signal was already there; the AI era sits a
little above it. Unweighted, the AI-era values sat inside the pre-AI range. The
cycle decomposition in `docs/framework.md` § Demand Composition Model finds an
AI-era term of +0.522 (nominal p = 0.0003), but it rests on the same three
periods, so the margin is consistent with acceleration and does not establish
it.

**The rebound-adjusted model has a pre-AI analog of the same size.** The blue
line is near zero or weakly positive through 2009→10, then turns negative — the
correct sign for a gross displacement measure — in every period from 2010→11 to
2018→19, at −0.324 to −0.556, significant in five of them (2011→12 to 2014→15,
and 2017→18 at −0.556), while Office and Administrative Support employment was
already falling (2018→19 crosses the SOC 2018 level break, where that sector
drops from 21.8M to 19.5M). The AI-era readings (−0.495, −0.522, −0.505, all significant)
sit inside that range, not beyond it, and all of them, like the composite, rest
on Office and Administrative Support (see `sector_level_employment_validation.md`).
The penetration-weighted term identifies clerical work, and clerical work was
shrinking long before generative AI. Unweighted, the pre-AI analog looked
smaller (−0.15 to −0.32 in 2016→19) and the AI era larger.

**The financial crisis (2007→09)** leaves the dynamic model positive (+0.437 in
2007→08, +0.279 in 2008→09) and the rebound-adjusted model near zero (−0.064,
+0.078). An earlier version of this page said the dynamic model flipped negative
in the crisis; it did not, weighted or unweighted.

**COVID disruption (2019→20, 2020→21):** Lockdown-induced sector shocks.
Physical sectors (Building/Grounds, Food Prep, Construction) were hit hardest,
and because those sectors have low AI exposure scores the gross models read
*positive* in 2019→20 (rebound-adjusted +0.146, observed coverage +0.238) — the
wrong sign for them, and not significant. These periods are excluded from every
statistic and are uninformative for AI trend detection.

## What this means for model interpretation

The **dynamic model** is tracking a structural property of the economy —
demand-elastic sectors have long grown faster. The pre-AI signal (significant in
6 of 21 periods, up to +0.581) means the model would appear predictive even
without AI; the AI-era values (+0.604, +0.681, +0.691) sit modestly above that
baseline. That is consistent with acceleration but does not establish it on
three periods. A pre-AI signal is the expected shape for a general theory of
labor-saving disruption.

The **rebound-adjusted model** shows a pre-AI analog as large as its AI-era
reading: −0.324 to −0.556 from 2010→11 to 2018→19, against −0.495 to −0.522 in
the AI era (2018→19 crosses the SOC 2018 level break, where Office and
Administrative Support drops from 21.8M to 19.5M). It is the clerical-displacement term, visible before and after
generative AI, and it rests on Office and Administrative Support. The CPS panel
puts the same model at the *opposite* sign at four of six 2025→2026 endpoints
(see [The CPS panel](#the-cps-panel-2025-2026)), though the CPS values are not
significant, so they do not overturn the OEWS result.

The **observed AI coverage** model is mostly weakly positive before 2010 and negative
from 2010→11 on (−0.206 to −0.409), never significant, with AI-era values of
−0.330 to −0.416 — behaving like the rebound-adjusted model without the
demand-type discount. Its AI-era negative values are smaller in size than the
rebound-adjusted model's; the difference is not tested, and both rest on Office
and Administrative Support.

## The CPS panel (2025→2026)

OEWS stops at a May 2025 reference month, so the main line cannot reach the most
recent year. The right-hand panel fills that span using CPS Table A-19, the same
household survey behind [cps_model_vs_actual.md](cps_model_vs_actual.md).

**It is drawn as a separate panel, not as more points on the line, and that is
deliberate.** Three things make a spliced series misleading:

1. **Different survey.** OEWS is an employer establishment survey (~1.1M records,
   occupation coded by the employer). CPS is a household survey (~60k interviews,
   occupation self-reported). The two disagree on both levels and changes for
   reasons unrelated to AI.
2. **Different growth statistic.** An OEWS sector point is the employment-weighted
   mean of *occupation-level* growth rates among model-matched occupations in that
   sector. A CPS sector point is the growth of the *major-group total*, covering
   every occupation in the group including those the model never scored. The model
   score on the x-axis is built identically in both cases — an employment-weighted
   mean over occupations, weighted by `TOT_EMP_2025` — so only the y-variable
   differs, but that is enough.
3. **No overlapping period exists to calibrate them.** The panel reaches back to
   2020-01 and carries May 2025, OEWS's last reference month, so the two surveys
   share exactly one month, not a span. One month does not give an estimate of the
   offset between them, so it cannot be removed. Any apparent jump from the last
   OEWS point to the CPS panel is of unknown composition — part survey difference,
   part real change.

**The panel's x-axis is the endpoint month, not time.** Each endpoint pairs a
CPS month with the same month a year earlier, and only pairs whose year-earlier
month is at or after May 2025 (OEWS's last reference month) are kept, so the
endpoints are May, Jun, Jul, Aug, Sep and Nov 2026 (October 2026 has no
year-earlier month, since October 2025 was not collected). April 2026 is dropped: its window
starts in April 2025, a month before OEWS's handoff, so it overlaps a period OEWS
already covers. The six windows overlap one another (adjacent windows share most of
their twelve months), and all six measure *nearly the same 12-month
2025→2026 span* from endpoints up to six months apart, so they are repeated
measurements of one period, not six independent tests. The points are drawn
hollow and deliberately **unconnected**: their vertical spread is endpoint
sensitivity, not a trend. Reading the six as a rising or falling sequence is the
specific misreading this layout exists to prevent. Overlaid filled diamond markers (`D`) at the latest month (`2026-11`) show the **post-Jan-2025 matched-month trailing YoY** (`build_trailing_year_over_year_growth`), which averages January–September and November 2026 over the same months of 2025 (`10` months, skipping missing `2025-10`) so neither side straddles the January 2025 population-control break while averaging over single-month endpoint noise. The comparison between the two sides still crosses the January 2026 population-control update, which A-19 does not back-revise, so part of the trailing change is a control artifact of unmeasured size.

### What the panel currently shows

Measured 2026-12-05 from the validate stage's console output (`CPS year-over-year signal` and `Post-break trailing YoY`; n = 22 sectors per endpoint, each weighted by its CPS employment at the window's start month; p in parentheses). The n = 22 significance threshold is |r| ≈ 0.42.

| Model | May | Jun | Jul | Aug | Sep | Nov | Spread | 10m matched trailing YoY (ending Nov 2026) |
|-------|----:|----:|----:|----:|----:|----:|-------:|-------------------------------------------:|
| Rebound-adjusted (−r = correct) | +0.258 (0.246) | +0.030 (0.893) | +0.026 (0.908) | +0.004 (0.986) | −0.068 (0.764) | −0.359 (0.101) | 0.617 | +0.025 (0.913) [unw +0.142] |
| Dynamic net change (+r = correct) | −0.021 (0.927) | +0.188 (0.401) | +0.093 (0.682) | +0.236 (0.290) | +0.362 (0.098) | +0.635 (0.002) | 0.655 | +0.271 (0.222) [unw +0.261] |
| Observed AI coverage (−r = correct) | +0.355 (0.105) | +0.097 (0.669) | −0.014 (0.949) | +0.064 (0.777) | +0.028 (0.902) | −0.116 (0.609) | 0.470 | +0.124 (0.582) |

One cell is nominally significant: the dynamic model at the November 2026 endpoint (`r = +0.635`, `p = 0.002`; unweighted `+0.237`; the p does not adjust for the weights concentrating the result in a few large groups, and no leave-one-out range exists for it). No other model is significant at any single endpoint month (smallest other p = 0.098), and none is on the smoothed 10-month post-break trailing YoY average (`r = +0.025` to `+0.271`, smallest `p = 0.222`). The 10-month post-break average, which also contains November 2026, reads `+0.271` (`p = 0.222`) on the dynamic model, against the `0.655` spread across single-month endpoints (`−0.021` in May to `+0.635` in Nov); one trailing value cannot yet show how much of that spread it removes.

**The dynamic model does not clearly reproduce on CPS.** Across the six endpoint months
of the one 2025→2026 span, r ranges from −0.021 to +0.635 (the correct sign at
five of six). Only the latest endpoint, November, is significant at n = 22, and it
is the endpoint with the largest gap between its weighted and unweighted values;
the smoothed matched trailing series is not significant. The range is endpoint
sensitivity, not six tests, and one significant endpoint among six does not make
a replication. The CPS panel is a separate instrument
and is not compared in level with the OEWS line. This changed when Adversarial share was added to absorption
capacity: the previous model version read +0.24, +0.37 and +0.48 (p = 0.023)
here (endpoints of the same span; the one significant value is a single endpoint of it), and the Adversarial-heavy sectors whose scores rose — Legal, Sales,
Protective Service, Management — fit their 2022→2025 OEWS growth better but
their 2025→2026 CPS growth worse. See `cps_model_vs_actual.md` for the
discussion. The cross-survey replication is an open question.

**The rebound-adjusted model does not reproduce on CPS.** Its OEWS
AI-era values are negative, the correct sign (−0.522, p = 0.013, in 2023→24;
−0.505, p = 0.017, in 2024→25; n = 22 sectors, occupation_exposure,
major-group growth). Across the six CPS endpoint months r ranges from −0.359 to
+0.258, the wrong sign at four of six, and none is significant (smallest
p = 0.101), so this is a failure to reproduce rather than a contradiction — but it is a
caution against treating the OEWS-era negative signal as established. Which of the
three explanations above accounts for the flip is not determinable from the data
on hand.

**Observed AI coverage is wrong-signed at four of the six endpoint months** on
employment (r from −0.116 to +0.355, none significant at n = 22; smallest
p = 0.105),
consistent with its weak employment showing throughout. (Its sector-level
*wage* signal is a different matter — see
`anthropic_observed_sector_level_wage_validation.md`.)

### Why CPS is absent from the occupation-level chart

[model_signal_over_time_occupation.md](model_signal_over_time_occupation.md) has
no CPS panel. A-19 publishes 22 major groups and no occupation detail, so there is
nothing to correlate at the occupation level. Adding CPS there would require the
detailed-occupation CPS route sketched in
[cps_data_expansion.md](../cps_data_expansion.md), which is unimplemented.

## How sector growth is measured

The model score on the x-axis of every point is the 2025-employment-weighted
mean over the scored occupations in each sector. Sector *growth* is **not** the
weighted mean of those occupations' growth rates. It is the change in the
sector's total employment, read from the major-group summary row of each year's
OEWS file (`data/output/bls_sector_trends.csv`).

The distinction matters before 2019. Detailed-occupation joins are anchored at
the 2022 code set, and the SOC 2018 revision renumbered whole blocks: Computer
and Mathematical retains four small mathematics occupations, 3% of its
employment, in every year before 2019, so a survivor-based sector growth rate
for that sector would have been the growth of actuaries and statisticians
standing in for software developers. Major-group codes are the same across SOC
2000, 2010 and 2018, so the totals series is complete for all 22 sectors in all 26 periods. Switching to it lowered several pre-AI points — the dynamic model's
unweighted 2009→10 r fell from +0.35 to +0.00 and the rebound-adjusted 2016→19
values roughly halved — while the AI-era points moved little.

Two level breaks remain even at major-group level, because the SOC revisions
moved some occupations between groups: 2009→2010 and 2018→2019 (Office and
Administrative Support drops from 21.8M to 19.5M across the latter). Those two
periods should be read with that in mind.

The occupation-level chart (`model_signal_over_time_occupation.png`) solves the
same survivorship problem at finer grain, correlating on harmonized SOC units
rather than major-group totals — see *Harmonized units* in
[model_signal_over_time_occupation.md](model_signal_over_time_occupation.md).
