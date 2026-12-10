"""Run the whole ELT pipeline in one command:
extract -> load -> dbt build (models + tests) -> analysis -> charts.

The Meteostat API is never called unless you pass --fetch-weather.
If weather files are missing without that flag, the pipeline stops before
loading and tells you how many calls would be needed.

Run:  .venv/python.exe run_pipeline.py                  # everything, no API calls
      .venv/python.exe run_pipeline.py --fetch-weather  # allow missing weather calls
      .venv/python.exe run_pipeline.py --from dbt       # start at a step
      .venv/python.exe run_pipeline.py --only analysis  # one step
      .venv/python.exe run_pipeline.py --list           # show the steps
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable  # the interpreter running this file (use the .venv one)

# Step name -> list of commands (each a list of arguments after the Python executable).
STEPS = {
    "extract-flights": [["extract/extract_flights.py"]],
    "extract-weather": None,  # special: decided at run time (API rule)
    "load": [["load/load_raw.py"]],
    "dbt": [["dbt/run_dbt.py", "build"]],
    "analysis": [["analysis/run_analysis.py"]],
    "charts": [["viz/make_charts.py"], ["viz/build_dashboard.py"]],
}


def missing_weather_calls() -> int:
    """How many Meteostat calls are still needed (files not yet cached)."""
    sys.path.insert(0, str(ROOT / "extract"))
    from config import STATIONS, WEATHER_END_UTC, WEATHER_MAX_DAYS_PER_CALL, WEATHER_START_UTC
    from extract_weather import make_chunks, raw_path

    chunks = make_chunks(WEATHER_START_UTC, WEATHER_END_UTC, WEATHER_MAX_DAYS_PER_CALL)
    return sum(1 for a, s in STATIONS.items() for c0, c1 in chunks if not raw_path(a, s, c0, c1).exists())


def weather_commands(fetch: bool) -> list[list[str]]:
    missing = missing_weather_calls()
    if missing == 0:
        return [["extract/extract_weather.py"]]  # dry run: reports "0 calls needed"
    if not fetch:
        sys.exit(f"\nSTOPPED: {missing} weather file(s) missing, which needs {missing} Meteostat API call(s).\n"
                 f"Re-run with --fetch-weather to allow exactly these calls.")
    print(f"--fetch-weather given: making {missing} Meteostat API call(s)")
    return [["extract/extract_weather.py", "--run"]]


def run_step(name: str, commands: list[list[str]]) -> float:
    print(f"\n=== {name} ===", flush=True)
    start = time.perf_counter()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # Windows console + non-ASCII output
    for cmd in commands:
        result = subprocess.run([PY, *cmd], cwd=ROOT, env=env)
        if result.returncode != 0:
            sys.exit(f"\nFAILED at step '{name}' ({' '.join(cmd)}), exit code {result.returncode}. "
                     f"Later steps were not run.")
    return time.perf_counter() - start


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Winter Storm Elliott pipeline.")
    parser.add_argument("--fetch-weather", action="store_true", help="allow Meteostat API calls for missing files")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--from", dest="start", choices=STEPS, help="start at this step")
    group.add_argument("--only", choices=STEPS, help="run only this step")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()

    names = list(STEPS)
    if args.list:
        print("\n".join(f"{i + 1}. {n}" for i, n in enumerate(names)))
        return
    if args.only:
        names = [args.only]
    elif args.start:
        names = names[names.index(args.start):]

    timings = []
    for name in names:
        commands = weather_commands(args.fetch_weather) if name == "extract-weather" else STEPS[name]
        timings.append((name, run_step(name, commands)))

    print("\n=== pipeline finished ===")
    for name, seconds in timings:
        print(f"  {name:<16} {seconds:6.1f} s")
    print(f"  {'total':<16} {sum(s for _, s in timings):6.1f} s")


if __name__ == "__main__":
    main()
