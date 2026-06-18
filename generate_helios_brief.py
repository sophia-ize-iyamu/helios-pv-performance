"""
Render Helios's brief in the portfolio house style (cipher/cadence/cornerstone): A4 HTML with Source
Serif / gold, a meta-row, narrative sections, embedded SVG figures, a researched + cited method note.
Numbers come from the engine (helios.py). Rendered to PDF via headless Edge.
"""
import os, subprocess, time
import helios as H

HERE = os.path.dirname(os.path.abspath(__file__))
BRIEFS = os.path.abspath(os.path.join(HERE, "..", "assets", "briefs"))
os.makedirs(BRIEFS, exist_ok=True)
HTMLP = os.path.join(HERE, "helios.html")
PDF = os.path.join(BRIEFS, "Helios_PV_Performance_SI.pdf")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

A = H.A
M = H.model(A)
CT = H.capacity_test(A, M, H.MEAS)
FV = H.fleet_view(A, M, H.FLEET)
cum = [v for (_, v, _) in M["waterfall"]]            # cumulative energy at each stage (kWh)
steps = M["waterfall"]                                # (label, energy, loss-frac)
ac_gwh = M["ac"] / 1e6

GOLD, MUTED_RED, GREEN, WARN = "#9C7E45", "#b23a1f", "#3d7a4a", "#b36a00"


