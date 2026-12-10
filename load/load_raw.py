"""Load raw files from data/raw/ into raw tables in POSTGRES_SCHEMA (no transformation).

- raw_flights:        all BTS rows, a fixed set of 37 source columns, every value as TEXT
- raw_weather_hourly: one row per Meteostat JSON file, the API response untouched as JSONB

Re-runnable: inside ONE transaction, each table is created on the first run and
emptied (TRUNCATE) and refilled on later runs. Tables are never dropped, so the
dbt views built on top of them stay valid. If a table's columns no longer match,
the script stops instead of dropping anything. If anything fails, everything
rolls back and the old data stays. Only the tables in OWNED_TABLES are touched.

Run:  .venv/python.exe load/load_raw.py
"""

import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd
from psycopg2 import sql

# Shared helpers live in extract/; make them importable from here.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "extract"))
from config import BTS_ZIP_NAME, FLIGHTS_RAW_DIR, WEATHER_RAW_DIR  # noqa: E402
from db import get_settings, make_engine, require_writable_schema  # noqa: E402

# The only tables this script may create or empty.
OWNED_TABLES = ("raw_flights", "raw_weather_hourly")

# Source columns kept from the 110 in the BTS file (names as in the CSV header).
FLIGHT_COLUMNS = [
    "FlightDate", "Reporting_Airline", "Tail_Number", "Flight_Number_Reporting_Airline",
    "Origin", "OriginCityName", "OriginState", "Dest", "DestCityName", "DestState",
    "CRSDepTime", "DepTime", "DepDelay", "DepDelayMinutes", "DepDel15", "DepTimeBlk",
    "TaxiOut", "WheelsOff", "WheelsOn", "TaxiIn",
    "CRSArrTime", "ArrTime", "ArrDelay", "ArrDelayMinutes", "ArrDel15",
    "Cancelled", "CancellationCode", "Diverted",
    "CRSElapsedTime", "ActualElapsedTime", "AirTime", "Distance",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]


def read_flights_csv(zip_path: Path) -> pd.DataFrame:
    """Read the CSV straight from the zip, every value as text, exactly as in the file."""
    with zipfile.ZipFile(zip_path) as z:
        csv_name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(csv_name) as f:
            # keep_default_na=False: no guessing of 'NA' etc.; empty cells become NULL in COPY.
            df = pd.read_csv(f, usecols=FLIGHT_COLUMNS, dtype=str, keep_default_na=False)
    df = df[FLIGHT_COLUMNS]  # fixed column order
    df.columns = [c.lower() for c in df.columns]
    df["_source_file"] = zip_path.name
    return df


WEATHER_COLUMNS = ["airport_code", "station_id", "start_utc", "end_utc", "extracted_at_utc",
                   "response", "_source_file", "_loaded_at"]


def prepare_table(cur, schema: str, table: str, expected_columns: list[str],
                  columns_sql: sql.Composable) -> None:
    """Create the table on the first run; on later runs empty it for a full reload."""
    assert table in OWNED_TABLES, f"not allowed to touch {table}"
    target = sql.Identifier(schema, table)
    cur.execute("SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position",
                (schema, table))
    existing = [row[0] for row in cur.fetchall()]
    if not existing:
        cur.execute(sql.SQL("CREATE TABLE {} ({})").format(target, columns_sql))
    elif existing == expected_columns:
        # TRUNCATE keeps the table, so dbt views that select from it stay valid.
        cur.execute(sql.SQL("TRUNCATE TABLE {}").format(target))
    else:
        raise SystemExit(f"{schema}.{table} exists with different columns than this script loads. "
                         f"Nothing was changed. Decide how to migrate it before re-running.")


def load_flights(cur, schema: str) -> int:
    df = read_flights_csv(FLIGHTS_RAW_DIR / BTS_ZIP_NAME)
    cols = list(df.columns)
    # _loaded_at uses now(): the same timestamp for every row of one load run.
    columns_sql = sql.SQL(", ").join(
        [sql.SQL("{} TEXT").format(sql.Identifier(c)) for c in cols]
        + [sql.SQL("_loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()")]
    )
    prepare_table(cur, schema, "raw_flights", cols + ["_loaded_at"], columns_sql)

    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    copy = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv)").format(
        sql.Identifier(schema, "raw_flights"),
        sql.SQL(", ").join(sql.Identifier(c) for c in cols),
    )
    cur.copy_expert(copy.as_string(cur), buffer)
    return len(df)


def load_weather(cur, schema: str) -> int:
    columns_sql = sql.SQL(
        "airport_code TEXT NOT NULL, station_id TEXT NOT NULL, "
        "start_utc DATE NOT NULL, end_utc DATE NOT NULL, extracted_at_utc TIMESTAMPTZ, "
        "response JSONB NOT NULL, _source_file TEXT NOT NULL, "
        "_loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()"
    )
    prepare_table(cur, schema, "raw_weather_hourly", WEATHER_COLUMNS, columns_sql)

    insert = sql.SQL(
        "INSERT INTO {} (airport_code, station_id, start_utc, end_utc, extracted_at_utc, "
        "response, _source_file) VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s)"
    ).format(sql.Identifier(schema, "raw_weather_hourly"))

    files = sorted(WEATHER_RAW_DIR.glob("hourly_*.json"))
    for path in files:
        wrapped = json.loads(path.read_text(encoding="utf-8"))
        m = wrapped["meta_extract"]
        cur.execute(insert, (m["airport_code"], m["station_id"], m["start_utc"], m["end_utc"],
                             m["extracted_at_utc"], json.dumps(wrapped["response"]), path.name))
    return len(files)


def main() -> None:
    settings = get_settings()
    schema = settings["POSTGRES_SCHEMA"]
    require_writable_schema(schema)

    engine = make_engine(settings)
    try:
        conn = engine.raw_connection()
    except Exception as exc:  # noqa: BLE001
        # Only the class: connection errors can contain host or user name.
        sys.exit(f"connection failed: {type(exc).__name__}")

    try:
        with conn.cursor() as cur:
            n_flights = load_flights(cur, schema)
            print(f"raw_flights: {n_flights} rows copied")
            n_weather = load_weather(cur, schema)
            print(f"raw_weather_hourly: {n_weather} files inserted")
        conn.commit()
        print(f"committed to schema '{schema}'")
    except BaseException:  # also SystemExit from prepare_table and Ctrl+C
        conn.rollback()
        print("load failed, rolled back: existing tables are unchanged")
        raise
    finally:
        conn.close()
        engine.dispose()


if __name__ == "__main__":
    main()
