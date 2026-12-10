# Changelog

## Stage 0 · Setup
- Starter files created: CLAUDE.md, .claude/settings.json, .env.example, .gitignore, requirements.txt, folder structure.
- Python 3.12 environment in `.venv` (conda; dbt is not yet reliable on 3.14). Installed requirements and pinned the top-level versions. `dbt-core==1.12.8` is pinned explicitly so pip doesn't install a beta.
- Git initialised on `main`. Verified `.env`, `.venv/`, `data/raw/*`, `profiles.yml` and `settings.local.json` are ignored. `data/raw/.gitkeep` keeps the folder in the repo.
- `extract/test_connection.py`: loads `.env` and connects to PostgreSQL. It prints only "connected", the server version and whether my schema exists, and never prints credentials.

## Stage 1 · Extract
- `extract/config.py`: shared settings (airports → Meteostat stations, dates, raw paths, source URLs).
- `extract/extract_flights.py`: downloads the BTS December 2022 zip to `data/raw/flights/`. It writes to a `.part` file first and checks the result is a real zip, and skips the download if a valid zip is already there. BTS reset the connection from this network, so the identical zip was copied from the team project (557,095 rows, 1–31 Dec).
- `extract/extract_weather.py`: Meteostat hourly data in UTC, 2 calls per station (1–30 Dec, 31 Dec–1 Jan, so all local hours of 31 Dec are covered). It only does a dry run unless given `--run`, skips files already cached, and saves each response untouched with a `meta_extract` block. 10 calls made, 768 hours per station, no duplicate hours.
- Data note: `snow`, `wpgt` and `tsun` are 100 % empty for all stations and `prcp` is 12 % empty, so snow has to come from the condition code `coco`.

## Stage 2 · Load
- `extract/db.py`: shared `get_settings()` / `make_engine()` plus a guard that refuses to write to `distant_thunders` or `public`. `test_connection.py` now uses it.
- `load/load_raw.py`: in one transaction it drops, recreates and fills only `raw_flights` and `raw_weather_hourly`. If anything fails it rolls back, and running it twice gives the same result.
  - `raw_flights`: all 557,095 BTS rows, 37 source columns (names lowercased), all TEXT, plus `_source_file`/`_loaded_at`. Loaded with `COPY` straight from the zip (~35 s, 169 MB).
  - `raw_weather_hourly`: 10 rows, one per Meteostat file, response kept as JSONB. Unpacks to 768 hours per airport.
- Data notes for Stage 3: 369 of 30,582 cancelled flights still have a `depdelay` (they left the gate before being cancelled). The schema already holds coursework tables named `prep_flights`, `staging_airports` etc., so dbt model names must not clash with them.
