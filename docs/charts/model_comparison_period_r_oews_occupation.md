# Share-Change Model Comparison: Signed r by Period — OEWS Occupation

**File:** `model_comparison_period_r_oews_occupation.png`, produced by `model_comparison.py` (the `compare` stage).

![Signed r by period, OEWS occupation level](images/model_comparison_period_r_oews_occupation.png)

## What this chart shows

The period-by-period view behind the ranking chart ([`model_comparison_ranking.md`](model_comparison_ranking.md)) at the OEWS harmonized-occupation level. One panel per candidate family — demand-type taxonomy, AI exposure, routine task content, offshorability, automation, skills (wage level), naive benchmarks and the macro benchmark — and one line per candidate within it. Each point is the employment-weighted correlation, across harmonized SOC units, between the candidate's score and that period's employment-share change, multiplied by the candidate's declared sign. Points above zero are periods in which the candidate moved in its declared direction.

The blue shaded region is the AI era (2022→23 onward), marked as in [`composition_model_signal_over_time.md`](composition_model_signal_over_time.md). Red bands are the COVID periods, which are excluded and left as gaps. The constant-share benchmark has no correlation and is not drawn. The naive benchmarks start later than the static scores because they need earlier growth, and the macro benchmark needs five earlier periods to estimate each unit's cyclical sensitivity.

The project's own scores here reproduce the occupation-level era table (`composition_model_era_comparison_occupation.csv`); the `compare` stage stops if they do not.

## Reading

Measured results are recorded in `docs/framework.md` § Share-Change Model Comparison. The numbers behind the chart are in `data/output/model_comparison_period_scores.csv` (`level == "oews_occupation"`).
