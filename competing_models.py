"""Competing models: published task, automation and AI exposure indices as share-change candidates.

Purpose: load each external occupation index the share-change model comparison ranks
against the project's own scores, and carry it onto the two keys the level builders
use — SOC 2018 `OCC_CODE` (OEWS levels, CPS groups) and `occ1990dd` (CPS detailed).

Sources (URL, citation, occupation code system):
  • Routine, abstract and manual task content — https://ddorn.net/data/occ1990dd_task_alm.zip
    (Dorn data file B1). occ1990dd. David Autor and David Dorn, "The Growth of Low-Skill
    Service Jobs and the Polarization of the U.S. Labor Market", American Economic Review
    103(5), 1553–1597, 2013. Routine task intensity is their definition,
    RTI = ln(routine) − ln(manual) − ln(abstract); a task value ≤ 0 is bottom-coded to that
    task's smallest positive value before logging (19 manual and 1 abstract value in the
    published file), and the count is reported in a warning.
  • Offshorability — https://ddorn.net/data/occ1990dd_task_offshore.zip (Dorn data file B2).
    occ1990dd. Same citation (Autor and Dorn 2013).
  • Probability of computerisation — Appendix table of Carl Benedikt Frey and Michael A.
    Osborne, "The Future of Employment: How Susceptible Are Jobs to Computerisation?",
    Technological Forecasting and Social Change 114, 254–280, 2017; working-paper PDF at
    https://www.oxfordmartin.ox.ac.uk/downloads/academic/The_Future_of_Employment.pdf.
    SOC 2010 (702 codes, including a few OEWS aggregate, broad-group and minor-group codes).
    Published only as a PDF table, so it is vendored as seeds/competing_models/
    frey_osborne_2017_appendix.csv (rank, probability, label, soc_code), extracted from the
    PDF on 2026-12-07; see docs/seeds.md for the extraction checks.
  • AI Occupational Exposure (AIOE) — https://raw.githubusercontent.com/AIOE-Data/AIOE/main/
    AIOE_DataAppendix.xlsx, sheet "Appendix A". SOC 2010 (774 codes). Edward Felten, Manav Raj
    and Robert Seamans, "Occupational, Industry, and Geographic Exposure to Artificial
    Intelligence: A Novel Dataset and Its Potential Uses", Strategic Management Journal
    42(12), 2195–2217, 2021.
  • Software and robot exposure — Michael Webb, "The Impact of Artificial Intelligence on the
    Labor Market", working paper, Stanford University, January 2020. The scores are not
    published as a public file: the author's site (https://www.michaelwebb.co/) offers them
    only through a mailing-list sign-up form. `load_webb_exposure` reads
    seeds/competing_models/webb_2020_occ1990dd.csv if someone obtains and commits it
    (columns occ1990dd plus pct_software / pct_robot, or software_exposure / robot_exposure);
    absent, both candidates are omitted with a warning.
  • GPT exposure — Tyna Eloundou, Sam Manning, Pamela Mishkin and Daniel Rock, "GPTs are
    GPTs: Labor Market Impact Potential of LLMs", Science 384(6702), 1306–1308, 2024; already
    downloaded by download_data.py and carried in occupation_exposure_report.csv as
    `eloundou_exposure_mid` by O*NET-SOC code, collapsed here to SOC by the mean, as
    validate_bls does.
  • 2022 median wage level — data/output/bls_trends.csv (OEWS). Censored (`#`) and withheld
    (`*`) annual medians are left missing, never imputed.

Crosswalks: SOC 2010 codes are first resolved to detailed SOC 2010 codes (identity; the
OEWS aggregate-code seed; a minor-group code ending 000 to every code of its minor
group; a broad-group code ending 0 to every code of its broad group), a code's own
published score winning over one spread from an aggregate. They then go to SOC 2018
through the BLS crosswalk: a split 2010 code gives each 2018 code the same score, and
2018 codes merged from several 2010 codes take their equal-weight mean. occ1990dd
scores reach SOC 2018 through the occ1990dd bridge weights: a SOC code with several
occ1990dd owners takes the bridge-weight-weighted mean of their scores.

Inputs: the files above. Outputs: `build_candidate_tables()` returns
(soc_candidates_df keyed OCC_CODE, occ1990dd_candidates_df keyed occ1990dd); nothing is
written. The candidates' signs and families are registered in model_comparison_core.
"""

import io
import os
import warnings
import zipfile
from functools import reduce

