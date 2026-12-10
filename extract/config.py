"""Shared settings for the whole pipeline: one place to change airports, dates and paths."""

from datetime import date
from pathlib import Path

# Project root = parent of this file's folder, so scripts work from any working directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw"
FLIGHTS_RAW_DIR = RAW_DIR / "flights"
WEATHER_RAW_DIR = RAW_DIR / "weather"

# Departure airports -> Meteostat station ID. PHX is the control airport (no storm).
STATIONS = {
    "DEN": "72565",
    "ORD": "72530",
    "MDW": "72534",
    "BUF": "72528",
    "PHX": "72278",
}

# Flights data period (local time).
YEAR, MONTH = 2022, 12
PERIOD_START = date(2022, 12, 1)
PERIOD_END = date(2022, 12, 31)

# Weather is requested in UTC. US airports are UTC-5 to UTC-7, so the last local
# hours of 31 Dec fall on 1 Jan UTC: request one extra day.
WEATHER_START_UTC = date(2022, 12, 1)
WEATHER_END_UTC = date(2023, 1, 1)
WEATHER_MAX_DAYS_PER_CALL = 30  # Meteostat limit for hourly requests

BTS_ZIP_NAME = (
    f"On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{YEAR}_{MONTH}.zip"
)
BTS_URL = f"https://transtats.bts.gov/PREZIP/{BTS_ZIP_NAME}"

METEOSTAT_HOST = "meteostat.p.rapidapi.com"
METEOSTAT_HOURLY_URL = f"https://{METEOSTAT_HOST}/stations/hourly"
