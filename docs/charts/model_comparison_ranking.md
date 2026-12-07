# Share-Change Model Comparison: Ranking

**File:** `model_comparison_ranking.png`, produced by `model_comparison.py` (the `compare` stage).

![Share-change model comparison ranking](images/model_comparison_ranking.png)

## What this chart shows

Which model of year-over-year employment-share change predicts it best out of sample, at each of four levels: OEWS sector (22 SOC major groups), OEWS occupation (harmonized SOC units), the ten CPS occupation groups, and CPS detailed occupations (occ1990dd). One row of panels per level; levels are never pooled, because their units, weights and noise differ.

- **Left panel:** each candidate's mean out-of-sample R² over all non-excluded periods, with its 90% moving-block bootstrap interval (block length 3, 2,000 draws). For each period, a slope is fitted only on earlier periods (at least five) and used to predict that period's demeaned share change. Zero is the constant-share benchmark; a negative value means the candidate's past relationship predicted worse than no change at all.
- **Right panel:** mean signed r, the Fisher-z average of each period's employment-weighted correlation multiplied by the candidate's declared sign. Positive means the candidate moved in the direction it was declared to before scoring.

Candidates are ordered top to bottom by rank (`mean_oos_r2`). Colour marks the group: the project's own four scores, published indices (Autor–Dorn routine, abstract and offshorability; Frey–Osborne; Felten–Raj–Seamans; Eloundou et al.; 2022 wage level), naive benchmarks (persistence, trailing five-period trend, constant share) and the macro benchmark. Hollow markers are unranked. The y-axis label shows the coverage of an unranked candidate when coverage is why it is unranked (under 80% of eligible employment). The macro benchmark, `cyclical_beta`, sits below the dotted divider and is never ranked: it uses each period's realised unemployment change, which no static score knows in advance. Out-of-sample R² below −1 would be drawn at the axis floor with its value printed.

COVID periods are excluded at every level, and coding-seam periods also at the CPS detailed level; excluded periods are neither scored nor used to train. The CPS detailed row is absent when gate G4 (the occ1990dd bridge check) fails.

## Reading

Measured results are recorded in `docs/framework.md` § Share-Change Model Comparison. The numbers behind the chart are in `data/output/model_comparison_ranking.csv` (`era == "all"`).

## Limitations

- Webb (2020) software and robot exposure are registered but absent: the scores are not published as a public file.
- An external index's coverage can differ between the OEWS levels and the CPS detailed level, because SOC candidates are joined differently there (see `docs/outputs.md`).
- The interval is over periods, not units: it reflects how stable a candidate's predictive power is from year to year.
