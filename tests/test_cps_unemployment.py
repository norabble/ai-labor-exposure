"""Tests for download_cps_unemployment.py and cps_unemployment_panel.py."""

import numpy as np
import pandas as pd
import pytest

from cps_unemployment_panel import (
    CHART_FILENAME,
    UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR,
    load_unemployment_panel,
    plot_cps_unemployment_validation,
    trailing_unemployment_change,
)
from download_cps_unemployment import parse_api_payload

SECTORS = sorted(UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR)


def _valid_payload(months=("2025-09", "2025-11")) -> dict:
    series_list = []
    for soc_major, series_id in UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR.items():
        data_rows = [{"year": month[:4], "period": f"M{month[5:7]}", "value": f"{2.0 + int(soc_major) * 0.1:.1f}"} for month in months]
        data_rows.append({"year": "2025", "period": "M13", "value": "3.0"})  # annual average must be ignored
        series_list.append({"seriesID": series_id, "data": data_rows})
    return {"status": "REQUEST_SUCCEEDED", "Results": {"series": series_list}}


class TestParseUnemploymentApiPayload:
    def test_parses_all_22_groups_and_skips_m13(self):
        parsed_df = parse_api_payload(_valid_payload())
        assert len(parsed_df) == 44
        assert set(parsed_df["month"]) == {"2025-09", "2025-11"}
        assert parsed_df["source_reference_month"].iloc[0] == "2025-11"

    def test_raises_on_incomplete_month(self):
        payload = _valid_payload()
        payload["Results"]["series"][0]["data"] = [row for row in payload["Results"]["series"][0]["data"] if row["period"] != "M11"]
        with pytest.raises(ValueError, match="missing groups"):
            parse_api_payload(payload)

    def test_raises_on_api_failure_status(self):
        with pytest.raises(ValueError, match="REQUEST_FAILED"):
            parse_api_payload({"status": "REQUEST_FAILED", "message": ["bad"]})


class TestLoadAndTrailingChange:
    def test_api_overlay_wins_on_collisions(self, tmp_path):
        seed_path = tmp_path / "seed.csv"
        api_path = tmp_path / "api.csv"
        out_path = tmp_path / "out.csv"
        pd.DataFrame(
            [
                {
                    "month": "2025-09",
                    "soc_major": "15",
                    "occupation": "Computer and mathematical occupations",
                    "unemployment_rate": 2.5,
                    "source_reference_month": "2025-09",
                }
            ]
        ).to_csv(seed_path, index=False)
        pd.DataFrame(
            [
                {
                    "month": "2025-09",
                    "soc_major": "15",
                    "occupation": "Computer and mathematical occupations",
                    "unemployment_rate": 2.9,
                    "source_reference_month": "2026-10",
                }
            ]
        ).to_csv(api_path, index=False)

        merged_df = load_unemployment_panel(str(seed_path), str(api_path), str(out_path))
        assert out_path.exists()
        assert merged_df.loc[0, "unemployment_rate"] == pytest.approx(2.9)

    def test_trailing_change_matches_calendar_months_across_missing_october(self):
        rows = []
        for month in pd.period_range("2024-11", "2026-10", freq="M"):
            label = str(month)
            if label == "2025-10":
                continue
            rate = 3.0 if month <= pd.Period("2025-10", freq="M") else 4.2
            rows.append(
                {
                    "month": label,
                    "soc_major": "43",
                    "occupation": "Office and administrative support occupations",
                    "unemployment_rate": rate,
                    "source_reference_month": "2026-10",
                }
            )
        change_df = trailing_unemployment_change(pd.DataFrame(rows), "2026-10", "2025-10", window_months=12).set_index("soc_major")
        # 2025-10 is absent, so Oct drops from both windows -> 11 matched calendar months.
        assert change_df.loc["43", "matched_calendar_months"] == 11
        assert change_df.loc["43", "rate_change_pp"] == pytest.approx(1.2)


class TestValidationAndPlot:
    def test_validation_and_plot_recover_positive_exposure_correlation(self, tmp_path):
        unemployment_rows = []
        a19_rows = []
        exposure_by_sector = dict(zip(SECTORS, np.linspace(0.05, 0.45, len(SECTORS))))
        for month in pd.period_range("2022-01", "2026-10", freq="M"):
            label = str(month)
            if label == "2025-10":
                continue
            year = month.year
            for sector in SECTORS:
                exposure_value = exposure_by_sector[sector]
                rate = 3.0 + (2.0 * exposure_value if year == 2026 else 0.0)
                unemployment_rows.append(
                    {
                        "month": label,
                        "soc_major": sector,
                        "occupation": sector,
                        "unemployment_rate": rate,
                        "source_reference_month": "2026-10",
                    }
                )
                a19_rows.append({"month": label, "soc_major": sector, "employed_thousands": 1000.0})

        dynamic_df = pd.DataFrame(
            {
                "OCC_CODE": [f"{sector}-1011" for sector in SECTORS],
                "TOT_EMP_2025": [1000.0] * len(SECTORS),
                "occupation_exposure": [exposure_by_sector[sector] for sector in SECTORS],
                "net_employment_change": [-exposure_by_sector[sector] for sector in SECTORS],
            }
        )
        exposure_group_df = pd.DataFrame({"soc_major": SECTORS, "group_dominant_demand": ["Bounded"] * len(SECTORS)})

        validation_out = tmp_path / "validation.csv"
        summary_df = plot_cps_unemployment_validation(
            str(tmp_path),
            pd.DataFrame(unemployment_rows),
            pd.DataFrame(a19_rows),
            dynamic_df,
            exposure_group_df,
            validation_output_path=str(validation_out),
        )
        assert validation_out.exists()
        assert (tmp_path / CHART_FILENAME).exists()
        assert (tmp_path / "chart_manifest.json").exists()
        latest_exp = summary_df[(summary_df["window"] == "latest_12m_yoy") & (summary_df["score"] == "occupation_exposure")]
        assert latest_exp["pearson_r"].iloc[0] == pytest.approx(1.0)
        latest_dyn = summary_df[(summary_df["window"] == "latest_12m_yoy") & (summary_df["score"] == "net_employment_change")]
        assert latest_dyn["pearson_r"].iloc[0] == pytest.approx(-1.0)
