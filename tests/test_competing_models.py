"""Tests for competing_models: loaders, crosswalks and the candidate tables, on small fixtures."""

import io
import os
import zipfile

import numpy as np
import pandas as pd
import pytest

import competing_models as cm

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "fixtures", "competing_models")


def _write_dorn_zip(zip_path, data_name: str, task_df: pd.DataFrame) -> str:
    """A zip shaped like Dorn's: one Stata file plus a README."""
    stata_buffer = io.BytesIO()
    task_df.to_stata(stata_buffer, write_index=False)
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(f"{data_name}.dta", stata_buffer.getvalue())
        archive.writestr(f"README for {data_name}.dta.txt", "fixture")
    return str(zip_path)


def _dorn_task_fixture() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "occ1990dd": np.array([4, 7, 8, 13], dtype=np.int16),
            "task_abstract": np.array([5.0, 0.0, 2.0, 1.0], dtype=np.float32),
            "task_routine": np.array([2.0, 4.0, 6.0, 3.0], dtype=np.float32),
            "task_manual": np.array([0.5, 0.25, 0.0, -1.0], dtype=np.float32),
        }
    )


def test_rti_is_log_routine_minus_log_manual_minus_log_abstract(tmp_path):
    zip_path = _write_dorn_zip(tmp_path / "occ1990dd_task_alm.zip", "occ1990dd_task_alm", _dorn_task_fixture())

    with pytest.warns(UserWarning, match=r"bottom-coded") as recorded:
        dorn_tasks_df = cm.load_dorn_tasks(zip_path)

    messages = " ".join(str(warning.message) for warning in recorded)
    assert "task_manual: 2" in messages
    assert "task_abstract: 1" in messages
    indexed_df = dorn_tasks_df.set_index("occ1990dd")
    # occ 4: no bottom-coding
    assert indexed_df.loc[4, "routine_task_intensity"] == pytest.approx(np.log(2.0) - np.log(0.5) - np.log(5.0))
    # occ 7: abstract 0 is bottom-coded to the smallest positive abstract value, 1.0
    assert indexed_df.loc[7, "routine_task_intensity"] == pytest.approx(np.log(4.0) - np.log(0.25) - np.log(1.0))
    # occ 8 and 13: manual 0 and -1 are bottom-coded to the smallest positive manual value, 0.25
    assert indexed_df.loc[8, "routine_task_intensity"] == pytest.approx(np.log(6.0) - np.log(0.25) - np.log(2.0))
    assert indexed_df.loc[13, "routine_task_intensity"] == pytest.approx(np.log(3.0) - np.log(0.25) - np.log(1.0))
    assert indexed_df.loc[7, "abstract_task_content"] == 0.0
    assert list(dorn_tasks_df.columns) == ["occ1990dd", "routine_task_intensity", "abstract_task_content"]
    assert dorn_tasks_df["occ1990dd"].dtype == np.int64


def test_dorn_offshorability_keyed_by_integer_occ1990dd(tmp_path):
    offshore_df = pd.DataFrame(
        {"occ1990dd": np.array([4.0, 7.0], dtype=np.float32), "task_offshorability": np.array([0.5, -1.2], dtype=np.float32)}
    )
    zip_path = _write_dorn_zip(tmp_path / "occ1990dd_task_offshore.zip", "occ1990dd_task_offshore", offshore_df)

    offshorability_df = cm.load_dorn_offshorability(zip_path)

    assert list(offshorability_df.columns) == ["occ1990dd", "offshorability"]
    assert offshorability_df["occ1990dd"].tolist() == [4, 7]
    assert offshorability_df["occ1990dd"].dtype == np.int64
    assert offshorability_df["offshorability"].tolist() == pytest.approx([0.5, -1.2])


