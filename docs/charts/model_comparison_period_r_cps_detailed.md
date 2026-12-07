# Share-Change Model Comparison: Signed r by Period — CPS Detailed Occupation

**File:** `model_comparison_period_r_cps_detailed.png`, produced by `model_comparison.py` (the `compare` stage).

![Signed r by period, CPS detailed occupation level](images/model_comparison_period_r_cps_detailed.png)

## What this chart shows

The same layout as [`model_comparison_period_r_oews_occupation.md`](model_comparison_period_r_oews_occupation.md), at the CPS detailed-occupation level: occ1990dd occupations tabulated from IPUMS CPS microdata, periods from 1983 onward. One panel per candidate family, one line per candidate; each point is the employment-weighted correlation across occupations between the candidate's score and that period's employment-share change, multiplied by the candidate's declared sign.

The headline rules of `cps_detailed_validation.py` apply: in each period only occupations reliable at both ends (relative standard error under the cutoff) and carrying a demand-type label are scored. Coding-seam periods (grey bands) and COVID periods (red bands) are excluded and left as gaps. The blue shaded region is the AI era (2022→23 onward). The constant-share benchmark has no correlation and is not drawn.

Year-over-year growth at this grain is mostly sampling noise (`cps_detailed_reliability.csv`), so every line is biased toward zero and swings from period to period; read the ranking's averages rather than single periods. The chart is not drawn when gate G4 (the occ1990dd bridge check) fails.

## Reading

Measured results are recorded in `docs/framework.md` § Share-Change Model Comparison. The numbers behind the chart are in `data/output/model_comparison_period_scores.csv` (`level == "cps_detailed"`).
