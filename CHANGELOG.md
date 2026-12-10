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