def test_soc_2010_split_code_takes_same_score_and_merged_codes_average():
    crosswalk_df = pd.DataFrame(
        {
            "from_code": ["11-1111", "11-1111", "22-2221", "22-2222", "33-3331"],
            "to_code": ["11-1112", "11-1113", "22-2220", "22-2220", "33-3331"],
        }
    )
    soc_2010_scores_df = pd.DataFrame(
        {"OCC_CODE": ["11-1111", "22-2221", "22-2222", "33-3331"], "computerisation_probability": [0.3, 0.2, 0.6, 0.9]}
    )

    soc_2018_df = cm.soc_2010_to_2018_scores(soc_2010_scores_df, ["computerisation_probability"], crosswalk_df).set_index("OCC_CODE")

    assert soc_2018_df.loc["11-1112", "computerisation_probability"] == pytest.approx(0.3)
    assert soc_2018_df.loc["11-1113", "computerisation_probability"] == pytest.approx(0.3)
    assert soc_2018_df.loc["22-2220", "computerisation_probability"] == pytest.approx(0.4)
    assert soc_2018_df.loc["33-3331", "computerisation_probability"] == pytest.approx(0.9)
    assert soc_2018_df.index.is_unique


def test_soc_2010_aggregate_codes_resolve_to_members_and_direct_scores_win():
    vocabulary = {"29-1061", "29-1062", "29-1063", "25-1011", "25-1022", "15-1122", "15-1134", "15-1143"}
    aggregate_codes_df = pd.DataFrame(
        {
            "generation": ["soc2010"] * 3,
            "oews_code": ["15-1179"] * 3,
            "oews_title": ["Information Security Analysts, Web Developers, and Computer Network Architects"] * 3,
            "member_soc_code": ["15-1122", "15-1134", "15-1143"],
            "source": ["title"] * 3,
        }
    )
    published_df = pd.DataFrame(
        {
            "OCC_CODE": ["29-1060", "29-1062", "25-1000", "15-1179", "99-9999"],
            "computerisation_probability": [0.1, 0.5, 0.2, 0.3, 0.7],
        }
    )

    with pytest.warns(UserWarning, match=r"99-9999"):
        resolved_df = cm.resolve_soc_2010_scores(published_df, ["computerisation_probability"], vocabulary, aggregate_codes_df)

    resolved = resolved_df.set_index("OCC_CODE")["computerisation_probability"]
    # broad group 29-1060 gives its members its score, but 29-1062's own score wins
    assert resolved["29-1061"] == pytest.approx(0.1)
    assert resolved["29-1063"] == pytest.approx(0.1)
    assert resolved["29-1062"] == pytest.approx(0.5)
    # minor group 25-1000 reaches every 25-1 code
    assert resolved["25-1011"] == pytest.approx(0.2)
    assert resolved["25-1022"] == pytest.approx(0.2)
    # an OEWS aggregate code resolves through the seed
    assert resolved[["15-1122", "15-1134", "15-1143"]].tolist() == pytest.approx([0.3, 0.3, 0.3])
    assert "99-9999" not in resolved.index


def test_occ1990dd_to_soc_is_bridge_weighted_mean_over_owners():
    bridge_weights_df = pd.DataFrame(
        {
            "occ1990dd": [10, 10, 20],
            "soc_2018_code": ["11-1011", "11-1021", "11-1021"],
            "weight": [0.6, 0.25, 0.75],
        }
    )
    occ1990dd_scores_df = pd.DataFrame({"occ1990dd": [10, 20], "routine_task_intensity": [1.0, 3.0]})

    soc_scores_df = cm.occ1990dd_to_soc_scores(occ1990dd_scores_df, bridge_weights_df, ["routine_task_intensity"]).set_index("OCC_CODE")

    assert soc_scores_df.loc["11-1011", "routine_task_intensity"] == pytest.approx(1.0)
    assert soc_scores_df.loc["11-1021", "routine_task_intensity"] == pytest.approx((0.25 * 1.0 + 0.75 * 3.0) / (0.25 + 0.75))