def bars(vals, labels, fmt, h=150, w=560, color=GOLD):
    mx = max(vals) * 1.18; pad_b, pad_t, pad_l = 26, 14, 6
    ch = h - pad_b - pad_t; n = len(vals); gap = (w - pad_l) / n; bw = gap * 0.5
    out = [f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    out.append(f'<line x1="{pad_l}" y1="{h-pad_b}" x2="{w}" y2="{h-pad_b}" stroke="#c0c0c4" stroke-width="0.8"/>')
    for i, v in enumerate(vals):
        x = pad_l + gap * i + (gap - bw) / 2; bh = ch * (v / mx); y = h - pad_b - bh
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{color}"/>')
        out.append(f'<text x="{x+bw/2:.1f}" y="{y-4:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="9" font-weight="700" fill="#0a0a0d">{fmt(v)}</text>')
        out.append(f'<text x="{x+bw/2:.1f}" y="{h-pad_b+13:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="9" fill="#6a6a6f">{labels[i]}</text>')
    out.append('</svg>')
    return "".join(out)


def colored_bars(vals, labels, colors, fmt, h=160, w=560):
    mx = max(vals) * 1.16; pad_b, pad_t, pad_l = 30, 14, 6
    ch = h - pad_b - pad_t; n = len(vals); gap = (w - pad_l) / n; bw = gap * 0.5
    out = [f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    out.append(f'<line x1="{pad_l}" y1="{h-pad_b}" x2="{w}" y2="{h-pad_b}" stroke="#c0c0c4" stroke-width="0.8"/>')
    for i, v in enumerate(vals):
        x = pad_l + gap * i + (gap - bw) / 2; bh = ch * (v / mx); y = h - pad_b - bh
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{colors[i]}"/>')
        out.append(f'<text x="{x+bw/2:.1f}" y="{y-4:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="9" font-weight="700" fill="#0a0a0d">{fmt(v)}</text>')
        out.append(f'<text x="{x+bw/2:.1f}" y="{h-pad_b+13:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="8.5" fill="#6a6a6f">{labels[i]}</text>')
    out.append('</svg>')
    return "".join(out)


def waterfall(h=200, w=560):
    """Floating-bar energy waterfall from ideal energy down to delivered AC."""
    labels = ["Ideal", "Temp", "Soiling+DC", "Clip", "Inverter", "Avail", "Delivered"]
    mx = cum[0] * 1.06; pad_b, pad_t, pad_l = 32, 16, 6
    ch = h - pad_b - pad_t; n = 7; gap = (w - pad_l) / n; bw = gap * 0.56
    def yv(v): return pad_t + ch * (1 - v / mx)
    base = h - pad_b
    out = [f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    out.append(f'<line x1="{pad_l}" y1="{base}" x2="{w}" y2="{base}" stroke="#c0c0c4" stroke-width="0.8"/>')

    def bar(i, top_y, bot_y, fill):
        x = pad_l + gap * i + (gap - bw) / 2
        out.append(f'<rect x="{x:.1f}" y="{top_y:.1f}" width="{bw:.1f}" height="{max(bot_y-top_y,1):.1f}" fill="{fill}"/>')
        return x
    # Ideal (full bar)
    x = bar(0, yv(cum[0]), base, GOLD)
    out.append(f'<text x="{x+bw/2:.1f}" y="{yv(cum[0])-4:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="8.5" font-weight="700" fill="#0a0a0d">{cum[0]/1e6:.0f}</text>')
    # Loss drops (floating)
    for i in range(1, 6):
        top, bot = cum[i - 1], cum[i]
        x = bar(i, yv(top), yv(bot), MUTED_RED)
        loss = steps[i][2]
        out.append(f'<text x="{x+bw/2:.1f}" y="{yv(bot)+11:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="8" font-weight="700" fill="{MUTED_RED}">-{loss*100:.1f}%</text>')
    # Delivered (full bar)
    x = bar(6, yv(cum[-1]), base, GREEN)
    out.append(f'<text x="{x+bw/2:.1f}" y="{yv(cum[-1])-4:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="8.5" font-weight="700" fill="#0a0a0d">{cum[-1]/1e6:.0f}</text>')
    # x labels
    for i, lb in enumerate(labels):
        x = pad_l + gap * i + gap / 2
        out.append(f'<text x="{x:.1f}" y="{base+13:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-size="8" fill="#6a6a6f">{lb}</text>')
    out.append('</svg>')
    return "".join(out)


month_fig = bars([e / 1e6 for e in M["monthly_ac"]], H.MONTHS, lambda v: f"{v:.0f}", h=110, color=GOLD)
wf_fig = waterfall(h=148)
status_color = {"OK": GREEN, "WATCH": WARN, "INVESTIGATE": MUTED_RED}
fleet_fig = colored_bars([s["pr"] * 100 for s in FV], [s["site"].split()[0] for s in FV],
                         [status_color[s["status"]] for s in FV], lambda v: f"{v:.1f}", h=78)


def loss_rows():
    return "\n".join(
        f"<tr><td>{name}</td><td>{energy/1e6:.1f} GWh</td><td>{loss:.1%}</td></tr>"
        for name, energy, loss in steps)


def fleet_rows():
    out = []
    for s in FV:
        sev = {"OK": "ok", "WATCH": "warn", "INVESTIGATE": "hi"}[s["status"]]
        out.append(f"<tr><td>{s['site']}</td><td>{s['mw']} MW</td><td>{s['pr']:.3f}</td>"
                   f"<td>{s['avail']:.1f}%</td><td class='st st--{sev}'>{s['status']}</td></tr>")
    return "\n".join(out)


CSS = """@page { size: A4; margin: 1.5cm; }
:root{--text:#1a1a1c;--muted:#6a6a6f;--rule:#c0c0c4;--rule-soft:#e0dfdb;--gold:#9C7E45;--gold-light:#D4B26B;--ink:#0a0a0d;--bg:#fff;--bg-tint:#f9f9f7;--hi:#b23a1f;--warn:#b36a00;--ok:#3d7a4a;}
*{box-sizing:border-box;} html,body{margin:0;padding:0;}
@media screen{body{background:#ececec;padding:1.5rem;} .page{background:#fff;max-width:21cm;margin:0 auto 1.5rem;padding:1.5cm;box-shadow:0 2px 8px rgba(0,0,0,.08);}}
html{font-size:11pt;} body{font-family:"Source Serif 4","Source Serif Pro",Charter,Cambria,Georgia,serif;color:var(--text);line-height:1.27;-webkit-print-color-adjust:exact;print-color-adjust:exact;}
.page{page-break-after:always;} .page:last-of-type{page-break-after:auto;}
h1,h2,h3{font-family:"Source Serif 4",Charter,Georgia,serif;color:var(--ink);font-weight:600;line-height:1.15;margin:0 0 .35em;}
h1{font-size:17pt;letter-spacing:-.02em;} h2{font-size:12pt;margin:.5em 0 .25em;padding-top:.3em;border-top:.5pt solid var(--rule-soft);}
.page>h2:first-of-type{border-top:0;padding-top:0;} h3{font-size:10.5pt;color:var(--gold);margin:.55em 0 .2em;font-style:italic;}
p{margin:0 0 .3em;} strong{color:var(--ink);font-weight:600;} em{font-style:italic;}
.eyebrow{font-family:"Inter",Helvetica,Arial,sans-serif;font-size:8.5pt;letter-spacing:.18em;text-transform:uppercase;font-weight:700;color:var(--gold);margin:0 0 .4em;}
.subhead{font-style:italic;color:var(--muted);font-size:11pt;margin:.2em 0 .35em;line-height:1.32;}
.meta-row{display:flex;flex-wrap:wrap;gap:.2cm .8cm;font-family:"Inter",sans-serif;font-size:8.5pt;color:var(--muted);border-top:.5pt solid var(--rule);border-bottom:.5pt solid var(--rule);padding:.15cm 0;margin:.2cm 0 .35cm;}
.meta-row strong{color:var(--ink);font-weight:600;}
.callout{background:var(--bg-tint);border-left:2pt solid var(--gold);padding:.22cm .4cm;margin:.25cm 0;font-size:10.5pt;}
.callout__label{font-family:"Inter",sans-serif;font-size:7.8pt;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--gold);margin:0 0 .18em;}
.callout p:last-child{margin-bottom:0;}
.figure{margin:.25cm 0;} .figure svg{display:block;max-width:100%;height:auto;}
.figure__label{font-family:"Inter",sans-serif;font-size:8pt;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--gold);margin-bottom:.12cm;}
.figure__caption{font-family:"Inter",sans-serif;font-size:8.5pt;color:var(--muted);font-style:italic;margin-top:.12cm;line-height:1.35;}
.two-col{display:grid;grid-template-columns:1.4fr 1fr;gap:.5cm;align-items:start;margin:.3cm 0;}
.kpi-mini{border:.5pt solid var(--rule);padding:.22cm .3cm;background:var(--bg-tint);margin-bottom:.22cm;}
.kpi-mini__label{font-family:"Inter",sans-serif;font-size:7.2pt;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:.04cm;}
.kpi-mini__value{font-family:"Source Serif 4",serif;font-size:14pt;font-weight:600;color:var(--ink);letter-spacing:-.01em;line-height:1;margin:.05cm 0;}
.kpi-row{display:grid;grid-template-columns:repeat(5,1fr);gap:.18cm;margin:.25cm 0;}
table.tbl{width:100%;border-collapse:collapse;font-size:9.5pt;margin:.22cm 0;}
table.tbl th,table.tbl td{border-bottom:.5pt solid var(--rule-soft);padding:.1cm .18cm;text-align:left;vertical-align:top;line-height:1.28;}
table.tbl th{font-family:"Inter",sans-serif;font-size:7.5pt;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);background:var(--bg-tint);border-bottom:.5pt solid var(--rule);}
table.tbl tbody tr:last-child td{border-bottom:.5pt solid var(--rule);} table.tbl tbody tr:nth-child(even) td{background:rgba(0,0,0,.015);}
.st{font-family:"Inter",sans-serif;font-size:8pt;font-weight:700;letter-spacing:.04em;} .st--ok{color:var(--ok);} .st--warn{color:var(--warn);} .st--hi{color:var(--hi);}
.risk{display:grid;grid-template-columns:1.0cm 1fr;gap:.25cm;border-top:.5pt solid var(--rule-soft);padding:.13cm 0;}
.risk:last-of-type{border-bottom:.5pt solid var(--rule-soft);}
.risk__sev{font-family:"Inter",sans-serif;font-size:8pt;font-weight:700;letter-spacing:.06em;text-transform:uppercase;}
.risk__sev--high{color:var(--hi);} .risk__sev--med{color:var(--warn);}
.risk__name{font-size:9.8pt;font-weight:600;color:var(--ink);margin:0 0 .05cm;line-height:1.3;} .risk__mit{font-size:9pt;margin:0;line-height:1.35;}
.pgfooter{font-family:"Inter",sans-serif;font-size:7.5pt;color:var(--muted);display:flex;justify-content:space-between;border-top:.5pt solid var(--rule-soft);padding-top:.1cm;margin-top:.25cm;letter-spacing:.04em;}
.pgfooter__brand{letter-spacing:.12em;text-transform:uppercase;font-weight:700;color:var(--ink);} @media print{.pgfooter{display:none;}}
.title-em{color:var(--gold);font-style:italic;}"""


def kpi(label, value):
    return f'<div class="kpi-mini"><div class="kpi-mini__label">{label}</div><div class="kpi-mini__value">{value}</div></div>'


HTML = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<title>Helios · PV Performance Report · Sophia Ize-Iyamu</title><style>{CSS}</style></head><body>

<div class="page">
  <p class="eyebrow">Performance Report · Utility-Scale Solar O&amp;M</p>
  <h1>Helios: operating a {A['dc_mw']:.0f} MW solar plant against its <span class="title-em">contract</span>.</h1>
  <p class="subhead">A {A['dc_mw']:.0f} MWdc single-axis-tracker plant, modeled and operated the way a performance engineer does it: an expected-energy model, the Performance Ratio and yield metrics owners and lenders track, a loss waterfall that accounts for every megawatt-hour, a capacity test that isolates excusable losses, and a fleet view that flags plants drifting below guarantee.</p>
  <div class="meta-row">
    <span><strong>Author</strong> S. Ize-Iyamu</span>
    <span><strong>Audience</strong> Asset owner &middot; O&amp;M performance team</span>
    <span><strong>Length</strong> 3 pages</span>
    <span><strong>Status</strong> Performance report</span>
    <span><strong>Targets</strong> SOLV Energy &middot; utility-scale solar O&amp;M</span>
  </div>

  <h2>The Plant</h2>
  <p><strong>A {A['dc_mw']:.0f} MWdc plant inverter-loaded to {M['p_ac']/1000:.1f} MWac ({A['dc_ac_ratio']:.2f} ILR), single-axis tracking in the US Southwest.</strong> Against a representative resource of {M['Yr']:.0f} kWh/m&sup2; of plane-of-array irradiance, the P50 model delivers <strong>{ac_gwh:.0f} GWh</strong> in year one, a specific yield of <strong>{M['spec_yield']:.0f} kWh/kWp</strong> and a <strong>{M['pr']:.1%}</strong> Performance Ratio. That model is the number the asset is judged against: the energy estimate the financing was sized on, and the baseline every month of production is measured back to.</p>
  <p>Performance engineering is the discipline of holding the plant to that model. The owner is paid for delivered energy, not sunlight; the gap between the two, temperature, soiling, clipping, inverter losses, and downtime, is the engineer's domain to measure, attribute to a cause, and act on where it is widening.</p>
  <div class="kpi-row">
    {kpi("DC capacity", f"{A['dc_mw']:.0f} MW")}
    {kpi("Specific yield", f"{M['spec_yield']:.0f}")}
    {kpi("Performance ratio", f"{M['pr']:.1%}")}
    {kpi("Capacity factor", f"{M['cf_ac']:.1%}")}
    {kpi("Annual energy", f"{ac_gwh:.0f} GWh")}
  </div>

  <h2>How Performance Is Measured</h2>
  <p>Four metrics carry the contract. <strong>Performance Ratio</strong> (IEC 61724-1) is delivered energy over what the irradiance and nameplate should have produced, the climate-neutral measure of conversion; this plant runs <strong>{M['pr']:.1%}</strong>, the shortfall dominated by desert cell temperature. <strong>Specific yield</strong> ({M['spec_yield']:.0f} kWh/kWp) normalizes energy to nameplate. <strong>Capacity factor</strong> ({M['cf_ac']:.1%} AC) measures against a 24/7 run at AC nameplate. <strong>Availability</strong> is the share of generating hours the plant could produce, the metric most inside the operator's control.</p>
  <div class="figure">
    <p class="figure__label">Figure 1 &middot; Monthly delivered energy (GWh, AC)</p>
    {month_fig}
    <p class="figure__caption">Production tracks the tracker-boosted irradiance and is pulled down in mid-summer by cell-temperature losses despite peak sun.</p>
  </div>
  <div class="callout"><p class="callout__label">The number that matters</p><p>The {M['pr']:.1%} Performance Ratio is the one figure an owner, a lender, and the O&amp;M contractor all watch: it strips out weather and plant size to ask whether the asset is converting the sun it receives as well as it should. Everything downstream, the loss waterfall, the capacity test, and the fleet ranking, exists to defend or explain that single number.</p></div>
  <div class="pgfooter"><span class="pgfooter__brand">Helios</span><span>PV Performance &middot; The Plant</span></div>
</div>

<div class="page">
  <h2>Energy Loss Accounting</h2>
  <p>The waterfall is the core of the work: from the ideal energy the irradiance and nameplate imply, it steps down through each loss to the energy delivered. From <strong>{cum[0]/1e6:.0f} GWh</strong>, cell <strong>temperature</strong> takes {steps[1][2]:.1%} (the largest, a desert signature), <strong>soiling and DC losses</strong> {steps[2][2]:.1%}, <strong>clipping</strong> {steps[3][2]:.1%} at the {A['dc_ac_ratio']:.2f} loading ratio, <strong>inverter</strong> {steps[4][2]:.1%}, and <strong>availability</strong> {steps[5][2]:.1%}, leaving <strong>{cum[-1]/1e6:.0f} GWh</strong>. Attribution turns a weak month into a work order: temperature is physics, soiling is a wash decision, availability is a tracker or inverter fix.</p>
  <div class="figure">
    <p class="figure__label">Figure 2 &middot; Energy-loss waterfall, ideal to delivered (GWh)</p>
    {wf_fig}
    <p class="figure__caption">Each red step is energy lost to a named mechanism; green is energy delivered. Temperature and soiling/DC together account for the bulk of the {(1-M['pr']):.0%} gap from ideal.</p>
  </div>
  <table class="tbl">
    <thead><tr><th>Stage</th><th>Cumulative energy</th><th>Loss (% of ideal)</th></tr></thead>
    <tbody>{loss_rows()}</tbody>
  </table>

  <h2>Acceptance / Capacity Test</h2>
  <p>At commissioning and each anniversary, the plant is tested against guarantee: measured energy versus model, excusable losses added back. Year-one energy came in <strong>{H.MEAS['underperf']:.1%}</strong> below P50, a measured PR of <strong>{CT['measured_pr']:.3f}</strong>. Of that gap, <strong>{CT['excusable']:.1%}</strong> is excusable, grid curtailment ({H.MEAS['curtailment']:.1%}) and a force-majeure outage ({H.MEAS['force_maj']:.1%}) the O&amp;M agreement does not charge the operator. Adding it back lifts the adjusted PR to <strong>{CT['adj_pr']:.3f}</strong>, clearing the <strong>{A['pr_guarantee']:.2f}</strong> guarantee.</p>
  <table class="tbl">
    <thead><tr><th>Capacity test</th><th>Value</th><th>Result</th></tr></thead>
    <tbody>
      <tr><td>P50 modeled energy</td><td>{CT['expected']/1e6:.1f} GWh</td><td>baseline</td></tr>
      <tr><td>Measured energy</td><td>{CT['measured']/1e6:.1f} GWh</td><td>-{H.MEAS['underperf']:.1%} vs model</td></tr>
      <tr><td>Measured PR</td><td>{CT['measured_pr']:.3f}</td><td>below guarantee</td></tr>
      <tr><td>Excusable losses (curtailment + force majeure)</td><td>{CT['excusable']:.1%}</td><td>added back</td></tr>
      <tr><td>Adjusted PR vs {A['pr_guarantee']:.2f} guarantee</td><td>{CT['adj_pr']:.3f}</td><td class="st st--ok">{'PASS' if CT['pr_pass'] else 'FAIL'}</td></tr>
      <tr><td>Availability vs {A['avail_guar']:.0%} guarantee</td><td>{H.MEAS['meas_avail']:.1%}</td><td class="st st--ok">{'PASS' if CT['avail_pass'] else 'FAIL'}</td></tr>
    </tbody>
  </table>
  <div class="callout"><p class="callout__label">Why it passes</p><p>The plant misses its raw PR but clears the guarantee once excusable curtailment and force majeure are isolated. Separating operator-controllable losses from contractually-excused ones is the difference between a liquidated-damages claim and a clean anniversary.</p></div>
  <div class="pgfooter"><span class="pgfooter__brand">Helios</span><span>Loss Accounting &middot; Capacity Test</span></div>
</div>

<div class="page">
  <h2>Fleet Performance &amp; Anomaly Detection</h2>
  <p>One plant is a report; a fleet is triage. Ranking siblings on PR and availability shows where to send the next truck roll. <strong>Dry Lake</strong> is the outlier, {FV[2]['pr']:.3f} PR and {FV[2]['avail']:.1f}% availability flag it <span class="st st--hi">INVESTIGATE</span>, consistent with a tracker fault or missed wash dragging a block. <strong>Ocotillo</strong> and <strong>Saguaro Flat</strong> sit on <span class="st st--warn">WATCH</span>; the rest, including Mesa Verde at {FV[0]['pr']:.3f}, hold guarantee.</p>
  <div class="figure">
    <p class="figure__label">Figure 3 &middot; Fleet Performance Ratio by site (flagged)</p>
    {fleet_fig}
    <p class="figure__caption">Green holds guarantee, amber is on watch, red is flagged for investigation. Bar height is PR; the flag also weighs availability.</p>
  </div>
  <table class="tbl">
    <thead><tr><th>Site</th><th>Size</th><th>PR</th><th>Availability</th><th>Status</th></tr></thead>
    <tbody>{fleet_rows()}</tbody>
  </table>

  <h2>Key Risks</h2>
  <div class="risk"><div class="risk__sev risk__sev--high">High</div><div><p class="risk__name">Soiling and tracker faults</p><p class="risk__mit">The largest controllable losses; addressed by a soiling-driven wash schedule and tracker monitoring, with Dry Lake's flag triggering an inspection before the loss compounds.</p></div></div>
  <div class="risk"><div class="risk__sev risk__sev--med">Med</div><div><p class="risk__name">Degradation drift</p><p class="risk__mit">Modules degrade ~{A['degradation']:.1%}/yr; annual capacity tests confirm the plant tracks the curve rather than a step-change fault.</p></div></div>
  <div class="risk"><div class="risk__sev risk__sev--med">Med</div><div><p class="risk__name">Curtailment misattribution</p><p class="risk__mit">Excusable curtailment must be metered at interconnection or it is wrongly charged to availability; the capacity test isolates it to protect the guarantee.</p></div></div>

  <h2>Recommendation</h2>
  <div class="callout"><p class="callout__label">Action</p><p>Dispatch a Dry Lake inspection (tracker and soiling), hold the wash schedule on the watch-list plants, and report the fleet at a {sum(s['pr'] for s in FV)/len(FV):.3f} average PR with one plant below guarantee. The portfolio clears its contractual energy once excusable losses are isolated; the residual risk is concentrated and actionable.</p></div>

  <h2>Method &amp; Sources</h2>
  <p>Energy is modeled with the NREL <strong>PVWatts</strong> method (POA irradiance, a cell-temperature derate, a combined DC-loss stack, clipping at the loading ratio, conversion and availability); Performance Ratio and yield follow <strong>IEC 61724-1</strong>, and the capacity test follows the <strong>ASTM E2848</strong> expected-versus-measured framework. The plant and field results are illustrative, calibrated to a representative US-Southwest tracker plant; live plants run off metered SCADA and a site-specific TMY. Model open at github.com/sophia-ize-iyamu/helios-pv-performance.</p>
  <p><strong>References, fact-checked (Jun 2026):</strong> Dobos, A., <em>PVWatts Version 5 Manual</em>, NREL/TP-6A20-62641 (2014); IEC 61724-1:2021, <em>Photovoltaic system performance, Part 1: Monitoring</em>; ASTM E2848-13, <em>Reporting Photovoltaic Non-Concentrator System Performance</em>; Holmgren, Hansen &amp; Mikofski, <em>pvlib python</em>, Journal of Open Source Software (2018); NREL <em>System Advisor Model (SAM)</em> and <em>National Solar Radiation Database (NSRDB)</em>, 2025; Jordan &amp; Kurtz, <em>Photovoltaic Degradation Rates</em>, NREL/Progress in Photovoltaics (2013).</p>
  <div class="pgfooter"><span class="pgfooter__brand">Helios</span><span>Fleet &middot; Risks &middot; Method</span></div>
</div>

</body></html>"""

open(HTMLP, "w", encoding="utf-8").write(HTML)
if os.path.exists(PDF):
    os.remove(PDF)
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
    "--user-data-dir=" + os.path.join(os.environ["TEMP"], "edge_helios"),
    "--print-to-pdf=" + PDF, "file:///" + HTMLP.replace("\\", "/")], capture_output=True, timeout=90)
for _ in range(50):
    if os.path.exists(PDF) and os.path.getsize(PDF) > 0:
        break
    time.sleep(0.3)
try:
    import fitz; d = fitz.open(PDF); n = d.page_count; d.close()
except Exception:
    n = "?"
print(f"Wrote {os.path.relpath(PDF, HERE)} (pages={n}); source helios.html kept")
