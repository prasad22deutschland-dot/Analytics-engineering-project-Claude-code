# Changelog

## Stage 0 · Setup
- Starter files created: CLAUDE.md, .claude/settings.json, .env.example, .gitignore, requirements.txt, folder structure.
- Python 3.12 environment in `.venv` (conda; dbt is not yet reliable on 3.14). Installed requirements and pinned the top-level versions. `dbt-core==1.12.8` is pinned explicitly so pip doesn't install a beta.
- Git initialised on `main`. Verified `.env`, `.venv/`, `data/raw/*`, `profiles.yml` and `settings.local.json` are ignored. `data/raw/.gitkeep` keeps the folder in the repo.
- `extract/test_connection.py`: loads `.env` and connects to PostgreSQL. It prints only "connected", the server version and whether my schema exists, and never prints credentials.