def test_occ1990dd_to_soc_skips_owner_without_a_score():
    bridge_weights_df = pd.DataFrame({"occ1990dd": [10, 20], "soc_2018_code": ["11-1021", "11-1021"], "weight": [0.25, 0.75]})
    occ1990dd_scores_df = pd.DataFrame({"occ1990dd": [10, 20], "offshorability": [2.0, np.nan]})

    soc_scores_df = cm.occ1990dd_to_soc_scores(occ1990dd_scores_df, bridge_weights_df, ["offshorability"])

    assert soc_scores_df.set_index("OCC_CODE").loc["11-1021", "offshorability"] == pytest.approx(2.0)


def test_wage_level_is_log_of_2022_annual_median_censored_rows_dropped():
    wage_df = cm.load_wage_level(os.path.join(FIXTURE_DIR, "bls_trends_2022.csv")).set_index("OCC_CODE")

    assert wage_df.loc["11-1011", "log_median_wage_2022"] == pytest.approx(np.log(189520))
    assert wage_df.loc["43-9021", "log_median_wage_2022"] == pytest.approx(np.log(37790))
    assert np.isnan(wage_df.loc["29-1211", "log_median_wage_2022"])
    assert np.isnan(wage_df.loc["27-2011", "log_median_wage_2022"])


def test_eloundou_collapses_onet_codes_to_soc_by_mean():
    eloundou_df = cm.load_eloundou(os.path.join(FIXTURE_DIR, "occupation_exposure_report.csv")).set_index("OCC_CODE")

    assert eloundou_df.loc["11-1011", "gpt_exposure"] == pytest.approx(0.5)
    assert eloundou_df.loc["43-9021", "gpt_exposure"] == pytest.approx(0.9)


def _point_sources_at_fixtures(monkeypatch, tmp_path):
    """Every source path at a fixture; Webb, AIOE and Dorn offshorability left absent."""
    alm_path = _write_dorn_zip(tmp_path / "occ1990dd_task_alm.zip", "occ1990dd_task_alm", _dorn_task_fixture())
    monkeypatch.setattr(cm, "DORN_TASKS_PATH", alm_path)
    monkeypatch.setattr(cm, "DORN_OFFSHORABILITY_PATH", str(tmp_path / "absent_offshore.zip"))
    monkeypatch.setattr(cm, "WEBB_PATH", str(tmp_path / "absent_webb.csv"))
    monkeypatch.setattr(cm, "FELTEN_AIOE_PATH", str(tmp_path / "absent_aioe.xlsx"))
    monkeypatch.setattr(cm, "FREY_OSBORNE_PATH", os.path.join(FIXTURE_DIR, "frey_osborne.csv"))
    monkeypatch.setattr(cm, "EXPOSURE_REPORT_PATH", os.path.join(FIXTURE_DIR, "occupation_exposure_report.csv"))
    monkeypatch.setattr(cm, "TRENDS_PATH", os.path.join(FIXTURE_DIR, "bls_trends_2022.csv"))


def test_missing_source_warns_and_omits(monkeypatch, tmp_path):
    missing_path = str(tmp_path / "no_such_file.xlsx")
    with pytest.warns(UserWarning, match="no_such_file.xlsx"):
        assert cm.load_felten_aioe(missing_path) is None
    with pytest.warns(UserWarning, match="no_such_file.xlsx"):
        assert cm.load_frey_osborne(missing_path) is None
    with pytest.warns(UserWarning, match="no_such_file.xlsx"):
        assert cm.load_webb_exposure(missing_path) is None
    with pytest.warns(UserWarning, match="no_such_file.xlsx"):
        assert cm.load_dorn_tasks(missing_path) is None
    with pytest.warns(UserWarning, match="no_such_file.xlsx"):
        assert cm.load_dorn_offshorability(missing_path) is None

    _point_sources_at_fixtures(monkeypatch, tmp_path)
    with pytest.warns(UserWarning) as recorded:
        soc_candidates_df, occ1990dd_candidates_df = cm.build_candidate_tables()

    messages = " ".join(str(warning.message) for warning in recorded)
    for absent_file in ("absent_offshore.zip", "absent_webb.csv", "absent_aioe.xlsx"):
        assert absent_file in messages
    for absent_column in ("offshorability", "software_exposure", "robot_exposure", "ai_occupational_exposure"):
        assert absent_column not in soc_candidates_df.columns
        assert absent_column not in occ1990dd_candidates_df.columns
    assert {"computerisation_probability", "gpt_exposure", "log_median_wage_2022", "routine_task_intensity"} <= set(
        soc_candidates_df.columns
    )
    assert list(occ1990dd_candidates_df.columns) == ["occ1990dd", "routine_task_intensity", "abstract_task_content"]
    assert soc_candidates_df["OCC_CODE"].is_unique
    assert occ1990dd_candidates_df["occ1990dd"].is_unique
    assert soc_candidates_df.set_index("OCC_CODE").loc["43-9021", "computerisation_probability"] == pytest.approx(0.99)


