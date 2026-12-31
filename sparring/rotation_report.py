"""Offline report for a completed validation and paired rehearsal."""
from html import escape
import json
from .prepare import RUN


def main():
    gate = json.loads((RUN / "gate2.json").read_text())
    demo = json.loads((RUN / "rehearsal.json").read_text())
    test = gate["test"]
    model, rule = test["model"], test["rule"]
    x = [60, 200, 340, 480, 620]
    def y(v):
        return 280-650*v
    def label(t):
        return f"{t:+}s" if t else "Entry"
    lines = []
    for i in range(5):
        pos = y(i/10)
        lines.append(f'<path d="M60 {pos}H620" stroke="#324155"/><text x="30" y="{pos+5}">{i*10}%</text>')
    for i, row in enumerate(model["rows"]):
        lines.append(f'<text x="{x[i]}" y="310">{label(row["offset"])}</text>')
    lines.append('<path d="M340 20V280" stroke="#87a1bd" stroke-dasharray="4 4"/>')
    for name, rows, key, color in (("Rule", rule["rows"], "predicted", "#ffb675"),
                                   ("Observed", model["rows"], "actual", "#ebf4ff"),
                                   ("Model", model["rows"], "predicted", "#54dfc0")):
        points = " ".join(f'{u},{y(r[key])}' for u,r in zip(x,rows))
        lines.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
        for u, row in zip(x, rows):
            lines.append(f'<circle cx="{u}" cy="{y(row[key])}" r="5" fill="{color}"><title>{name} {row[key]:.2%}</title></circle>')
    table = "".join(f'<tr><th>{label(r["offset"])}</th><td>{r["actual"]:.2%}</td>'
                    f'<td class="mint">{r["predicted"]:.2%}</td><td>{100*r["error"]:+.2f}</td>'
                    f'<td class="gold">{b["predicted"]:.2%}</td><td>{r["rounds"]:,}</td><td>{r["slots"]:,}</td></tr>'
                    for r,b in zip(model["rows"],rule["rows"],strict=True))
    run_count = model["runs"]*test["eligible"]
    scenarios = {k: v["metrics"]["within"] for k,v in demo["scenarios"].items()}
    runs = demo["scenarios"]["direct"]["metrics"]["runs"]
    page = f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sparring · Rotation validation</title>
<style>
body{{margin:30px auto;max-width:940px;padding:0 16px;background:#0a1018;color:#ebf4ff;font:16px/1.5 system-ui}}
h1,h2,p{{margin:8px 0}}p,small{{color:#afc1d4}}header,.row{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px}}
header{{letter-spacing:2px;border-bottom:1px solid #344259;padding-bottom:14px}}.mint,b{{color:#54dfc0}}.gold{{color:#ffb675}}
section{{padding:20px;background:#111d2b;border:1px solid #28374a;border-radius:14px;margin:18px 0}}
svg{{width:100%;max-height:325px}}text{{font:14px system-ui;fill:#c5d4e5;text-anchor:middle}}
table{{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}}
td,th{{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #2b3949}}th:first-child{{text-align:left}}
.scroll{{overflow:auto}}select{{background:#1c3044;color:white;border:1px solid #45566c;border-radius:6px;padding:8px}}
</style><header><b>// SPARRING</b><small>HAVEN · GATE 2</small></header>
<h1>How closely did defenders rotate?</h1>
<p>{test["matches"]} held-out matches · {test["eligible"]:,} rounds · {run_count:,} learned rollouts</p>
<section><div class="row"><h2 class="mint">{'Passed' if model["passed"] else 'Failed'} · {model["worst"]*100:.2f} points worst error</h2>
<p>Limit {gate["limit"]*100:g} points</p></div>
<p>Share of observed living defenders on the first site entered, compared with the same defenders in simulation.</p>
<div class="row"><span>● Observed</span><span class="mint">● Transformer</span><span class="gold">● Rule policy</span></div>
<svg viewBox="0 0 660 330" role="img" aria-label="Site occupancy around entry">{''.join(lines)}</svg>
<div class="scroll"><table><tr><th>Time</th><th>Observed</th><th>Model</th><th>Error (pp)</th><th>Rule</th><th>Rounds</th><th>Defenders</th></tr>{table}</table></div>
<p>Matched within one second. Counts vary with telemetry and survival. The recorded attack and death times were supplied. This checks aggregate occupancy and cannot establish individual routes or the effect of a fake.</p>
<details><summary>Validation protocol</summary><p>Ten simulations per eligible round. First positions within six seconds. Model temperature {gate["temperature"]} selected on {gate["tune"]["matches"]} tuning matches. Excluded {test["excluded"].get("no_hit",0)} rounds without a recorded entry and {test["excluded"].get("no_observations",0)} without matched samples.</p></details></section>
<section><small>SEPARATE SIMULATION · A ENTRY AT 16s</small><h2>Does a B flash delay the rotation?</h2>
<p>{runs} paired runs per plan. Opening setups sampled from {demo["own"]} {escape(demo["team"])} rounds and {demo["league"]:,} league rounds. Reactions are league-wide. The same four attackers enter A in every plan.</p>
<label>Arrival of <select id="target"><option value="1">first defender</option><option value="2" selected>second defender</option><option value="3">third defender</option></select></label>
<div class="scroll"><table><thead><tr><th>Plan</th><th>At entry</th><th>+2s</th><th>+4s</th><th>+6s</th><th>+8s</th><th>+10s</th></tr></thead><tbody id="rates"></tbody></table></div>
<p>Each cell shows the fraction of runs reaching that count by the indicated time. Compare the last two rows to isolate the flash. Small differences can reflect sampling noise.</p></section>
<script>
const rates={json.dumps(scenarios)},target=document.getElementById('target');
function show(){{document.getElementById('rates').innerHTML=Object.entries({{direct:'Hold Mid Window',route:'Move to B Main',flash:'Same route + B flash'}}).map(([k,name])=>'<tr><th>'+name+'</th>'+[0,2,4,6,8,10].map(t=>'<td>'+(rates[k][target.value][t]*100).toFixed(1)+'%</td>').join('')+'</tr>').join('')}}
target.onchange=show;show();
</script></html>'''
    output = RUN / "rotations.html"
    output.write_text(page)
    print(output.resolve())


if __name__ == "__main__":
    main()
