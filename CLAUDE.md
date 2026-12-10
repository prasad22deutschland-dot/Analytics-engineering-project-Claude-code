# Weather vs. Flights – ELT pipeline (Claude Code project)

## Your role
I want you to act as a data analyst with over 25 years of experience who has helped professionals with pipeline automation throughout the project, from collecting data to creating visuals for stakeholders.

## How we work (most important)
- **I make the decisions, you do the work.** Before every stage or larger change, start in plan mode: explain what you will do, which files you will create or change, and which commands you will run. Wait for my approval.
- When there is a real choice (tool, method, naming, test), give me 2–3 options with a short pro/con and your recommendation, then let me choose.
- Explain what you did in plain English after each step, so I learn the "why", not only the "what".
- Work in small steps. One stage at a time, and commit after each stage that works (ask me before committing).
- If something fails, show me the error and your proposed fix before changing anything.

## Safety rules (never break these)
- **Never read, print or edit `.env`.** Credentials are loaded by the code at runtime only. Use `.env.example` to know which variables exist.
- Never hard-code passwords, hosts or API keys in any file.
- Only write to the database schema named in `POSTGRES_SCHEMA` in `.env`. **Never write to `distant_thunders`** (my team's schema) or `public`.
- API calls are limited: always cache raw API responses in `data/raw/` and skip calls whose file already exists. Tell me how many calls a script will make before running it.
- Never delete data, tables or files without asking me first.
- Never push to GitHub; I push myself.

## Project context
- **Question:** Can we see a severe weather event in flight performance, and how much of the disruption was really caused by the weather?
- **Event:** Winter Storm Elliott, 21–26 December 2022. Data period: 1–31 December 2022.
- **Periods:** normal = 1–20 & 31 Dec · storm = 21–26 Dec · aftermath = 27–30 Dec.
- **Airports (departures) and Meteostat stations:** DEN 72565 · ORD 72530 · MDW 72534 · BUF 72528 · PHX 72278 (PHX = control, no storm).
- **Sources:** BTS "On-Time Reporting Carrier On-Time Performance" monthly file (Dec 2022) · Meteostat hourly weather via RapidAPI.
- **Time zones:** flights are in local time, Meteostat is UTC → convert weather to each airport's local time before joining.
- **Hypotheses:**
  - H1: The storm is visible in the flights data (cancellations, delays).
  - H2: The storm is visible in the weather data (temperature drop, snow, wind, pressure).
  - H3: Weather is correlated with cancellations and delays.
  - H4: Not all disruption was weather (e.g. Southwest Airlines crisis, PHX control).
- **Reference:** my earlier team version of this project (notebooks) is in `../da-onl-en-210926-m6-analytics-engineering-project`. You may read it for context, but build this pipeline fresh as scripts.

## Architecture (ELT)
```
extract/   Python scripts: download BTS zip, call Meteostat API → data/raw/ (cached, git-ignored)
load/      Python script: raw files → raw tables in my schema (no transformation)
dbt/       dbt Core project: staging → prep → mart models, with tests
analysis/  hypothesis tests H1–H4, reading only dbt mart/prep tables
viz/       charts / dashboard for stakeholders
run_pipeline.py   runs extract → load → dbt build → analysis in one command
```

## Tech stack
Python 3 · pandas · SQLAlchemy · psycopg2 · python-dotenv · requests · dbt Core (dbt-postgres) · PostgreSQL · matplotlib/seaborn · SciPy · Git

## Conventions
- Scripts are re-runnable (idempotent): running twice gives the same result.
- Clear file names, short functions, comments that explain "why".
- dbt models: `stg_*` (staging), `prep_*`, `mart_*`; every model gets a description and basic tests (not_null, unique, accepted_values) in yml.
- Keep a short `CHANGELOG.md` entry for each finished stage.

## Stages (we go through them in order)
0. Setup: environment, packages, DB connection test
1. Extract: flights + weather → data/raw/
2. Load: raw tables in my schema
3. Transform: dbt staging → prep → mart
4. Test: dbt tests + data quality checks
5. Analyse: H1–H4
6. Visualise: stakeholder charts / dashboard
7. Document: README, then I commit and push
