"""
download_cps_unemployment.py
────────────────────────────
Fetches monthly CPS occupational unemployment rates for all 22 SOC major groups
from the BLS public API (`LNU04034019`–`LNU04034033` and `LNU04032220`–`LNU04032228`)
and writes `data/raw/cps/unemployment_api_history.csv`.

Inputs:
  • BLS_API_KEY (optional, .env or environment) — raises API request limits
Outputs:
  • data/raw/cps/unemployment_api_history.csv — month, soc_major, occupation,
    unemployment_rate, source_reference_month; 2020-01 onward
"""

import os
import sys
from datetime import date

import pandas as pd
import requests

from cps_panel import OCCUPATION_BY_SOC_MAJOR
from cps_unemployment_panel import (
    API_UNEMPLOYMENT_HISTORY_PATH,
    PANEL_COLUMNS,
    SEED_UNEMPLOYMENT_PANEL_PATH,
    UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR,
)
from historical_displacement import BLS_API_URL, REQUEST_TIMEOUT_SECONDS, _api_key

HISTORY_START_YEAR = 2020
ANNUAL_AVERAGE_PERIOD = "M13"


def fetch_unemployment_payload(start_year: int = HISTORY_START_YEAR, end_year: int | None = None) -> dict:
    """One batched POST for all 22 occupational unemployment-rate series."""
    request_body: dict[str, object] = {
        "seriesid": list(UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR.values()),
        "startyear": str(start_year),
        "endyear": str(end_year or date.today().year),
    }
    if _api_key():
        request_body["registrationkey"] = _api_key()
    response = requests.post(BLS_API_URL, json=request_body, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def parse_api_payload(payload: dict) -> pd.DataFrame:
    """API response → unemployment-rate panel rows. Raises on API error or incomplete months."""
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError(f"BLS API returned {payload.get('status')}: {payload.get('message')}")

    soc_major_by_series = {series_id: soc_major for soc_major, series_id in UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR.items()}
    history_rows = []
    for series in payload.get("Results", {}).get("series", []):
        series_id = series["seriesID"]
        if series_id not in soc_major_by_series:
            continue
        soc_major = soc_major_by_series[series_id]
        for observation in series.get("data", []):
            period = observation["period"]
            if not period.startswith("M") or period == ANNUAL_AVERAGE_PERIOD:
                continue
            rate_value = pd.to_numeric(str(observation["value"]).replace(",", ""), errors="coerce")
            if pd.isna(rate_value):
                continue
            history_rows.append(
                {
                    "month": f"{observation['year']}-{period[1:]}",
                    "soc_major": soc_major,
                    "occupation": OCCUPATION_BY_SOC_MAJOR[soc_major],
                    "unemployment_rate": round(float(rate_value), 1),
                }
            )

    history_df = pd.DataFrame(history_rows, columns=["month", "soc_major", "occupation", "unemployment_rate"])
    groups_per_month = history_df.groupby("month")["soc_major"].nunique()
    incomplete_months = sorted(groups_per_month[groups_per_month != len(UNEMPLOYMENT_RATE_SERIES_BY_SOC_MAJOR)].index)
    if history_df.empty or incomplete_months:
        raise ValueError(
            f"BLS unemployment API history is missing groups for month(s) {incomplete_months or 'all'}; "
            "a partial month would skew group comparisons"
        )

    history_df["source_reference_month"] = history_df["month"].max()
    return history_df.sort_values(["month", "soc_major"]).reset_index(drop=True)[PANEL_COLUMNS]


def main() -> None:
    try:
        history_df = parse_api_payload(fetch_unemployment_payload())
    except (requests.RequestException, ValueError, KeyError) as fetch_error:
        message = f"Could not fetch CPS occupational unemployment history from the BLS API: {fetch_error}"
        if os.environ.get("CI"):
            print(f"WARNING: {message} — the pipeline will use {SEED_UNEMPLOYMENT_PANEL_PATH}.")
            return
        sys.exit(message)

    os.makedirs(os.path.dirname(API_UNEMPLOYMENT_HISTORY_PATH), exist_ok=True)
    history_df.to_csv(API_UNEMPLOYMENT_HISTORY_PATH, index=False)
    print(
        f"Saved {API_UNEMPLOYMENT_HISTORY_PATH} "
        f"({history_df['month'].nunique()} months, {history_df['month'].min()} → {history_df['month'].max()})"
    )


if __name__ == "__main__":
    main()
