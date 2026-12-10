"""Build viz/dashboard.html: one self-contained interactive dashboard (no internet needed).

Same data and palette as the PNGs. Data is embedded as JSON; charts are drawn
as SVG by a small vanilla-JS renderer (hover tooltips, keyboard focus, data
tables, light/dark mode).

Run:  .venv/python.exe viz/build_dashboard.py
"""

import json
from pathlib import Path

import pandas as pd

import chart_data
from theme import AIRPORT_ORDER, CAUSE_NOTE, DARK, LIGHT

OUT = Path(__file__).resolve().parent / "dashboard.html"


def records(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> JSON-safe records (dates as ISO strings, NaN as null)."""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict("records")


def build_data() -> dict:
    daily = chart_data.day_by_day()
    scatter, stat = chart_data.weather_vs_cancel()
    causes = chart_data.causes()
    causes["order"] = causes["airport_code"].map({a: i for i, a in enumerate(AIRPORT_ORDER)})
    causes["period_order"] = causes["period"].map({"storm": 0, "aftermath": 1})
    causes = causes.sort_values(["order", "period_order"]).drop(columns=["order", "period_order"])
    return {
        "airports": AIRPORT_ORDER,
        "daily": records(daily),
        "scatter": records(scatter),
        "scatterStat": stat,
        "causes": records(causes),
        "southwest": records(chart_data.southwest_vs_others()[
            ["flight_date", "period", "cancel_rate_southwest", "cancel_rate_others"]]),
        "kpis": chart_data.kpis(),
    }


def css_vars(t: dict) -> str:
    names = {"surface": "--surface", "page": "--page", "text": "--text", "text_secondary": "--text-2",
             "grid": "--grid", "axis": "--axis", "series_1": "--s1", "series_2": "--s2",
             "series_3": "--s3", "muted": "--muted", "band_storm": "--band-storm",
             "band_after": "--band-after"}
    return "\n".join(f"    {names[k]}: {v};" for k, v in t.items())


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Winter Storm Elliott – flights and weather, December 2022</title>
<style>
  .viz-root {
    color-scheme: light;
__LIGHT__
  }
  @media (prefers-color-scheme: dark) {
    :root:where(:not([data-theme="light"])) .viz-root {
      color-scheme: dark;
__DARK__
    }
  }
  :root[data-theme="dark"] .viz-root {
    color-scheme: dark;
__DARK__
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         background: var(--page); color: var(--text); line-height: 1.4; }
  main { max-width: 1180px; margin: 0 auto; padding: 24px 20px 48px; }
  header { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
  h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
  h2 { font-size: 15px; font-weight: 600; margin: 0 0 2px; }
  .sub { color: var(--text-2); font-size: 13px; margin: 0; }
  .note { color: var(--text-2); font-size: 12px; margin: 8px 0 0; }
  button.theme { font: inherit; font-size: 12px; color: var(--text); background: var(--surface);
                 border: 1px solid var(--axis); border-radius: 6px; padding: 6px 10px; cursor: pointer; }
  .kpis { display: grid; grid-template-columns: 1.4fr 1fr 1fr 1fr; gap: 12px; margin: 20px 0; }
  .tile, .card { background: var(--surface); border-radius: 10px; padding: 16px;
                 box-shadow: 0 0 0 1px rgba(127,127,127,0.15); }
  .tile .label { color: var(--text-2); font-size: 12.5px; }
  .tile .value { font-size: 28px; font-weight: 600; margin-top: 4px; }
  .tile.hero .value { font-size: 52px; line-height: 1.05; }
  .tile .detail { color: var(--text-2); font-size: 12.5px; margin-top: 4px; }
  .card { margin-top: 16px; }
  .legend { display: flex; flex-wrap: wrap; gap: 16px; font-size: 12.5px; color: var(--text-2); margin: 10px 0 4px; }
  .legend span { display: inline-flex; align-items: center; gap: 6px; }
  .key-line { width: 16px; height: 0; border-top: 2px solid; display: inline-block; }
  .key-rect { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
  .key-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .multiples { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; margin-top: 8px; }
  .multiples .ap { font-weight: 600; font-size: 13.5px; }
  .row-label { font-size: 11.5px; color: var(--text-2); margin-top: 4px; }
  svg { display: block; width: 100%; overflow: visible; }
  svg text { font-family: inherit; }
  svg:focus { outline: 2px solid var(--s1); outline-offset: 2px; border-radius: 4px; }
  details { margin-top: 10px; font-size: 12.5px; }
  summary { cursor: pointer; color: var(--text-2); }
  .table-wrap { max-height: 320px; overflow: auto; margin-top: 8px; }
  table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
  th, td { text-align: right; padding: 4px 10px; border-bottom: 1px solid var(--grid); white-space: nowrap; }
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align: left; }
  th { color: var(--text-2); font-weight: 600; position: sticky; top: 0; background: var(--surface); }
  #tip { position: fixed; pointer-events: none; z-index: 10; background: var(--surface); color: var(--text);
         border-radius: 8px; padding: 8px 10px; font-size: 12px; min-width: 140px;
         box-shadow: 0 2px 10px rgba(0,0,0,0.18), 0 0 0 1px rgba(127,127,127,0.2); display: none; }
  #tip .t { color: var(--text-2); margin-bottom: 4px; }
  #tip .r { display: flex; align-items: center; gap: 6px; margin-top: 2px; }
  #tip .r strong { font-weight: 600; }
  #tip .r .n { color: var(--text-2); }
  @media (max-width: 900px) {
    .kpis { grid-template-columns: 1fr 1fr; }
    .multiples { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @media (max-width: 600px) {
    main { padding: 16px 12px 32px; }
    header { flex-direction: column; }
    .kpis, .multiples { grid-template-columns: 1fr; }
  }
</style>
</head>
<body class="viz-root">
<main>
  <header>
    <div>
      <h1>Winter Storm Elliott: flights and weather, December 2022</h1>
      <p class="sub">Departures from Buffalo, Chicago Midway, Denver, Chicago O'Hare and Phoenix (control, no storm).
        Storm 21–26 Dec, aftermath 27–30 Dec.</p>
    </div>
    <button class="theme" id="theme" type="button">Switch to dark mode</button>
  </header>

  <section class="kpis" id="kpis" aria-label="Headline numbers"></section>

  <section class="card" aria-labelledby="c1t">
    <h2 id="c1t">Daily departure cancellation rate and minimum temperature, 1–31 Dec 2022</h2>
    <p class="sub">One column per airport, same scales. Shaded: storm (darker) and aftermath. Hover or focus a chart and use ← → for daily values.</p>
    <div class="multiples" id="c1"></div>
    <p class="note">Source: BTS On-Time Performance, Meteostat hourly weather (converted to local time).</p>
    <details><summary>Show data table</summary><div class="table-wrap" id="c1table"></div></details>
  </section>

  <section class="card" aria-labelledby="c2t">
    <h2 id="c2t">Daily snow hours vs departure cancellation rate</h2>
    <p class="sub">BUF, DEN, MDW and ORD. One dot per airport and day.</p>
    <div class="legend" id="c2legend"></div>
    <p class="note" id="c2stat"></p>
    <div id="c2"></div>
    <p class="note">Correlation is not causation; consecutive days are not independent. Snow hours come from Meteostat condition codes.</p>
    <details><summary>Show data table</summary><div class="table-wrap" id="c2table"></div></details>
  </section>

  <section class="card" aria-labelledby="c3t">
    <h2 id="c3t">Share of cancelled departures by reported cause, storm vs aftermath</h2>
    <p class="sub">Number at the bar end = cancelled departures.</p>
    <div class="legend" id="c3legend"></div>
    <div id="c3"></div>
    <p class="note">__CAUSE_NOTE__</p>
    <details><summary>Show data table</summary><div class="table-wrap" id="c3table"></div></details>
  </section>

  <section class="card" aria-labelledby="c4t">
    <h2 id="c4t">Daily share of flights cancelled, Southwest vs all other airlines</h2>
    <p class="sub">All US airports, 1–31 Dec 2022.</p>
    <div class="legend" id="c4legend"></div>
    <div id="c4"></div>
    <p class="note">Source: BTS On-Time Performance.</p>
    <details><summary>Show data table</summary><div class="table-wrap" id="c4table"></div></details>
  </section>
</main>
<div id="tip" role="status" aria-live="polite"></div>

<script>
const DATA = __DATA__;
const NS = "http://www.w3.org/2000/svg";
const v = name => getComputedStyle(document.body).getPropertyValue(name).trim();
const pct = x => x == null ? "–" : (x * 100).toFixed(1) + " %";
const pct0 = x => Math.round(x * 100) + "%";
const num = x => x == null ? "–" : Number(x).toLocaleString("en-US");
const dayOf = iso => Number(iso.slice(8, 10));
const dateLabel = iso => dayOf(iso) + " Dec";

function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, val] of Object.entries(attrs || {})) e.setAttribute(k, val);
  if (parent) parent.appendChild(e);
  return e;
}
function text(parent, x, y, str, attrs) {
  const t = el("text", Object.assign({ x, y, fill: v("--text-2"), "font-size": 11 }, attrs || {}), parent);
  t.textContent = str;  // labels are data: never innerHTML
  return t;
}
function div(cls, str, parent) {
  const d = document.createElement("div");
  if (cls) d.className = cls;
  if (str != null) d.textContent = str;
  if (parent) parent.appendChild(d);
  return d;
}

// ---------- tooltip (values lead, labels follow; line keys) ----------
const tip = document.getElementById("tip");
function showTip(clientX, clientY, title, rows) {
  tip.replaceChildren();
  div("t", title, tip);
  for (const r of rows) {
    const row = div("r", null, tip);
    if (r.color) {
      const k = document.createElement("span");
      k.className = r.dot ? "key-dot" : "key-line";
      if (r.dot) k.style.background = r.color; else k.style.borderTopColor = r.color;
      row.appendChild(k);
    }
    const s = document.createElement("strong"); s.textContent = r.value; row.appendChild(s);
    const n = document.createElement("span"); n.className = "n"; n.textContent = r.label; row.appendChild(n);
  }
  tip.style.display = "block";
  const w = tip.offsetWidth, h = tip.offsetHeight;
  let x = clientX + 14, y = clientY - h - 10;
  if (x + w > window.innerWidth - 8) x = clientX - w - 14;
  if (y < 8) y = clientY + 16;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const hideTip = () => { tip.style.display = "none"; };

// ---------- shared pieces ----------
function bands(svg, xs, top, bottom, withLabels) {
  for (const [a, b, varName, name] of [[21, 26, "--band-storm", "Storm"], [27, 30, "--band-after", "Aftermath"]]) {
    const x0 = xs(a - 0.5), x1 = xs(b + 0.5);
    el("rect", { x: x0, y: top, width: x1 - x0, height: bottom - top, fill: v(varName) }, svg);
    if (withLabels) text(svg, (x0 + x1) / 2, top - 4, name, { "text-anchor": "middle", "font-size": 10.5 });
  }
}
function legend(host, items) {
  host.replaceChildren();
  for (const it of items) {
    const s = document.createElement("span");
    const k = document.createElement("span");
    k.className = it.kind === "rect" ? "key-rect" : it.kind === "dot" ? "key-dot" : "key-line";
    if (it.kind === "line") k.style.borderTopColor = it.color; else k.style.background = it.color;
    s.appendChild(k);
    s.appendChild(document.createTextNode(it.label));
    host.appendChild(s);
  }
}
function table(host, headers, rows) {
  host.replaceChildren();
  const t = document.createElement("table");
  const tr = t.createTHead().insertRow();
  for (const h of headers) { const th = document.createElement("th"); th.textContent = h; tr.appendChild(th); }
  const body = t.createTBody();
  for (const r of rows) { const row = body.insertRow(); for (const c of r) row.insertCell().textContent = c; }
  host.appendChild(t);
}

// ---------- line chart with crosshair, tooltip and keyboard ----------
function lineChart(host, o) {
  const W = host.clientWidth || 300, H = o.height;
  const m = { l: o.ml || 40, r: o.mr || 10, t: o.bandLabels ? 18 : 8, b: o.xAxis ? 22 : 6 };
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, tabindex: 0, role: "img",
                          "aria-label": o.aria }, host);
  const xs = d => m.l + (d - 1) / 30 * (W - m.l - m.r);
  const ys = y => m.t + (o.yMax - y) / (o.yMax - o.yMin) * (H - m.t - m.b);
  bands(svg, xs, m.t, H - m.b, o.bandLabels);
  for (const tk of o.yTicks) {
    el("line", { x1: m.l, x2: W - m.r, y1: ys(tk), y2: ys(tk), stroke: tk === 0 ? v("--axis") : v("--grid"), "stroke-width": 1 }, svg);
    if (o.yLabels) text(svg, m.l - 6, ys(tk) + 4, o.yFmt(tk), { "text-anchor": "end", "font-size": 10.5 });
  }
  if (o.xAxis) for (const d of [1, 11, 21, 31]) text(svg, xs(d), H - 6, o.xFmt ? o.xFmt(d) : String(d), { "text-anchor": "middle", "font-size": 10.5 });
  for (const s of o.series) {
    const pts = s.values.map((y, i) => y == null ? null : `${xs(i + 1)},${ys(y)}`).filter(Boolean).join(" ");
    el("polyline", { points: pts, fill: "none", stroke: s.color, "stroke-width": 2,
                     "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
  }
  if (o.peak) {  // label the one value the story is about
    const s = o.series[o.peak.series], vals = s.values;
    let i = 0; vals.forEach((y, j) => { if (y != null && y > vals[i]) i = j; });
    text(svg, xs(i + 1), ys(vals[i]) - 6, o.peak.fmt(vals[i]), { "text-anchor": "middle", fill: v("--text"), "font-size": 11 });
  }
  const cross = el("line", { y1: m.t, y2: H - m.b, stroke: v("--axis"), "stroke-width": 1, visibility: "hidden" }, svg);
  const dots = o.series.map(s => el("circle", { r: 4, fill: s.color, stroke: v("--surface"), "stroke-width": 2, visibility: "hidden" }, svg));
  const hit = el("rect", { x: m.l, y: 0, width: W - m.l - m.r, height: H, fill: "transparent" }, svg);
  let idx = null;
  function show(i, cx, cy) {
    idx = Math.max(0, Math.min(30, i));
    cross.setAttribute("x1", xs(idx + 1)); cross.setAttribute("x2", xs(idx + 1));
    cross.setAttribute("visibility", "visible");
    o.series.forEach((s, k) => {
      const y = s.values[idx];
      dots[k].setAttribute("visibility", y == null ? "hidden" : "visible");
      if (y != null) { dots[k].setAttribute("cx", xs(idx + 1)); dots[k].setAttribute("cy", ys(y)); }
    });
    const r = svg.getBoundingClientRect();
    const px = cx != null ? cx : r.left + xs(idx + 1) * r.width / W;
    const py = cy != null ? cy : r.top + m.t;
    showTip(px, py, o.tipTitle(idx), o.tipRows(idx));
  }
  function clear() { cross.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); hideTip(); }
  hit.addEventListener("pointermove", e => {
    const r = svg.getBoundingClientRect();
    const xIn = (e.clientX - r.left) * W / r.width;
    show(Math.round((xIn - m.l) / (W - m.l - m.r) * 30), e.clientX, e.clientY);
  });
  hit.addEventListener("pointerleave", clear);
  svg.addEventListener("focus", () => show(idx == null ? 20 : idx));
  svg.addEventListener("blur", clear);
  svg.addEventListener("keydown", e => {
    if (e.key === "ArrowRight") { show((idx ?? 20) + 1); e.preventDefault(); }
    if (e.key === "ArrowLeft") { show((idx ?? 20) - 1); e.preventDefault(); }
  });
}

// ---------- KPIs ----------
function renderKpis() {
  const k = DATA.kpis, host = document.getElementById("kpis");
  host.replaceChildren();
  const tiles = [
    { hero: true, label: "Share of storm-airport cancellations the airlines coded as weather, 21–30 Dec",
      value: pct(k.weather_share), detail: "The other half was mostly the airlines' own cause" },
    { label: "Cancelled departures at the 4 storm airports, 21–30 Dec", value: num(k.storm_airport_cancellations) },
    { label: "Southwest: median daily cancellation rate, 21–30 Dec, nationwide", value: pct(k.southwest_median_rate),
      detail: "All other airlines: " + pct(k.others_median_rate) },
    { label: "Cancelled departures at PHX (control, no storm), 21–30 Dec", value: num(k.phx_cancellations),
      detail: pct(k.phx_carrier_share) + " coded as the airline's own cause" },
  ];
  for (const t of tiles) {
    const d = div("tile" + (t.hero ? " hero" : ""), null, host);
    div("label", t.label, d); div("value", t.value, d);
    if (t.detail) div("detail", t.detail, d);
  }
}

// ---------- chart 1: small multiples ----------
function renderC1() {
  const host = document.getElementById("c1"); host.replaceChildren();
  const temps = DATA.daily.map(r => r.min_temp_c).filter(x => x != null);
  const tMin = Math.floor(Math.min(...temps) / 10) * 10, tMax = Math.ceil(Math.max(...temps) / 10) * 10;
  // Axis numbers on the first column only, or on every chart when airports are stacked in one column.
  const oneCol = getComputedStyle(host).gridTemplateColumns.trim().split(/\s+/).length === 1;
  DATA.airports.forEach((ap, col) => {
    const first = oneCol || col === 0;
    const rows = DATA.daily.filter(r => r.airport_code === ap);
    const cell = div("", null, host);
    div("ap", ap + (rows[0].airport_role === "control" ? " (control)" : ""), cell);
    div("row-label", "Departures cancelled", cell);
    const top = div("", null, cell);
    div("row-label", "Daily min. temperature (°C)", cell);
    const bottom = div("", null, cell);
    const tipTitle = i => ap + " · " + dateLabel(rows[i].local_date);
    const tipRows = i => [
      { value: pct(rows[i].cancel_rate), label: `cancelled (${num(rows[i].flights_cancelled)} of ${num(rows[i].flights_scheduled)})`, color: v("--s1") },
      { value: rows[i].min_temp_c == null ? "–" : rows[i].min_temp_c.toFixed(1) + " °C", label: "min. temperature" },
    ];
    lineChart(top, { height: 130, yMin: 0, yMax: 1.1, yTicks: [0, 0.5, 1], yLabels: first, ml: first ? 40 : 8,
      yFmt: pct0, bandLabels: false, xAxis: false,
      series: [{ color: v("--s1"), values: rows.map(r => r.cancel_rate) }],
      peak: { series: 0, fmt: pct0 },
      aria: `${ap}: daily cancellation rate, peak shown; use arrow keys for each day`, tipTitle, tipRows });
    lineChart(bottom, { height: 120, yMin: tMin, yMax: tMax, yTicks: [tMin, 0, tMax].filter((x, i, a) => a.indexOf(x) === i),
      yLabels: first, ml: first ? 40 : 8, yFmt: x => String(x), xAxis: true,
      series: [{ color: v("--s1"), values: rows.map(r => r.min_temp_c) }],
      aria: `${ap}: daily minimum temperature; use arrow keys for each day`, tipTitle, tipRows });
  });
  table(document.getElementById("c1table"),
    ["Airport", "Date", "Scheduled", "Cancelled", "Cancel rate", "Min temp °C"],
    DATA.daily.map(r => [r.airport_code, r.local_date, num(r.flights_scheduled), num(r.flights_cancelled),
                         pct(r.cancel_rate), r.min_temp_c == null ? "–" : r.min_temp_c.toFixed(1)]));
}

// ---------- chart 2: scatter ----------
function renderC2() {
  const host = document.getElementById("c2"); host.replaceChildren();
  const groups = [["normal", v("--muted"), "Normal days"], ["aftermath", v("--s2"), "Aftermath (27–30 Dec)"],
                  ["storm", v("--s1"), "Storm (21–26 Dec)"]];
  legend(document.getElementById("c2legend"), groups.map(([p, c, l]) =>
    ({ kind: "dot", color: c, label: `${l} (n = ${DATA.scatter.filter(r => r.period === p).length})` })));
  const W = host.clientWidth || 600, H = 360, m = { l: 48, r: 12, t: 10, b: 42 };
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img",
                          "aria-label": "Scatter of daily snow hours against cancellation rate" }, host);
  const xs = x => m.l + (x + 1) / 26 * (W - m.l - m.r), ys = y => m.t + (1.03 - y) / 1.06 * (H - m.t - m.b);
  for (const tk of [0, 0.25, 0.5, 0.75, 1]) {
    el("line", { x1: m.l, x2: W - m.r, y1: ys(tk), y2: ys(tk), stroke: v("--grid") }, svg);
    text(svg, m.l - 6, ys(tk) + 4, pct0(tk), { "text-anchor": "end" });
  }
  for (const tk of [0, 6, 12, 18, 24]) text(svg, xs(tk), H - m.b + 16, String(tk), { "text-anchor": "middle" });
  text(svg, (m.l + W - m.r) / 2, H - 6, "Hours with snowfall that day", { "text-anchor": "middle" });
  const st = DATA.scatterStat;
  document.getElementById("c2stat").textContent =
    `Spearman ρ = ${st.rho.toFixed(2)} over all ${st.n} airport-days (Holm-corrected p ${st.p_holm < 0.001 ? "< 0.001" : "= " + st.p_holm.toFixed(3)}).`;
  for (const [p, c, l] of groups) {
    for (const r of DATA.scatter.filter(d => d.period === p)) {
      const g = el("g", { tabindex: 0, role: "img",
        "aria-label": `${r.airport_code} ${dateLabel(r.local_date)}: ${r.snow_hours} snow hours, ${pct(r.cancel_rate)} cancelled` }, svg);
      el("circle", { cx: xs(r.snow_hours), cy: ys(r.cancel_rate), r: 4.5, fill: c, stroke: v("--surface"), "stroke-width": 2 }, g);
      const hitC = el("circle", { cx: xs(r.snow_hours), cy: ys(r.cancel_rate), r: 12, fill: "transparent" }, g);
      const show = (x, y) => showTip(x, y, `${r.airport_code} · ${dateLabel(r.local_date)}`, [
        { value: pct(r.cancel_rate), label: "cancelled", color: c, dot: true },
        { value: String(r.snow_hours), label: "hours with snowfall" }]);
      hitC.addEventListener("pointermove", e => show(e.clientX, e.clientY));
      hitC.addEventListener("pointerleave", hideTip);
      g.addEventListener("focus", () => { const b = g.getBoundingClientRect(); show(b.left + b.width / 2, b.top); });
      g.addEventListener("blur", hideTip);
    }
  }
  table(document.getElementById("c2table"), ["Airport", "Date", "Period", "Snow hours", "Cancel rate"],
    DATA.scatter.map(r => [r.airport_code, r.local_date, r.period, String(r.snow_hours), pct(r.cancel_rate)]));
}

// ---------- chart 3: stacked bars ----------
function renderC3() {
  const host = document.getElementById("c3"); host.replaceChildren();
  const parts = [["weather", v("--s1"), "Weather"], ["carrier", v("--s2"), "Carrier (airline's own cause)"],
                 ["other", v("--s3"), "Air traffic system / security"]];
  legend(document.getElementById("c3legend"), parts.map(([k, c, l]) => ({ kind: "rect", color: c, label: l })));
  const rows = DATA.causes, W = host.clientWidth || 700, labelW = 170, endW = 52, barH = 20, rowH = 30, gapAp = 12;
  let y = 6; const ys = [];
  rows.forEach((r, i) => { if (i && r.airport_code !== rows[i - 1].airport_code) y += gapAp; ys.push(y); y += rowH; });
  const H = y + 24, x0 = labelW, x1 = W - endW, xs = s => x0 + s * (x1 - x0);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img",
                          "aria-label": "Cancelled departures by reported cause per airport and period" }, host);
  for (const tk of [0, 0.25, 0.5, 0.75, 1]) {
    el("line", { x1: xs(tk), x2: xs(tk), y1: 0, y2: H - 22, stroke: v("--grid") }, svg);
    text(svg, xs(tk), H - 6, pct0(tk), { "text-anchor": "middle" });
  }
  rows.forEach((r, i) => {
    const cy = ys[i] + rowH / 2;
    text(svg, labelW - 10, cy + 4, `${r.airport_code}${r.airport_role === "control" ? " (control)" : ""} · ${r.period}`,
         { "text-anchor": "end", fill: v("--text"), "font-size": 12 });
    let left = 0;
    for (const [k, c, l] of parts) {
      const share = r[k] / r.total;
      if (share > 0) {
        const xa = xs(left) + (left > 0 ? 1 : 0), xb = xs(left + share) - (left + share < 0.9999 ? 1 : 0);  // 2px surface gap
        const g = el("g", { tabindex: 0, role: "img", "aria-label": `${r.airport_code} ${r.period}, ${l}: ${r[k]} (${pct(share)})` }, svg);
        el("rect", { x: xa, y: cy - barH / 2, width: Math.max(0.5, xb - xa), height: barH, fill: c, rx: 3 }, g);
        if (xb - xa >= 42) text(g, xa + 6, cy + 4, pct0(share), { fill: "#ffffff", "font-weight": 600 });
        const show = (x, yy) => showTip(x, yy, `${r.airport_code} · ${r.period}`, [
          { value: num(r[k]) + " (" + pct(share) + ")", label: l, color: c, dot: true },
          { value: num(r.total), label: "cancelled in total" }]);
        g.addEventListener("pointermove", e => show(e.clientX, e.clientY));
        g.addEventListener("pointerleave", hideTip);
        g.addEventListener("focus", () => { const b = g.getBoundingClientRect(); show(b.left + b.width / 2, b.top); });
        g.addEventListener("blur", hideTip);
      }
      left += share;
    }
    text(svg, x1 + 8, cy + 4, num(r.total), { fill: v("--text") });
  });
  table(document.getElementById("c3table"), ["Airport", "Period", "Cancelled", "Weather", "Carrier", "Other"],
    rows.map(r => [r.airport_code, r.period, num(r.total), num(r.weather), num(r.carrier), num(r.other)]));
}

// ---------- chart 4: Southwest vs others ----------
function renderC4() {
  const host = document.getElementById("c4"); host.replaceChildren();
  const s = DATA.southwest;
  legend(document.getElementById("c4legend"), [{ kind: "line", color: v("--s1"), label: "Southwest" },
                                               { kind: "line", color: v("--muted"), label: "All other airlines" }]);
  lineChart(host, { height: 300, yMin: 0, yMax: 0.85, yTicks: [0, 0.2, 0.4, 0.6, 0.8], yLabels: true, yFmt: pct0,
    bandLabels: true, xAxis: true, xFmt: d => d + " Dec",
    series: [{ color: v("--muted"), values: s.map(r => r.cancel_rate_others) },
             { color: v("--s1"), values: s.map(r => r.cancel_rate_southwest) }],
    peak: { series: 1, fmt: pct0 },
    aria: "Daily cancellation rate of Southwest and all other airlines; use arrow keys for each day",
    tipTitle: i => dateLabel(s[i].flight_date),
    tipRows: i => [{ value: pct(s[i].cancel_rate_southwest), label: "Southwest", color: v("--s1") },
                   { value: pct(s[i].cancel_rate_others), label: "All other airlines", color: v("--muted") }] });
  table(document.getElementById("c4table"), ["Date", "Period", "Southwest", "All other airlines"],
    s.map(r => [r.flight_date, r.period, pct(r.cancel_rate_southwest), pct(r.cancel_rate_others)]));
}

function renderAll() { hideTip(); renderKpis(); renderC1(); renderC2(); renderC3(); renderC4(); }

// ---------- theme toggle (viewer's choice wins over the OS setting) ----------
const btn = document.getElementById("theme");
const isDark = () => getComputedStyle(document.body).colorScheme === "dark";
function syncButton() { btn.textContent = isDark() ? "Switch to light mode" : "Switch to dark mode"; }
btn.addEventListener("click", () => {
  document.documentElement.dataset.theme = isDark() ? "light" : "dark";
  syncButton(); renderAll();
});
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { syncButton(); renderAll(); });
let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(renderAll, 150); });
const forced = location.hash.slice(1);
if (forced === "light" || forced === "dark") document.documentElement.dataset.theme = forced;
syncButton(); renderAll();
</script>
</body>
</html>
"""


def main() -> None:
    data_json = json.dumps(build_data(), ensure_ascii=False).replace("</", "<\\/")  # safe inside <script>
    html = (TEMPLATE.replace("__LIGHT__", css_vars(LIGHT))
                    .replace("__DARK__", css_vars(DARK))
                    .replace("__CAUSE_NOTE__", CAUSE_NOTE)
                    .replace("__DATA__", data_json))
    OUT.write_text(html, encoding="utf-8")
    print(f"saved viz/dashboard.html ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
