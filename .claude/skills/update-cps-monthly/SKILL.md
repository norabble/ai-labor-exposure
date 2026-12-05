---
name: update-cps-monthly
description: Use after a BLS Employment Situation release (first Friday of the month, sometimes the second) to pull the new CPS month into the A-19 panel, the occupational unemployment panel and the ten-group occupation panel, re-run the CPS-dependent stages, promote the seeds, and update every dated figure — or when asked whether new monthly CPS data is out.
---

# Monthly CPS update

The CPS forecast and validation charts move forward one month per Employment
Situation release. This is the whole routine; skipping a step leaves seeds, charts
and prose describing different months.

**Sandbox.** Every command that reaches api.bls.gov or www.bls.gov
(`download_cps_history.py`, `download_cps_unemployment.py`, `node download_cps.js`,
the pipeline run) must run outside the Bash sandbox; headless Chrome crashes inside
it. In a sandboxed session `uv run` can also fail because uv cannot write its
cache — `.venv/bin/python` is equivalent, so use it wherever `uv run` is shown
below. `git commit` needs the sandbox off too: the pre-commit hook writes its stash
to `~/.cache/pre-commit`, which is read-only inside it.

**This routine mirrors `.github/workflows/release.yml`.** Every download step and
seed promotion there should appear here. When a new monthly source is added to the
pipeline, add it to both in the same commit.

## 1. Is the month out?

The release lands at 8:30 ET on the first Friday (second when the first falls too
early in the month). Check the API directly — it is the source:

    uv run python -c "from download_cps_history import fetch_history_payload, parse_api_payload; print(parse_api_payload(fetch_history_payload())['month'].max())"

Compare with `tail -1 seeds/cps_a19_panel.csv`. Same month → stop; nothing to do.

`parse_api_payload` raises if any month lacks one of the 22 groups. A partially
published month therefore shows up as an error: read it as "not out yet or
incomplete", not as a bug to bypass.

## 2. Fetch

    uv run download_cps_history.py
    uv run download_cps_unemployment.py
    node download_cps.js

A `ValueError` saying the A-19 page disagrees with the BLS API is a real finding:
a series ID moved or one product was revised. Stop and report it; never bypass it.

Both API scripts print the month range they saved; both should end at the new
month. If `download_cps_unemployment.py` is skipped, `validate` silently rebuilds
the unemployment panel from the previous month's cache.

## 3. Re-run

    uv run main.py validate composition forecast

`composition` re-fetches the ten-group occupation series. Cache files covering the
current year expire after 24 hours automatically
(`historical_displacement.CURRENT_YEAR_CACHE_MAX_AGE_SECONDS`), so only a re-run
within 24 hours of an earlier same-day run can still serve the previous month.
Check: the latest year's `months_observed` in `data/output/cps_occupation_panel.csv`
must equal the A-19 panel's month count for that year. If it is one short, delete
`data/raw/bls_api/*_<this year>.json` and re-run `composition forecast`.

For this routine the forecast stage prints the 22 × 12 seasonal-factor table and
writes `data/output/cps_seasonal_factors.csv`. A line reading
"⚠ … seasonally adjusted start skipped" means the factors could not be estimated —
report it; do not carry on as if the adjusted start were current.

## 4. Promote the seeds

    cp data/output/cps_a19_panel.csv seeds/
    cp data/output/cps_unemployment_panel.csv seeds/
    cp data/output/cps_occupation_panel.csv seeds/

**Monthly seeds (A-19 and unemployment).** Each diff should add exactly 22 rows,
one per group, for the one new month. Existing rows keep their
`source_reference_month` stamp and change only if BLS revised a value; a revised
row takes the new stamp. Two known exceptions in the line diff, neither a revision:

- **A-19: the year-ago month is restamped.** The A-19 page carries the latest month
  and the same month a year earlier, and the page merge stamps both with the release
  month, so the year-ago rows (e.g. 2025-11 in the 2026-11 update) take the new
  stamp with unchanged values. Accept it.
- **Unemployment: every row is restamped.** `download_cps_unemployment.py` stamps
  the whole pull with its latest month and, unlike `cps_panel.merge_api_history`,
  has no stamp-preserving merge. Restore the old stamp on unchanged rows (below)
  so the diff shows only the real change.

