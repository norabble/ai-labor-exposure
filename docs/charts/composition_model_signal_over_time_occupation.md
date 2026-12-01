# Composition Model Signal Over Time — Occupation Level (1999→2025)

`data/output/visualizations/composition_model_signal_over_time_occupation.png`,
produced by `composition_era_validation.py`.

The occupation-level twin of
[`composition_model_signal_over_time.md`](composition_model_signal_over_time.md).
Identical layout, identical four score lines, identical COVID bands and 2022
boundary — the only difference is the unit of observation. Each point is a
Pearson r across **harmonized SOC units** rather than across 22 major groups, so
n rises from 22 into the hundreds and the same occupation definitions carry every
period instead of moving with SOC survivorship.

Unit scores are the employment-weighted mean over a unit's 2022 OEWS members
(`build_unit_scores` in `validate_bls.py`); unit growth comes from
`bls_harmonized_trends.csv`. Both are the same inputs
`model_signal_over_time_occupation.png` already uses.

## What it shows

Each period's r is weighted by each unit's start-of-period employment; measured
2026-12-01 from `composition_cycle_decomposition_occupation.csv` (n = 24 periods)
and the composition stage's console output.

**The baseline is also positive at occupation level.** The composition-only
intercept is +0.115 (nominal p < 0.0001) with a cyclical term of +0.081 (nominal
p < 0.0001), from a predictor carrying no technology data at all. Harmonized
units carry their sector's composition, so this includes the between-sector
signal and does not by itself show a within-sector mechanism.

**The AI-era terms take the same signs at both levels.** Weighted, the two levels
agree in sign on every score's AI-era term. Occupation units carry their
sector's composition and both levels rest on the same three AI-era periods, so
this agreement is not independent confirmation of an AI-specific increment:

| Score | sector `ai_era` | occupation `ai_era` |
|---|---:|---:|
| `composition_net_change` | +0.204 (p = 0.089) | +0.092 (p = 0.065) |
| `net_employment_change` | **+0.522 (p = 0.0003)** | **+0.234 (p = 0.0004)** |
| `occupation_exposure` | −0.409 (p = 0.0053) | −0.223 (p = 0.0002) |
| `observed_exposure` | −0.334 (p = 0.0072) | −0.188 (p = 0.0003) |

The dynamic redistribution model's AI-era premium — the strongest AI-specific
result in the project at sector level — is also nominally significant at
occupation level (+0.234, p = 0.0004), as are the two gross exposure measures',
at the correct negative sign. Composition-only's is positive and not significant at either
level.

Unweighted, the dynamic model's occupation-level premium was absent (+0.011,
p = 0.651), and an earlier version of this page read that as the direct
measurement of the limitation `docs/framework.md` records under
[Scope and limitations](../framework.md#scope-and-limitations): that the dynamic
model "is better understood as identifying *which sectors absorb displaced labor*
than as predicting *occupation-specific flows*." Weighted, this chart no longer
measures that. Harmonized units carry their sector's composition with them, so
an occupation-level correlation includes the between-sector signal; the
limitation is tested by removing it, and the sector-adjusted validation still
finds no within-sector signal (composite +0.062, p = 0.087; see
`dynamic_model_growth_validation.md`).

**Magnitudes are uniformly smaller than at sector level.** Expected: sector
means average away idiosyncratic occupation-level noise, which raises r without
adding information. Levels with different n are not compared in magnitude;
compare within a level, never across.

## Reading cautions

**The composition score ties heavily.** It is a function of demand-type mix
alone, so occupations with identical Bounded/Unbounded/Adversarial composition
get identical scores — **239 of 770 occupations (31%) share one value**, and there
are only 513 distinct scores across 770 occupations. Pearson r is bounded by that
tie structure in a way it is not at sector level, where employment-weighted
aggregation hides it. Read the composition line's *magnitude* with that in mind;
its significance and sign are unaffected.

**Higher n is not proportionally higher power.** Units within a sector are
correlated, so the effective sample is well below the nominal unit count.

**The demand-type labels are from 2025 O\*NET task statements applied backwards**,
and are more anachronistic the further back a period sits — as everywhere in this
project.

**The COVID periods are plotted but excluded from every statistic**, matching the
sector chart.

## Related

- `docs/charts/composition_model_signal_over_time.md` — the sector-level original
- `docs/charts/model_signal_over_time_occupation.md` — the same unit of
  observation for the AI-era models, without the composition line
- `docs/framework.md` § Demand Composition Model — the model and its full result
  tables
