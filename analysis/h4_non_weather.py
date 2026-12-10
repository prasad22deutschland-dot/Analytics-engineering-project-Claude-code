"""H4: Not all disruption was weather (Southwest Airlines crisis, PHX control).

Three pieces of evidence, each judged true/false:
  E1  Southwest's daily cancellation rate was significantly higher than all other
      airlines combined on the storm + aftermath days (nationwide, Wilcoxon signed-rank, paired by day).
  E2  The control airport PHX had a significant rise in cancellations during the storm
      (from H1) while showing no significant weather change (from H2).
  E3  At the storm airports, the share of cancellations the airlines coded as their own
      cause (carrier, code A) was higher in the aftermath than during the storm:
      disruption outlasted the weather.
Also reports the cancellation-cause mix, which answers "how much was really weather?".
BTS cause codes are reported by the airlines themselves, so they are indicative.
"""

import numpy as np
import pandas as pd
from scipy import stats

from common import ALPHA, PERIOD_ORDER, fmt, md_table, read_mart, write_csv

REASONS = ["cancelled_carrier", "cancelled_weather", "cancelled_nas", "cancelled_security"]


def cause_mix(daily: pd.DataFrame) -> pd.DataFrame:
    out = (daily.groupby(["airport_code", "airport_role", "period"], as_index=False)
                [["flights_cancelled", *REASONS, "cancelled_southwest"]].sum())
    for col in [*REASONS, "cancelled_southwest"]:
        out[f"share_{col.removeprefix('cancelled_')}"] = out[col] / out["flights_cancelled"].replace(0, np.nan)
    out["period"] = pd.Categorical(out["period"], PERIOD_ORDER, ordered=True)
    return out.sort_values(["airport_code", "period"])


def southwest_vs_others(airline: pd.DataFrame) -> pd.DataFrame:
    a = airline.assign(group=np.where(airline["is_southwest"], "southwest", "others"))
    g = a.groupby(["flight_date", "period", "group"], as_index=False)[
        ["flights_scheduled", "flights_cancelled"]].sum()
    g["cancel_rate"] = g["flights_cancelled"] / g["flights_scheduled"]
    wide = g.pivot(index=["flight_date", "period"], columns="group", values="cancel_rate").reset_index()
    wide = wide.rename(columns={"southwest": "cancel_rate_southwest", "others": "cancel_rate_others"})
    wide["diff"] = wide["cancel_rate_southwest"] - wide["cancel_rate_others"]
    return wide.sort_values("flight_date")


def pooled_shares(daily: pd.DataFrame, role: str, periods: list[str]) -> pd.Series:
    sub = daily[(daily["airport_role"] == role) & (daily["period"].isin(periods))]
    total = sub["flights_cancelled"].sum()
    return sub[[*REASONS, "cancelled_southwest"]].sum() / total if total else pd.Series(dtype=float)


def run(h1_tests: pd.DataFrame, h2_tests: pd.DataFrame) -> dict:
    daily = read_mart("mart_elliott_airport_daily")
    airline = read_mart("mart_elliott_airline_daily")

    causes = cause_mix(daily)
    write_csv(causes, "h4_cancellation_causes.csv")

    # E1: Southwest vs others, nationwide, on disrupted days
    wn = southwest_vs_others(airline)
    write_csv(wn, "h4_southwest_vs_others_daily.csv")
    disrupted = wn[wn["period"] != "normal"]
    w_stat, w_p = stats.wilcoxon(disrupted["cancel_rate_southwest"], disrupted["cancel_rate_others"])
    e1 = bool(w_p < ALPHA and disrupted["diff"].median() > 0)

    # E2: PHX control
    phx_h1 = h1_tests[(h1_tests["airport_code"] == "PHX") & (h1_tests["metric"] == "cancel_rate")
                      & (h1_tests["comparison"] == "storm_vs_normal")].iloc[0]
    phx_weather_changes = int(h2_tests[(h2_tests["airport_code"] == "PHX")
                                       & (h2_tests["comparison"] == "storm_vs_normal")]["significant"].sum())
    e2 = bool(phx_h1["significant"] and phx_h1["diff"] > 0 and phx_weather_changes == 0)

    # E3: carrier share storm vs aftermath at storm airports
    storm_share = pooled_shares(daily, "storm", ["storm"])
    after_share = pooled_shares(daily, "storm", ["aftermath"])
    e3 = bool(after_share["cancelled_carrier"] > storm_share["cancelled_carrier"])

    evidence = pd.DataFrame([
        {"id": "E1", "evidence": "Southwest cancelled significantly more than other airlines (storm + aftermath, nationwide)",
         "result": e1, "detail": f"median daily rate {fmt(disrupted['cancel_rate_southwest'].median(), 'pct')} "
                                 f"vs {fmt(disrupted['cancel_rate_others'].median(), 'pct')}, "
                                 f"Wilcoxon p = {fmt(w_p, 'p')}, n = {len(disrupted)} days"},
        {"id": "E2", "evidence": "PHX (no storm) still had significantly more cancellations during the storm",
         "result": e2, "detail": f"median daily rate {fmt(phx_h1['median_normal'], 'pct')} → "
                                 f"{fmt(phx_h1['median_other'], 'pct')}, p (Holm) = {fmt(phx_h1['p_holm'], 'p')}; "
                                 f"significant weather changes at PHX: {phx_weather_changes}"},
        {"id": "E3", "evidence": "Carrier-caused share of cancellations rose after the weather cleared (storm airports)",
         "result": e3, "detail": f"storm {fmt(storm_share['cancelled_carrier'], 'pct')} → "
                                 f"aftermath {fmt(after_share['cancelled_carrier'], 'pct')}"},
    ])
    write_csv(evidence, "h4_evidence.csv")
    n_true = int(evidence["result"].sum())
    verdict = "SUPPORTED" if n_true == 3 else "PARTLY SUPPORTED" if n_true else "NOT SUPPORTED"

    # Headline: cause mix at storm airports over storm + aftermath, and at PHX
    rows = []
    for label, role in [("4 storm airports", "storm"), ("PHX (control)", "control")]:
        s = pooled_shares(daily, role, ["storm", "aftermath"])
        n = daily[(daily["airport_role"] == role) & (daily["period"] != "normal")]["flights_cancelled"].sum()
        rows.append({"airports": label, "cancellations": n, "weather (B)": s["cancelled_weather"],
                     "carrier (A)": s["cancelled_carrier"], "air traffic system (C)": s["cancelled_nas"],
                     "security (D)": s["cancelled_security"], "of which Southwest": s["cancelled_southwest"]})
    headline = pd.DataFrame(rows)
    pct_cols = ["weather (B)", "carrier (A)", "air traffic system (C)", "security (D)", "of which Southwest"]

    shown = evidence.assign(result=evidence["result"].map({True: "yes", False: "no"}))
    lines = [
        f"**Verdict: {verdict}.** {n_true} of 3 pieces of evidence point to disruption beyond the weather.",
        "",
        md_table(shown[["id", "evidence", "result", "detail"]]),
        "",
        "**How much was really weather?** Cancellations 21–30 Dec by the cause the airline reported:",
        "",
        md_table(headline, {"cancellations": "int", **{c: "pct" for c in pct_cols}}),
        "",
        "Caveat: cause codes are self-reported by airlines; air traffic system (C) "
        "cancellations can also be weather-related.",
    ]
    return {"verdict": verdict, "lines": lines, "evidence": evidence}


if __name__ == "__main__":
    import h1_flights, h2_weather
    print("\n".join(run(h1_flights.run()["tests"], h2_weather.run()["tests"])["lines"]))
