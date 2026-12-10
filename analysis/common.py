"""Shared helpers for the hypothesis tests: read-only mart access, statistics, output.

The analysis only READS the dbt marts. Every query runs in a READ ONLY
transaction, so even a coding mistake here cannot change the database.
"""

import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy import text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "extract"))
from db import get_settings, make_engine  # noqa: E402

RESULTS_DIR = ROOT / "analysis" / "results"
ALPHA = 0.05
PERIOD_ORDER = ["normal", "storm", "aftermath"]
COMPARISONS = [("storm", "storm_vs_normal"), ("aftermath", "aftermath_vs_normal")]

# The analysis may read only these tables.
ALLOWED_TABLES = {
    "mart_elliott_airport_daily",
    "mart_elliott_airport_hourly",
    "mart_elliott_airline_daily",
}


# ---------- data access ----------

@lru_cache(maxsize=None)
def _engine_and_schema():
    settings = get_settings()
    return make_engine(settings), settings["POSTGRES_SCHEMA"]


def _decimals_to_float(df: pd.DataFrame) -> pd.DataFrame:
    # PostgreSQL NUMERIC arrives as Python Decimal; statistics need floats.
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna()
            if not sample.empty and isinstance(sample.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df


@lru_cache(maxsize=None)
def _read(table: str) -> pd.DataFrame:
    if table not in ALLOWED_TABLES:
        raise ValueError(f"analysis may not read {table}")
    engine, schema = _engine_and_schema()
    with engine.connect() as conn:
        conn.execute(text("SET TRANSACTION READ ONLY"))
        df = pd.read_sql(text(f'select * from "{schema}"."{table}"'), conn)
    return _decimals_to_float(df)


def read_mart(table: str) -> pd.DataFrame:
    """Return a copy so callers can't change the cached frame."""
    return _read(table).copy()


# ---------- statistics ----------

def mann_whitney(other: pd.Series, normal: pd.Series) -> dict:
    """Two-sided Mann-Whitney U: is `other` (storm/aftermath) shifted vs `normal`?

    effect_r = rank-biserial correlation: +1 = every other-day is higher than every
    normal day, -1 = every one is lower, 0 = no shift.
    """
    x, y = other.dropna(), normal.dropna()
    result = {"n_normal": len(y), "n_other": len(x),
              "median_normal": y.median(), "median_other": x.median()}
    result["diff"] = result["median_other"] - result["median_normal"]
    if len(x) == 0 or len(y) == 0:
        return {**result, "u_stat": np.nan, "effect_r": np.nan, "p_value": np.nan}
    if pd.concat([x, y]).nunique() == 1:
        # All values identical (e.g. 0 snow hours at PHX): no difference at all.
        return {**result, "u_stat": np.nan, "effect_r": 0.0, "p_value": 1.0}
    u, p = stats.mannwhitneyu(x, y, alternative="two-sided")
    return {**result, "u_stat": u, "effect_r": 2 * u / (len(x) * len(y)) - 1, "p_value": p}


def compare_periods(daily: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    """Per airport and metric: storm vs normal and aftermath vs normal (days as unit)."""
    rows = []
    for (airport, role), g in daily.groupby(["airport_code", "airport_role"]):
        normal = g[g["period"] == "normal"]
        for metric in metrics:
            for period, label in COMPARISONS:
                other = g[g["period"] == period]
                rows.append({"airport_code": airport, "airport_role": role,
                             "metric": metric, "comparison": label,
                             **mann_whitney(other[metric], normal[metric])})
    return pd.DataFrame(rows)


def spearman(x: pd.Series, y: pd.Series) -> dict:
    """Spearman rank correlation on rows where both values exist."""
    pair = pd.concat([x, y], axis=1).dropna()
    n = len(pair)
    if n < 3 or pair.iloc[:, 0].nunique() < 2 or pair.iloc[:, 1].nunique() < 2:
        return {"n": n, "rho": np.nan, "p_value": np.nan}  # constant: undefined
    rho, p = stats.spearmanr(pair.iloc[:, 0], pair.iloc[:, 1])
    return {"n": n, "rho": rho, "p_value": p}


def holm(p_values: pd.Series) -> pd.Series:
    """Holm-Bonferroni adjusted p-values (controls false positives over many tests).

    Sort p ascending; the k-th smallest (k from 0) is multiplied by (m - k);
    then enforce that adjusted values never decrease; cap at 1. NaN stays NaN.
    """
    p = p_values.astype(float)
    valid = p.dropna().sort_values()
    m = len(valid)
    adjusted = (valid * (m - np.arange(m))).cummax().clip(upper=1.0)
    return adjusted.reindex(p.index)


# ---------- output ----------

def write_csv(df: pd.DataFrame, name: str) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(RESULTS_DIR / name, index=False, float_format="%.6g")


def fmt(value, kind: str = "num") -> str:
    """Format one value for the Markdown summary."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "–"
    if kind == "pct":
        return f"{value * 100:.1f} %"
    if kind == "p":
        return "< 0.001" if value < 0.001 else f"{value:.3f}"
    if kind == "int":
        return f"{int(value):,}"
    return f"{value:.2f}" if isinstance(value, float) else str(value)


def md_table(df: pd.DataFrame, kinds: dict | None = None) -> str:
    """Small Markdown table writer (avoids an extra dependency)."""
    kinds = kinds or {}
    header = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    body = ["| " + " | ".join(fmt(row[c], kinds.get(c, "num")) for c in df.columns) + " |"
            for _, row in df.iterrows()]
    return "\n".join([header, sep, *body])
