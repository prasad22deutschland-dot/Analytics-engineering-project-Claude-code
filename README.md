# Weather vs. Flights: Winter Storm Elliott (December 2022)

**Question:** Can we see a severe weather event in flight performance, and how much of the disruption was really caused by the weather?

**Answer, in short:**

- **The storm is clearly visible in the flight data.** At the four storm airports, departure cancellations jumped from about 1 % or less on normal days to 16–59 % during 21–26 December.
- **Only about half of it was coded as weather.** Of 3,844 cancelled departures at the storm airports over 21–30 Dec, the airlines reported **49.6 % as weather** and **49.5 % as their own (carrier) cause**.
- **Southwest stands out.** Nationwide, Southwest cancelled a median **47.7 %** of its flights per day over 21–30 Dec. All other airlines combined cancelled **4.8 %**.
- **Phoenix had no storm, yet 15.7 % of its departures were cancelled during the storm days** (0.5 % normally). Of its cancellations over 21–30 Dec, 82 % were coded as the airline's own cause and 83 % were Southwest flights.

![Daily cancellation rate and minimum temperature per airport](viz/charts/01_day_by_day.png)

![Cancellations by reported cause, storm vs aftermath](viz/charts/03_cancellation_causes.png)

![Southwest vs all other airlines](viz/charts/04_southwest_vs_others.png)

