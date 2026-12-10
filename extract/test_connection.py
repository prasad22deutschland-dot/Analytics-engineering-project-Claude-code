"""Stage 0 smoke test: can we reach PostgreSQL, and does my schema exist?

Prints only three facts: "connected", the server version and whether
POSTGRES_SCHEMA exists. Credentials, host and the connection string are
never printed, not even inside error messages.

Run:  .venv/python.exe extract/test_connection.py
"""

import os
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine

REQUIRED_VARS = [
    "POSTGRES_USER",
    "POSTGRES_PASS",
    "POSTGRES_HOST",
    "POSTGRES_PORT",
    "POSTGRES_DB",
    "POSTGRES_SCHEMA",
]

# Schemas we must never write to (team schema and the default one).
FORBIDDEN_SCHEMAS = {"distant_thunders", "public"}


def get_settings() -> dict:
    """Read DB settings from .env. On a missing value, name it but never show values."""
    load_dotenv()
    settings = {name: (os.getenv(name) or "").strip() for name in REQUIRED_VARS}
    missing = [name for name, value in settings.items() if not value]
    if missing:
        sys.exit(f"missing variables in .env: {', '.join(missing)}")
    return settings


def make_engine(settings: dict) -> Engine:
    # URL.create escapes special characters in the password safely,
    # unlike building an f-string connection URL by hand.
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASS"],
        host=settings["POSTGRES_HOST"],
        port=int(settings["POSTGRES_PORT"]),
        database=settings["POSTGRES_DB"],
    )
    # hide_parameters keeps values out of any SQLAlchemy error text.
    return create_engine(url, hide_parameters=True)


def check_connection(engine: Engine, schema: str) -> tuple[str, bool]:
    """Run two read-only queries: server version and schema existence."""
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version()")).scalar_one()
        exists = conn.execute(
            text("SELECT 1 FROM information_schema.schemata WHERE schema_name = :schema"),
            {"schema": schema},
        ).first() is not None
    return version, exists


def main() -> None:
    settings = get_settings()
    schema = settings["POSTGRES_SCHEMA"]

    if schema.lower() in FORBIDDEN_SCHEMAS:
        print(f"WARNING: POSTGRES_SCHEMA is '{schema}'. The pipeline must never write there.")

    engine = make_engine(settings)
    try:
        version, exists = check_connection(engine, schema)
    except Exception as exc:  # noqa: BLE001
        # Only the exception class: driver messages can contain host or user name.
        sys.exit(f"connection failed: {type(exc).__name__}")
    finally:
        engine.dispose()

    print("connected")
    print(f"PostgreSQL version: {version}")
    print(f"Schema '{schema}' exists: {exists}")


if __name__ == "__main__":
    main()
