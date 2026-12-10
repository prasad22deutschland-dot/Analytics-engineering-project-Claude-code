"""Shared database helpers: read settings from .env and build an engine.

Credentials are only read here at runtime and are never printed.
"""

import os
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine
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


def require_writable_schema(schema: str) -> None:
    """Stop before writing if the schema is one we must never touch."""
    if schema.lower() in FORBIDDEN_SCHEMAS:
        sys.exit(f"refusing to write: POSTGRES_SCHEMA is '{schema}' (forbidden)")
