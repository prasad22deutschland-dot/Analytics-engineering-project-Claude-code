"""Make the 4 stakeholder PNG charts in viz/charts/.

Run:  .venv/python.exe viz/make_charts.py
Reads the marts read-only and the Stage 5 result CSVs; writes only PNG files.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no screen needed
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

import chart_data  # noqa: E402
from theme import AFTERMATH, AIRPORT_ORDER, CAUSE_NOTE, FONT_STACK, LIGHT, SOURCE_NOTE, STORM  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent / "charts"
T = LIGHT
DPI = 200


def setup_style() -> None:
    plt.rcParams.update({
        "font.family": FONT_STACK, "font.size": 9,
        "text.color": T["text"], "axes.labelcolor": T["text_secondary"],
        "xtick.color": T["text_secondary"], "ytick.color": T["text_secondary"],
        "axes.edgecolor": T["axis"], "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": T["grid"], "grid.linewidth": 0.8, "grid.linestyle": "-",
        "axes.axisbelow": True, "figure.facecolor": T["surface"], "axes.facecolor": T["surface"],
        "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "legend.frameon": False,
    })


def shade_periods(ax, label: bool = False) -> None:
    """Grey bands for storm (darker) and aftermath (lighter); x axis must be dates."""
    for (start, end), colour, name in [(STORM, T["band_storm"], "Storm"),
                                       (AFTERMATH, T["band_after"], "Aftermath")]:
        x0 = pd.Timestamp(start) - pd.Timedelta(hours=12)
        x1 = pd.Timestamp(end) + pd.Timedelta(hours=12)
        ax.axvspan(x0, x1, color=colour, zorder=0, lw=0)
        if label:
            ax.text(x0 + (x1 - x0) / 2, 1.0, name, transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=7.5, color=T["text_secondary"])


def date_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 11, 21, 31]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d Dec" if not _windows() else "%#d Dec"))
    ax.set_xlim(pd.Timestamp("2022-11-30 12:00"), pd.Timestamp("2022-12-31 12:00"))
    ax.grid(axis="x", visible=False)


def _windows() -> bool:
    import os
    return os.name == "nt"


def titles(fig, title: str, subtitle: str, top: float = 0.97) -> None:
    fig.text(0.01, top, title, fontsize=12.5, fontweight="bold", color=T["text"], va="top")
    fig.text(0.01, top - 0.055, subtitle, fontsize=9, color=T["text_secondary"], va="top")


def footer(fig, note: str) -> None:
    fig.text(0.01, 0.015, note, fontsize=7.5, color=T["text_secondary"], va="bottom")


def save(fig, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / name, dpi=DPI, facecolor=T["surface"])
    plt.close(fig)
    print(f"saved viz/charts/{name}")


# ---------- chart 1: day by day, 5 airports ----------

def chart_day_by_day() -> None:
    d = chart_data.day_by_day()
    fig, axes = plt.subplots(2, 5, figsize=(12, 5.6), sharex=True, sharey="row")
    fig.subplots_adjust(left=0.07, right=0.99, top=0.80, bottom=0.14, hspace=0.25, wspace=0.08)
    for col, airport in enumerate(AIRPORT_ORDER):
        g = d[d["airport_code"] == airport]
        role = g["airport_role"].iloc[0]
        top, bottom = axes[0, col], axes[1, col]
        for ax in (top, bottom):
            shade_periods(ax)
            date_axis(ax)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%#d" if _windows() else "%-d"))
        top.plot(g["local_date"], g["cancel_rate"], color=T["series_1"], lw=2)
        bottom.plot(g["local_date"], g["min_temp_c"], color=T["series_1"], lw=2)
        bottom.axhline(0, color=T["axis"], lw=0.8, zorder=1)
        name = f"{airport} (control)" if role == "control" else airport
        top.set_title(name, fontsize=10.5, fontweight="bold", color=T["text"], pad=6, loc="left")
        # Label the peak: the one value the story is about.
        peak = g.loc[g["cancel_rate"].idxmax()]
        top.annotate(f"{peak['cancel_rate']:.0%}", (peak["local_date"], peak["cancel_rate"]),
                     xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                     fontsize=8, color=T["text"])
    axes[0, 0].set_ylim(0, 1.15)
    for ax in axes[1]:
        ax.set_xlabel("December 2022", fontsize=8)
    axes[0, 0].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    axes[0, 0].set_ylabel("Departures cancelled")
    axes[1, 0].set_ylabel("Daily min. temperature (°C)")
    titles(fig, "Daily departure cancellation rate and minimum temperature, 1–31 Dec 2022",
           "Five airports, local dates. Shaded: storm 21–26 Dec (darker) and aftermath 27–30 Dec. "
           "PHX had no storm and serves as the control.")
    footer(fig, SOURCE_NOTE)
    save(fig, "01_day_by_day.png")


# ---------- chart 2: snow hours vs cancellation rate ----------

def chart_weather_vs_cancel() -> None:
    d, stat = chart_data.weather_vs_cancel()
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.81, bottom=0.14)
    groups = [("normal", T["muted"], "Normal days"), ("aftermath", T["series_2"], "Aftermath (27–30 Dec)"),
              ("storm", T["series_1"], "Storm (21–26 Dec)")]
    for period, colour, label in groups:  # storm drawn last, on top
        g = d[d["period"] == period]
        ax.scatter(g["snow_hours"], g["cancel_rate"], s=46, color=colour, edgecolor=T["surface"],
                   linewidth=1.5, label=f"{label} (n = {len(g)})", zorder=3)
    ax.set_xlim(-1, 25)
    ax.set_ylim(-0.03, 1.03)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Hours with snowfall that day (Meteostat condition codes)")
    ax.set_ylabel("Departures cancelled that day")
    ax.legend(loc="upper left", fontsize=8.5, handletextpad=0.3)
    ax.text(0.99, 0.03, f"Spearman ρ = {stat['rho']:.2f} over all {stat['n']} airport-days\n"
                        f"(Holm-corrected p {'< 0.001' if stat['p_holm'] < 0.001 else '= ' + format(stat['p_holm'], '.3f')})",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5, color=T["text"])
    titles(fig, "Daily snow hours vs departure cancellation rate",
           "BUF, DEN, MDW and ORD, 1–31 Dec 2022. One dot per airport and day.")
    footer(fig, "Correlation is not causation; consecutive days are not independent. " + SOURCE_NOTE)
    save(fig, "02_weather_vs_cancellations.png")


# ---------- chart 3: cancellations by cause ----------

def chart_causes() -> None:
    c = chart_data.causes()
    rows = []
    for airport in AIRPORT_ORDER:
        for period in ["storm", "aftermath"]:
            r = c[(c["airport_code"] == airport) & (c["period"] == period)]
            if not r.empty:
                rows.append(r.iloc[0])
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    fig.subplots_adjust(left=0.20, right=0.90, top=0.80, bottom=0.12)
    parts = [("weather", T["series_1"], "Weather"), ("carrier", T["series_2"], "Carrier (airline's own cause)"),
             ("other", T["series_3"], "Air traffic system / security")]
    y_positions, labels = [], []
    y = 0.0
    for i, r in enumerate(rows):
        if i and r["airport_code"] != rows[i - 1]["airport_code"]:
            y += 0.55  # air between airports
        y_positions.append(y)
        role = " (control)" if r["airport_role"] == "control" else ""
        labels.append(f"{r['airport_code']}{role} · {r['period']}")
        left = 0.0
        for key, colour, _ in parts:
            share = r[key] / r["total"]
            if share > 0:
                ax.barh(y, share, left=left, height=0.62, color=colour, edgecolor=T["surface"], linewidth=1.5)
                if share >= 0.12:  # label only where it fits
                    ax.text(left + 0.015, y, f"{share:.0%}", va="center", ha="left", fontsize=8,
                            color="#ffffff", fontweight="bold")
            left += share
        ax.text(1.015, y, f"{int(r['total']):,}", va="center", ha="left", fontsize=8, color=T["text"])
        y += 1.0
    ax.set_yticks(y_positions, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.text(1.015, -0.75, "Cancelled", ha="left", va="center", fontsize=7.5, color=T["text_secondary"])
    handles = [plt.Rectangle((0, 0), 1, 1, color=colour) for _, colour, _ in parts]
    ax.legend(handles, [name for *_, name in parts], loc="lower left", bbox_to_anchor=(0, 1.0),
              ncol=3, fontsize=8.5, handlelength=1.0, borderaxespad=0.3)
    titles(fig, "Share of cancelled departures by reported cause, storm vs aftermath",
           "Storm 21–26 Dec, aftermath 27–30 Dec 2022. Number at the bar end = cancelled departures.")
    footer(fig, CAUSE_NOTE + " Source: BTS On-Time Performance (Dec 2022).")
    save(fig, "03_cancellation_causes.png")


# ---------- chart 4: Southwest vs other airlines ----------

def chart_southwest() -> None:
    s = chart_data.southwest_vs_others()
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    fig.subplots_adjust(left=0.09, right=0.86, top=0.79, bottom=0.13)
    shade_periods(ax, label=True)
    date_axis(ax)
    ax.plot(s["flight_date"], s["cancel_rate_others"], color=T["muted"], lw=2)
    ax.plot(s["flight_date"], s["cancel_rate_southwest"], color=T["series_1"], lw=2)
    ax.set_ylim(0, 0.85)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Flights cancelled")
    # Names placed where the two lines are far apart (at the ends they overlap).
    sw_label = s[s["flight_date"] == pd.Timestamp("2022-12-23")].iloc[0]
    ax.annotate("Southwest", (sw_label["flight_date"], sw_label["cancel_rate_southwest"]),
                xytext=(-8, 0), textcoords="offset points", ha="right", va="center",
                fontsize=8.5, color=T["text"], fontweight="bold")
    oth = s.loc[s["cancel_rate_others"].idxmax()]
    ax.annotate("All other airlines", (oth["flight_date"], oth["cancel_rate_others"]),
                xytext=(8, 4), textcoords="offset points", ha="left", va="bottom",
                fontsize=8.5, color=T["text"])
    peak = s.loc[s["cancel_rate_southwest"].idxmax()]
    ax.annotate(f"{peak['cancel_rate_southwest']:.0%}", (peak["flight_date"], peak["cancel_rate_southwest"]),
                xytext=(0, 5), textcoords="offset points", ha="center", fontsize=8.5, color=T["text"])
    titles(fig, "Daily share of flights cancelled, Southwest vs all other airlines",
           "All US airports, 1–31 Dec 2022.")
    footer(fig, "Source: BTS On-Time Performance (Dec 2022).")
    save(fig, "04_southwest_vs_others.png")


def main() -> None:
    setup_style()
    chart_day_by_day()
    chart_weather_vs_cancel()
    chart_causes()
    chart_southwest()


if __name__ == "__main__":
    main()
