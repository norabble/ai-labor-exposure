# Composition Model Signal Over Time (1999→2025)

`data/output/visualizations/composition_model_signal_over_time.png`, produced by
`composition_era_validation.py`.

Sector-level Pearson r between each model score and year-over-year employment
growth, one point per period, n = 22 sectors throughout. Ringed markers are
individually significant at p < 0.05. Red bands are the COVID periods (2019→20,
2020→21); the dashed blue line and shaded region mark the AI era from 2022→23.
Periods before 2005 come from OEWS files with an annual rather than May
reference period before 2003, so the 2002→03 interval is not a clean twelve
months.

Four lines, with different sign conventions — the redistribution models validate
with positive r (more net change → more growth), the gross exposure measures with
negative r (more exposure → less growth):

| Line | Score | Correct sign |
|---|---|---|
| Purple diamonds | `composition_net_change` — demand composition only, no technology data | + |
| Orange squares | `net_employment_change` — dynamic model on AI penetration | + |
| Blue circles | `occupation_exposure` — rebound-adjusted | − |
| Green triangles | `observed_exposure` — Anthropic observed task coverage | − |

## What it shows

Each point is weighted by start-of-period sector employment; figures measured
2026-12-01 from the composition stage.

**The composition-only line has a pre-AI signal.** It is significant in three
consecutive pre-AI periods — 2006→07 (+0.60), 2007→08 (+0.67), 2008→09 (+0.58) —
from a predictor containing no technology-exposure information at all. Its AI-era
values (+0.36, +0.49, +0.50; the last two individually significant) sit *inside*
that pre-AI range rather than above it.

**Its strongest periods are the financial crisis.** That is the chart's most
important feature and the reason the era comparison cannot be read on its own: a
pre-AI signal is consistent both with the taxonomy describing a general mechanism
and with it picking up cyclical sorting, since Bounded and clerical work is shed
in downturns and rehired in recoveries. `composition_cycle_decomposition.csv`
separates the two — the signal survives at zero cyclical movement (intercept
+0.254, p < 0.0001) but gains +0.136 per percentage point of rising unemployment
(p = 0.0018).

**The AI-penetration line sits higher after 2022.** Pre-2022 the two
redistribution lines have similar Fisher-z means (+0.278 for the AI model against
+0.235 for composition-only; the difference is not tested), but they fit
different years: composition-only peaks in the 2007–09 downturn, the AI model in
the 2010s recovery, where composition-only is never significant. After 2022 the
orange line sits above the purple one in all three periods (+0.60, +0.68, +0.69
against +0.36, +0.49, +0.50), and the cycle decomposition finds a nominally
significant AI-era term for the AI model (+0.522, p = 0.0003) against a smaller,
non-significant one for composition-only (+0.204, p = 0.089). The difference is
not tested and both rest on three AI-era periods, so this is consistent with
penetration adding information after 2022 but does not establish it.

## Reading cautions

**The demand-type labels are from 2025 O\*NET task statements applied backwards.**
Earlier periods are more anachronistic; `docs/framework.md` flags this for every
historical test in the project.

**Sector growth is the major-group total**, from `bls_sector_trends.csv` via
`sector_growth_series` — never the mean growth of the surviving detailed
occupations, which lose 97% of Computer and Mathematical employment before 2019.
See `docs/charts/model_signal_over_time.md` § How sector growth is measured.

**The COVID periods are plotted but excluded from every statistic.** 2019→20 and
2020→21 are shutdown and rehiring rather than any mechanism these models
describe, and they dominate the cycle term if left in. Note that composition-only
reaches +0.47 and is significant in 2019→20, which is consistent with the cyclical
reading and is precisely why it is excluded.

**n = 22 sectors needs r ≈ 0.42 for p < 0.05.** Two of the composition model's
three AI-era points clear it (+0.49, +0.50) and one does not (+0.36), on an AI-era
mean of +0.450; the one that does not (+0.36) is a null at n = 22, which cannot
distinguish low power from no signal.

## Related

- `docs/framework.md` § Demand Composition Model — the model, the D-invariance
  property that makes this test non-circular, and the full result tables
- `docs/charts/model_signal_over_time.md` — the same layout for the AI-era models
  alone, without the composition line
- `docs/model_vs_observed_exposure.md` § Confound: pre-existing sector
  composition — the observation this chart exists to test
