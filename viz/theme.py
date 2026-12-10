"""One palette and style for the PNG charts and the HTML dashboard.

Categorical slots 1-3 (blue, orange, aqua) were checked with the dataviz
validator: colourblind-safe in light and dark mode. Orange and aqua sit below
3:1 contrast on white, so every chart that uses them also has visible labels
(PNG) or a table view (dashboard).
"""

LIGHT = {
    "surface": "#ffffff",
    "page": "#f9f9f9",
    "text": "#191919",
    "text_secondary": "#666666",
    "grid": "#e7e7e7",
    "axis": "#c2c2c2",
    "series_1": "#257de0",   # blue   - main series / weather cause
    "series_2": "#f47230",   # orange - carrier cause / aftermath
    "series_3": "#00b894",   # aqua   - other causes
    "muted": "#b3b3b3",      # de-emphasis grey (context series, normal days)
    "band_storm": "#ececec",
    "band_after": "#f6f6f6",
}

DARK = {
    "surface": "#191919",
    "page": "#0b0b0b",
    "text": "#efefef",
    "text_secondary": "#9c9c9c",
    "grid": "#303030",
    "axis": "#474747",
    "series_1": "#338ced",
    "series_2": "#e76624",
    "series_3": "#00a888",
    "muted": "#7a7a7a",
    "band_storm": "#2a2a2a",
    "band_after": "#222222",
}

FONT_STACK = ["Segoe UI", "DejaVu Sans", "Arial", "sans-serif"]

STORM = ("2022-12-21", "2022-12-26")
AFTERMATH = ("2022-12-27", "2022-12-30")
AIRPORT_ORDER = ["BUF", "MDW", "DEN", "ORD", "PHX"]  # by storm cancel rate; PHX (control) last
CAUSE_NOTE = "Causes are self-reported by airlines (BTS cancellation codes)."
SOURCE_NOTE = "Source: BTS On-Time Performance (Dec 2022), Meteostat hourly weather."
