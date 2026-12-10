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

## Stage 3 · Transform (dbt)
- dbt project in `dbt/`. `profiles.yml` has no secrets: it reads only `env_var()` values, so it is committed. `run_dbt.py` loads `.env`, refuses forbidden schemas, blocks `dbt debug` (it prints host and user) and turns off dbt usage tracking.
- All models are named `*_elliott_*` so they never clash with the coursework tables in the schema (`prep_flights` etc.).
- Seeds: `seed_elliott_airports` (station, IANA time zone, storm/control role) and `seed_elliott_weather_codes` (Meteostat `coco` codes → label, `is_snow` for 14/15/16/21/22, `is_freezing_precip` for 6/10–13/19/20).
- Macros: `period_of()` (normal/storm/aftermath, defined once) and `hhmm_to_timestamp()` (turns `2400` into 00:00 of the next day).
- Staging views: `stg_elliott_flights` (all 557,095 flights, typed, `flight_id` md5 key) and `stg_elliott_weather_hourly` (JSONB unpacked, 3,840 UTC hours).
- Prep tables: `prep_elliott_flights` (67,198 departures from the 5 airports) and `prep_elliott_weather_hourly` (744 local hours per airport, converted from UTC to local time).
- Marts: `mart_elliott_airport_daily` (155 rows), `mart_elliott_airport_hourly` (3,720 rows), `mart_elliott_airline_daily` (527 rows, nationwide).
- Delay metrics are calculated over operated flights only, so the 369 cancelled flights that carry a delay don't distort them.
- `dbt build`: 83 of 83 passed (2 seeds, 7 models, 74 tests). Flight counts match from raw through prep to the hourly and daily marts (67,198 each).

## Stage 4 · Test
- 8 singular tests in `dbt/tests/`:
  - integrity (error): raw = staging rows; departures equal across raw, prep and both marts; 24 weather hours per airport-day; 21/6/4 days per period; operated + cancelled = scheduled; cancellation reasons add up; all flights dated Dec 2022
  - plausibility (warn): the control airport PHX has no snow or freezing hours
- Generic test `value_between`, applied to cancellation rates in all 3 marts (error) and to temperature, wind, pressure, humidity and average delay (warn).
- `dbt build`: 99 of 99 passed (90 tests, 0 warnings).

## Stage 5 · Analyse
- `analysis/`: `common.py` (read-only mart access in `READ ONLY` transactions, Mann–Whitney with effect size, Spearman, Holm correction), one script per hypothesis, and `run_analysis.py`.
- Method: days per airport as the unit; storm and aftermath each compared with normal days; two-sided tests; Holm correction within each hypothesis; α = 0.05.
- Output: 8 CSV files and `analysis/results/summary.md`, identical on every re-run.
- Verdicts: H1 supported (4/4 storm airports) · H2 partly supported (DEN shows no significant weather shift over 6 days) · H3 supported (pooled |rho| 0.31–0.40) · H4 supported (3/3 pieces of evidence: Southwest 47.7 % vs 4.8 % daily cancellations; PHX +17 points without a weather change; carrier share 36.5 % → 83.1 % in the aftermath).

## Stage 6 · Visualise
- `viz/theme.py`: one palette for PNGs and the dashboard; slots 1–3 checked colourblind-safe in light and dark mode with the dataviz validator.
- `viz/chart_data.py`: one data function per chart, reading the marts (read-only) and the Stage 5 CSVs, so the visuals show exactly the analysed numbers.
- `viz/make_charts.py` → `viz/charts/`: 01 day by day (small multiples: cancellation rate + minimum temperature per airport), 02 snow hours vs cancellation rate, 03 cancellations by reported cause (storm vs aftermath), 04 Southwest vs all other airlines.
- `viz/build_dashboard.py` → `viz/dashboard.html`: self-contained (works offline, data embedded), 4 headline tiles, the same 4 charts with hover tooltips, keyboard support, a data table per chart, light and dark mode (add `#light` or `#dark` to the URL to force one), and a single-column layout on narrow screens.
- Every PNG was opened and checked for label collisions; the dashboard was rendered in headless Edge in light, dark and narrow layouts.

## Stage 7 · Document
- `run_pipeline.py`: extract → load → dbt build → analysis → charts in one command; `--from`, `--only`, `--list`; stops at the first failing step. The Meteostat API is called only with `--fetch-weather`; without it, the pipeline stops before loading if weather files are missing and prints the call count.
- Fix in `load/load_raw.py`, found by the first full pipeline run: the load dropped `raw_flights`, which the dbt view `stg_elliott_flights` depends on. The tables are now created once and emptied and refilled (TRUNCATE + COPY) in one transaction. Nothing is dropped, and a column mismatch stops the script without changing anything.
- Verified: a full run (103 s, 0 API calls, dbt 99/99) reproduces every committed result, chart and the dashboard byte for byte. With one weather file moved away, the API guard stops without calling the API.
- `README.md`: findings first (answer, key charts, H1–H4 table, caveats), then architecture, setup, how to run, data quality, sources and structure.
