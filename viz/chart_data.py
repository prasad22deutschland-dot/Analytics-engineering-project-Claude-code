"""Data for the stakeholder charts: one function per chart, shared by PNGs and dashboard.

Reads the dbt marts read-only (via analysis/common.read_mart) and the Stage 5
result CSVs, so the visuals show exactly the numbers the analysis reported.
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
from common import RESULTS_DIR, read_mart  # noqa: E402


def _daily() -> pd.DataFrame:
    d = read_mart("mart_elliott_airport_daily")
    d["local_date"] = pd.to_datetime(d["local_date"])
    return d


def day_by_day() -> pd.DataFrame:
    """Chart 1: per airport and day, cancellation rate and minimum temperature."""
    cols = ["airport_code", "airport_role", "local_date", "period", "flights_scheduled",
            "flights_cancelled", "cancel_rate", "min_temp_c"]
    return _daily()[cols].sort_values(["airport_code", "local_date"])


def weather_vs_cancel() -> tuple[pd.DataFrame, dict]:
    """Chart 2: storm airports, one point per airport-day, plus the pooled Spearman result."""
    d = _daily()
    d = d[d["airport_role"] == "storm"][["airport_code", "local_date", "period", "snow_hours", "cancel_rate"]]
    corr = pd.read_csv(RESULTS_DIR / "h3_correlations.csv")
    row = corr[(corr["scope"] == "storm airports pooled") & (corr["level"] == "daily")
               & (corr["lag_days"] == 0) & (corr["weather"] == "snow_hours")
               & (corr["outcome"] == "cancel_rate")].iloc[0]
    return d, {"rho": float(row["rho"]), "n": int(row["n"]), "p_holm": float(row["p_holm"])}


def causes() -> pd.DataFrame:
    """Chart 3: cancellations by reported cause per airport, storm vs aftermath."""
    c = pd.read_csv(RESULTS_DIR / "h4_cancellation_causes.csv")
    c = c[c["period"].isin(["storm", "aftermath"])].copy()
    c["other"] = c["cancelled_nas"] + c["cancelled_security"]
    c = c.rename(columns={"cancelled_weather": "weather", "cancelled_carrier": "carrier",
                          "flights_cancelled": "total"})
    return c[["airport_code", "airport_role", "period", "total", "weather", "carrier", "other"]]


def southwest_vs_others() -> pd.DataFrame:
    """Chart 4: nationwide daily cancellation rate, Southwest vs all other airlines."""
    s = pd.read_csv(RESULTS_DIR / "h4_southwest_vs_others_daily.csv")
    s["flight_date"] = pd.to_datetime(s["flight_date"])
    return s


def kpis() -> dict:
    """Headline numbers for the dashboard (all 21-30 Dec, i.e. storm + aftermath)."""
    d = _daily()
    disrupted = d[d["period"] != "normal"]
    storm_ap = disrupted[disrupted["airport_role"] == "storm"]
    sw = southwest_vs_others()
    sw_dis = sw[sw["period"] != "normal"]
    return {
        "storm_airport_cancellations": int(storm_ap["flights_cancelled"].sum()),
        "weather_share": float(storm_ap["cancelled_weather"].sum() / storm_ap["flights_cancelled"].sum()),
        "southwest_median_rate": float(sw_dis["cancel_rate_southwest"].median()),
        "others_median_rate": float(sw_dis["cancel_rate_others"].median()),
        "phx_cancellations": int(disrupted.loc[disrupted["airport_role"] == "control", "flights_cancelled"].sum()),
        "phx_carrier_share": float(
            disrupted.loc[disrupted["airport_role"] == "control", "cancelled_carrier"].sum()
            / disrupted.loc[disrupted["airport_role"] == "control", "flights_cancelled"].sum()),
    }
