"""H1: The storm is visible in the flights data (cancellations, delays).

Unit = days per airport. Storm days and aftermath days are each compared with
normal days (Mann-Whitney U, two-sided), Holm-corrected over all H1 tests.
"""

import numpy as np
import pandas as pd

from common import ALPHA, PERIOD_ORDER, compare_periods, holm, md_table, read_mart, write_csv

METRICS = ["cancel_rate", "avg_dep_delay_min", "share_dep_delayed_15"]


def period_summary(daily: pd.DataFrame) -> pd.DataFrame:
    """Totals per airport and period (rates pooled over all flights of the period)."""
    d = daily.assign(delay_x_operated=daily["avg_dep_delay_min"] * daily["flights_operated"])
    out = (d.groupby(["airport_code", "airport_role", "period"], as_index=False)
             .agg(days=("local_date", "count"),
                  flights_scheduled=("flights_scheduled", "sum"),
                  flights_cancelled=("flights_cancelled", "sum"),
                  flights_operated=("flights_operated", "sum"),
                  delay_x_operated=("delay_x_operated", "sum")))
    out["cancel_rate"] = out["flights_cancelled"] / out["flights_scheduled"]
    out["avg_dep_delay_min"] = out["delay_x_operated"] / out["flights_operated"]
    out["period"] = pd.Categorical(out["period"], PERIOD_ORDER, ordered=True)
    return out.drop(columns="delay_x_operated").sort_values(["airport_code", "period"])


def run() -> dict:
    daily = read_mart("mart_elliott_airport_daily")

    tests = compare_periods(daily, METRICS)
    tests["p_holm"] = holm(tests["p_value"])
    tests["significant"] = tests["p_holm"] < ALPHA
    write_csv(tests, "h1_flights_tests.csv")

    summary = period_summary(daily)
    write_csv(summary, "h1_flights_by_period.csv")

    # Verdict: do all storm airports show a significant RISE in cancel rate during the storm?
    key = tests[(tests["metric"] == "cancel_rate") & (tests["comparison"] == "storm_vs_normal")]
    storm = key[key["airport_role"] == "storm"]
    n_up = int((storm["significant"] & (storm["diff"] > 0)).sum())
    verdict = ("SUPPORTED" if n_up == len(storm) else "PARTLY SUPPORTED" if n_up else "NOT SUPPORTED")

    rates = summary.pivot(index="airport_code", columns="period", values="cancel_rate", )
    rates = rates.reindex(columns=PERIOD_ORDER).reset_index()
    delays = summary.pivot(index="airport_code", columns="period", values="avg_dep_delay_min")
    delays = delays.reindex(columns=PERIOD_ORDER).reset_index()
    show = key[["airport_code", "airport_role", "median_normal", "median_other", "p_holm"]].rename(
        columns={"median_normal": "median daily rate, normal",
                 "median_other": "median daily rate, storm", "p_holm": "p (Holm)"})

    lines = [
        f"**Verdict: {verdict}.** {n_up} of {len(storm)} storm airports show a significant rise "
        f"in the daily cancellation rate during the storm (Holm-corrected, α = {ALPHA}).",
        "",
        "Cancellation rate per period (all flights of the period):",
        "",
        md_table(rates, {p: "pct" for p in PERIOD_ORDER}),
        "",
        "Average departure delay of operated flights per period (minutes):",
        "",
        md_table(delays),
        "",
        "Storm vs normal, daily cancellation rate (Mann-Whitney U):",
        "",
        md_table(show, {"median daily rate, normal": "pct", "median daily rate, storm": "pct",
                        "p (Holm)": "p"}),
    ]
    return {"verdict": verdict, "lines": lines, "tests": tests, "summary": summary}


if __name__ == "__main__":
    print("\n".join(run()["lines"]))