def test_dorn_path_holding_a_non_zip_body_warns_and_omits(tmp_path):
    html_path = tmp_path / "occ1990dd_task_alm.zip"
    html_path.write_text("<html><body>Service unavailable</body></html>")

    with pytest.warns(UserWarning, match="occ1990dd_task_alm.zip"):
        assert cm.load_dorn_tasks(str(html_path)) is None
    with pytest.warns(UserWarning, match="occ1990dd_task_alm.zip"):
        assert cm.load_dorn_offshorability(str(html_path)) is None


def test_dorn_zip_without_its_stata_member_warns_and_omits(tmp_path):
    zip_path = tmp_path / "occ1990dd_task_offshore.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("README.txt", "no Stata file here")

    with pytest.warns(UserWarning, match="occ1990dd_task_offshore.zip"):
        assert cm.load_dorn_offshorability(str(zip_path)) is None


def test_dorn_zip_missing_an_expected_column_warns_and_omits(tmp_path):
    renamed_df = pd.DataFrame({"occ1990dd": np.array([4, 7], dtype=np.int16), "offshore_index": np.array([0.5, 1.0], dtype=np.float32)})
    zip_path = _write_dorn_zip(tmp_path / "occ1990dd_task_offshore.zip", "occ1990dd_task_offshore", renamed_df)

    with pytest.warns(UserWarning, match="occ1990dd_task_offshore.zip"):
        assert cm.load_dorn_offshorability(zip_path) is None


def test_aioe_file_missing_the_expected_column_warns_and_omits(tmp_path):
    aioe_path = tmp_path / "AIOE_DataAppendix.xlsx"
    pd.DataFrame({"SOC Code": ["43-9021"], "Exposure Score": [1.0]}).to_excel(aioe_path, sheet_name=cm.FELTEN_AIOE_SHEET, index=False)

    with pytest.warns(UserWarning, match="AIOE_DataAppendix.xlsx"):
        assert cm.load_felten_aioe(str(aioe_path)) is None


def test_aioe_path_holding_a_non_xlsx_body_warns_and_omits(tmp_path):
    aioe_path = tmp_path / "AIOE_DataAppendix.xlsx"
    aioe_path.write_text("<html><body>Not found</body></html>")

    with pytest.warns(UserWarning, match="AIOE_DataAppendix.xlsx"):
        assert cm.load_felten_aioe(str(aioe_path)) is None


def test_every_candidate_column_is_registered_with_its_declared_sign():
    from model_comparison_core import CANDIDATES

    expected = {
        "routine_task_intensity": (-1, "routine"),
        "abstract_task_content": (1, "routine"),
        "offshorability": (-1, "offshoring"),
        "computerisation_probability": (-1, "automation"),
        "software_exposure": (-1, "automation"),
        "robot_exposure": (-1, "automation"),
        "ai_occupational_exposure": (-1, "ai"),
        "gpt_exposure": (-1, "ai"),
        "log_median_wage_2022": (1, "skills"),
    }
    for name, (declared_sign, family) in expected.items():
        assert CANDIDATES[name].declared_sign == declared_sign
        assert CANDIDATES[name].family == family
        assert CANDIDATES[name].kind == "static"
