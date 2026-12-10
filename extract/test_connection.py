"""Stage 0 smoke test: can we reach PostgreSQL, and does my schema exist?

Prints only three facts: "connected", the server version and whether
POSTGRES_SCHEMA exists. Credentials, host and the connection string are
never printed, not even inside error messages.

Run:  .venv/python.exe extract/test_connection.py
"""

import sys

from sqlalchemy import text
from sqlalchemy.engine import Engine

from db import FORBIDDEN_SCHEMAS, get_settings, make_engine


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
