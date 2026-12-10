"""H3: Weather is correlated with cancellations and delays.

Spearman rank correlation between weather and flight outcomes:
- daily, per airport (31 days) and pooled over the 4 storm airports (124 airport-days)
- daily with a 1-day lag (weather today vs cancellations tomorrow), pooled
- hourly, pooled over the storm airports (hours with at least one departure)
Holm-corrected over all H3 tests. Neighbouring days/hours are similar
(autocorrelation), so p-values are indicative, not exact.
"""

import pandas as pd

from common import ALPHA, holm, md_table, read_mart, spearman, write_csv

DAILY_WEATHER = ["min_temp_c", "max_wind_kmh", "snow_hours", "min_pressure_hpa"]
DAILY_OUTCOMES = ["cancel_rate", "avg_dep_delay_min"]
HOURLY_WEATHER = ["temp_c", "wind_speed_kmh", "is_snow", "pressure_hpa"]
STRONG = 0.3  # |rho| from which we call a correlation at least moderate


def daily_correlations(daily: pd.DataFrame) -> list[dict]:
    rows = []
    storm = daily[daily["airport_role"] == "storm"].sort_values(["airport_code", "local_date"]).copy()
    for outcome in DAILY_OUTCOMES:
        # Lag: tomorrow's outcome at the same airport.
        storm[f"{outcome}_next_day"] = storm.groupby("airport_code")[outcome].shift(-1)
    scopes = [(a, g) for a, g in daily.groupby("airport_code")] + [("storm airports pooled", storm)]
    for scope, g in scopes:
        for w in DAILY_WEATHER:
            for o in DAILY_OUTCOMES:
                rows.append({"level": "daily", "scope": scope, "weather": w, "outcome": o,
                             "lag_days": 0, **spearman(g[w], g[o])})
    for w in DAILY_WEATHER:
        for o in DAILY_OUTCOMES:
            rows.append({"level": "daily", "scope": "storm airports pooled", "weather": w,
                         "outcome": o, "lag_days": 1, **spearman(storm[w], storm[f"{o}_next_day"])})
    return rows


def hourly_correlations(hourly: pd.DataFrame) -> list[dict]:
    h = hourly[(hourly["airport_role"] == "storm") & (hourly["departures_scheduled"] > 0)].copy()
    h["is_snow"] = h["is_snow"].astype(int)
    return [{"level": "hourly", "scope": "storm airports pooled", "weather": w,
             "outcome": "cancel_rate", "lag_days": 0, **spearman(h[w], h["cancel_rate"])}
            for w in HOURLY_WEATHER]


def run() -> dict:
    daily = read_mart("mart_elliott_airport_daily")
    hourly = read_mart("mart_elliott_airport_hourly")

    corr = pd.DataFrame(daily_correlations(daily) + hourly_correlations(hourly))
    corr["p_holm"] = holm(corr["p_value"])
    corr["significant"] = corr["p_holm"] < ALPHA
    write_csv(corr, "h3_correlations.csv")

    pooled = corr[(corr["scope"] == "storm airports pooled") & (corr["outcome"] == "cancel_rate")]
    same_day = pooled[(pooled["level"] == "daily") & (pooled["lag_days"] == 0)]
    sig = same_day[same_day["significant"]]
    if (sig["rho"].abs() >= STRONG).any():
        verdict = "SUPPORTED"
    elif len(sig):
        verdict = "PARTLY SUPPORTED"
    else:
        verdict = "NOT SUPPORTED"

    show = pooled[["level", "lag_days", "weather", "n", "rho", "p_holm"]].rename(
        columns={"lag_days": "lag (days)", "p_holm": "p (Holm)"})
    per_airport = corr[(corr["level"] == "daily") & (corr["lag_days"] == 0)
                       & (corr["outcome"] == "cancel_rate") & (corr["scope"] != "storm airports pooled")]
    grid = per_airport.pivot(index="scope", columns="weather", values="rho")[DAILY_WEATHER]
    grid = grid.reset_index().rename(columns={"scope": "airport"})

    lines = [
        f"**Verdict: {verdict}.** Pooled over the 4 storm airports, {len(sig)} of {len(same_day)} "
        f"daily weather measures correlate significantly with the cancellation rate "
        f"(at least moderate = |rho| ≥ {STRONG}).",
        "",
        "Weather vs cancellation rate, storm airports pooled (Spearman rho):",
        "",
        md_table(show, {"n": "int", "p (Holm)": "p"}),
        "",
        "Same-day rho per airport (daily cancellation rate; PHX snow is always 0, so undefined):",
        "",
        md_table(grid),
        "",
        "Caveat: correlation is not causation, and consecutive days/hours are not independent, "
        "so p-values overstate certainty. A 1-day lag checks whether disruption trails the weather.",
    ]
    return {"verdict": verdict, "lines": lines, "corr": corr}


if __name__ == "__main__":
    print("\n".join(run()["lines"]))