import numpy as np
import pandas as pd

from harmonize_soc import load_aggregate_codes, load_soc_2010_to_2018, soc_vocabularies

DORN_TASKS_URL = "https://ddorn.net/data/occ1990dd_task_alm.zip"
DORN_OFFSHORABILITY_URL = "https://ddorn.net/data/occ1990dd_task_offshore.zip"
FELTEN_AIOE_URL = "https://raw.githubusercontent.com/AIOE-Data/AIOE/main/AIOE_DataAppendix.xlsx"

DORN_TASKS_PATH = "data/raw/occ1990dd_task_alm.zip"
DORN_OFFSHORABILITY_PATH = "data/raw/occ1990dd_task_offshore.zip"
FELTEN_AIOE_PATH = "data/raw/AIOE_DataAppendix.xlsx"
FREY_OSBORNE_PATH = "seeds/competing_models/frey_osborne_2017_appendix.csv"
WEBB_PATH = "seeds/competing_models/webb_2020_occ1990dd.csv"
EXPOSURE_REPORT_PATH = "data/output/occupation_exposure_report.csv"
TRENDS_PATH = "data/output/bls_trends.csv"

FELTEN_AIOE_SHEET = "Appendix A"
DORN_TASK_COLUMNS = ["task_routine", "task_manual", "task_abstract"]
WEBB_COLUMN_NAMES = {"pct_software": "software_exposure", "pct_robot": "robot_exposure"}
WEBB_VALUE_COLUMNS = ["software_exposure", "robot_exposure"]


def _source_missing(path: str, source: str) -> bool:
    """Warn naming the absent file; True when it is absent."""
    if os.path.exists(path):
        return False
    warnings.warn(f"{source}: {path} not found; its candidates are omitted", UserWarning, stacklevel=3)
    return True


SOURCE_PARSE_ERRORS = (zipfile.BadZipFile, StopIteration, KeyError, ValueError)


def _parse_or_omit(parse_source, path: str, source: str) -> pd.DataFrame | None:
    """Run a loader's parse; a file that is present but unreadable (an error page saved
    under the right name, a zip without its Stata member, a renamed column) warns naming
    the file and returns None, so its candidates are omitted rather than crashing the stage."""
    try:
        return parse_source(path)
    except SOURCE_PARSE_ERRORS as parse_error:
        warnings.warn(
            f"{source}: {path} could not be read ({type(parse_error).__name__}: {parse_error}); its candidates are omitted",
            UserWarning,
            stacklevel=3,
        )
        return None


def _read_dorn_stata(path: str, data_name: str) -> pd.DataFrame:
    """The one Stata file of a Dorn zip, skipping the macOS resource-fork copies."""
    with zipfile.ZipFile(path) as archive:
        member_name = next(name for name in archive.namelist() if name.endswith(f"{data_name}.dta") and not name.startswith("__MACOSX"))
        stata_bytes = archive.read(member_name)
    task_df = pd.read_stata(io.BytesIO(stata_bytes))
    return task_df.assign(occ1990dd=task_df["occ1990dd"].astype("int64"))


def load_dorn_tasks(path: str = DORN_TASKS_PATH) -> pd.DataFrame | None:
    """occ1990dd routine task intensity (Autor-Dorn definition) and abstract task content."""
    if _source_missing(path, "Autor-Dorn task content"):
        return None
    return _parse_or_omit(_parse_dorn_tasks, path, "Autor-Dorn task content")


def _parse_dorn_tasks(path: str) -> pd.DataFrame:
    task_df = _read_dorn_stata(path, "occ1990dd_task_alm")
    logged_tasks = {}
    bottom_coded_counts = {}
    for task_column in DORN_TASK_COLUMNS:
        task_values = task_df[task_column].astype(float)
        is_non_positive = task_values <= 0
        bottom_coded_counts[task_column] = int(is_non_positive.sum())
        smallest_positive = task_values[task_values > 0].min()
        logged_tasks[task_column] = np.log(task_values.where(~is_non_positive, smallest_positive))
    if any(bottom_coded_counts.values()):
        counts_text = ", ".join(f"{task_column}: {count}" for task_column, count in bottom_coded_counts.items())
        warnings.warn(
            f"Autor-Dorn task values <= 0 bottom-coded to the task's smallest positive value before logging ({counts_text})",
            UserWarning,
            stacklevel=4,
        )
    return pd.DataFrame(
        {
            "occ1990dd": task_df["occ1990dd"],
            "routine_task_intensity": logged_tasks["task_routine"] - logged_tasks["task_manual"] - logged_tasks["task_abstract"],
            "abstract_task_content": task_df["task_abstract"].astype(float),
        }
    )


