"""Fetch hourly Meteostat weather (UTC) for each station into data/raw/weather/.

API calls are limited, so:
- by default this is a DRY RUN: it only lists the calls it would make;
- add --run to really call the API;
- chunks whose JSON file already exists are skipped (re-running costs 0 calls).

Run:  .venv/python.exe extract/extract_weather.py          (dry run)
      .venv/python.exe extract/extract_weather.py --run    (real calls)
"""

import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

from config import (
    METEOSTAT_HOST,
    METEOSTAT_HOURLY_URL,
    STATIONS,
    WEATHER_END_UTC,
    WEATHER_MAX_DAYS_PER_CALL,
    WEATHER_RAW_DIR,
    WEATHER_START_UTC,
)


def make_chunks(start: date, end: date, max_days: int) -> list[tuple[date, date]]:
    """Split [start, end] into inclusive date ranges of at most max_days."""
    chunks, cur = [], start
    while cur <= end:
        chunk_end = min(cur + timedelta(days=max_days - 1), end)
        chunks.append((cur, chunk_end))
        cur = chunk_end + timedelta(days=1)
    return chunks


def raw_path(airport: str, station: str, start: date, end: date) -> Path:
    return WEATHER_RAW_DIR / f"hourly_{airport}_{station}_{start}_{end}.json"


def fetch(api_key: str, station: str, start: date, end: date) -> requests.Response:
    headers = {"x-rapidapi-key": api_key, "x-rapidapi-host": METEOSTAT_HOST}
    params = {"station": station, "start": str(start), "end": str(end), "tz": "UTC"}
    return requests.get(METEOSTAT_HOURLY_URL, headers=headers, params=params, timeout=60)


def save(path: Path, airport: str, station: str, start: date, end: date, response: dict) -> None:
    # Keep the API response untouched; extraction details go in a separate block.
    wrapped = {
        "meta_extract": {
            "airport_code": airport,
            "station_id": station,
            "start_utc": str(start),
            "end_utc": str(end),
            "extracted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "response": response,
    }
    part = path.with_suffix(".json.part")
    part.write_text(json.dumps(wrapped), encoding="utf-8")
    part.replace(path)  # atomic: a half-written file is never treated as cached


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="store_true", help="really call the API")
    args = parser.parse_args()

    WEATHER_RAW_DIR.mkdir(parents=True, exist_ok=True)
    chunks = make_chunks(WEATHER_START_UTC, WEATHER_END_UTC, WEATHER_MAX_DAYS_PER_CALL)
    planned = [(a, s, c0, c1) for a, s in STATIONS.items() for c0, c1 in chunks]
    todo = [p for p in planned if not raw_path(*p).exists()]

    print(f"{len(STATIONS)} stations x {len(chunks)} chunks = {len(planned)} files planned")
    print(f"already cached: {len(planned) - len(todo)} | API calls needed: {len(todo)}")
    for a, s, c0, c1 in todo:
        print(f"  would call: {a} ({s}) {c0} -> {c1}")

    if not todo:
        return
    if not args.run:
        print("dry run only, no API calls made. Add --run to fetch.")
        return

    load_dotenv()
    api_key = (os.getenv("RAPIDAPI_KEY") or "").strip()
    if not api_key:
        sys.exit("missing variable in .env: RAPIDAPI_KEY")

    failures = 0
    for i, (airport, station, start, end) in enumerate(todo):
        if i:
            time.sleep(1)  # stay well inside the rate limit
        r = fetch(api_key, station, start, end)
        if r.status_code != 200:
            failures += 1
            print(f"  FAILED {airport} {start} -> {end}: HTTP {r.status_code} {r.text[:200]}")
            continue
        payload = r.json()
        rows = payload.get("data") or []
        if not rows:
            failures += 1
            print(f"  FAILED {airport} {start} -> {end}: response has no data, not saved")
            continue
        save(raw_path(airport, station, start, end), airport, station, start, end, payload)
        print(f"  saved {airport} ({station}) {start} -> {end}: {len(rows)} hours")

    print(f"done: {len(todo) - failures} saved, {failures} failed")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