**[Open the interactive dashboard](https://prasad22deutschland-dot.github.io/Analytics-engineering-project-Claude-code/viz/dashboard.html)**: hover tooltips, data tables, light and dark mode.

More: [snow hours vs cancellations](viz/charts/02_weather_vs_cancellations.png) · [full test results](analysis/results/summary.md) · [dashboard source](viz/dashboard.html) (a single file that also works offline)

---

## Hypotheses and results

| | Hypothesis | Verdict | Key evidence |
|---|---|---|---|
| H1 | The storm is visible in the flights data | **Supported** | All 4 storm airports: significant rise in the daily cancellation rate (Mann–Whitney U, Holm-corrected) |
| H2 | The storm is visible in the weather data | **Partly supported** | BUF, MDW and ORD significantly colder; DEN's cold front (−30 °C on 22 Dec) was too short to stand out over 6 days; PHX unchanged |
| H3 | Weather correlates with cancellations and delays | **Supported** | Pooled over storm airports, Spearman \|ρ\| = 0.31–0.40 for temperature, wind, snow hours and pressure |
| H4 | Not all disruption was weather | **Supported** | Southwest vs others (Wilcoxon p = 0.002); PHX disruption without a weather change; carrier share of cancellations 36.5 % → 83.1 % from storm to aftermath |

**Method.** The unit is days per airport: 21 normal days (1–20 and 31 Dec), 6 storm days (21–26 Dec) and 4 aftermath days (27–30 Dec). Storm and aftermath days are each compared with normal days using two-sided tests. p-values are Holm-corrected within each hypothesis, α = 0.05. PHX is the control airport.

### Caveats

- **Cancellation causes are self-reported by airlines** (BTS codes A–D), so the weather/carrier split is indicative, not exact.
- **Only 6 storm days.** The tests have little power, so "not significant" means "not provable here", not "no effect". This is why DEN fails H2 despite its −30 °C day.
- **Correlation is not causation**, and neighbouring days are not independent, which makes H3 p-values look stronger than they are.
- **Snow is inferred.** Meteostat's `snow` column is empty for these stations, so snow hours come from the weather condition codes (`coco` 14–16, 21–22).
- **Departures only**, from five airports: DEN, ORD, MDW, BUF and PHX (the control).

---

## Architecture (ELT)

```mermaid
flowchart LR
    A[BTS monthly zip] --> E1[extract_flights.py]
    B[Meteostat API] --> E2[extract_weather.py]
    E1 --> R[(data/raw/)]
    E2 --> R
    R --> L[load_raw.py]
    L --> RAW[(raw_flights<br/>raw_weather_hourly)]
    RAW --> STG[dbt staging<br/>views]
    STG --> PREP[dbt prep<br/>tables]
    PREP --> MART[dbt marts<br/>tables]
    MART --> AN[analysis/<br/>H1–H4]
    MART --> VIZ[viz/<br/>PNGs + dashboard]
    AN --> VIZ
```

| Layer | What it does |
|---|---|
| `extract/` | Downloads the BTS December 2022 file and the Meteostat hourly weather into `data/raw/`. Files are cached, so a re-run downloads nothing. The API is only called with `--run`. |
| `load/` | Copies the raw files 1:1 into two raw tables (every flight value as text, weather as untouched JSON) in one transaction. |
| `dbt/` | **staging** (`stg_elliott_*`): types and names · **prep** (`prep_elliott_*`): the 5 airports, periods, UTC→local time, snow flags · **marts** (`mart_elliott_airport_daily`, `_airport_hourly`, `_airline_daily`) |
| `analysis/` | Hypothesis tests on the marts (read-only). Results go to `analysis/results/` as CSV files plus `summary.md`. |
| `viz/` | Stakeholder PNG charts and a self-contained HTML dashboard. |
| `run_pipeline.py` | Runs everything in order with one command. |

All dbt objects carry `elliott` in their names, so they never clash with other tables in the same schema.

---

## Setup

Requirements: Python 3.12 (dbt does not yet support 3.14) and access to a PostgreSQL database. A RapidAPI key for Meteostat is needed only to fetch weather data. Commands use Windows paths (`.venv/python.exe`). On macOS or Linux, use `.venv/bin/python`.

```bash
conda create -p .venv python=3.12 -y          # or any Python 3.12 virtual env
.venv/python.exe -m pip install -r requirements.txt
cp .env.example .env                          # then fill in your own values
.venv/python.exe extract/test_connection.py   # prints: connected, version, schema exists
```

`.env` holds `POSTGRES_USER`, `POSTGRES_PASS`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_SCHEMA` and `RAPIDAPI_KEY`. It is git-ignored and is read only at runtime. `dbt/profiles.yml` contains no secrets: it reads the same variables via `env_var()`, and `dbt/run_dbt.py` loads them from `.env`.

## How to run

```bash
.venv/python.exe run_pipeline.py                   # extract → load → dbt build → analysis → charts
.venv/python.exe run_pipeline.py --fetch-weather   # allow Meteostat calls for missing weather files
.venv/python.exe run_pipeline.py --from dbt        # start at a step
.venv/python.exe run_pipeline.py --only analysis   # run one step
.venv/python.exe run_pipeline.py --list            # show the steps
```

- **The API is never called by accident.** Without `--fetch-weather`, the pipeline stops if weather files are missing and prints how many calls would be needed (10 for a fresh start: 5 stations × 2 date chunks).
- **Re-runnable.** Running the pipeline twice gives the same database, results and charts. The raw tables are emptied and refilled inside one transaction; if anything fails, the transaction rolls back.
- **Run time** is about 2 minutes when the files are cached.
- **dbt directly:** `.venv/python.exe dbt/run_dbt.py build`. `dbt debug` is blocked because it prints connection details.

**If the BTS download fails.** transtats.bts.gov may refuse automated downloads from some networks. In that case, download *On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2022_12.zip* in a browser from the BTS "Reporting Carrier On-Time Performance" page and put it in `data/raw/flights/`. The script checks the file and skips the download.

## Data quality

`dbt build` runs **90 tests** on every run. Integrity tests stop the build if they fail; plausibility checks (weather ranges, PHX having no snow) only warn.

- **Keys and categories:** unique, not-null and accepted values on keys and categories, and relationships from every airport to the seed.
- **Reconciliation:** 557,095 flights in raw = staging, and 67,198 departures from the 5 airports in raw = prep = daily mart = hourly mart.
- **Completeness:** 24 weather hours per airport-day, and 21 / 6 / 4 days per period.
- **Consistency:** operated + cancelled = scheduled, and the cancellation reasons add up to the total.
- **Ranges:** cancellation rates between 0 and 1. Plausibility ranges for temperature, wind, pressure, humidity and delay produce warnings only.

## Data sources

- **Flights:** U.S. Bureau of Transportation Statistics, *Reporting Carrier On-Time Performance (1987–present)*, December 2022. 557,095 flights.
- **Weather:** [Meteostat](https://meteostat.net) hourly observations via RapidAPI, in UTC and converted to each airport's local time in dbt. Stations: DEN 72565, ORD 72530, MDW 72534, BUF 72528, PHX 72278.

## Project structure

```
extract/        config.py, db.py, test_connection.py, extract_flights.py, extract_weather.py
load/           load_raw.py
dbt/            dbt_project.yml, profiles.yml (no secrets), run_dbt.py
  models/       staging/ · prep/ · mart/   (+ yml with descriptions and tests)
  seeds/        airports (station, time zone, role) · Meteostat weather codes
  macros/       period_of, hhmm_to_timestamp
  tests/        8 cross-table checks + generic value_between
analysis/       common.py, h1_flights.py … h4_non_weather.py, run_analysis.py
  results/      CSV per hypothesis + summary.md
viz/            theme.py, chart_data.py, make_charts.py, build_dashboard.py, dashboard.html
  charts/       4 PNGs
data/raw/       cached downloads (git-ignored)
run_pipeline.py
CHANGELOG.md    what was built in each stage
```

**Tech stack:** Python 3.12 · pandas · SQLAlchemy · psycopg2 · requests · dbt Core (dbt-postgres) · PostgreSQL · SciPy · matplotlib.
