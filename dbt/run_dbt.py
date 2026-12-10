"""Run dbt with credentials from .env, without ever printing them.

dbt does not read .env itself, so this wrapper loads it, checks the target
schema is allowed, then passes the command through to dbt.

Run:  .venv/python.exe dbt/run_dbt.py build
      .venv/python.exe dbt/run_dbt.py build --select mart_elliott_airport_daily
"""

import os
import sys
from pathlib import Path

DBT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DBT_DIR.parent / "extract"))
from db import get_settings, require_writable_schema  # noqa: E402

# 'dbt debug' prints host, user and database name: not allowed in this project.
BLOCKED_COMMANDS = {"debug"}


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] in BLOCKED_COMMANDS:
        print(f"'dbt {args[0]}' is blocked because it prints connection details. "
              "Use extract/test_connection.py instead.")
        return 2

    settings = get_settings()
    require_writable_schema(settings["POSTGRES_SCHEMA"])
    os.environ.update(settings)  # stripped values for profiles.yml env_var()
    os.environ["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "False"  # no tracking calls

    from dbt.cli.main import dbtRunner  # imported late: env must be set first

    result = dbtRunner().invoke(
        args + ["--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    )
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
