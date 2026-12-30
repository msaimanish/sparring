"""Summarize observed Haven defence. No simulated results enter this report."""
from collections import defaultdict
import gzip
from html import escape
import json
import pickle

from .grid import CACHE
from .score import wilson


def observations(rounds, casts):
    by_team = defaultdict(list)
    by_round = defaultdict(list)
    for c in casts:
        by_round[c["round_id"]].append(c)
    for r in rounds:
        defenders = {p.pid: p for p in r.players if p.side == "D"}
        holders = [p for p in defenders.values() if "operator" in p.weapons]
        points = []
        for p in holders:
            opening = next((q for q in r.samples[p.slot] if q.t <= 10), None)
            if opening:
                points.append((opening.x, opening.y))
        setup = defaultdict(list)
        for c in by_round[r.round_id]:
            if c["pid"] in defenders and c["t"] < 0:
                pos = c["position"]
                if pos:
                    setup[c["ability"]].append((pos["x"], pos["y"]))
                else:
                    setup[c["ability"]]  # count the cast even when its location is unknown
        by_team[r.team].append((r, bool(holders), points, setup))
    return by_team


def ratio(k, n):
    lo, hi = wilson(k, n)
    return f"<b>{k} / {n}</b> rounds · {k/n:.0%} <small>95% interval {lo:.0%}–{hi:.0%}</small>"


def report(rounds, casts):
    groups = observations(rounds, casts)
    # A common coordinate system, derived only from observed player positions.
    coords = [(q.x, q.y) for r in rounds for h in r.samples.values() for q in h]
    xs, ys = zip(*coords)
    x0, y0 = min(xs), max(ys)
    scale = 480 / max(max(xs) - x0, y0 - min(ys))

    def project(x, y):
        return round(10 + (x-x0)*scale, 1), round(10 + (y0-y)*scale, 1)

    bins = sorted({(int(x/3)*3, int(y/3)*3) for x, y in map(lambda p: project(*p), coords)})
    background = "".join(f"M{x} {y}h2" for x, y in bins)
    html = ['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Sparring · Haven scouting</title><style>
body{max-width:1000px;margin:5vh auto;padding:0 16px;background:#0b1420;color:#eff6ff;font:16px/1.6 system-ui}
h1,h2,p{margin:8px 0}small,p{color:#a6bbce}small{display:block}
summary{cursor:pointer;font-weight:600;padding:12px 0}
details{border-top:1px solid #324456}b,em{color:#5ce4cd}strong{color:#ffbf65}
section{display:grid;grid-template-columns:1fr 1fr;gap:20px}svg{width:100%;background:#101f30}
@media(max-width:650px){section{grid-template-columns:1fr}}
</style><em>SPARRING &nbsp; / &nbsp; SCOUT</em><h1>Haven · Defence</h1>''',
            f"<p>{len(rounds)} observed rounds across {len({r.match_id for r in rounds})} series. "
            "Each row counts rounds with at least one occurrence. Intervals use the Wilson method and "
            "do not account for rounds from the same match being correlated.</p>",
            f'<svg width="0" height="0"><defs><path id="floor" stroke="#435b72" stroke-width="2" d="{background}"/></defs></svg>']
    for team, rows in sorted(groups.items(), key=lambda item: -len(item[1])):
        n = len(rows)
        if n < 5:
            continue
        k = sum(row[1] for row in rows)
        matches = len({row[0].match_id for row in rows})
        html.append(f'<details{" open" if n == len(rounds) or team == "Cloud9" else ""}>'
                    f'<summary>{escape(team)} · {n} defensive rounds · {matches} series</summary>'
                    f'<section><div><strong>Operator at round start</strong><br>{ratio(k,n)}')
        utility = {a for _, _, _, setup in rows for a in setup}
        counts = sorted(((sum(a in row[3] for row in rows), a) for a in utility), reverse=True)
        html.append('<h3>Pre-round utility</h3>')
        for count, name in counts[:5]:
            html.append(f'<em>{escape(name)}</em><br>{ratio(count,n)}')
        html.append('</div><div><svg viewBox="0 0 500 500" role="img" aria-label="Observed locations"><use href="#floor"/>')
        for r, _, points, setup in rows:
            for color, locations in [("#5ce4cd", setup.get(counts[0][1], []) if counts else []),
                                     ("#ffbf65", points)]:
                for point in locations:
                    x, y = project(*point)
                    html.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}" opacity=".8">'
                                f'<title>{escape(r.date)} · round {escape(r.round_id.split("-")[-1])}</title></circle>')
        name = escape(counts[0][1]) if counts else "No setup casts"
        html.append(f'</svg><small><strong>● Operator</strong> first sample within 10s &nbsp; '
                    f'<em>● {name}</em> cast origins</small><small>Grey shows player positions. '
                    'Dots can overlap. Cast origins do not identify landing spots.</small></div></section></details>')
    return "\n".join(html)


def main():
    manifest = json.loads((CACHE / "manifest.json").read_text())
    rounds, casts = [], []
    for name in manifest["files"]:
        # Only read trusted local caches created by sparring.grid.
        with gzip.open(CACHE / name, "rb") as f:
            rr, cc = pickle.load(f)
        rounds.extend(rr)
        casts.extend(cc)
    result = CACHE / "scout.html"
    result.write_text(report(rounds, casts), encoding="utf-8")
    print(result.resolve())


if __name__ == "__main__":
    main()
