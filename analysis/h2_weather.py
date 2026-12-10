"""H2: The storm is visible in the weather data (temperature drop, snow, wind, pressure).

Same design as H1: days per airport, storm and aftermath each vs normal,
Mann-Whitney U, Holm-corrected. PHX (control) should show NO change.
"""

import numpy as np
import pandas as pd

from common import ALPHA, PERIOD_ORDER, compare_periods, holm, md_table, read_mart, write_csv

# Expected direction during a winter storm: +1 = rises, -1 = falls.
EXPECTED = {"min_temp_c": -1, "max_wind_kmh": +1, "snow_hours": +1, "min_pressure_hpa": -1}


def run() -> dict:
    daily = read_mart("mart_elliott_airport_daily")

    tests = compare_periods(daily, list(EXPECTED))
    tests["p_holm"] = holm(tests["p_value"])
    tests["significant"] = tests["p_holm"] < ALPHA
    tests["expected_direction"] = tests["metric"].map(EXPECTED)
    tests["as_expected"] = tests["significant"] & (np.sign(tests["diff"]) == tests["expected_direction"])
    write_csv(tests, "h2_weather_tests.csv")

    by_period = (daily.groupby(["airport_code", "airport_role", "period"], as_index=False)
                      .agg(min_temp_c=("min_temp_c", "min"), max_wind_kmh=("max_wind_kmh", "max"),
                           snow_hours=("snow_hours", "sum"), min_pressure_hpa=("min_pressure_hpa", "min")))
    by_period["period"] = pd.Categorical(by_period["period"], PERIOD_ORDER, ordered=True)
    by_period = by_period.sort_values(["airport_code", "period"])
    write_csv(by_period, "h2_weather_by_period.csv")

    storm = tests[tests["comparison"] == "storm_vs_normal"]
    hits = storm.groupby(["airport_code", "airport_role"])["as_expected"].sum().reset_index(name="hits")
    storm_hits = hits[hits["airport_role"] == "storm"]
    control_hits = int(hits.loc[hits["airport_role"] == "control", "hits"].sum())
    n_storm_ok = int((storm_hits["hits"] > 0).sum())
    if n_storm_ok == len(storm_hits) and control_hits == 0:
        verdict = "SUPPORTED"
    elif n_storm_ok:
        verdict = "PARTLY SUPPORTED"
    else:
        verdict = "NOT SUPPORTED"

    grid = storm.pivot(index="airport_code", columns="metric", values="as_expected")[list(EXPECTED)]
    grid = grid.replace({True: "yes", False: "no"}).reset_index()
    medians = storm.pivot(index="airport_code", columns="metric", values="diff")[list(EXPECTED)].reset_index()

    lines = [
        f"**Verdict: {verdict}.** {n_storm_ok} of {len(storm_hits)} storm airports show at least one "
        f"significant weather change in the expected direction during the storm; "
        f"the control airport PHX shows {control_hits}.",
        "",
        "Significant change in the expected direction, storm vs normal days "
        "(temperature ↓, wind ↑, snow hours ↑, pressure ↓; Holm-corrected):",
        "",
        md_table(grid),
        "",
        "Change in the daily median, storm minus normal (°C, km/h, hours, hPa):",
        "",
        md_table(medians),
        "",
        "Note: snow is flagged from Meteostat condition codes; the API's snow column is empty.",
    ]
    return {"verdict": verdict, "lines": lines, "tests": tests}


if __name__ == "__main__":
    print("\n".join(run()["lines"]))
