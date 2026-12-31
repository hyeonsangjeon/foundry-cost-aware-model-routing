"""Self-contained offline dashboard for the routing service.

The page is a single inline HTML/CSS/JS string with no external assets, fonts,
or network calls other than same-origin fetches to this service's own JSON
endpoints (``/healthz``, ``/policy``, ``/replay``). It renders the policy table,
runs a replay over the bundled synthetic workload, animates the per-task routing
decisions, and aggregates the results into cost-by-class, model-usage, and
mode/reason statistics. The replay uses placeholder models. A static export
can also supply the masked, read-only experiment 12 snapshot in its own tab.
"""

from __future__ import annotations

DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>@@k000@@</title>
<style>
  :root {
    --bg: #faf9f6; --panel: #fff; --elev: #f6f8fb; --line: #dce1e9; --line2: #e9edf2;
    --ink: #10213d; --muted: #506078; --faint: #596984;
    --brand: #2853d8; --brand-soft: #eef3ff; --blue: var(--brand);
    --green: #08775d; --success: #effaf6; --amber: #925600; --red: #b23638;
    --purple: #6747ae; --cyan: #0e7490;
    --m0: var(--cyan); --m1: var(--blue); --m2: var(--purple); --m3: var(--amber); --m4: var(--red);
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
    --radius: 13px;
    --pad: clamp(16px, 3vw, 28px);
  }
  * { box-sizing: border-box; min-width: 0; }
  [hidden] { display: none !important; }
  :focus-visible { outline: 3px solid var(--brand); outline-offset: 3px; }
  :target { scroll-margin-top: 1rem; }
  html { -webkit-text-size-adjust: 100%; }
  html:lang(ko) { word-break: keep-all; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font-family: var(--sans); font-size: 15px; line-height: 1.55;
    overflow-wrap: anywhere; -webkit-font-smoothing: antialiased;
  }
  .mono, .num, code { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  h1, h2, h3, p { margin: 0; }
  h2 { font-size: clamp(25px, 3.3vw, 36px); line-height: 1.17; letter-spacing: -.035em; text-wrap: balance; }
  h2.sec, h3 { font-size: 18px; line-height: 1.4; letter-spacing: -.015em; }
  a { color: var(--brand); text-underline-offset: 4px; }
  a:hover { color: var(--ink); }
  button, select { color: inherit; font: inherit; cursor: pointer; }
  select { padding: 8px; max-width: 100%; border: 1px solid #9aa7ba; border-radius: 7px; background: var(--panel); }
  .scroll { overflow-x: auto; }
  .scroll:focus-visible, .tracewrap:focus-visible { outline-offset: -3px; }

  /* ---- header ---- */
  header.top { background: var(--panel); border-bottom: 1px solid var(--line); }
  .top-inner, main { max-width: 1160px; margin: 0 auto; padding-inline: var(--pad); }
  .top-inner, .journey, .decision-heading, .foot.end {
    display: flex; align-items: center; justify-content: space-between; gap: 10px 22px; flex-wrap: wrap;
  }
  .top-inner { padding-block: 13px; }
  .brand { display: flex; align-items: center; gap: 10px; font-size: 19px; letter-spacing: -.035em; }
  .logo { width: 32px; height: 32px; border-radius: 9px; background: var(--brand); color: #fff; padding: 2px; }
  .page-links, .journey-cta, .jump { display: flex; gap: 6px 20px; flex-wrap: wrap; align-items: center; font-size: 14px; }
  .page-links a, .jump a, .cta { font-weight: 600; padding-block: 7px; text-decoration: none; }
  .page-links a:hover, .jump a:hover, .cta:hover { text-decoration: underline; }
  #localeSwitch { color: var(--ink); border: 1px solid var(--line); padding: 6px 12px; border-radius: 7px; }
  .badge {
    font-size: 13px; padding: 3px 9px; border-radius: 7px; font-weight: 500;
    border: 1px solid var(--line); color: var(--muted); background: var(--panel);
  }
  .badge.ok { color: var(--green); border-color: #b7dfc6; background: var(--success); }
  .badge.measured { color: var(--amber); border-color: #ecd9ac; background: #fbf5e7; }
  main { padding-bottom: 40px; }
  [role=tabpanel] { padding-top: var(--pad); }
  #tabpanelOffline, #measuredPanel { display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; }
  .panel, .disc {
    background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
  }
  .panel { padding: var(--pad); }
  .eyebrow {
    font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .07em;
    color: var(--brand); margin: 0 0 6px;
  }
  .sec-sub { font-size: 14px; color: var(--muted); margin: 5px 0 14px; }

  /* ---- hero ---- */
  .hero { display: grid; grid-template-columns: 1fr auto; gap: 8px 24px; align-items: center; }
  .lead { color: var(--muted); font-size: 16px; margin-top: 8px; max-width: 72ch; }
  .jump { grid-column: 1/-1; margin-top: 4px; }
  .controls { display: grid; grid-template-columns: auto 1fr; gap: 2px 12px; align-items: center; }
  .btn {
    grid-row: span 2; background: var(--brand); color: #fff; border: 0;
    border-radius: 9px; padding: 12px 19px; font-weight: 650;
  }
  .btn:hover { background: #163cae; }
  .btn:disabled { opacity: .65; cursor: progress; }
  label.toggle { display: flex; gap: 7px; align-items: center; cursor: pointer; font-size: 14px; }
  label.toggle input { accent-color: var(--brand); margin: 0; width: 17px; height: 17px; flex: none; }
  #progress { color: var(--muted); font-size: 13px; }
  .caveat { font-size: 13px; color: var(--muted); margin: 10px 0 0; }
  #savedAbs { margin-top: 14px; }
  #mixCaveat { margin-top: 4px; }
  .decision { margin-top: 20px; padding-top: 18px; border-top: 1px solid var(--line); }
  .decision-heading label { color: var(--muted); font-size: 14px; }
  #tracePick { color: var(--ink); font-family: var(--mono); margin-left: 6px; }
  .path { display: flex; gap: 28px; padding: 0; margin: 0; list-style: none; }
  .path li {
    position: relative; flex: 1; display: grid; align-content: center; gap: 4px;
    padding: 13px 16px; border-radius: 9px; background: var(--elev); border: 1px solid var(--line);
  }
  .path:not(.parallel) li + li::before {
    content: "→"; color: var(--muted); font-size: 18px; position: absolute;
    top: calc(50% - 14px); left: -24px;
  }
  .path .selected { background: var(--success); border-color: #adddce; }
  .path .status { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 12px; justify-content: space-between; font-size: 13px; }
  .path .status b { color: var(--green); }
  .path .failed .status b { color: var(--red); }
  .path .model { font: 600 17px/1.4 var(--mono); }
  .path small { color: var(--muted); font-size: 13px; }
  @media (max-width: 880px) {
    .hero { grid-template-columns: 1fr; gap: 14px; }
    .controls { justify-self: start; }
    .jump { margin-top: 0; }
  }
  @media (max-width: 720px) {
    .path { flex-direction: column; gap: 22px; }
    .path.parallel { gap: 8px; }
    .path:not(.parallel) li + li::before { content: "↓"; left: 16px; top: -27px; }
    .path li { padding: 10px 12px; }
    .path .model { font-size: 15px; }
    .path .status { font-size: 12px; }
    #tracePick { margin-left: 0; }
    .top-inner { gap: 4px 12px; }
    .brand { font-size: 17px; gap: 6px; }
    .logo { width: 27px; height: 27px; }
    .page-links, .journey-cta, .jump { font-size: 13px; gap: 0 14px; }
    .btn { padding: 11px 14px; }
    .lead { font-size: 15px; }
  }

  /* ---- spotlight ---- */
  .spotlight .spot-meta { font-family: var(--mono); font-size: 12px; color: var(--muted); font-weight: 500; letter-spacing: 0; }
  .spot-grid { display: grid; grid-template-columns: 1fr auto 1fr; gap: 14px; align-items: stretch; margin: 6px 0 2px; }
  .spot-arm { border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; background: var(--elev); }
  .spotlight { margin-top: 22px; }
  .spot-arm.routed { border-color: #b7dfc6; background: var(--success); }
  .spot-lbl { font-size: 11px; text-transform: uppercase; letter-spacing: .06em; font-weight: 700; color: var(--muted); margin-bottom: 8px; }
  .spot-arm.routed .spot-lbl { color: var(--green); }
  .spot-model { font-family: var(--mono); font-size: 15px; font-weight: 700; color: var(--ink); }
  .spot-cost { font-family: var(--mono); font-size: 22px; font-weight: 700; margin-top: 4px; letter-spacing: -.01em; }
  .spot-arm.routed .spot-cost { color: var(--green); }
  .spot-vs { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; padding: 0 4px; }
  .spot-vs span { font-family: var(--mono); font-size: 26px; font-weight: 800; color: var(--ink); line-height: 1; }
  .spot-vs small { font-size: 11px; color: var(--muted); }
  @media (max-width: 640px) { .spot-grid { grid-template-columns: 1fr; } .spot-vs { flex-direction: row; gap: 8px; } }

  /* ---- one problem, four strategies ---- */
  .arena .arena-meta { font-size: 14px; color: var(--muted); margin: 8px 0; }
  .arena-tasks { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 16px; }
  .achip {
    background: var(--panel); border: 1px solid var(--line); border-radius: 8px;
    min-height: 40px; padding: 7px 13px; font-size: 14px; font-weight: 600;
  }
  .achip:hover { border-color: var(--brand); }
  .achip.on { border-color: var(--brand); color: var(--brand); background: var(--brand-soft); }
  .arena-problem { margin: 0 0 12px; }
  .apr-title { font-weight: 650; font-size: 17px; }
  .apr-prompt, .apr-accept { font-size: 14px; margin-top: 5px; color: var(--muted); }
  .apr-accept b { color: var(--ink); }
  .arena-grid { margin-top: 20px; }
  .acard {
    display: grid; grid-template-columns: 1.2fr 1.6fr .55fr 1fr 1fr; gap: 8px 14px;
    align-items: center; border-top: 1px solid var(--line2); padding: 11px 12px; font-size: 14px;
  }
  .acard.router { background: var(--brand-soft); border-radius: 8px; }
  .atag, .apass { font-weight: 650; }
  .apass.ok, .wtag { color: var(--green); }
  .apass.no { color: var(--red); }
  .amodel { font: 13px/1.55 var(--mono); color: var(--muted); }
  .arow { display: flex; align-items: baseline; gap: 3px 7px; flex-wrap: wrap; }
  .ak { font-size: 13px; color: var(--muted); }
  .av { font: 600 14px var(--mono); }
  .wtag { font-size: 12px; font-weight: 600; }
  .arena-verdict { margin-top: 16px; font-size: 14px; }
  @media (max-width: 800px) {
    .acard { grid-template-columns: 1fr 1fr; padding-inline: 8px; gap: 4px 12px; }
    .atag { grid-column: 1/-1; }
    .apass { text-align: right; }
    .achip { padding: 6px 9px; font-size: 13px; }
    .arena-tasks { gap: 6px; }
  }

  /* ---- fresh-clone journey: success screen + Star CTA (BOLT-03E) ---- */
  .journey { font-size: 14px; padding: 0 4px; }
  #journeyVerdict { color: var(--green); }
  .journey-meta { color: var(--muted); margin-left: 6px; font-size: 13px; }
  .cta.star { color: var(--ink); }

  /* ---- strategy comparison ---- */
  .strategy-grid { display: grid; grid-template-columns: 1fr 1.15fr; gap: 24px; }
  @media (max-width: 960px) { .strategy-grid { grid-template-columns: 1fr; } }
  .strats { display: flex; flex-direction: column; gap: 14px; }
  .strat {
    border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; background: var(--elev);
  }
  .strat.win { border-color: #b7dfc6; background: var(--success); }
  .strat .lbl { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 6px 12px; margin-bottom: 9px; }
  .strat .name { font-size: 13.5px; color: var(--ink); }
  .strat .desc { color: var(--muted); font-size: 12.5px; }
  .stag { display: inline-block; font-weight: 700; padding: 2px 8px; border-radius: 6px; font-size: 11px; margin-right: 9px; font-family: var(--mono); }
  .stag.prem { background: rgba(194,59,59,.12); color: var(--red); }
  .stag.mini { background: rgba(183,121,31,.14); color: var(--amber); }
  .stag.mix  { background: rgba(26,127,75,.14); color: var(--green); }
  .strat .cost { font-family: var(--mono); font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .bar { height: 12px; background: #e6ebf0; border-radius: 999px; overflow: hidden; }
  .bar > span { display: block; height: 100%; width: 0; border-radius: 999px; transition: width .5s cubic-bezier(.4,0,.2,1); }
  .bar.prem > span { background: var(--red); }
  .bar.mini > span { background: var(--amber); }
  .bar.mix  > span { background: var(--green); }
  .covline { display: flex; align-items: center; flex-wrap: wrap; gap: 6px 10px; margin-top: 9px; }
  .covline small { color: var(--muted); font-size: 12px; }
  .covpill {
    font-size: 11px; padding: 2px 9px; border-radius: 999px; font-weight: 600;
    border: 1px solid var(--line); color: var(--muted); white-space: nowrap; font-family: var(--mono);
  }
  .covpill.ok { color: var(--green); border-color: #b7dfc6; background: #eefaf1; }
  .covpill.warn { color: var(--amber); border-color: #ecd9ac; background: #fbf5e7; font-weight: 700; }
  .takeaway {
    margin-top: 16px; padding: 13px 16px; font-size: 13.5px; line-height: 1.6;
    border-left: 3px solid var(--brand); background: var(--brand-soft); border-radius: 8px; color: var(--ink);
  }

  /* ---- cost x task-pass-rate frontier ---- */
  .frontier svg, .sweep svg { width: 100%; min-width: 460px; max-width: 640px; height: auto; display: block; margin: auto; }
  .fttl { font-size: 12.5px; color: var(--ink); font-weight: 600; margin: 2px 0 6px; }
  .faxis { stroke: var(--line2); stroke-width: 1.2; }
  .fgrid { stroke: var(--line); stroke-width: 1; stroke-dasharray: 3 3; }
  .fax-lbl { fill: var(--muted); font-size: 10px; font-family: var(--mono); }
  .fzone { fill: #d9f2e8; }
  .fzone-lbl { fill: var(--green); font-size: 10px; font-weight: 600; }
  .fconn { stroke: var(--muted); stroke-width: 1.4; stroke-dasharray: 4 3; }
  .fpt { stroke: #fff; stroke-width: 2; }
  .fpt-mini { fill: var(--amber); } .fpt-prem { fill: var(--red); } .fpt-mix { fill: var(--green); }
  .fpt-ens { fill: var(--purple); } .fpt-mr { fill: var(--blue); }
  .flbl { font-size: 11px; font-weight: 700; }
  .flbl-mini { fill: var(--amber); } .flbl-prem { fill: var(--red); } .flbl-mix { fill: var(--green); }
  .flbl-ens { fill: var(--purple); } .flbl-mr { fill: var(--blue); }
  .fsub { fill: var(--muted); font-size: 10px; font-family: var(--mono); }
  .fnote { margin-top: 10px; font-size: 12px; line-height: 1.55; color: var(--muted); }
  .fnote b { color: var(--ink); }
  .fnote-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%;
    background: var(--blue); margin-right: 5px; vertical-align: middle; }
  .fnote a { color: var(--blue); font-weight: 700; text-decoration: none; }
  .fnote a:hover { text-decoration: underline; }

  /* ---- Fan-out dial sweep (experiment 05 vs 06) ---- */
  .sweep { margin-top: 6px; }
  .sweep-bar { fill: var(--purple); }
  .sweep-bar.zero { fill: #cfc6e6; }
  .sweep-flat { stroke-width: 1.6; stroke-dasharray: 5 3; fill: none; }
  .sweep-flat.cov { stroke: var(--green); }
  .sweep-flat.sav { stroke: var(--brand); }
  .sweep-vlbl { fill: var(--purple); font-size: 10px; font-weight: 700; font-family: var(--mono); }
  .sweep-xlbl { fill: var(--ink); font-size: 10px; font-weight: 700; }
  .sweep-xsub { fill: var(--muted); font-size: 9px; font-family: var(--mono); }
  .sweep-key { display: flex; gap: 16px; flex-wrap: wrap; margin: 4px 0 12px; font-size: 12px; color: var(--muted); }
  .sweep-key b { font-weight: 700; }
  .sweep-key .k-tax { color: var(--purple); } .sweep-key .k-cov { color: var(--green); } .sweep-key .k-sav { color: var(--brand); }
  table.sweep-tbl { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 12.5px; }
  table.sweep-tbl th, table.sweep-tbl td { text-align: right; padding: 6px 8px; border-bottom: 1px solid var(--line); font-variant-numeric: tabular-nums; }
  table.sweep-tbl th { color: var(--muted); font-weight: 600; }
  table.sweep-tbl td:first-child, table.sweep-tbl th:first-child { text-align: left; }
  table.sweep-tbl td.tax { color: var(--purple); font-weight: 700; font-family: var(--mono); }
  table.sweep-tbl tr.off td { background: rgba(26,127,75,.06); }

  /* ---- Coverage cliff (policy A/B) ---- */
  .cliff-hd { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin: 0 0 14px; flex-wrap: wrap; }
  .cliff-drop { font-weight: 650; color: var(--red); }
  #sweepDrop { color: var(--green); }
  .stag.seed { background: rgba(26,127,75,.14); color: var(--green); }
  .stag.cut  { background: rgba(194,59,59,.12); color: var(--red); }
  .bar.cut > span { background: var(--red); }
  .bar.seed > span { background: var(--green); }

  /* ---- KPI strip ---- */
  .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; }
  .kpi { display: flex; flex-direction: column; justify-content: space-between; gap: 4px; }
  .kpi .v { font-size: clamp(22px, 3vw, 32px); font-weight: 650; line-height: 1.2; font-variant-numeric: tabular-nums; letter-spacing: -.025em; }
  #kCov:not(.warn) { color: var(--green); }
  .kpi .v.warn { color: var(--red); }
  .kpi .k { font-size: 14px; color: var(--muted); }
  .stats { margin-bottom: 20px; }
  .stats .v { font-size: 21px; }
  @media (max-width: 660px) {
    .kpis { grid-template-columns: repeat(2, 1fr); }
    .kpi .k { font-size: 13px; }
  }
  .covnote {
    display: none; margin-top: 14px; padding: 10px 14px; font-size: 12.5px;
    color: #8a5a12; border: 1px solid #ecd9ac; border-radius: 9px; background: #fbf5e7;
  }
  .covnote.show { display: block; }

  /* ---- progressive disclosure ---- */
  summary { cursor: pointer; }
  summary:hover { color: var(--brand); }
  .disc > summary {
    list-style: none; padding: 18px var(--pad); font-weight: 650; font-size: 17px;
    display: flex; align-items: center; gap: 14px; line-height: 1.35; letter-spacing: -.015em;
  }
  .disc > summary::-webkit-details-marker { display: none; }
  .disc > summary::after {
    content: ""; width: 8px; height: 8px; flex: none; margin-left: auto; border: solid var(--brand);
    border-width: 0 2px 2px 0; transform: rotate(45deg) translate(-2px, -2px);
  }
  .disc[open] > summary::after { transform: rotate(225deg); }
  .disc > summary .sumsub { color: var(--muted); font-weight: 400; font-size: 14px; letter-spacing: 0; }
  .disc-body { padding: 4px var(--pad) var(--pad); }
  .disc .disc { margin-top: 16px; border-width: 1px 0 0; border-radius: 0; }
  .disc .disc > summary { font-size: 15px; padding: 14px 4px 0; }
  .disc .disc > .disc-body { padding: 14px 0 0; }
  @media (max-width: 700px) {
    .disc > summary { display: grid; grid-template-columns: 1fr auto; gap: 3px 12px; font-size: 16px; padding-block: 15px; }
    .disc > summary::after { grid-area: 1 / 2; }
    .disc > summary .sumsub { font-size: 13px; grid-column: 1; }
  }

  .cards { display: grid; grid-template-columns: 1fr; gap: 16px; }
  @media (min-width: 720px) { .cards { grid-template-columns: 1fr 1fr; } }
  .card { background: var(--elev); border: 1px solid var(--line); border-radius: 11px; padding: 16px; }
  .card h3, .grid2 h3 { margin: 0 0 12px; font-size: 15px; }
  .aggrow { margin: 10px 0; }
  .aggrow-h { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 4px 10px; font-size: 13px; margin-bottom: 4px; }
  .aggrow-f { font-size: 11.5px; color: var(--muted); margin-top: 3px; font-family: var(--mono); }
  .track { height: 13px; background: #e6ebf0; border: 1px solid var(--line); border-radius: 999px; overflow: hidden; }
  .track.full { width: 100%; }
  .track > span { display: block; height: 100%; width: 0; border-radius: 999px; transition: width .5s cubic-bezier(.4,0,.2,1); }
  .fill-routed { background: var(--green); }
  .m0 { background: var(--m0); } .m1 { background: var(--m1); }
  .m2 { background: var(--m2); } .m3 { background: var(--m3); } .m4 { background: var(--m4); }
  .mdot::before { content: "●"; margin-right: 7px; font-size: 10px; vertical-align: 1px; }
  .mdot.m0::before { color: var(--m0); } .mdot.m1::before { color: var(--m1); }
  .mdot.m2::before { color: var(--m2); } .mdot.m3::before { color: var(--m3); } .mdot.m4::before { color: var(--m4); }
  .mdot { color: var(--ink); background: none !important; font-family: var(--mono); font-size: 12.5px; }
  .usage-split { margin-top: 14px; font-size: 12.5px; color: var(--muted); line-height: 1.6; padding-top: 12px; border-top: 1px solid var(--line2); }
  .usage-split b { color: var(--ink); }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 7px 11px; font-size: 12.5px; font-family: var(--mono); }
  .chip b { color: var(--ink); } .chip small { color: var(--muted); }

  table { width: 100%; border-collapse: collapse; font-family: var(--mono); }
  th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--line2); white-space: nowrap; font-size: 12.5px; }
  th { color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; font-family: var(--sans); position: sticky; top: 0; background: var(--panel); }
  .tracewrap { max-height: 460px; overflow: auto; border: 1px solid var(--line); border-radius: 11px; }
  .tracewrap button { background: none; border: 0; padding: 4px; color: var(--brand); text-decoration: underline; }
  .pill { font-size: 11px; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--line); font-family: var(--sans); }
  .reason-clean-first { color: var(--green); border-color: #b7dfc6; background: #eefaf1; }
  .reason-escalated { color: var(--amber); border-color: #ecd9ac; background: #fbf5e7; }
  .reason-compared, .reason-tie-broken { color: var(--purple); border-color: #d3c8ee; background: #f2eefb; }
  .mode-compare { color: var(--purple); font-weight: 600; }
  .mode-ordered { color: var(--muted); }
  tbody tr { animation: fade .25s ease; }
  tbody tr:hover td { background: var(--elev); }
  @keyframes fade { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; } }

  .legend { display: grid; grid-template-columns: 1fr; gap: 8px; }
  .legend .li { font-size: 12.5px; }
  .legend .term { color: var(--brand); font-weight: 700; font-family: var(--mono); }
  .legend .li small { color: var(--muted); }

  .cls { color: var(--brand); font-weight: 700; margin: 14px 0 5px; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; font-family: var(--mono); }
  .cls:first-child { margin-top: 0; }
  .polrow { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 3px 10px; padding: 4px 0; border-bottom: 1px dashed var(--line); font-family: var(--mono); font-size: 12.5px; }
  .polrow:last-child { border-bottom: 0; }
  .tiertag { display: inline-block; font-size: 12px; padding: 1px 7px; border-radius: 6px; border: 1px solid var(--line); margin-left: 7px; font-family: var(--sans); }
  .t0 { color: var(--m0); border-color: #a9d7e0; } .t1 { color: var(--m1); border-color: #b7d2f4; }
  .t2 { color: var(--m2); border-color: #d3c8ee; } .t3 { color: var(--m3); border-color: #ecd9ac; }
  .t4 { color: var(--m4); border-color: #ecc0c0; }
  .catrow { padding: 10px 0; border-bottom: 1px dashed var(--line); }
  .catrow:last-child { border-bottom: 0; }
  .catrow .h { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
  .catrow .name { font-weight: 600; font-family: var(--mono); font-size: 13px; }
  .catrow .role { color: var(--ink); font-size: 14px; margin-top: 4px; }
  .catrow .rw { font-size: 13px; color: var(--muted); margin-top: 2px; }

  .foot { color: var(--muted); font-size: 13px; margin-top: 12px; line-height: 1.6; }
  .grid2 { display: grid; grid-template-columns: 1fr; gap: 18px; }
  @media (min-width: 760px) { .grid2 { grid-template-columns: 1fr 1fr; } }

  /* ---- experiments (click for metrics) ---- */
  .exp-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .exp-detail { border-top: 1px solid var(--line2); padding-top: 14px; }
  .exp-tab {
    font-family: var(--mono); font-size: 12.5px; padding: 7px 13px; border-radius: 999px;
    border: 1px solid var(--line); background: var(--elev); color: var(--ink); cursor: pointer;
    transition: all .12s;
  }
  .exp-tab:hover { border-color: var(--brand); color: var(--brand); }
  .exp-tab.active { background: var(--brand); color: #fff; border-color: var(--brand); }
  .exp-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
  .exp-head .badge { flex-shrink: 0; }
  @media (max-width: 720px) { .exp-head { flex-wrap: wrap; } }
  .exp-head h3 { margin: 0 0 3px; font-size: 15px; }
  .exp-kpis {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin: 14px 0;
  }
  @media (min-width: 640px) { .exp-kpis { grid-template-columns: repeat(5, 1fr); } }
  .exp-kpi {
    background: var(--elev); border: 1px solid var(--line2); border-radius: 10px; padding: 11px 12px;
  }
  .exp-kpi .v { font-family: var(--mono); font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .exp-kpi .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; margin-top: 2px; }
  .taxbox {
    background: var(--brand-soft); border: 1px solid #cfe6da; border-radius: 10px;
    padding: 12px 14px; margin: 4px 0 12px; font-size: 12.5px; color: var(--ink);
  }
  .taxbox b { color: var(--brand); font-family: var(--mono); }
  .exp-checks { display: flex; flex-wrap: wrap; gap: 8px; }
  .chk {
    font-family: var(--mono); font-size: 11.5px; padding: 4px 9px; border-radius: 7px;
    border: 1px solid var(--line);
  }
  .chk.ok { color: var(--green); border-color: #b7dfc6; background: #eefaf1; }
  .chk.no { color: var(--red); border-color: #edc4c4; background: #fbeaea; }

  /* ---- historical dashboard ---- */
  table.htable { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  table.htable th, table.htable td {
    text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line2); white-space: nowrap;
  }
  table.htable th { color: var(--muted); font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: .05em; }
  table.htable td.num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  table.htable tr:hover td { background: var(--elev); }
  .hstate.pass { color: var(--green); font-weight: 600; }
  .hstate.fail { color: var(--red); font-weight: 600; }

  /* ---- Fleet & live routing ---- */
  .fleet-grid { display: grid; grid-template-columns: 1fr; gap: 18px; }
  @media (min-width: 820px) { .fleet-grid { grid-template-columns: 1.05fr 1fr; } }
  .fleet-cat .catrow { padding: 8px 0; }
  .fleet-roles { display: grid; gap: 12px; }
  .fleet-role { display: grid; gap: 5px; }
  .fleet-role > label { font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); font-weight: 700; }
  .fleet-role select { font-family: var(--mono); font-size: 12.5px; padding: 7px 9px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); color: var(--ink); }
  .fleet-ens { display: flex; flex-wrap: wrap; gap: 7px; }
  .fleet-ens label { font-family: var(--mono); font-size: 11.5px; padding: 4px 9px; border-radius: 7px; border: 1px solid var(--line); background: var(--elev); cursor: pointer; display: flex; gap: 6px; align-items: center; }
  .fleet-ens input { accent-color: var(--green); }
  .fleet-run { margin-top: 14px; font-family: var(--sans); font-size: 13px; font-weight: 600; padding: 9px 16px; border-radius: 9px; border: 1px solid var(--brand); background: var(--brand); color: #fff; cursor: pointer; }
  .fleet-run:hover { filter: brightness(1.05); }
  .fleet-run:disabled { opacity: .6; cursor: default; }
  .fleet-arms { display: grid; grid-template-columns: repeat(auto-fit, minmax(118px,1fr)); gap: 10px; margin: 14px 0 12px; }
  .fleet-arm { background: var(--elev); border: 1px solid var(--line); border-radius: 10px; padding: 11px 13px; }
  .fleet-arm .k { font-size: 11px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  .fleet-arm .v { font-family: var(--mono); font-weight: 700; font-size: 15px; margin: 3px 0; }
  .fleet-arm.router { border-color: #b7dfc6; background: #eefaf1; }
  .fleet-cmd { font-family: var(--mono); font-size: 12px; background: #0f1720; color: #d7e2ee; border-radius: 9px; padding: 12px 14px; white-space: pre-wrap; word-break: break-word; line-height: 1.7; margin: 8px 0; }
  /* ---- live cockpit (Phase C) ---- */
  .panel.cockpit { border-color: #e6b7b7; background: #fdf5f5; }
  .panel.cockpit .eyebrow { color: #b4453a; }
  .ck-grid { display: grid; grid-template-columns: 1fr; gap: 16px; margin: 6px 0 4px; }
  @media (min-width: 820px) { .ck-grid { grid-template-columns: 1fr 1fr; } }
  .ck-box { background: var(--elev); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; font-size: 13px; }
  .ck-box .kv { display: flex; justify-content: space-between; gap: 12px; padding: 3px 0; border-bottom: 1px dashed var(--line); }
  .ck-box .kv:last-child { border-bottom: 0; }
  .ck-box .kv .k { color: var(--muted); }
  .ck-box .kv .v { font-family: var(--mono); font-weight: 600; word-break: break-word; text-align: right; }
  .ck-box .miss { color: #b4453a; font-family: var(--mono); font-size: 12px; margin-top: 6px; }
  .ck-task { border-bottom: 1px dashed var(--line); padding: 7px 0; }
  .ck-task:last-child { border-bottom: 0; }
  .ck-task .id { font-family: var(--mono); font-weight: 700; font-size: 12px; }
  .ck-task .cl { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; margin-left: 6px; }
  .ck-task .pr { font-size: 12px; color: var(--fg); margin: 3px 0; }
  .ck-task .va { font-family: var(--mono); font-size: 11px; color: var(--brand); }
  .ck-run { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin: 8px 0 4px; }
  .ck-run input[type=number] { font-family: var(--mono); font-size: 13px; padding: 7px 10px; border: 1px solid var(--line); border-radius: 8px; width: 130px; }
  .ck-approve { font-size: 13px; display: flex; align-items: center; gap: 6px; }
  .ck-gauge { height: 14px; background: var(--elev); border: 1px solid var(--line); border-radius: 8px; overflow: hidden; margin: 8px 0 4px; }
  .ck-gauge span { display: block; height: 100%; width: 0; background: var(--brand); transition: width .3s; }
  .ck-gauge span.over { background: #b4453a; }

  /* ---- demo-mode tabs: offline replay vs sealed measured 03D run ---- */
  .tabbar { display: flex; gap: 22px; border-bottom: 1px solid var(--line); }
  .tabbtn {
    border: none; border-bottom: 3px solid transparent; background: none;
    color: var(--muted); padding: 17px 4px 13px; font-weight: 600; line-height: 1.3;
  }
  .tabbtn:hover { color: var(--ink); }
  .tabbtn.active { border-color: var(--brand); color: var(--brand); }
  #measuredStatus { margin-top: 18px; color: var(--muted); }
  @media (max-width: 520px) {
    .tabbar { gap: 8px; }
    .tabbtn { font-size: 14px; flex: 1; padding-block: 12px; }
  }
  /* ---- measured 03D panel ---- */
  .arm-key { margin-top: 8px; font-size: 14px; color: var(--brand); }
  .arm-key summary { width: fit-content; }
  .arm-key .mnote { color: var(--ink); }
  .mlabels { display: flex; flex-wrap: wrap; gap: 6px 24px; margin-top: 16px; font-size: 14px; font-weight: 600; }
  .mhead { margin: 6px 0 16px; }
  .mdominated { border-left: 3px solid var(--amber); background: #fdf8ee; border-radius: 6px; padding: 10px 14px; font-size: 14px; }
  .mdominated strong { display: block; margin-bottom: 2px; }
  .armcols, .marm {
    display: grid; grid-template-columns: 1.65fr 2fr .8fr 1fr .9fr 1fr;
    align-items: center; gap: 12px; margin: 0; padding: 14px 10px;
  }
  .armcols, .marm dt { font-size: 13px; color: var(--muted); font-weight: 600; }
  .armcols { background: var(--elev); border-radius: 7px; padding-block: 10px; }
  .marm { border-bottom: 1px solid var(--line); }
  .marm dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
  .marm dd small { display: block; font-weight: 400; font-size: 13px; color: var(--muted); }
  .marm .backend { display: flex; gap: 4px; flex-wrap: wrap; align-items: baseline; font-size: 13px; }
  .marm .backend b { font-weight: 500; color: var(--muted); }
  @media (min-width: 970px) {
    .marm dt { position: absolute; width: 1px; height: 1px; clip-path: inset(50%); overflow: hidden; }
  }
  @media (max-width: 969px) {
    .armcols { display: none; }
    .marm { grid-template-columns: repeat(4, 1fr); align-items: start; padding: 14px 0; border-top: 1px solid var(--line); border-bottom: none; }
    .marm > div:nth-child(-n+2) { grid-column: span 2; }
    .marm dt { margin-bottom: 2px; font-size: 12px; }
  }
  @media (max-width: 550px) {
    .marm { grid-template-columns: 1fr 1fr; gap: 8px 16px; }
    .marm dd small { display: inline; margin-left: 6px; }
  }
  .mnote { font-size: 14px; color: var(--muted); margin: 8px 0 14px; }
  .mbackrow { margin: 0 0 12px; }
  .mbackrow .bl { display: flex; justify-content: space-between; gap: 6px; flex-wrap: wrap; font-size: 14px; margin: 0 0 4px; }
  .mbackrow .bl .an { font-family: var(--mono); font-weight: 700; color: var(--ink); }
  .mbar { display: flex; height: 20px; border-radius: 6px; overflow: hidden; border: 1px solid var(--line); background: #fff; }
  .mbar > span { display: block; height: 100%; }
  .mbleg { font-size: 13px; color: var(--muted); margin: 4px 0 0; font-family: var(--mono); display: flex; flex-wrap: wrap; gap: 6px 16px; }
  .mbleg .sw { display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin: 0 4px 0 10px; vertical-align: baseline; }
  .mbleg .sw:first-child { margin-left: 0; }
  #mTo { align-items: start; }
  .mtable th, .mtable td { text-align: left; padding: 6px; font-size: 13px; text-transform: none; white-space: normal; }
  .mtable .n { font-variant-numeric: tabular-nums; text-align: right; }
  .mtable td.z { color: var(--green); font-weight: 700; }
  #mLimTitle { margin-top: 24px; }
  .mlimits { padding-left: 20px; margin: 8px 0 0; }
  .mlimits li { font-size: 14px; color: var(--muted); margin: 6px 0; }
  .mlimits li b { color: var(--ink); }
  /* ---- measured 03D setup block ---- */
  .msetup { display: grid; gap: 11px; margin: 2px 0 4px; }
  .msetrow { display: grid; grid-template-columns: 190px 1fr; gap: 14px; align-items: start; }
  .msetk { font-size: 14px; font-weight: 600; }
  .msetv { font-size: 14px; color: var(--muted); }
  @media (max-width: 640px) { .msetrow { grid-template-columns: 1fr; gap: 4px; } .msetk { padding-top: 0; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
</head>
<body>
<header class="top" id="top">
  <div class="top-inner">
    <h1 class="brand">
      <svg class="logo" aria-hidden="true" viewBox="0 0 32 32" fill="none">
        <path d="M7 16h5c5 0 4-9 10-9h3m-13 9c5 0 4 9 10 9h3" stroke="currentColor" stroke-width="2.5"/>
        <circle cx="7" cy="16" r="3.5" fill="currentColor"/>
        <circle cx="25" cy="7" r="3.5" fill="currentColor"/>
        <circle cx="25" cy="25" r="3.5" fill="#82f2cd"/>
      </svg>
      @@k001@@
    </h1>
    <!-- pages-nav -->
  </div>
</header>
<main>
  <div class="tabbar" id="tabbar" role="tablist" hidden aria-label="@@k002@@">
    <button type="button" class="tabbtn active" role="tab" id="tabOffline" aria-selected="true" aria-controls="tabpanelOffline">
      <span id="tabOfflineLbl">@@k006@@</span>
    </button>
    <button type="button" class="tabbtn" role="tab" id="tabMeasured" tabindex="-1" aria-selected="false" aria-controls="tabpanelMeasured">
      <span id="tabMeasuredLbl">@@k008@@</span>
    </button>
  </div>
  <p id="measuredStatus" role="status" hidden></p>
  <div id="tabpanelOffline" role="tabpanel" aria-labelledby="tabOffline">

  <section class="hero">
    <div>
      <h2>@@k010@@</h2>
      <p class="lead">@@k011@@</p>
    </div>
    <div class="controls">
      <button id="run" class="btn" type="button">@@k014@@</button>
      <label class="toggle"><input type="checkbox" id="synth" checked />@@k015@@</label>
      <span id="progress" role="status">@@k016@@</span>
    </div>
    <nav class="jump" aria-label="@@k012@@">
      <a id="arenaJump" hidden href="#arenaPanel">@@k037@@</a>
      <a id="strategyJump" hidden href="#strategyDetails">@@k098@@</a>
      <a href="#policyDetails">@@k233@@</a>
      <a href="#experimentsPanel">@@k124@@</a>
    </nav>
  </section>

  <section class="panel" id="replayPanel" hidden>
    <div class="kpis" id="kpis">
      <div class="kpi"><div class="k">@@k013@@</div><div class="v" id="replayCost"></div></div>
      <div class="kpi"><div class="k">@@k018@@</div><div class="v" id="baselineCost"></div></div>
      <div class="kpi"><div class="k">@@k017@@</div><div class="v" id="savedPct"></div></div>
      <div class="kpi"><div class="k">@@k184@@</div><div class="v" id="kCov"></div></div>
    </div>
    <div class="covnote" id="covNote"></div>
    <p id="savedAbs"></p>
    <p class="caveat" id="mixCaveat"><span id="excludedCost"></span> @@k019@@</p>
    <div class="decision" id="decisionPanel">
      <div class="decision-heading">
        <h2 class="sec">@@k020@@</h2>
        <label>@@k227@@ <select id="tracePick"></select></label>
      </div>
      <div aria-live="polite">
        <p class="sec-sub" id="decisionReason"></p>
        <ol class="path" id="decisionPath"></ol>
      </div>
    </div>
  </section>

  <section class="journey" id="journeyPanel" hidden aria-live="polite">
    <div>
      <strong id="journeyVerdict">@@k021@@</strong>
      <span class="journey-meta" id="journeyMeta">@@k022@@ <code>@@k023@@</code></span>
    </div>
    <div class="journey-cta">
      <a class="cta" id="ctaTrace" href="#trace-details">@@k024@@</a>
      <a class="cta" id="ctaMethod"
         href="https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/measurement-protocol/"
         target="_blank" rel="noopener noreferrer">@@k025@@</a>
      <a class="cta star" id="ctaStar" href="https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing"
         target="_blank" rel="noopener noreferrer" aria-label="@@k027@@">@@k026@@</a>
    </div>
  </section>

  <details class="disc" id="trace-details" hidden>
    <summary>@@k225@@<span class="sumsub">@@k226@@</span></summary>
    <div class="disc-body">
      <div class="tracewrap" tabindex="0" role="region" aria-label="@@k225@@">
        <table>
          <thead><tr><th>@@k227@@</th><th>@@k228@@</th><th>@@k229@@</th><th>@@k230@@</th><th>@@k231@@</th><th>@@k232@@</th></tr></thead>
          <tbody id="traceBody"></tbody>
        </table>
      </div>
    </div>
  </details>

  <details class="disc arena" id="arenaPanel" open hidden>
    <summary>@@k038@@<span class="sumsub">@@k039@@</span></summary>
    <div class="disc-body">
      <div class="arena-tasks" id="arenaTasks" role="group" aria-label="@@k040@@"></div>
      <div class="arena-problem" id="arenaProblem" hidden></div>
      <div class="arena-meta" id="arenaMeta"></div>
      <ol class="path" id="arenaPath" aria-live="polite"></ol>
      <div class="arena-grid" id="arenaGrid"></div>
      <div class="arena-verdict" id="arenaVerdict"></div>
      <p class="caveat">@@k047@@</p>
    </div>
  </details>

  <section class="panel cockpit" id="cockpitPanel" hidden>
    <div class="eyebrow">@@k052@@</div>
    <h2 class="sec">@@k053@@<span class="arena-meta" id="ckMode">&mdash;</span></h2>
    <p class="sec-sub">@@k054@@<code>@@k055@@</code>@@k056@@<b>@@k057@@</b>@@k058@@<b>@@k059@@</b>@@k060@@<b>@@k061@@</b>@@k062@@</p>

    <div class="ck-grid">
      <div class="ck-col">
        <div class="cls">@@k063@@</div>
        <div id="ckStatus" class="ck-box"><div class="foot">@@k064@@</div></div>
      </div>
      <div class="ck-col">
        <div class="cls">@@k065@@</div>
        <div id="ckCatalog" class="ck-box"><div class="foot">@@k066@@</div></div>
      </div>
    </div>

    <div class="cls">@@k067@@</div>
    <div id="ckPlan" class="ck-box"><div class="foot">@@k068@@</div></div>
    <div class="ck-run">
      <label for="ckBudget">@@k069@@</label>
      <input id="ckBudget" type="number" step="0.01" min="0" placeholder="set in plan" />
      <label class="ck-approve"><input id="ckApprove" type="checkbox" />@@k070@@</label>
      <button class="fleet-run" id="ckRunBtn">@@k071@@</button>
    </div>
    <p class="caveat" id="ckGate">@@k072@@<b>@@k073@@</b>@@k074@@</p>

    <div id="ckProgress" hidden>
      <div class="cls">@@k075@@<button class="fleet-run" id="ckAbortBtn">@@k076@@</button></div>
      <div class="ck-gauge"><span id="ckGaugeBar"></span></div>
      <p class="foot" id="ckProgressText">&mdash;</p>
    </div>

    <div id="ckSnapshot" hidden>
      <div class="cls">@@k077@@</div>
      <div id="ckSnapshotBody" class="ck-box"><div class="foot">&mdash;</div></div>
    </div>
  </section>

  <section class="panel" id="fleetPanel" hidden>
    <div class="eyebrow">@@k078@@</div>
    <h2 class="sec">@@k079@@<span class="arena-meta" id="fleetMeta">&mdash;</span></h2>
    <p class="sec-sub">@@k080@@<b>@@k081@@</b>@@k082@@<b>@@k083@@</b>@@k084@@<b>@@k085@@</b>@@k086@@<b>@@k087@@</b>@@k088@@<b>@@k089@@</b>@@k090@@</p>
    <div class="fleet-grid">
      <div class="fleet-cat" id="fleetCatalog"><div class="foot">@@k091@@</div></div>
      <div>
        <div class="fleet-roles">
          <div class="fleet-role"><label for="selRouter">@@k092@@</label><select id="selRouter"></select></div>
          <div class="fleet-role"><label for="selCheapest">@@k093@@</label><select id="selCheapest"></select></div>
          <div class="fleet-role"><label for="selPremium">@@k094@@</label><select id="selPremium"></select></div>
          <div class="fleet-role"><label>@@k095@@</label><div class="fleet-ens" id="fleetEnsemble"></div></div>
        </div>
        <button class="fleet-run" id="fleetRun">@@k096@@</button>
      </div>
    </div>
    <div id="fleetResult" hidden>
      <div class="fleet-arms" id="fleetArms"></div>
      <div class="chips" id="fleetLabels"></div>
      <p class="foot" id="fleetRouterMix">&mdash;</p>
      <div class="cls">@@k097@@</div>
      <div class="fleet-cmd" id="fleetLive">&mdash;</div>
      <p class="caveat" id="fleetNote">&mdash;</p>
    </div>
  </section>

  <details class="disc" id="strategyDetails" hidden>
    <summary>@@k098@@<span class="sumsub">@@k099@@</span></summary>
    <div class="disc-body">
    <div class="strategy-grid">
    <div class="strats" id="strats">
      <div class="strat">
        <div class="lbl">
          <span class="name"><span class="stag mini">@@k100@@</span><span class="desc">@@k101@@</span></span>
          <b class="cost" id="miniVal">&mdash;</b>
        </div>
        <div class="bar mini"><span id="miniBar"></span></div>
        <div class="covline"><span class="covpill" id="miniCov">@@k102@@</span><small>@@k103@@</small></div>
      </div>
      <div class="strat">
        <div class="lbl">
          <span class="name"><span class="stag prem">@@k104@@</span><span class="desc">@@k105@@</span></span>
          <b class="cost" id="premVal">&mdash;</b>
        </div>
        <div class="bar prem"><span id="premBar"></span></div>
        <div class="covline"><span class="covpill" id="premCov">@@k106@@</span><small>@@k107@@</small></div>
      </div>
      <div class="strat win">
        <div class="lbl">
          <span class="name"><span class="stag mix">@@k108@@</span><span class="desc">@@k109@@</span></span>
          <b class="cost" id="afterVal">&mdash;</b>
        </div>
        <div class="bar mix"><span id="afterBar"></span></div>
        <div class="covline"><span class="covpill" id="mixCov">@@k111@@</span><small>@@k112@@</small></div>
      </div>
    </div>
    <div class="frontier">
      <div class="fttl" id="frontierTitle">@@k113@@</div>
      <div id="frontier" class="scroll" tabindex="0" role="region" aria-labelledby="frontierTitle"><small>@@k114@@</small></div>
      <div class="fnote"><span class="fnote-dot"></span><b>@@k115@@</b>@@k116@@ <a href="https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/07-model-router/">@@k121@@</a></div>
    </div>
    </div>
    <div class="takeaway" id="takeaway">@@k123@@</div>
    <section class="spotlight" id="spotlightPanel" hidden>
      <h3>@@k031@@ <span class="spot-meta" id="spotMeta"></span></h3>
      <div class="spot-grid">
        <div class="spot-arm routed">
          <div class="spot-lbl">@@k033@@</div>
          <div class="spot-model" id="spotRoutedModel"></div>
          <div class="spot-cost" id="spotRoutedCost"></div>
        </div>
        <div class="spot-vs"><span id="spotRatio"></span><small>@@k034@@</small></div>
        <div class="spot-arm">
          <div class="spot-lbl">@@k035@@</div>
          <div class="spot-model" id="spotNaiveModel"></div>
          <div class="spot-cost" id="spotNaiveCost"></div>
        </div>
      </div>
      <p class="caveat">@@k036@@</p>
    </section>
    </div>
  </details>

  <details class="disc" id="breakdown" hidden>
    <summary>@@k192@@<span class="sumsub">@@k193@@</span></summary>
    <div class="disc-body">
      <div class="kpis stats">
        <div class="kpi"><div class="k">@@k183@@</div><div class="v" id="kTasks"></div></div>
        <div class="kpi"><div class="k">@@k185@@</div><div class="v" id="kSingle"></div></div>
        <div class="kpi"><div class="k">@@k186@@</div><div class="v" id="kEnsemble"></div></div>
        <div class="kpi"><div class="k">@@k187@@</div><div class="v" id="kAvg"></div></div>
      </div>
      <div class="cards">
        <div class="card">
          <h3>@@k194@@</h3>
          <div id="byClass"></div>
        </div>
        <div class="card">
          <h3>@@k196@@</h3>
          <div id="byModel"></div>
          <div class="usage-split" id="usageSplit"></div>
        </div>
        <div class="card">
          <h3>@@k198@@</h3>
          <div class="chips" id="byMode"></div>
          <h3 style="margin-top:16px">@@k200@@</h3>
          <div class="chips" id="byReason"></div>
        </div>
        <div class="card">
          <h3>@@k202@@</h3>
          <div class="legend">
            <div class="li"><span class="term">@@k203@@</span>@@k204@@</div>
            <div class="li"><span class="term">@@k205@@</span>@@k206@@</div>
            <div class="li"><span class="term">@@k207@@</span>: <small><b>@@k208@@</b>@@k209@@<b>@@k210@@</b>@@k211@@</small></div>
            <div class="li"><span class="term">@@k212@@</span>@@k213@@</div>
            <div class="li"><span class="term">@@k214@@</span>: <small><b>@@k215@@</b>@@k216@@<b>@@k217@@</b>@@k218@@<b>@@k219@@</b>@@k220@@<b>@@k221@@</b>@@k222@@</small></div>
            <div class="li"><span class="term">@@k223@@</span>: <small>@@k224@@</small></div>
          </div>
        </div>
      </div>
    </div>
  </details>

  <details class="disc" id="policyDetails">
    <summary>@@k233@@<span class="sumsub">@@k234@@</span></summary>
    <div class="disc-body">
      <div class="grid2">
        <div>
          <h3>@@k236@@</h3>
          <div id="catalog"><small>@@k237@@</small></div>
        </div>
        <div>
          <h3>@@k234@@</h3>
          <div id="policy">@@k235@@</div>
        </div>
      </div>
      <p class="caveat">@@k238@@</p>
      <div class="foot"><span id="health">@@k003@@</span> / <span id="polver">@@k004@@</span></div>
    </div>
  </details>

  <details class="disc" id="experimentsPanel">
    <summary>@@k124@@<span class="sumsub">@@k125@@</span></summary>
    <div class="disc-body">
    <p class="sec-sub">@@k126@@</p>
    <div class="exp-tabs" id="expTabs" role="group" aria-label="@@k124@@"><small>@@k129@@</small></div>
    <div class="exp-detail" id="expDetail" hidden>
      <div class="exp-head">
        <div>
          <h3 id="expTitle">&mdash;</h3>
          <p class="sec-sub" id="expSummary" style="margin:0"></p>
        </div>
        <span class="badge" id="expRepro">&mdash;</span>
      </div>
      <div class="exp-kpis" id="expKpis"></div>
      <div class="taxbox" id="expFanout"></div>
      <div class="exp-checks" id="expChecks"></div>
    </div>

  <details class="disc" id="historyPanel">
    <summary>@@k131@@</summary>
    <div class="disc-body">
    <p class="sec-sub">@@k132@@</p>
    <div class="scroll" role="region" tabindex="0" aria-label="@@k131@@">
      <table class="htable">
        <thead>
          <tr>
            <th>@@k133@@</th><th>@@k134@@</th><th>@@k135@@</th><th>@@k136@@</th>
            <th>@@k137@@</th><th>@@k138@@</th><th>@@k139@@</th><th>@@k140@@</th>
          </tr>
        </thead>
        <tbody id="histBody"><tr><td colspan="8"><small style="color:var(--muted)">@@k141@@</small></td></tr></tbody>
      </table>
    </div>
    </div>
  </details>

  <details class="disc" id="cliffPanel" hidden>
    <summary>@@k142@@</summary>
    <div class="disc-body">
    <div class="cliff-hd">
      <p class="sec-sub">@@k143@@<code>@@k144@@</code>, <code>@@k145@@</code>@@k146@@</p>
      <span class="cliff-drop" id="cliffDrop">&mdash;</span>
    </div>
    <div class="strats">
      <div class="strat">
        <div class="lbl">
          <span class="name"><span class="stag seed">@@k147@@</span><span class="desc">@@k148@@</span></span>
          <b class="cost" id="cliffBaseCov">&mdash;</b>
        </div>
        <div class="bar seed"><span id="cliffBaseBar"></span></div>
        <div class="covline"><span class="covpill ok" id="cliffBaseCost">@@k149@@</span><small>@@k150@@</small></div>
      </div>
      <div class="strat">
        <div class="lbl">
          <span class="name"><span class="stag cut">@@k151@@</span><span class="desc">@@k152@@</span></span>
          <b class="cost" id="cliffCandCov">&mdash;</b>
        </div>
        <div class="bar cut"><span id="cliffCandBar"></span></div>
        <div class="covline"><span class="covpill warn" id="cliffCandCost">@@k153@@</span><small>@@k154@@</small></div>
      </div>
    </div>
    <div class="takeaway" id="cliffTakeaway">@@k155@@</div>
    <p class="caveat">@@k156@@ <a href="https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/03-coverage-cliff/">@@k159@@</a></p>
    </div>
  </details>

  <details class="disc" id="sweepPanel" hidden>
    <summary>@@k160@@</summary>
    <div class="disc-body">
    <div class="cliff-hd">
      <p class="sec-sub">@@k161@@<code>@@k162@@</code>@@k163@@</p>
      <span class="cliff-drop" id="sweepDrop">&mdash;</span>
    </div>
    <div class="sweep-key">
      <span class="k-tax"><b>@@k164@@</b>@@k165@@</span>
      <span class="k-cov"><b>@@k166@@</b>@@k167@@</span>
      <span class="k-sav"><b>@@k168@@</b>@@k169@@</span>
    </div>
    <div class="sweep scroll" id="sweepChart" tabindex="0" role="region" aria-label="@@k160@@"></div>
    <div class="scroll" tabindex="0" role="region" aria-label="@@k170@@">
    <table class="sweep-tbl">
      <thead><tr><th>@@k170@@</th><th>@@k171@@</th><th>@@k172@@</th><th>@@k173@@</th><th>@@k174@@</th><th>@@k175@@</th></tr></thead>
      <tbody id="sweepBody"></tbody>
    </table>
    </div>
    <div class="takeaway" id="sweepTakeaway">@@k176@@</div>
    <p class="caveat">@@k177@@ <a href="https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/06-fanout-dial/">@@k180@@</a></p>
    </div>
  </details>
    </div>
  </details>
  <div class="foot end">
    <code id="modeBadge">@@k005@@</code>
    <a href="#top">@@k239@@ &uarr;</a>
  </div>
  </div><!-- /tabpanelOffline -->

  <div id="tabpanelMeasured" role="tabpanel" aria-labelledby="tabMeasured" hidden>
    <section id="measuredPanel" aria-labelledby="mTitle">
    <div>
      <div class="eyebrow" id="mEyebrow"></div>
      <h2 id="mTitle"></h2>
      <details class="arm-key">
        <summary>@@armKeyTitle@@</summary>
        <p class="mnote" id="mArmKey"></p>
      </details>
      <p class="lead" id="mSub"></p>
      <nav class="jump" aria-label="@@k012@@">
        <a href="#mArmsTitle">@@modelsCosts@@</a>
        <a href="#mToTitle">@@timeouts@@</a>
        <a href="#mLimTitle">@@limits@@</a>
      </nav>
    </div>
    <section class="panel measured">
      <h3 id="mArmsTitle"></h3>
      <p class="mhead" id="mHead"></p>
      <div id="mArms"></div>
      <div class="mlabels" id="mLabels"></div>
      <p class="mnote" id="mArmsNote"></p>
      <div class="mdominated" id="mDom" hidden>
        <strong id="mDomH"></strong> <span id="mDomP"></span>
      </div>
    </section>
    <section class="panel">
      <h3 id="mToTitle"></h3>
      <p class="mnote" id="mToNote"></p>
      <div class="grid2" id="mTo"></div>
      <h3 id="mLimTitle"></h3>
      <ul class="mlimits" id="mLimits"></ul>
    </section>
    <details class="disc">
      <summary id="mBackTitle"></summary>
      <div class="disc-body">
        <p class="mnote" id="mBackNote"></p>
        <div id="mBack"></div>
      </div>
    </details>
    <details class="disc">
      <summary id="mSetupTitle"></summary>
      <div class="disc-body">
        <p class="mnote" id="mSetupNote"></p>
        <div class="msetup" id="mSetup"></div>
      </div>
    </details>
    <div class="foot end">
      <span><span id="mCaveat"></span> <a id="mCaveatLink" href="https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/routing-measured-results/" target="_blank" rel="noopener noreferrer"></a></span>
      <a href="#top">@@k239@@ &uarr;</a>
    </div>
    </section>
  </div>
</main>
<script>
const $ = (id) => document.getElementById(id);
// Text-safe HTML escaping (03C): any workload/config/API-derived value that is
// composed into innerHTML must pass through esc() so a prompt or reason string
// can never inject markup. Prefer textContent; esc() is for the concat sites.
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[c]));
// Endpoint map — defaults hit this service's live JSON routes. A static export
// (e.g. Vercel) injects window.__ENDPOINTS__ to point at pre-rendered files.
const EP = (typeof window !== "undefined" && window.__ENDPOINTS__) || {
  health: "/healthz",
  policy: "/policy",
  replay: (synth) => "/replay?synth=" + synth,
  regression: "/regression",
  fanoutSweep: "/fanout-sweep",
  compare: "/compare",
  experiments: "/experiments",
  metricsHistory: "/metrics/history",
  fleet: "/fleet",
  fleetRun: "/fleet/run",
};
// Display rounding (P1): totals at 2 decimals; sub-cent values keep up to 4 so
// tiny per-task/model costs don't collapse to $0.00. Underlying data is untouched.
const usd = (n) => "$" + Number(n).toFixed(2);
const usdSmart = (n) => (Math.abs(Number(n)) >= 0.01 ? usd(n) : "$" + Number(n).toFixed(4));
const usdAvg = (n) => "$" + Number(n).toFixed(4);
const pct = (n) => (Number(n) * 100).toFixed(1) + "%";

// Pure presentation decision for the coverage guard (P2.4): 100% is the claim,
// anything less is a quality regression that must warn.
function coverageState(cov) {
  if (Number(cov) >= 1) return { warn: false, note: "" };
  return { warn: true, note: D.covWarn };
}

let MODEL_ORDER = [];   // cheapest first
let MODEL_INDEX = {};   // model -> palette index 0..4
let MODEL_META = {};    // model -> {tier, reasoning, role}

async function loadHealth() {
  try {
    const h = await (await fetch(EP.health)).json();
    $("health").textContent = h.status === "ok" ? D.healthOk : D.healthBad;
    if (h.status === "ok") $("health").classList.add("ok");
  } catch (e) { $("health").textContent = D.healthErr; }
}

function tierTag(model) {
  const i = MODEL_INDEX[model];
  const meta = MODEL_META[model];
  if (i === undefined || !meta) return "";
  return "<span class='tiertag t" + i + "'>" + esc(meta.tier) + "</span>";
}

async function loadPolicy() {
  const p = await (await fetch(EP.policy)).json();
  $("polver").textContent = D.policyVer + p.version;

  const catalog = p.catalog || [];
  MODEL_ORDER = catalog.map((c) => c.model);
  catalog.forEach((c, i) => {
    MODEL_INDEX[c.model] = Math.min(i, 4);
    MODEL_META[c.model] = c;
  });

  const box = $("policy");
  box.innerHTML = "";
  for (const [cls, cands] of Object.entries(p.classes)) {
    const h = document.createElement("div");
    h.className = "cls";
    h.textContent = cls;
    box.appendChild(h);
    for (const c of cands) {
      const row = document.createElement("div");
      row.className = "polrow";
      if (c.role) row.title = c.tier + ": " + c.role;
      row.innerHTML = "<span>" + esc(c.model) + tierTag(c.model) + "</span>" +
        "<span>" + esc(D.priorPass) + " " + pct(c.prior_pass) + " / " + usd(c.prior_usd_resolved) + "</span>";
      box.appendChild(row);
    }
  }

  $("catalog").innerHTML = catalog.map((c) => {
    const i = MODEL_INDEX[c.model];
    return "<div class='catrow'><div class='h'>" +
      "<span class='name mdot m" + i + "'>" + esc(c.model) + "</span>" + tierTag(c.model) + "</div>" +
      "<div class='rw'>" + esc(D.reasoning) + " " + esc(c.reasoning) + "</div>" +
      "<div class='role'>" + esc(c.role) + "</div></div>";
  }).join("");
}

function renderByClass(byClass) {
  const rows = Object.entries(byClass).sort((a, b) => b[1].baseline_usd - a[1].baseline_usd);
  const maxBase = Math.max(...rows.map((r) => r[1].baseline_usd), 1e-9);
  $("byClass").innerHTML = rows.map(([cls, v]) => {
    const trackPct = (100 * v.baseline_usd / maxBase).toFixed(2);
    const fillPct = (100 * v.routed_usd / (v.baseline_usd || 1)).toFixed(2);
    return "<div class='aggrow'>" +
      "<div class='aggrow-h'><span>" + esc(cls) + "</span>" +
      "<span style='color:var(--green)'>" + esc(mfmt(D.clsSaved, { pct: pct(v.saved_pct) })) + "</span></div>" +
      "<div class='track' style='width:" + trackPct + "%'>" +
      "<span class='fill-routed' style='width:" + fillPct + "%'></span></div>" +
      "<div class='aggrow-f'>" + esc(mfmt(D.clsFooter, {
        routed: usd(v.routed_usd), base: usd(v.baseline_usd), n: v.tasks,
      })) + "</div></div>";
  }).join("");
}

function renderByModel(byModel) {
  const rows = MODEL_ORDER.filter((m) => byModel[m]).map((m) => [m, byModel[m]]);
  const maxCost = Math.max(...rows.map((r) => r[1].routed_usd), 1e-9);
  $("byModel").innerHTML = rows.map(([m, v]) => {
    const i = MODEL_INDEX[m];
    const w = (100 * v.routed_usd / maxCost).toFixed(2);
    return "<div class='aggrow'>" +
      "<div class='aggrow-h'><span class='mdot m" + i + "'>" + esc(m) + tierTag(m) + "</span>" +
      "<span>" + esc(mfmt(D.modelTasks, { n: v.tasks, usd: usdSmart(v.routed_usd) })) + "</span></div>" +
      "<div class='track full'><span class='m" + i + "' style='width:" + w + "%'></span></div></div>";
  }).join("");
}

function renderModeReason(modeCounts, modeCost, reasonCounts) {
  $("byMode").innerHTML = Object.entries(modeCounts).map(([k, c]) =>
    "<div class='chip'><b>" + esc(k) + "</b> " + esc(mfmt(D.modeTasks, { n: c })) +
    " <small>/ " + usd(modeCost[k] || 0) + "</small></div>").join("");
  $("byReason").innerHTML = Object.entries(reasonCounts).map(([k, c]) =>
    "<span class='pill reason-" + esc(k) + "'>" + esc(k) + ": " + esc(c) + "</span>").join(" ");
}

function renderAggregation(s) {
  const bd = s.breakdown || {};
  renderByClass(bd.by_class || {});
  renderByModel(bd.by_model || {});
  renderUsageSplit(bd.by_model || {});
  renderModeReason(s.mode_counts || {}, bd.mode_cost_usd || {}, bd.reason_counts || {});
  $("kTasks").textContent = s.tasks;
  const cov = coverageState(s.coverage);
  const covEl = $("kCov");
  covEl.textContent = pct(s.coverage);
  covEl.className = "v" + (cov.warn ? " warn" : "");
  const note = $("covNote");
  note.textContent = cov.note;
  note.className = "covnote" + (cov.warn ? " show" : "");
  $("kSingle").textContent = (s.mode_counts.ordered || 0);
  $("kEnsemble").textContent = (s.mode_counts.compare || 0);
  $("kAvg").textContent = usdAvg(s.total_cost_usd / (s.tasks || 1));
}

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

// P2: name the cheap-vs-premium volume split with the run's real counts.
function renderUsageSplit(byModel) {
  const el = $("usageSplit");
  if (!el) return;
  const used = MODEL_ORDER.filter((m) => byModel[m]);
  if (used.length < 2) { el.textContent = ""; return; }
  const tasksFor = (m) => (byModel[m] ? byModel[m].tasks : 0);
  const cheapTwo = MODEL_ORDER.slice(0, 2).filter((m) => byModel[m]);
  const cheapCount = cheapTwo.reduce((a, m) => a + tasksFor(m), 0);
  const top = MODEL_ORDER[MODEL_ORDER.length - 1];
  el.innerHTML = mfmt(D.usageSplit, {
    cheap: esc(cheapTwo.join(", ")), cheapN: cheapCount, top: esc(top), topN: tasksFor(top),
  });
}

function setCov(id, cov) {
  const el = $(id);
  if (!el) return;
  const st = coverageState(cov);
  el.textContent = D.covPill + pct(cov) + (st.warn ? " \\u26A0" : "");
  el.className = "covpill " + (st.warn ? "warn" : "ok");
}

// P1: three-way comparison — all-mini vs all-premium vs cheapest-first escalation.
function renderStrategies(s) {
  const st = s.strategies || {};
  const prem = st.all_premium || { total_cost_usd: s.baseline_total_usd, coverage: 1 };
  const mini = st.all_mini || { total_cost_usd: s.total_cost_usd, coverage: s.coverage };
  const scale = prem.total_cost_usd || 1;
  $("premVal").textContent = usd(prem.total_cost_usd);
  $("premBar").style.width = "100%";
  setCov("premCov", prem.coverage);
  $("miniVal").textContent = usd(mini.total_cost_usd);
  $("miniBar").style.width = (100 * mini.total_cost_usd / scale).toFixed(2) + "%";
  setCov("miniCov", mini.coverage);
  setCov("mixCov", s.coverage);
  $("takeaway").textContent = mfmt(D.takeaway, {
    mini: pct(mini.coverage), prem: pct(prem.coverage), mix: pct(s.coverage),
  });
}

// Cost vs task pass rate, including the two extra baselines when present.
function renderFrontier(s) {
  const host = $("frontier");
  if (!host) return;
  const st = s.strategies || {};
  const prem = st.all_premium || { total_cost_usd: s.baseline_total_usd, coverage: 1 };
  const mini = st.all_mini || { total_cost_usd: s.total_cost_usd, coverage: s.coverage };
  const mix = { total_cost_usd: s.total_cost_usd, coverage: s.coverage };
  const ens = st.all_ensemble || null;
  const mr = st.single_call || st.model_router || null;
  const W = 460, H = 250, L = 52, R = 20, T = 40, B = 40;
  const pw = W - L - R, ph = H - T - B, yb = T + ph, x1 = W - R;
  const costMax = Math.max(prem.total_cost_usd, mix.total_cost_usd, mini.total_cost_usd,
    ens ? ens.total_cost_usd : 0, mr ? mr.total_cost_usd : 0) || 1;
  const X = (c) => (L + (c / costMax) * pw);
  const Y = (v) => (T + (1 - Math.max(0, Math.min(1, v))) * ph);
  let g = "";
  [0, 0.5, 1].forEach((v) => {
    const y = Y(v).toFixed(1);
    g += "<line class='fgrid' x1='" + L + "' y1='" + y + "' x2='" + x1 + "' y2='" + y + "'/>";
    g += "<text class='fax-lbl' x='" + (L - 7) + "' y='" + (Y(v) + 3).toFixed(1) + "' text-anchor='end'>" + (v * 100).toFixed(0) + "%</text>";
  });
  const zone = mix.coverage >= prem.coverage && mix.total_cost_usd < prem.total_cost_usd
    ? "<rect class='fzone' x='" + L + "' y='" + (T - 6) + "' width='" + (X(prem.total_cost_usd) - L) + "' height='12' rx='4'/>" +
      "<text class='fzone-lbl' x='" + (L + 4) + "' y='" + (T - 11) + "'>" + esc(D.frontierZone) + "</text>"
    : "";
  const axes =
    "<line class='faxis' x1='" + L + "' y1='" + yb + "' x2='" + x1 + "' y2='" + yb + "'/>" +
    "<line class='faxis' x1='" + L + "' y1='" + T + "' x2='" + L + "' y2='" + yb + "'/>" +
    "<text class='fax-lbl' x='" + L + "' y='" + (yb + 15) + "' text-anchor='start'>$0</text>" +
    "<text class='fax-lbl' x='" + x1 + "' y='" + (yb + 15) + "' text-anchor='end'>" + esc(D.aRowCost) + " → " + usd(costMax) + "</text>" +
    "<text class='fax-lbl' transform='rotate(-90 12 " + (T + ph / 2).toFixed(1) + ")' x='12' y='" + (T + ph / 2).toFixed(1) + "' text-anchor='middle'>" + esc(D.frontierAxis) + "</text>";
  const conn =
    "<line class='fconn' x1='" + X(prem.total_cost_usd).toFixed(1) + "' y1='" + Y(prem.coverage).toFixed(1) +
    "' x2='" + X(mix.total_cost_usd).toFixed(1) + "' y2='" + Y(mix.coverage).toFixed(1) + "'/>";
  const dot = (o, cls, r) =>
    "<circle class='fpt fpt-" + cls + "' cx='" + X(o.total_cost_usd).toFixed(1) + "' cy='" + Y(o.coverage).toFixed(1) + "' r='" + r + "'/>";
  const label = (o, cls, name, anchor, dx, dy) => {
    const x = (X(o.total_cost_usd) + dx).toFixed(1), y = (Y(o.coverage) + dy).toFixed(1);
    return "<text class='flbl flbl-" + cls + "' x='" + x + "' y='" + y + "' text-anchor='" + anchor + "'>" + esc(name) + "</text>" +
      "<text class='fsub' x='" + x + "' y='" + (Number(y) + 12).toFixed(1) + "' text-anchor='" + anchor + "'>" + usd(o.total_cost_usd) + " / " + pct(o.coverage) + "</text>";
  };
  const dots = dot(mini, "mini", 6) + dot(prem, "prem", 6) +
    (ens ? dot(ens, "ens", 6) : "") + (mr ? dot(mr, "mr", 6) : "") + dot(mix, "mix", 8);
  const labels =
    label(mini, "mini", D.frontierMini, "start", 11, 4) +
    label(prem, "prem", D.frontierPremium, "middle", 0, -22) +
    (ens ? label(ens, "ens", D.frontierAll, "end", 0, -22) : "") +
    (mr ? label(mr, "mr", D.frontierSingle, "start", 11, 4) : "") +
    label(mix, "mix", D.frontierMix, "middle", 0, 22);
  host.innerHTML =
    "<svg viewBox='0 0 " + W + " " + H + "' role='img' aria-label='" + esc(D.frontierAria) + "'>" +
    zone + g + axes + conn + dots + labels + "</svg>";
}

// Pass-rate cliff (policy A/B): the bundled seed policy vs the cost-cut
// candidate over shared synthetic signals. Bars show coverage; the cost-cut arm
// looks cheaper only because it dropped a third of the tasks. Data comes from
// EP.regression (live /regression, or regression.json in the static export);
// the panel stays hidden if that endpoint is unavailable.
function renderCliff(r) {
  const panel = $("cliffPanel");
  if (!panel || !r || !r.base || !r.candidate) return;
  const b = r.base, c = r.candidate;
  $("cliffBaseCov").textContent = pct(b.coverage);
  $("cliffBaseBar").style.width = (100 * Math.max(0, Math.min(1, b.coverage))).toFixed(1) + "%";
  $("cliffBaseCost").textContent = mfmt(D.cliffRouted, { usd: usd(b.routed_total_usd) });
  $("cliffCandCov").textContent = pct(c.coverage);
  $("cliffCandBar").style.width = (100 * Math.max(0, Math.min(1, c.coverage))).toFixed(1) + "%";
  $("cliffCandCost").textContent = mfmt(D.cliffRouted, { usd: usd(c.routed_total_usd) });
  const dropPts = Math.round((b.coverage - c.coverage) * 1000) / 10;
  $("cliffDrop").textContent = mfmt(D.cliffDrop, { pts: dropPts });
  $("cliffTakeaway").textContent = mfmt(D.cliffTake, {
    cand: usd(c.routed_total_usd), seed: usd(b.routed_total_usd), pts: dropPts,
  });
  panel.hidden = false;
}

// Fan-out dial sweep (experiment 05 vs 06): re-runs the ensemble workload across
// a ladder of budget-gate thresholds. Purple bars = the extra candidate-call cost
// (collapses as fewer tasks fan out); dashed lines = the task pass rate and the
// savings (both flat). Data
// comes from EP.fanoutSweep (live /fanout-sweep, or fanout-sweep.json in the
// static export); the panel stays hidden if that endpoint is unavailable.
function renderSweep(d) {
  const panel = $("sweepPanel");
  if (!panel || !d || !Array.isArray(d.rows) || d.rows.length === 0) return;
  const rows = d.rows;
  const host = $("sweepChart");
  const W = 460, H = 220, L = 44, R = 44, T = 20, B = 46;
  const pw = W - L - R, ph = H - T - B, yb = T + ph;
  const taxMax = Math.max.apply(null, rows.map((r) => r.ensemble_tax_usd)) || 1;
  const n = rows.length, slot = pw / n, bw = Math.min(46, slot * 0.5);
  const Ytax = (v) => (T + (1 - Math.max(0, v) / taxMax) * ph);
  const cx = (i) => (L + slot * (i + 0.5));
  let g = "";
  [0, 0.5, 1].forEach((f) => {
    const y = (T + (1 - f) * ph).toFixed(1);
    g += "<line class='fgrid' x1='" + L + "' y1='" + y + "' x2='" + (W - R) + "' y2='" + y + "'/>";
    g += "<text class='fax-lbl' x='" + (L - 7) + "' y='" + (Number(y) + 3).toFixed(1) + "' text-anchor='end'>" + usd(taxMax * f) + "</text>";
    g += "<text class='fax-lbl' x='" + (W - R + 6) + "' y='" + (Number(y) + 3).toFixed(1) + "'>" + f * 100 + "%</text>";
  });
  let bars = "";
  rows.forEach((r, i) => {
    const x = (cx(i) - bw / 2).toFixed(1), y = Ytax(r.ensemble_tax_usd).toFixed(1);
    const h = Math.max(0, yb - Ytax(r.ensemble_tax_usd)).toFixed(1);
    const zero = r.ensemble_tax_usd <= 0.0001 ? " zero" : "";
    bars += "<rect class='sweep-bar" + zero + "' x='" + x + "' y='" + y + "' width='" + bw.toFixed(1) + "' height='" + h + "' rx='3'/>";
    bars += "<text class='sweep-vlbl' x='" + cx(i).toFixed(1) + "' y='" + (Number(y) - 5).toFixed(1) + "' text-anchor='middle'>" + usd(r.ensemble_tax_usd) + "</text>";
    bars += "<text class='sweep-xlbl' x='" + cx(i).toFixed(1) + "' y='" + (yb + 16) + "' text-anchor='middle'>" + esc(mfmt(D.swFanOut, { n: r.fanout_tasks, total: r.fanout_tasks + r.single_tasks })) + "</text>";
    bars += "<text class='sweep-xsub' x='" + cx(i).toFixed(1) + "' y='" + (yb + 30) + "' text-anchor='middle'>" + esc(mfmt(D.swThreshold, { v: r.threshold.toFixed(2) })) + "</text>";
  });
  const flat = (val, cls) => {
    const y = (T + (1 - Math.max(0, Math.min(1, val))) * ph).toFixed(1);
    return "<line class='sweep-flat " + cls + "' x1='" + L + "' y1='" + y + "' x2='" + (W - R) + "' y2='" + y + "'/>";
  };
  const covLine = flat(rows[0].coverage, "cov"), savLine = flat(rows[0].delta_pct, "sav");
  const axis = "<line class='faxis' x1='" + L + "' y1='" + yb + "' x2='" + (W - R) + "' y2='" + yb + "'/>" +
    "<line class='faxis' x1='" + L + "' y1='" + T + "' x2='" + L + "' y2='" + yb + "'/>";
  host.innerHTML =
    "<svg viewBox='0 0 " + W + " " + H + "' role='img' aria-label='" + esc(D.sweepAria) + "'>" +
    g + axis + covLine + savLine + bars + "</svg>";

  const body = $("sweepBody");
  body.innerHTML = "";
  rows.forEach((r) => {
    const off = r.ensemble_tax_usd <= 0.0001;
    const tr = document.createElement("tr");
    if (off) tr.className = "off";
    tr.innerHTML =
      "<td>" + r.fanout_tasks + " / " + (r.fanout_tasks + r.single_tasks) + "</td>" +
      "<td>" + pct(r.coverage) + "</td>" +
      "<td>" + pct(r.delta_pct) + "</td>" +
      "<td class='tax'>" + usdSmart(r.ensemble_tax_usd) + "</td>" +
      "<td>" + usdSmart(r.fanout_usd) + "</td>" +
      "<td>" + (r.tax_ratio > 0 ? r.tax_ratio.toFixed(2) + "\\u00d7" : "\\u2014") + "</td>";
    body.appendChild(tr);
  });
  const top = rows[0], bot = rows[rows.length - 1];
  $("sweepDrop").textContent = mfmt(D.sweepDrop, {
    from: usdSmart(top.ensemble_tax_usd), to: usdSmart(bot.ensemble_tax_usd),
  });
  panel.hidden = false;
}

async function loadSweep() {
  try {
    const d = await (await fetch(EP.fanoutSweep)).json();
    renderSweep(d);
  } catch (e) { /* fan-out sweep endpoint unavailable — leave the panel hidden */ }
}

let running = false;
let traces = [];

function renderPath(host, attempts, chosen, parallel = false) {
  host.classList.toggle("parallel", parallel);
  host.innerHTML = attempts.map((a, i) => {
    const selected = a.model === chosen && a.accepted;
    const label = parallel ? D.candidate : mfmt(D.attempt, { n: i + 1 });
    const status = selected ? D.selected : (a.accepted ? D.aPass : D.aFail);
    const signals = a.signals || {};
    const failed = Object.keys(D.checks).filter((k) => signals[k] === false).map((k) => D.checks[k]);
    const cost = signals.cost_usd == null ? "" : usdAvg(signals.cost_usd);
    const detail = failed.length ? mfmt(D.failedChecks, { checks: failed.join(", ") }) : "";
    return "<li class='" + (selected ? "selected" : a.accepted ? "" : "failed") + "'>" +
      "<span class='status'><span>" + esc(label) + "</span><b>" + esc(status) + "</b></span>" +
      "<span class='model'>" + esc(a.model) + "</span>" +
      (cost || detail ? "<small>" + esc([cost, detail].filter(Boolean).join(" / ")) + "</small>" : "") +
      "</li>";
  }).join("");
}

function showDecision(index) {
  const t = traces[index];
  if (!t) return;
  $("tracePick").value = String(index);
  $("decisionReason").textContent = D.reasons[t.reason] || t.reason;
  renderPath($("decisionPath"), t.attempts, t.chosen, t.mode === "compare");
}

function loadDecisions(rows) {
  traces = rows;
  $("tracePick").innerHTML = traces.map((t, i) =>
    "<option value='" + i + "'>" + esc(t.task_id) + " / " + esc(t.class) + "</option>"
  ).join("");
  $("decisionPanel").hidden = !traces.length;
  showDecision(0);
}

function renderSpotlight(sp) {
  const panel = $("spotlightPanel");
  if (!panel) return;
  if (!sp) { panel.hidden = true; return; }
  panel.hidden = false;
  $("spotMeta").textContent = [sp.task_id, sp["class"], sp.reason].join(" / ");
  $("spotRoutedModel").textContent = sp.chosen_model || "\\u2014";
  $("spotRoutedCost").textContent = usdAvg(sp.routed_usd);
  $("spotNaiveModel").textContent = sp.naive_model;
  $("spotNaiveCost").textContent = usdAvg(sp.naive_usd);
  $("spotRatio").textContent = Number(sp.ratio).toFixed(1) + "\\u00d7";
}

// ---- Arena: one problem, four strategies ----
// Reads EP.compare (live /compare, or compare.json in the static export): a task
// menu plus every task's pre-computed head-to-head, so switching problems needs
// no round-trip. Cost & accuracy come from the same offline machinery as the
// other panels; latency is an illustrative projection (measured = false).
let ARENA = null;

function arenaMs(ms) {
  const n = Number(ms);
  return n >= 1000 ? (n / 1000).toFixed(1) + D.aUnitS : Math.round(n) + D.aUnitMs;
}

function arenaApproachCard(a, passing) {
  const passCls = a.passed ? "ok" : "no";
  const passTxt = a.passed ? D.aPass : D.aFail;
  const router = a.approach === "router";
  // Highlight ties, and compare only approaches that passed the checks.
  const row = (key, val, metric, tag) => {
    const win = a.passed && passing.every((p) => a[metric] <= p[metric]);
    return "<div class='arow'><span class='ak'>" + esc(key) + "</span>" +
      "<span class='av'>" + esc(val) + "</span>" +
      (win ? "<span class='wtag'>" + esc(tag) + "</span>" : "") + "</div>";
  };
  return "<div class='acard" + (router ? " router" : "") + "'>" +
    "<span class='atag'>" + esc(a.label) + "</span>" +
    "<span class='amodel'>" + esc(router ? (a.chosen_model || "—") : a.models.join(", ")) + "</span>" +
    "<span class='apass " + passCls + "'>" + esc(passTxt) + "</span>" +
    row(D.aRowCost, usdAvg(a.cost_usd), "cost_usd", D.aWinCost) +
    row(D.aRowLatency, arenaMs(a.latency_ms), "latency_ms", D.aWinLatency) +
    "</div>";
}

function arenaChips(payload, activeId) {
  return payload.tasks.map((t) => {
    const selected = t.task_id === activeId;
    const label = t["class"].replace(/_/g, " ");
    return "<button class='achip" + (selected ? " on" : "") + "' data-task='" + esc(t.task_id) +
      "' aria-pressed='" + selected + "' title='" + esc(t.title) + "' type='button'>" +
      esc(label.charAt(0).toUpperCase() + label.slice(1)) + "</button>";
  }).join("");
}

// The problem statement is authored user text (may contain <, >, quotes), so it
// is rendered via textContent — never innerHTML — to stay injection-safe.
function renderArenaProblem(arena) {
  const box = $("arenaProblem");
  if (!box) return;
  const p = arena.problem;
  box.innerHTML = "";
  if (!p || (!p.title && !p.prompt)) { box.hidden = true; return; }
  const el = (cls, text) => { const d = document.createElement("div"); d.className = cls; d.textContent = text; return d; };
  if (p.title) box.appendChild(el("apr-title", p.title));
  if (p.prompt) box.appendChild(el("apr-prompt", p.prompt));
  if (p.acceptance) {
    const a = document.createElement("div");
    a.className = "apr-accept";
    const b = document.createElement("b");
    b.textContent = D.aAcceptance;
    a.appendChild(b);
    a.appendChild(document.createTextNode(p.acceptance));
    box.appendChild(a);
  }
  box.hidden = false;
}

function arenaVerdict(arena) {
  const by = {};
  arena.approaches.forEach((a) => { by[a.approach] = a; });
  const w = arena.winners, cheapest = by.cheapest, premium = by.premium, router = by.router, ensemble = by.ensemble;
  if (cheapest && cheapest.passed && w.cost === "cheapest" && w.latency === "cheapest") {
    return mfmt(D.aVerdictEasy, { difficulty: esc(arena.difficulty) });
  }
  if (router && router.passed) {
    let s = D.aVerdictRouter;
    if (premium && premium.passed && premium.cost_usd > router.cost_usd && router.cost_usd > 0) {
      s += mfmt(D.aVerdictRatio, { ratio: (premium.cost_usd / router.cost_usd).toFixed(1) });
    } else if (premium && premium.passed && premium.cost_usd === router.cost_usd) {
      s += D.aVerdictEqual;
    }
    if (ensemble && ensemble.passed && ensemble.cost_usd > router.cost_usd) {
      s += mfmt(D.aVerdictEnsemble, { usd: usdAvg(ensemble.cost_usd) });
    }
    if (premium && premium.passed && premium.latency_ms < router.latency_ms) {
      s += D.aVerdictLatency;
    }
    return s;
  }
  return D.aVerdictNone;
}

function renderArena(payload, taskId) {
  const panel = $("arenaPanel");
  if (!panel || !payload || !payload.arenas) return;
  const id = taskId && payload.arenas[taskId] ? taskId : payload.default;
  const arena = payload.arenas[id];
  if (!arena) return;
  if (ARENA !== payload) {
    $("arenaTasks").innerHTML = arenaChips(payload, id);
    ARENA = payload;
  } else {
    $("arenaTasks").querySelectorAll("[data-task]").forEach((btn) => {
      const selected = btn.dataset.task === id;
      btn.classList.toggle("on", selected);
      btn.setAttribute("aria-pressed", String(selected));
    });
  }
  renderArenaProblem(arena);
  $("arenaMeta").textContent = mfmt(D.aPath, { id, difficulty: arena.difficulty });
  const router = arena.approaches.find((a) => a.approach === "router");
  // The curated comparison is ordered even when the separate workload replay
  // compares candidates in parallel on a task with the same identifier.
  const attempts = router.models.map((model) => ({ model, accepted: router.passed && model === router.chosen_model }));
  renderPath($("arenaPath"), attempts, router.chosen_model);
  const passing = arena.approaches.filter((a) => a.passed);
  $("arenaGrid").innerHTML = arena.approaches.map((a) => arenaApproachCard(a, passing)).join("");
  $("arenaVerdict").innerHTML = arenaVerdict(arena);
  $("arenaJump").hidden = false;
  panel.hidden = false;
}

async function loadArena() {
  const host = $("arenaTasks");
  if (host && !host.dataset.wired) {
    host.dataset.wired = "1";
    host.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-task]");
      if (btn && ARENA) renderArena(ARENA, btn.getAttribute("data-task"));
    });
  }
  try {
    const d = await (await fetch(EP.compare)).json();
    renderArena(d, d.default);
  } catch (e) { /* compare endpoint unavailable — leave the panel hidden */ }
}

// ---- Experiments (click for metrics) + Historical dashboard ----
// Both read Foundry-shaped metrics: EP.experiments (live /experiments, or
// experiments.json in the static export) and EP.metricsHistory (/metrics/history
// or metrics-history.json). Each panel degrades gracefully if its endpoint is
// missing so the core replay always works.
let EXPERIMENTS = [];

// Contract checks arrive with their raw key (``coverage``, ``fanout_tax_ceiling``).
// The reader gets a label; the raw key stays beside it as code so the payload
// schema and the screen agree.
function checkLabel(name) {
  return (D.checkLabels && D.checkLabels[name]) || String(name);
}
function checkDetail(detail) {
  let out = String(detail == null ? "" : detail);
  (D.checkTerms || []).forEach(function (pair) { out = out.split(pair[0]).join(pair[1]); });
  return out;
}

function expKpi(value, key) {
  return "<div class='exp-kpi'><div class='v'>" + value + "</div><div class='k'>" + key + "</div></div>";
}

function renderExperimentCard(c) {
  const m = c.metrics || {};
  $("expTitle").textContent = c.title || c.name;
  $("expSummary").textContent = c.summary || "";
  const repro = $("expRepro");
  repro.textContent = c.reproducible ? D.eRepro : D.eReproFail;
  repro.className = "badge " + (c.reproducible ? "ok" : "measured");
  $("expKpis").innerHTML =
    expKpi(pct(m.coverage), D.eKpiPass) +
    expKpi(usdSmart(m.routed_usd), D.eKpiRouted) +
    expKpi(pct(m.delta_pct), D.eKpiSaved) +
    expKpi(m.tasks, D.eKpiTasks) +
    expKpi(m.ensemble_tasks + "/" + m.tasks, D.eKpiFanout);
  if (m.ensemble_tasks > 0) {
    $("expFanout").hidden = false;
    $("expFanout").innerHTML = mfmt(D.eFanout, {
      n: m.ensemble_tasks, spend: usdSmart(m.fanout_usd),
      winners: usdSmart(m.fanout_usd - m.ensemble_tax_usd),
      extra: usdSmart(m.ensemble_tax_usd), ratio: Number(m.tax_ratio).toFixed(1),
    });
  } else {
    $("expFanout").hidden = true;
  }
  $("expChecks").innerHTML = (c.checks || [])
    .map((ch) => "<span class='chk " + (ch.ok ? "ok" : "no") + "'>" +
      (ch.ok ? "\\u2713" : "\\u2717") + " " + esc(checkLabel(ch.name)) +
      " <code>" + esc(ch.name) + "</code>: " + esc(checkDetail(ch.detail)) + "</span>")
    .join("");
  $("expDetail").hidden = false;
}

function selectExperiment(i) {
  const c = EXPERIMENTS[i];
  if (!c) return;
  const tabs = $("expTabs");
  [...tabs.children].forEach((b, j) => {
    b.classList.toggle("active", j === i);
    b.setAttribute("aria-pressed", String(j === i));
  });
  renderExperimentCard(c);
}

async function loadExperiments() {
  const tabs = $("expTabs");
  if (!tabs) return;
  let data;
  try {
    data = await (await fetch(EP.experiments)).json();
  } catch (e) {
    tabs.textContent = D.eUnavailable;
    return;
  }
  EXPERIMENTS = data.experiments || [];
  tabs.innerHTML = "";
  EXPERIMENTS.forEach((c, i) => {
    const b = document.createElement("button");
    b.className = "exp-tab";
    b.type = "button";
    b.textContent = c.name;
    b.title = c.title || c.name;
    b.addEventListener("click", () => selectExperiment(i));
    tabs.appendChild(b);
  });
  if (EXPERIMENTS.length) selectExperiment(0);
  else tabs.textContent = D.eUnavailable;
}

async function loadHistory() {
  const body = $("histBody");
  if (!body) return;
  let data;
  try {
    data = await (await fetch(EP.metricsHistory)).json();
  } catch (e) {
    body.innerHTML = "<tr><td colspan='8'>" + esc(D.hUnavailable) + "</td></tr>";
    return;
  }
  const rows = data.history || [];
  if (!rows.length) {
    body.innerHTML = "<tr><td colspan='8'><small style='color:var(--muted)'>" + esc(D.hEmpty) + "</small></td></tr>";
    return;
  }
  body.innerHTML = "";
  rows.forEach((r) => {
    const tr = document.createElement("tr");
    const ok = r.reproducible;
    tr.innerHTML =
      "<td class='num'>" + esc(r.recorded_at || "\\u2014") + "</td>" +
      "<td>" + esc(r.experiment) + "</td>" +
      "<td class='num'>" + pct(r.coverage) + "</td>" +
      "<td class='num'>" + usdSmart(r.routed_usd) + "</td>" +
      "<td class='num'>" + pct(r.delta_pct) + "</td>" +
      "<td class='num'>" + usdSmart(r.ensemble_tax_usd) + "</td>" +
      "<td class='num'>" + (r.tax_ratio > 0 ? Number(r.tax_ratio).toFixed(1) + "\\u00d7" : "—") + "</td>" +
      "<td class='hstate " + (ok ? "pass" : "fail") + "'>" + esc(ok ? D.hPass : D.hFail) + "</td>";
    body.appendChild(tr);
  });
}

function showReplay(ready) {
  ["replayPanel", "trace-details", "strategyDetails", "strategyJump", "breakdown"].forEach((id) => {
    $(id).hidden = !ready;
  });
  $("arenaPanel").open = !ready;
  if (!ready) $("journeyPanel").hidden = true;
}

async function runReplay() {
  if (running) return;
  running = true;
  const btn = $("run");
  btn.disabled = true;
  $("synth").disabled = true;
  $("journeyPanel").hidden = true;
  $("progress").textContent = D.progRouting;
  try {
    $("traceBody").innerHTML = "";
    const synth = $("synth").checked;
    let data;
    try {
      const response = await fetch(EP.replay(synth));
      if (!response.ok) throw new Error();
      data = await response.json();
    } catch (e) {
      showReplay(false);
      $("progress").textContent = D.progError;
      return;
    }
    const s = data.summary;
    const before = s.baseline_total_usd, after = s.total_cost_usd;

    // fill aggregates + the 3-way strategy comparison immediately
    renderAggregation(s);
    renderStrategies(s);
    renderFrontier(s);
    renderSpotlight(s.spotlight);
    loadDecisions(data.traces);

    // The headline projects only the chosen attempts, never the total spend
    // of running every check, retry and comparison.
    const byModel = (s.breakdown && s.breakdown.by_model) || {};
    const top = MODEL_ORDER[MODEL_ORDER.length - 1];
    $("replayCost").textContent = usd(after);
    $("baselineCost").textContent = usd(before);
    $("savedPct").textContent = pct(s.delta_pct);
    $("savedAbs").textContent = mfmt(D.heroSub, {
      topN: byModel[top] ? byModel[top].tasks : 0, tasks: s.tasks, top,
      accepted: s.accepted,
    });
    const attempts = data.traces.flatMap((t) => t.attempts);
    $("excludedCost").textContent = attempts.length && attempts.every((a) => Number.isFinite(a.signals?.cost_usd))
      ? mfmt(D.allAttempts, { n: attempts.length, usd: usd(attempts.reduce((sum, a) => sum + a.signals.cost_usd, 0)) })
      : D.attemptsUnavailable;
    showReplay(true);

    // animate the per-task trace, accumulating the mix cost against the premium scale
    const body = $("traceBody");
    const step = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : (data.traces.length > 30 ? 12 : 260);
    let acc = 0;
    for (let i = 0; i < data.traces.length; i++) {
      const t = data.traces[i];
      acc += Number(t.cost_usd || 0);
      const tr = document.createElement("tr");
      const meta = MODEL_META[t.chosen];
      const chosenTitle = meta ? (meta.tier + ": " + meta.role) : "";
      tr.innerHTML =
        "<td><button type='button' data-trace='" + i + "'>" + esc(t.task_id) + "</button></td>" +
        "<td>" + esc(t.class) + "</td>" +
        "<td class='mode-" + esc(t.mode) + "'>" + esc(t.mode) + "</td>" +
        "<td title='" + esc(chosenTitle) + "'>" + esc(t.chosen || "—") + "</td>" +
        "<td><span class='pill reason-" + esc(t.reason) + "'>" + esc(t.reason) + "</span></td>" +
        "<td>" + usdAvg(t.cost_usd) + "</td>";
      body.appendChild(tr);
      $("afterVal").textContent = usd(acc);
      $("afterBar").style.width = (100 * acc / (before || 1)).toFixed(2) + "%";
      if (step && (step > 20 || i % 5 === 0)) {
        $("progress").textContent = mfmt(D.progRouted, { i: i + 1, n: data.traces.length });
        await sleep(step);
      }
    }
    $("afterVal").textContent = usd(after);
    $("afterBar").style.width = (100 * after / (before || 1)).toFixed(2) + "%";
    $("progress").textContent = mfmt(D.progDone, { n: s.tasks });
    if (s.coverage >= 1) revealJourney(s);
  } finally {
    running = false;
    btn.disabled = false;
    $("synth").disabled = false;
  }
}

// Fresh-clone success screen (BOLT-03E): revealed only after the offline replay
// completes — never before a PASS. Rendered from the sealed snapshot (task count
// from this run); the honesty label stays measured=false because nothing here is
// a live call. The Star CTA is a plain link; the app never stars the repo.
function revealJourney(s) {
  const panel = $("journeyPanel");
  if (!panel) return;
  const tasks = (s && typeof s.tasks === "number") ? s.tasks : null;
  $("journeyVerdict").textContent = D.journeyVerdict;
  $("journeyMeta").innerHTML = mfmt(D.journeyMeta, {
    tasks: (tasks === null ? "\\u2014" : String(tasks)),
  });
  panel.hidden = false;
}


function fleetFill(sel, models, current) {
  sel.innerHTML = "";
  for (const m of models) {
    const o = document.createElement("option");
    o.value = m.name;
    o.textContent = m.name + "  (" + m.deployment + ")";
    if (m.name === current) o.selected = true;
    sel.appendChild(o);
  }
}

async function loadFleet() {
  if (!EP.fleet) return;
  let d;
  try {
    const r = await fetch(EP.fleet);
    if (!r.ok) return;
    d = await r.json();
  } catch (e) {
    return;  // no live server (e.g. static export) — leave panel hidden
  }
  if (!d || !Array.isArray(d.models) || !d.models.length) return;
  FLEET = d;
  $("fleetPanel").hidden = false;
  const src = String(d.source || "").split("/").slice(-1)[0] || "default";
  $("fleetMeta").textContent = mfmt(D.setMeta, { n: d.models.length, source: src });
  const cat = $("fleetCatalog");
  cat.innerHTML = "";
  for (const m of d.models) {
    const row = document.createElement("div");
    row.className = "catrow";
    row.innerHTML =
      "<div class='h'><span class='name'>" + esc(m.name) + "</span>" +
      "<span class='tiertag'>" + esc(m.tier || "") + "</span></div>" +
      "<div class='role'>" + esc(m.label || "") + "</div>" +
      "<div class='rw'>deployment: " + esc(m.deployment) +
      " \\u00b7 provider: " + esc(m.provider || "openai") +
      " \\u00b7 roles: " + esc((m.roles || []).join(", ")) + "</div>";
    cat.appendChild(row);
  }
  const slate = d.slate || {};
  fleetFill($("selRouter"), d.models, slate.router);
  fleetFill($("selCheapest"), d.models, slate.cheapest);
  fleetFill($("selPremium"), d.models, slate.premium);
  const ens = $("fleetEnsemble");
  ens.innerHTML = "";
  const chosen = new Set(slate.ensemble || []);
  for (const m of d.models) {
    const lab = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = m.name;
    cb.checked = chosen.has(m.name);
    lab.appendChild(cb);
    lab.appendChild(document.createTextNode(m.name));
    ens.appendChild(lab);
  }
}

function fleetSelectedEnsemble() {
  return Array.from($("fleetEnsemble").querySelectorAll("input:checked")).map((c) => c.value);
}

async function runFleet() {
  if (!EP.fleetRun) return;
  const btn = $("fleetRun");
  btn.disabled = true;
  btn.textContent = "loading\\u2026";
  try {
    const roles = {
      router: $("selRouter").value,
      cheapest: $("selCheapest").value,
      premium: $("selPremium").value,
      ensemble: fleetSelectedEnsemble(),
    };
    const resp = await fetch(EP.fleetRun, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ roles }),
    });
    const d = await resp.json();
    if (!resp.ok) {
      $("fleetResult").hidden = false;
      $("fleetArms").innerHTML = "";
      $("fleetLabels").innerHTML = "";
      $("fleetRouterMix").textContent = "\\u2014";
      $("fleetLive").textContent = "\\u2014";
      $("fleetNote").textContent = d.error || D.setRunFailed;
      return;
    }
    renderFleetRun(d);
  } finally {
    btn.disabled = false;
    btn.textContent = D.setRunBtn;
  }
}

function renderFleetRun(d) {
  $("fleetResult").hidden = false;
  const rep = d.report || {};
  const arms = rep.arm_totals || {};
  // Fail closed: without an explicit disclosure the router arm is treated as
  // pricing-incomplete and no savings figure is rendered.
  const disc = rep.router_cost_disclosure || {
    annotation_available: false,
    savings_claim_allowed: false,
    affected_arms: ["router"],
    label: "pricing annotation unavailable",
    short: "Model Router cost is withheld because its pricing note couldn't be loaded.",
    withheld: "withheld"
  };
  const affected = new Set(disc.affected_arms || ["router"]);
  const host = $("fleetArms");
  host.innerHTML = "";
  for (const k of ["cheapest", "ensemble", "premium", "router"]) {
    const a = arms[k];
    if (!a) continue;
    const div = document.createElement("div");
    div.className = "fleet-arm" + (k === "router" ? " router" : "");
    const hit = affected.has(k);
    // Fail closed: an affected amount is shown only when a verified annotation
    // vouches for the artifact it came from. Otherwise the figure is withheld.
    const vouched = disc.annotation_available === true;
    const shown = (hit && (!vouched || a.total_cost_usd == null || a.cost_withheld === true))
      ? (disc.withheld || "withheld")
      : usdSmart(a.total_cost_usd);
    div.innerHTML =
      "<div class='k'>" + esc(k) + "</div>" +
      "<div class='v'>" + esc(shown) + (hit ? "\\u2020" : "") + "</div>" +
      "<div class='k'>" + Math.round(a.avg_latency_ms) + " ms avg</div>";
    host.appendChild(div);
  }
  const lab = rep.labels || {};
  const savings = rep.router_vs_premium_savings_pct;
  const claimable = disc.savings_claim_allowed === true && savings != null;
  const lb = $("fleetLabels");
  lb.innerHTML = "";
  const badges = [
    ["measured", String(lab.measured)],
    ["provenance", lab.provenance || "\\u2014"],
    ["cost_basis", lab.cost_basis || "\\u2014"],
    ["router vs premium", (claimable ? savings + "%" : (disc.withheld || "withheld"))],
  ];
  for (const [k, v] of badges) {
    const c = document.createElement("span");
    c.className = "chip";
    c.innerHTML = "<small>" + esc(k) + "</small> <b>" + esc(v) + "</b>";
    lb.appendChild(c);
  }
  const mix = rep.router_model_mix || {};
  const mixStr = Object.entries(mix).map(([m, n]) => m + "\\u00d7" + n).join(", ");
  $("fleetRouterMix").textContent = mixStr ? mfmt(D.setPicked, { mix: mixStr }) : "\\u2014";
  $("fleetLive").textContent = d.live_command || "\\u2014";
  $("fleetNote").textContent = "\\u2020 " + (disc.short || "") + " " + (d.note || "");
}

// -- live cockpit (Phase C) --------------------------------------------------
// Revealed only when the page URL carries cockpit=1 AND a session token, which
// only `cost-router dashboard --live` prints to the console. The public/static
// build never carries cockpit=1, so this panel and its /cockpit/* routes stay
// dark and no live surface ships (D10 parity: one UI, one mode flag).
let COCKPIT = null;
let CK_TIMER = null;
function ckUrl(path) {
  const sep = path.indexOf("?") >= 0 ? "&" : "?";
  return path + sep + "token=" + encodeURIComponent(COCKPIT.token);
}
function ckRow(k, v) {
  return "<div class='kv'><span class='k'>" + esc(k) + "</span><span class='v'>" + esc(v) + "</span></div>";
}
async function loadCockpitStatus() {
  try {
    const d = await (await fetch(ckUrl("/cockpit/status"))).json();
    COCKPIT.planBound = !!d.plan_bound;
    COCKPIT.planHash = d.plan_hash || null;
    const f = d.foundry || {};
    let html = ckRow("endpoint", f.endpoint || "\\u2014") +
      ckRow("sign-in method", f.auth_method || "\\u2014") +
      ckRow("settings complete", String(f.credentialed)) +
      ckRow("deployment", f.deployment || "\\u2014") +
      ckRow("API version", f.api_version || "\\u2014") +
      ckRow("pricing file (environment)", f.pricing_path || "\\u2014") +
      ckRow("measured", String(d.measured));
    const miss = f.missing || [];
    if (miss.length) {
      html += "<div class='miss'>Missing settings: " + esc(miss.join(", ")) +
        ". Add them to .env, then run `az login`.</div>";
    }
    $("ckStatus").innerHTML = html;
  } catch (e) {
    $("ckStatus").innerHTML = "<div class='foot'>Couldn't load the connection status.</div>";
  }
}
async function loadCockpitPlan() {
  // The approval preview: planned_cells + a base..max transport-attempts RANGE
  // (never "exactly N"), bound to the one server-side plan_hash.
  try {
    const d = await (await fetch(ckUrl("/cockpit/preview"))).json();
    if (d.error) { $("ckPlan").innerHTML = "<div class='foot'>" + esc(d.error) + "</div>"; return; }
    COCKPIT.planHash = d.plan_hash || COCKPIT.planHash;
    $("ckPlan").innerHTML =
      ckRow("plan_hash", d.plan_hash || "\\u2014") +
      ckRow("planned cells", String(d.planned_cells != null ? d.planned_cells : "\\u2014")) +
      ckRow("transport attempts / cell",
        (d.base_transport_attempts != null ? d.base_transport_attempts : "?") +
        " to " + (d.max_transport_attempts != null ? d.max_transport_attempts : "?") +
        ", depending on retries") +
      ckRow("budget", d.budget_usd != null ? usdSmart(d.budget_usd) : "\\u2014");
  } catch (e) {
    $("ckPlan").innerHTML = "<div class='foot'>Couldn't load the run plan. Start the dashboard with --config to use one.</div>";
  }
}
async function loadCockpitCatalog() {
  try {
    const d = await (await fetch(ckUrl("/cockpit/catalog?n=1"))).json();
    if (d.error) { $("ckCatalog").innerHTML = "<div class='foot'>" + esc(d.error) + "</div>"; return; }
    let html = "";
    for (const t of (d.tasks || [])) {
      const prompt = String(t.user_prompt || t.prompt || "").slice(0, 160);
      const va = t.validation ? ("check: " + JSON.stringify(t.validation)) : "not graded";
      html += "<div class='ck-task'><span class='id'>" + esc(t.task_id) + "</span>" +
        "<span class='cl'>" + esc(t.class || "") + "</span>" +
        "<div class='pr'>" + esc(prompt) + "</div>" +
        "<div class='va'>" + esc(va) + "</div></div>";
    }
    const est = d.estimate || {};
    if (est.est_total_usd != null) {
      html += "<div class='cls'>Dry-run estimate, no calls made</div>" +
        ckRow("tasks \\u00d7 candidates \\u00d7 repeats",
          est.tasks + " \\u00d7 " + est.candidates + " \\u00d7 " + est.n +
          " = " + est.calls + " calls") +
        ckRow("projected cost", usdSmart(est.est_total_usd));
    }
    $("ckCatalog").innerHTML = html || "<div class='foot'>This plan has no tasks with prompts.</div>";
  } catch (e) {
    $("ckCatalog").innerHTML = "<div class='foot'>Couldn't load the prompts.</div>";
  }
}
function ckNewIdemKey() {
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  return "ck-" + Date.now() + "-" + Math.random().toString(16).slice(2);
}
async function runCockpit() {
  const btn = $("ckRunBtn");
  const budget = parseFloat($("ckBudget").value);
  const approve = $("ckApprove").checked;
  btn.disabled = true;
  btn.textContent = "requesting\\u2026";
  // A fresh idempotency key per approved click; the server dedupes retries and
  // refuses a concurrent run via its active-run lock.
  COCKPIT.idemKey = ckNewIdemKey();
  COCKPIT.runId = null;
  try {
    const resp = await fetch(ckUrl("/cockpit/run"), {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        approve: approve,
        plan_hash: COCKPIT.planHash,
        idempotency_key: COCKPIT.idemKey,
        budget_usd: isNaN(budget) ? null : budget,
      }),
    });
    const d = await resp.json();
    if (!d.ran) {
      $("ckGate").textContent = "\\u26A0 " + (d.reason || d.error || "The run was refused.");
      return;
    }
    // The start response never claims measured=true — only a verified replay does.
    COCKPIT.runId = d.run_id;
    $("ckGate").textContent = "Run " + d.run_id +
      " started. It stays measured=false until it finishes and its saved record replays to the same result.";
    $("ckProgress").hidden = false;
    pollCockpitProgress(d.run_id, d.run_id);
  } catch (e) {
    $("ckGate").textContent = "The run request failed.";
  } finally {
    btn.disabled = false;
    btn.textContent = "approve & run";
  }
}
async function abortCockpit() {
  if (!COCKPIT.runId) return;
  const btn = $("ckAbortBtn");
  btn.disabled = true;
  btn.textContent = "aborting\\u2026";
  try {
    const d = await (await fetch(ckUrl("/cockpit/abort"), {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ run_id: COCKPIT.runId }),
    })).json();
    const flight = d.any_in_flight ? " A request that was already sent may still finish and be billed." : "";
    $("ckGate").textContent = "Abort status: " + (d.status || "requested") + "." + flight;
  } catch (e) {
    $("ckGate").textContent = "The abort request failed.";
  } finally {
    btn.disabled = false;
    btn.textContent = "abort run";
  }
}
const CK_TERMINAL = ["complete", "partial", "failed", "aborted", "replay_verified", "replay_failed"];
function renderCockpitProgress(p) {
  const total = p.cells_total || 0;
  const done = p.cells_done || 0;
  const spent = p.running_cost_usd || 0;
  const budget = p.budget_usd;
  const bar = $("ckGaugeBar");
  const spendFrac = budget ? Math.min(spent / budget, 1) : (total ? done / total : 0);
  bar.style.width = (spendFrac * 100).toFixed(1) + "%";
  bar.className = (budget && spent >= budget) ? "over" : "";
  const exposure = p.unreconciled_exposure_usd
    ? ", plus up to " + usdSmart(p.unreconciled_exposure_usd) + " for requests without a reply" : "";
  $("ckProgressText").textContent =
    done + "/" + total + " cells, " + usdSmart(spent) +
    (budget != null ? " of the " + usdSmart(budget) + " budget" : " spent") + exposure +
    (p.state ? ", " + p.state : "") +
    (p.stopped_reason ? ", " + p.stopped_reason : "");
  // The abort control is live only while the run can still be cancelled.
  const abortBtn = $("ckAbortBtn");
  if (abortBtn) abortBtn.hidden = !p.abort_available;
}
async function pollCockpitProgress(runId, snapRef) {
  if (CK_TIMER) clearInterval(CK_TIMER);
  CK_TIMER = setInterval(async () => {
    try {
      const d = await (await fetch(ckUrl("/cockpit/progress?run=" + encodeURIComponent(runId)))).json();
      const p = d.progress;
      if (!p) return;
      renderCockpitProgress(p);
      if (CK_TERMINAL.indexOf(p.state) >= 0) {
        clearInterval(CK_TIMER);
        CK_TIMER = null;
        const abortBtn = $("ckAbortBtn");
        if (abortBtn) abortBtn.hidden = true;
        loadCockpitSnapshot(snapRef);
      }
    } catch (e) { /* transient — keep polling */ }
  }, 1000);
}
async function loadCockpitSnapshot(run) {
  try {
    const d = await (await fetch(ckUrl("/cockpit/snapshot?run=" + encodeURIComponent(run)))).json();
    $("ckSnapshot").hidden = false;
    if (d.error) { $("ckSnapshotBody").innerHTML = "<div class='foot'>" + esc(d.error) + "</div>"; return; }
    let html =
      ckRow("run", d.run) +
      ckRow("state", d.state || "\\u2014") +
      ckRow("replay ok", String(d.ok)) +
      ckRow("summary matches", String(d.summary_matches)) +
      ckRow("measured", String(d.measured));
    // 03Z-b: an unverified replay withholds the cost amount itself.
    if (d.cost_withheld) {
      html += "<div class='miss'>Cost and savings are withheld because the saved record " +
        "didn't replay to the same result.</div>";
    }
    $("ckSnapshotBody").innerHTML = html;
  } catch (e) {
    $("ckSnapshotBody").innerHTML = "<div class='foot'>Couldn't load the saved record.</div>";
  }
}
function initCockpit() {
  if (window.__ENDPOINTS__) return;  // Never offer a live panel on a static export.
  const q = new URLSearchParams(window.location.search);
  if (q.get("cockpit") !== "1" || !q.get("token")) return;  // public build stays dark
  COCKPIT = { token: q.get("token"), planHash: null, runId: null };
  $("cockpitPanel").hidden = false;
  $("ckMode").textContent = "(localhost only, session token required)";
  $("ckRunBtn").addEventListener("click", runCockpit);
  const abortBtn = $("ckAbortBtn");
  if (abortBtn) { abortBtn.hidden = true; abortBtn.addEventListener("click", abortCockpit); }
  loadCockpitStatus();
  loadCockpitPlan();
  loadCockpitCatalog();
}

// ===== Measured track — sealed 03D snapshot (static-demo tab) =====
// Read-only render of the masked published.json bundle: aggregates only, no
// prompts/responses, no endpoint or tenant ids. No live calls happen here. In
// the live service EP.measured is undefined, so the tab bar stays hidden and
// the dashboard is exactly the single offline view it has always been.
const M_BUDGET = "$20.00";   // prereg hard cap (benchmarks/original-coding/prereg-03d*, budget_usd 20.00)
const M_COLORS = {
  "grok-4-1-fast-reasoning": "var(--green)",
  "gpt-5.6-sol": "var(--purple)",
  "gpt-5": "var(--blue)",
  "gpt-5.5": "var(--cyan)",
  "gpt-5.4": "var(--amber)",
};
const M_ARMS = [
  { arm: "router-cost",     dep: "model-router-cost" },
  { arm: "router-balanced", dep: "model-router" },
  { arm: "router-quality",  dep: "model-router-quality" },
  { arm: "direct-premium",  dep: "gpt-5.6-sol" },
];
const M_STR = __MEASURED_JSON__;
const D = __DYNAMIC_JSON__;
function mfmt(tpl, v) {
  return String(tpl).replace(/\\{(\\w+)\\}/g, function (_, k) { return (k in v) ? v[k] : ""; });
}
function mPct2(x) { return (Number(x) * 100).toFixed(2) + "%"; }

// This view describes one complete, published experiment. Do not turn an
// unavailable, partial or unpriced snapshot into a zero-cost measurement.
function measuredAvailable(d) {
  const r = d?.result;
  return d?.labels?.measured === true && !d.labels.partial && !d.partial &&
    typeof d.captured_at === "string" && d.n > 0 && d.provenance?.replay_ok &&
    d.provenance.summary_matches && r?.cost?.cost_complete && Number.isFinite(r.cost.total_usd) && r.cost.total_usd > 0 &&
    r.cost.unpriced_calls === 0 && Number.isFinite(r.grading?.coverage) &&
    r.grading.graded_cells > 0 && r.grading.planned_cells >= r.grading.graded_cells &&
    Array.isArray(r.failures_detail) && r.failures_detail.every((f) => f?.task_id && f.arm && f.fail_reason === "timeout") &&
    r.failures_detail.length === r.grading.planned_cells - r.grading.graded_cells &&
    M_ARMS.every(({ arm, dep }) => {
      const c = r.cost.by_candidate?.[dep], q = r.quality?.by_candidate?.[dep], cv = r.coverage_by_arm?.[dep];
      return c?.cost_complete && Number.isFinite(c.total_usd) && c.total_usd > 0 && Number.isFinite(q?.pass_rate) &&
        Number.isFinite(q.cost_per_pass_usd) && q.tasks_passed > 0 && q.tasks_planned >= q.tasks_passed &&
        Number.isFinite(cv?.coverage) && cv.graded > 0 && cv.planned >= cv.graded &&
        r.failures_detail.filter((f) => f.arm === arm && f.deployment === dep).length === cv.planned - cv.graded &&
        Object.values(r.backends?.[dep] || {}).reduce((sum, n) => sum + n, 0) === cv.graded;
    });
}

function renderMeasured(d) {
  const t = M_STR;
  const R = d.result;
  const byC = R.cost.by_candidate, byQ = R.quality.by_candidate;
  const covA = R.coverage_by_arm, backends = R.backends;
  $("mEyebrow").textContent = mfmt(t.eyebrow, { date: d.captured_at.slice(0, 10) });
  $("mTitle").textContent = t.title;
  $("mArmKey").innerHTML = t.armKey;
  $("mSub").textContent = t.sub;
  const labels = [
    mfmt(t.lblSpend, { spend: usd(R.cost.total_usd), cap: M_BUDGET }),
    mfmt(t.lblCoverage, { graded: R.grading.graded_cells, planned: R.grading.planned_cells, pct: mPct2(R.grading.coverage) }),
    mfmt(t.lblTimeouts, { n: R.failures_detail.length }),
  ];
  const L = $("mLabels"); L.innerHTML = "";
  labels.forEach((s) => { const b = document.createElement("span"); b.className = "mlabel"; b.textContent = s; L.appendChild(b); });
  // Headline contrast — cheapest router arm vs direct-premium (full-precision).
  const cCost = byC["model-router-cost"].total_usd, cPrem = byC["gpt-5.6-sol"].total_usd;
  const cheaper = (1 - cCost / cPrem) * 100;
  const qPrem = byQ["gpt-5.6-sol"].pass_rate, qCostR = byQ["model-router-cost"].pass_rate;
  const gap = (qPrem - qCostR) * 100;
  $("mHead").innerHTML = mfmt(t.head, { qCost: pct(qCostR), qPrem: pct(qPrem), cheaper: cheaper.toFixed(1), gap: gap.toFixed(2) });
  $("mDomH").textContent = t.domH;
  $("mDomP").innerHTML = mfmt(t.domP, {
    qCostUsd: usdAvg(byC["model-router-quality"].total_usd), premUsd: usdAvg(cPrem),
    qQual: pct(byQ["model-router-quality"].pass_rate), premQual: pct(qPrem),
  });
  $("mDom").hidden = false;
  // Experiment setup — deployments, router-selected backends, workload, run conditions (all sealed facts).
  $("mSetupTitle").textContent = t.setupTitle;
  $("mSetupNote").textContent = t.setupNote;
  const wl = mfmt(t.workloadVal, {
    tasks: byQ["gpt-5.6-sol"].tasks_planned, arms: M_ARMS.length, n: d.n, cells: R.grading.planned_cells,
  });
  const setupRows = [
    [t.setWorkload, wl],
    [t.setRun, t.runVal],
    [t.setBackends, t.rosterEvidence],
    [t.setEvidence, t.lblReplay + " / measured=true / evidence_tier=directional / " + t.lblUnpriced + " " + R.cost.unpriced_calls],
  ];
  $("mSetup").innerHTML = setupRows.map((r) =>
    '<div class="msetrow"><div class="msetk">' + esc(r[0]) + '</div><div class="msetv">' + esc(r[1]) + '</div></div>').join("");

  // Align each requested deployment with its resolved backends and the two
  // different denominators (tasks vs graded requests). No per-prompt inference.
  $("mArmsTitle").textContent = t.armsTitle;
  $("mArmsNote").textContent = t.armsNote;
  const columns = [t.requested, t.selected, t.cCost, t.cPass, t.cPerPass, t.cCov];
  const header = columns.map((name) => "<span>" + esc(name) + "</span>").join("");
  const armRows = M_ARMS.map(({ arm, dep }) => {
    const c = byC[dep], q = byQ[dep], cv = covA[dep];
    const selected = Object.entries(backends[dep]).sort((a, b) => b[1] - a[1])
      .map(([model, n]) => "<div class='backend'><code>" + esc(model) + "</code><b>× " + esc(n) + "</b></div>").join("");
    const cells = [
      esc(t.armLbl[arm]) + "<small><code>" + esc(dep) + "</code></small>",
      selected,
      usdAvg(c.total_usd),
      esc(q.tasks_passed) + "/" + esc(q.tasks_planned) + "<small>" + pct(q.pass_rate) + "</small>",
      usdAvg(q.cost_per_pass_usd),
      esc(cv.graded) + "/" + esc(cv.planned) + "<small>" + pct(cv.coverage) + "</small>",
    ];
    return "<dl class='marm'>" + cells.map((value, i) =>
      "<div><dt>" + esc(columns[i]) + "</dt><dd>" + value + "</dd></div>").join("") + "</dl>";
  });
  $("mArms").innerHTML = "<div class='armcols' aria-hidden='true'>" + header + "</div>" + armRows.join("");
  // Backend distribution — per-arm stacked bar over graded cells.
  $("mBackTitle").textContent = t.backTitle;
  $("mBackNote").textContent = t.backNote;
  const B = $("mBack"); B.innerHTML = "";
  M_ARMS.forEach((a) => {
    const dist = backends[a.dep];
    const models = Object.keys(dist);
    const total = covA[a.dep].graded;
    let segs = "", leg = "";
    models.forEach((m) => {
      const col = M_COLORS[m] || "var(--muted)";
      const p = (dist[m] / total) * 100;
      segs += '<span style="width:' + p.toFixed(1) + '%;background:' + col + '"></span>';
      leg += '<span><span class="sw" style="background:' + col + '"></span>' + esc(m) + ' ' + esc(dist[m]) + ' (' + p.toFixed(1) + '%)</span>';
    });
    const row = document.createElement("div");
    row.className = "mbackrow";
    row.innerHTML =
      '<div class="bl"><span class="an">' + esc(t.armLbl[a.arm]) + '</span><span>' + esc(mfmt(t.cells, { n: total })) + '</span></div>' +
      '<div class="mbar">' + segs + '</div>' +
      '<div class="mbleg">' + leg + '</div>';
    B.appendChild(row);
  });
  // 11 timeout cells — aggregated from failures_detail, never hidden.
  $("mToTitle").textContent = mfmt(t.toTitle, { n: R.failures_detail.length });
  $("mToNote").textContent = t.toNote;
  const fd = R.failures_detail || [];
  const byTask = {};
  fd.forEach((f) => { byTask[f.task_id] = (byTask[f.task_id] || 0) + 1; });
  const byArm = {};
  fd.forEach((f) => { byArm[f.arm] = (byArm[f.arm] || 0) + 1; });
  let timeouts = "";
  M_ARMS.forEach((a) => {
    const n = byArm[a.arm] || 0;
    timeouts += '<tr><td>' + esc(t.armLbl[a.arm]) + '</td><td class="n' + (n === 0 ? " z" : "") + '">' + n + '</td></tr>';
  });
  let taskRows = "";
  Object.keys(byTask).sort((x, y) => byTask[y] - byTask[x]).forEach((k) => {
    taskRows += '<tr><td>' + esc(k) + '</td><td class="n">' + byTask[k] + '</td></tr>';
  });
  $("mTo").innerHTML =
    '<table class="mtable"><thead><tr><th>' + esc(t.toByArm) + '</th><th class="n">' + esc(t.toN) + '</th></tr></thead><tbody>' + timeouts + '</tbody></table>' +
    '<table class="mtable"><thead><tr><th>' + esc(t.toByTask) + '</th><th class="n">' + esc(t.toN) + '</th></tr></thead><tbody>' + taskRows + '</tbody></table>';
  // Limits.
  $("mLimTitle").textContent = t.limTitle;
  const LI = $("mLimits"); LI.innerHTML = "";
  t.limits.forEach((s) => { const li = document.createElement("li"); li.innerHTML = s; LI.appendChild(li); });
  $("mCaveat").textContent = t.caveat;
  $("mCaveatLink").textContent = t.caveatLink;
}
async function initMeasuredTab() {
  if (!EP.measured) return;
  const q = new URLSearchParams(window.location.search);
  const initial = q.get("view") === "measured" || q.get("measured") === "1";
  const status = $("measuredStatus");
  if (initial) {
    $("tabpanelOffline").hidden = true;
    status.textContent = M_STR.loading;
    status.hidden = false;
  }
  let snapshot;
  try {
    const response = await fetch(EP.measured);
    if (!response.ok) throw new Error();
    snapshot = await response.json();
    if (!measuredAvailable(snapshot)) throw new Error();
  } catch (e) {
    $("tabpanelOffline").hidden = false;
    status.textContent = M_STR.unavailable;
    status.hidden = false;
    return;
  }

  const tabs = [$("tabOffline"), $("tabMeasured")];
  const other = $("localeSwitch");
  const otherPath = other && other.getAttribute("href");
  function select(measured, updateUrl) {
    if (measured && snapshot) {
      renderMeasured(snapshot);
      snapshot = null;
    }
    $("tabpanelOffline").hidden = measured;
    $("tabpanelMeasured").hidden = !measured;
    tabs.forEach((tab, index) => {
      const active = index === Number(measured);
      tab.tabIndex = active ? 0 : -1;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    if (updateUrl) {
      q.delete("measured");
      if (measured) q.set("view", "measured");
      else q.delete("view");
      const search = q.toString();
      window.history.replaceState(null, "", window.location.pathname + (search ? "?" + search : ""));
    }
    // Carry only the active public view across languages, never arbitrary query parameters.
    if (otherPath) {
      const auto = q.get("run") === "1" || q.has("autorun");
      other.href = otherPath + (measured ? "?view=measured" : auto ? "?run=1" : "");
    }
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => select(index === 1, true));
    tab.addEventListener("keydown", (e) => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
      e.preventDefault();
      const next = e.key === "Home" ? 0 : e.key === "End" ? 1 : 1 - index;
      select(next === 1, true);
      tabs[next].focus();
    });
  });
  select(initial, false);
  status.hidden = true;
  $("tabbar").hidden = false;
}

async function loadCliff() {
  try {
    const reg = await (await fetch(EP.regression)).json();
    renderCliff(reg);
  } catch (e) { /* Independent policy comparison: stay hidden when unavailable. */ }
}

$("run").addEventListener("click", runReplay);
$("synth").addEventListener("change", () => {
  showReplay(false);
  $("progress").textContent = $("synth").checked ? D.fullWorkload : D.sampleWorkload;
});
$("tracePick").addEventListener("change", (e) => showDecision(Number(e.target.value)));
$("traceBody").addEventListener("click", (e) => {
  const button = e.target.closest("[data-trace]");
  if (!button) return;
  showDecision(Number(button.dataset.trace));
  $("tracePick").focus();
  $("decisionPanel").scrollIntoView({ block: "center" });
});
document.querySelectorAll(".jump a, #ctaTrace").forEach((link) => {
  link.addEventListener("click", () => {
    const target = $(link.hash.slice(1));
    if (target && target.tagName === "DETAILS") target.open = true;
  });
});
$("fleetRun").addEventListener("click", runFleet);
loadHealth();
loadArena();
loadFleet();
initCockpit();
loadExperiments();
loadHistory();
loadCliff();
loadSweep();
initMeasuredTab();
$("run").disabled = true;
loadPolicy().then(() => {
  $("run").disabled = false;
  // Hero mode (cost-router hero --serve) opens the dashboard with ?run=1 so the
  // before/after animates on load — no click needed. Policy must load first so
  // MODEL_ORDER is populated before the replay renders.
  const q = new URLSearchParams(window.location.search);
  if (q.get("run") === "1" || q.has("autorun")) runReplay();
}).catch(() => {
  $("progress").textContent = D.policyError;
  $("policy").textContent = D.policyError;
  $("catalog").textContent = D.policyError;
});
</script>
</body>
</html>
"""

import json as _json  # noqa: E402

from .demo_i18n import dynamic_payload, measured_payload, render_demo_prose  # noqa: E402


def render_dashboard(locale: str = "en") -> str:
    """Render the dashboard HTML for ``locale`` (``en`` or ``ko``).

    Resolves the per-locale prose markers in :data:`DASHBOARD_TEMPLATE` and
    inlines the matching measured-tab payload in place of the
    ``__MEASURED_JSON__`` placeholder, so a single served ``<script>`` carries
    exactly one locale's measured strings (no cross-locale leak, no extra
    script block).
    """
    def _inline(obj: object) -> str:
        return _json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    template = DASHBOARD_TEMPLATE.replace("__MEASURED_JSON__", _inline(measured_payload(locale)))
    template = template.replace("__DYNAMIC_JSON__", _inline(dynamic_payload(locale)))
    return render_demo_prose(template, locale)


DASHBOARD_HTML = render_dashboard("en")