Compare the values, not the line diff, and restore unemployment stamps:

    import subprocess, io
    import pandas as pd
    keys = ["month", "soc_major"]
    for seed, value_column in [("cps_a19_panel.csv", "employed_thousands"),
                               ("cps_unemployment_panel.csv", "unemployment_rate")]:
        old = pd.read_csv(io.StringIO(subprocess.run(
            ["git", "show", f"HEAD:seeds/{seed}"], capture_output=True, text=True, check=True).stdout), dtype=str)
        new = pd.read_csv(f"seeds/{seed}", dtype=str)
        both = old.merge(new, on=keys, how="outer", suffixes=("_old", "_new"), indicator=True)
        print(seed, both["_merge"].value_counts().to_dict())  # expect 22 right_only, 0 left_only
        shared = both[both["_merge"] == "both"]
        revised = shared[shared[f"{value_column}_old"].astype(float) != shared[f"{value_column}_new"].astype(float)]
        print(revised)  # expect empty unless BLS revised
        if seed == "cps_unemployment_panel.csv":
            merged = new.merge(old[keys + [value_column, "source_reference_month"]], on=keys, how="left", suffixes=("", "_old"))
            unchanged = merged[f"{value_column}_old"].notna() & (
                merged[value_column].astype(float) == merged[f"{value_column}_old"].astype(float))
            merged.loc[unchanged, "source_reference_month"] = merged.loc[unchanged, "source_reference_month_old"]
            merged[new.columns].to_csv(f"seeds/{seed}", index=False)

Any row in a `revised` print is a BLS revision: report it (see § Revisions).

**Occupation seed.** `seeds/cps_occupation_panel.csv` carries the same four
columns as the output (`year, cps_group, employed_thousands, months_observed`), and
copying it should change only the current year's ten rows. Verify the diff touches
only the current year; if it touches any earlier year, that is a revision or a
fetch problem — report it rather than committing it.

## 5. Charts

    uv run check_charts.py

Copy each stale image from `data/output/visualizations/` to `docs/charts/images/`.
`check_charts.py` cannot flag a chart that has no committed fingerprint, so also
copy the regenerated image for every `docs/charts` page whose figures you update in
step 6 (the text must match the image). Then copy `chart_manifest.json`.

## 6. Dated figures

    grep -rn -E "<previous month name> 20[0-9]{2}|<previous YYYY-MM>" docs README.md

Update each with the `record-measured-result` skill. The figures that move every
month:

- the CPS chart pages: `cps_2026_direction.md`, `cps_model_vs_actual.md`,
  `model_signal_over_time.md` (CPS endpoint table), and
  `composition_model_signal_over_time_cps.md`
- `forecast_cps_start_basis.md` and `forecast_sector_change_2030.md`
- the `docs/framework.md` § Composition Forecast table (raw and seasonally adjusted
  CPS starts), and the CPS era-comparison and cycle-decomposition lines that read the
  ten-group occupation panel — they drift as each month extends that panel's partial
  year
- the `docs/outputs.md` month counts
- `cps_unemployment_rate_changes.md` (month count, the `latest_12m_yoy` and
  `2022_to_latest` rows, and the latest-window movers) and `docs/framework.md`
  § Phase 2 (matched trailing YoY, the OEWS-scale nowcast r, and the unemployment
  validation line)
- the `with_excluded_periods` CPS `β_AI` in `framework.md` and
  `forecast_slope_history.md`: that specification includes the partial `2025→26`
  period, whose unemployment-change regressor moves with each new month

Each new endpoint month also adds a point to the CPS year-over-year endpoint table.
An October endpoint has no year-over-year pair (October 2025 was never collected),
so the YoY rows and hatched bars disappear for that one month and return the next;
prose written in an October update that says YoY is unavailable must be rewritten,
not just re-numbered.

Then dispatch `claims-auditor` on every changed doc, and `inference-reviewer` if a
sign or significance verdict changed.

## 7. Commit

One commit for seeds, one for charts and docs. `uv run pytest tests/ -q` first.

## What does not move

The CPS slope is fitted on `cps_major_rollup_trends.csv`, built from the IPUMS
detailed panel — a local-only build. Monthly A-19 data never reaches it, so the
decomposition coefficients and the excluded-period label ("2026 averages N months")
stay put until the IPUMS panel is rebuilt. A change there in a monthly update is a
bug.

The seasonal factors themselves change only slightly month to month: a new month
adds at most one ratio per group. A large jump in a factor is worth investigating.

## Revisions

An empty `revised` print in step 4 is the expected result, not a sign revisions are
being dropped. Every series this routine reads is **not seasonally adjusted** CPS
(`LNU02…` employment, `LNU04…` unemployment rates, and Table A-19, which is NSA).
BLS does not revise NSA CPS estimates month to month. The January population-control
update changes levels going forward without revising earlier months, which is why
the docs treat each January as a break rather than expecting history to move. Only
*seasonally adjusted* CPS series are revised (each January, five years back), and
the payroll survey (CES) is revised monthly and benchmarked each February — neither
feeds this routine's panels.

The merges would still take a revision if one came: the A-19 and unemployment API
pulls cover 2020-01 onward every month, and the later pull wins. The ten-group
occupation panel only re-fetches from the seed's latest year forward, so a revision
to an earlier year there would be missed. That is acceptable for NSA data but would
need a full refetch if BLS ever re-issues history (as it has after a decennial
census).