def load_dorn_offshorability(path: str = DORN_OFFSHORABILITY_PATH) -> pd.DataFrame | None:
    """occ1990dd offshorability (Autor-Dorn 2013)."""
    if _source_missing(path, "Autor-Dorn offshorability"):
        return None
    return _parse_or_omit(_parse_dorn_offshorability, path, "Autor-Dorn offshorability")


def _parse_dorn_offshorability(path: str) -> pd.DataFrame:
    offshore_df = _read_dorn_stata(path, "occ1990dd_task_offshore")
    return pd.DataFrame({"occ1990dd": offshore_df["occ1990dd"], "offshorability": offshore_df["task_offshorability"].astype(float)})


def resolve_soc_2010_scores(
    published_df: pd.DataFrame,
    value_columns: list[str],
    vocabulary: set[str] | None = None,
    aggregate_codes_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Published SOC 2010 scores on detailed SOC 2010 codes; aggregate codes spread to their members.

    A code's own published score wins over one spread from an aggregate; a member reached
    by several aggregates takes their mean. Codes that resolve nowhere are dropped with a warning.
    """
    vocabulary = soc_vocabularies()["soc2010"] if vocabulary is None else vocabulary
    aggregate_codes_df = load_aggregate_codes() if aggregate_codes_df is None else aggregate_codes_df
    seed_rows_df = aggregate_codes_df[aggregate_codes_df["generation"] == "soc2010"]
    seed_members = {oews_code: sorted(set(rows_df["member_soc_code"])) for oews_code, rows_df in seed_rows_df.groupby("oews_code")}

    published_df = published_df.assign(OCC_CODE=published_df["OCC_CODE"].astype(str).str.strip())
    is_direct = published_df["OCC_CODE"].isin(vocabulary)
    direct_df = published_df.loc[is_direct, ["OCC_CODE", *value_columns]]
    spread_rows = []
    unresolved_codes = []
    for published_row in published_df.loc[~is_direct].to_dict("records"):
        soc_code = published_row["OCC_CODE"]
        if soc_code in seed_members:
            member_codes = seed_members[soc_code]
        elif soc_code.endswith("000"):
            member_codes = sorted(code for code in vocabulary if code[:4] == soc_code[:4])
        elif soc_code.endswith("0"):
            member_codes = sorted(code for code in vocabulary if code[:6] == soc_code[:6])
        else:
            member_codes = []
        if not member_codes:
            unresolved_codes.append(soc_code)
        spread_rows.extend(
            {"OCC_CODE": member_code, **{column: published_row[column] for column in value_columns}} for member_code in member_codes
        )
    if unresolved_codes:
        warnings.warn(f"SOC 2010 codes resolving to no detailed code were dropped: {unresolved_codes}", UserWarning, stacklevel=2)

    spread_df = pd.DataFrame(spread_rows, columns=["OCC_CODE", *value_columns])
    spread_df = spread_df[~spread_df["OCC_CODE"].isin(set(direct_df["OCC_CODE"]))]
    return pd.concat([direct_df, spread_df]).groupby("OCC_CODE", as_index=False)[value_columns].mean()


def soc_2010_to_2018_scores(
    soc_2010_scores_df: pd.DataFrame, value_columns: list[str], crosswalk_df: pd.DataFrame | None = None
) -> pd.DataFrame:
    """SOC 2010 scores on SOC 2018 codes: splits copy the score, merges take the equal-weight mean."""
    crosswalk_df = load_soc_2010_to_2018() if crosswalk_df is None else crosswalk_df
    edges_df = crosswalk_df[["from_code", "to_code"]].dropna().drop_duplicates()
    merged_df = soc_2010_scores_df.merge(edges_df, left_on="OCC_CODE", right_on="from_code", how="left")
    unmatched_codes = sorted(merged_df.loc[merged_df["to_code"].isna(), "OCC_CODE"].unique())
    if unmatched_codes:
        warnings.warn(f"SOC 2010 codes absent from the 2010-to-2018 crosswalk were dropped: {unmatched_codes}", UserWarning, stacklevel=2)
    merged_df = merged_df.dropna(subset=["to_code"])
    return merged_df.groupby("to_code", as_index=False)[value_columns].mean().rename(columns={"to_code": "OCC_CODE"})


def _soc_2010_index_on_2018(published_df: pd.DataFrame, value_column: str) -> pd.DataFrame:
    resolved_df = resolve_soc_2010_scores(published_df, [value_column])
    return soc_2010_to_2018_scores(resolved_df, [value_column])


def load_frey_osborne(path: str = FREY_OSBORNE_PATH) -> pd.DataFrame | None:
    """Frey-Osborne (2017) probability of computerisation on SOC 2018 codes."""
    if _source_missing(path, "Frey-Osborne computerisation probability"):
        return None
    appendix_df = pd.read_csv(path, dtype={"soc_code": str})
    published_df = pd.DataFrame(
        {"OCC_CODE": appendix_df["soc_code"], "computerisation_probability": appendix_df["probability"].astype(float)}
    )
    return _soc_2010_index_on_2018(published_df, "computerisation_probability")


def load_felten_aioe(path: str = FELTEN_AIOE_PATH) -> pd.DataFrame | None:
    """Felten-Raj-Seamans (2021) AI occupational exposure on SOC 2018 codes."""
    if _source_missing(path, "Felten-Raj-Seamans AIOE"):
        return None
    published_df = _parse_or_omit(_parse_felten_aioe, path, "Felten-Raj-Seamans AIOE")
    if published_df is None:
        return None
    return _soc_2010_index_on_2018(published_df, "ai_occupational_exposure")


def _parse_felten_aioe(path: str) -> pd.DataFrame:
    appendix_df = pd.read_excel(path, sheet_name=FELTEN_AIOE_SHEET, dtype={"SOC Code": str})
    return pd.DataFrame({"OCC_CODE": appendix_df["SOC Code"], "ai_occupational_exposure": appendix_df["AIOE"].astype(float)})


def load_webb_exposure(path: str = WEBB_PATH) -> pd.DataFrame | None:
    """Webb (2020) software and robot exposure, keyed occ1990dd (or SOC 2018 OCC_CODE from a SOC 2010 file)."""
    if _source_missing(path, "Webb software and robot exposure"):
        return None
    webb_df = pd.read_csv(path).rename(columns=WEBB_COLUMN_NAMES)
    value_columns = [column for column in WEBB_VALUE_COLUMNS if column in webb_df.columns]
    if not value_columns:
        warnings.warn(f"Webb software and robot exposure: {path} has none of {WEBB_VALUE_COLUMNS}; omitted", UserWarning, stacklevel=2)
        return None
    if "occ1990dd" in webb_df.columns:
        return webb_df.assign(occ1990dd=webb_df["occ1990dd"].astype("int64"))[["occ1990dd", *value_columns]]
    published_df = webb_df.assign(OCC_CODE=webb_df["OCC_CODE"].astype(str))
    return soc_2010_to_2018_scores(resolve_soc_2010_scores(published_df, value_columns), value_columns)


def load_eloundou(report_path: str = EXPOSURE_REPORT_PATH) -> pd.DataFrame | None:
    """Eloundou et al. GPT exposure (`eloundou_exposure_mid`), O*NET-SOC codes collapsed to SOC by the mean."""
    if _source_missing(report_path, "Eloundou GPT exposure"):
        return None
    report_df = pd.read_csv(report_path)
    if "eloundou_exposure_mid" not in report_df.columns:
        warnings.warn(f"Eloundou GPT exposure: {report_path} has no eloundou_exposure_mid; omitted", UserWarning, stacklevel=2)
        return None
    soc_codes = report_df["O*NET-SOC Code"].astype(str).str.split(".").str[0]
    return (
        report_df.assign(OCC_CODE=soc_codes)
        .groupby("OCC_CODE", as_index=False)["eloundou_exposure_mid"]
        .mean()
        .rename(columns={"eloundou_exposure_mid": "gpt_exposure"})
    )


def _is_flagged(flag_column: pd.Series) -> pd.Series:
    return flag_column.astype(str).str.strip().str.lower().eq("true")


def load_wage_level(trends_path: str = TRENDS_PATH) -> pd.DataFrame:
    """Log of the 2022 OEWS annual median wage; censored or withheld medians are NaN."""
    trends_df = pd.read_csv(trends_path, usecols=["OCC_CODE", "A_MEDIAN_2022", "A_MEDIAN_censored_2022", "A_MEDIAN_withheld_2022"])
    median_wage = pd.to_numeric(trends_df["A_MEDIAN_2022"], errors="coerce")
    is_usable = ~_is_flagged(trends_df["A_MEDIAN_censored_2022"]) & ~_is_flagged(trends_df["A_MEDIAN_withheld_2022"]) & (median_wage > 0)
    return pd.DataFrame({"OCC_CODE": trends_df["OCC_CODE"].astype(str), "log_median_wage_2022": np.log(median_wage.where(is_usable))})


def occ1990dd_to_soc_scores(occ1990dd_scores_df: pd.DataFrame, bridge_weights_df: pd.DataFrame, value_columns: list[str]) -> pd.DataFrame:
    """occ1990dd scores on SOC 2018 codes: the bridge-weight-weighted mean over each code's scored owners."""
    merged_df = bridge_weights_df.assign(occ1990dd=bridge_weights_df["occ1990dd"].astype("int64")).merge(
        occ1990dd_scores_df.assign(occ1990dd=occ1990dd_scores_df["occ1990dd"].astype("int64")), on="occ1990dd", how="inner"
    )
    soc_scores_df = pd.DataFrame(index=pd.Index(sorted(merged_df["soc_2018_code"].unique()), name="OCC_CODE"))
    for column in value_columns:
        scored_df = merged_df.dropna(subset=[column])
        weight_total = scored_df.groupby("soc_2018_code")["weight"].sum()
        weighted_total = (scored_df[column] * scored_df["weight"]).groupby(scored_df["soc_2018_code"]).sum()
        soc_scores_df[column] = weighted_total / weight_total.where(weight_total > 0)
    return soc_scores_df.reset_index()


def _merge_on(frames: list[pd.DataFrame], key: str) -> pd.DataFrame:
    return reduce(lambda left_df, right_df: left_df.merge(right_df, on=key, how="outer", validate="one_to_one"), frames)


def build_candidate_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(soc_candidates_df keyed OCC_CODE, occ1990dd_candidates_df keyed occ1990dd); absent sources omitted with a warning.

    occ1990dd-native candidates appear in both tables: natively at occ1990dd, and carried
    to SOC 2018 over the bridge weights. SOC-native candidates appear only in the SOC table;
    the detailed level builder carries them to occ1990dd itself.
    """
    occ1990dd_frames = [
        loaded_df
        for loaded_df in (load_dorn_tasks(DORN_TASKS_PATH), load_dorn_offshorability(DORN_OFFSHORABILITY_PATH))
        if loaded_df is not None
    ]
    soc_frames = [
        loaded_df
        for loaded_df in (load_frey_osborne(FREY_OSBORNE_PATH), load_felten_aioe(FELTEN_AIOE_PATH), load_eloundou(EXPOSURE_REPORT_PATH))
        if loaded_df is not None
    ]
    webb_df = load_webb_exposure(WEBB_PATH)
    if webb_df is not None:
        (occ1990dd_frames if "occ1990dd" in webb_df.columns else soc_frames).append(webb_df)

    if occ1990dd_frames:
        occ1990dd_candidates_df = _merge_on(occ1990dd_frames, "occ1990dd").sort_values("occ1990dd").reset_index(drop=True)
    else:
        occ1990dd_candidates_df = pd.DataFrame({"occ1990dd": pd.Series(dtype="int64")})
    native_columns = [column for column in occ1990dd_candidates_df.columns if column != "occ1990dd"]

    if not _source_missing(TRENDS_PATH, "OEWS 2022 wage level and occ1990dd bridge anchor"):
        soc_frames.append(load_wage_level(TRENDS_PATH))
        if native_columns:
            from occ1990dd_soc_bridge import build_bridge_weights, load_anchor_employment

            bridge_weights_df = build_bridge_weights(load_anchor_employment(TRENDS_PATH))
            soc_frames.append(occ1990dd_to_soc_scores(occ1990dd_candidates_df, bridge_weights_df, native_columns))

    if soc_frames:
        soc_candidates_df = _merge_on([frame.assign(OCC_CODE=frame["OCC_CODE"].astype(str)) for frame in soc_frames], "OCC_CODE")
        soc_candidates_df = soc_candidates_df.sort_values("OCC_CODE").reset_index(drop=True)
    else:
        soc_candidates_df = pd.DataFrame({"OCC_CODE": pd.Series(dtype=str)})
    return soc_candidates_df, occ1990dd_candidates_df
