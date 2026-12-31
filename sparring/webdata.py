"""Build the private, local Haven UI index from trusted match caches."""
from collections import defaultdict
from dataclasses import asdict
import gzip
import json
import pickle

from .gate2 import opening
from .grid import CACHE, DATA, rows
from .haven import LAYOUT, load
from .maps import area_of
from .rehearse import plans
from .state import alive_at
from .types import FRESH

ROOT = CACHE / "web"


def record(r, casts, m, players):
    frames = []
    for slot in range(10):
        current = None
        history = iter(r.samples.get(slot, []))
        q = next(history, None)
        track = []
        for t in range(0, min(30, int(r.end)) + 1, 2):
            while q and q.t <= t:
                current = q.t, area_of(m, q.x, q.y)
                q = next(history, None)
            track.append(current[1] if current and t-current[0] <= FRESH
                         and alive_at(r, slot, t) else -1)
        frames.append(track)
    roster = sorted(r.players, key=lambda p: p.slot)
    slots = {p.pid: p.slot for p in roster}
    utility = []
    for c in casts:
        if c["t"] < 0 and c["pid"] in slots:
            pos = c["position"]
            utility.append((slots[c["pid"]], c["ability"],
                            area_of(m, pos["x"], pos["y"]) if pos else -1))
    return dict(id=r.round_id, date=r.date, match=r.match_id, frames=list(zip(*frames)),
                players=[players.get(p.pid, p.pid) for p in roster],
                operators=[p.slot for p in roster if "operator" in p.weapons], utility=utility)


def build():
    ROOT.mkdir(exist_ok=True)
    m, data = load()
    players = {p["player_id"]: p["name"] for p in rows(DATA/"meta/players.csv") if p["title"] == "val"}
    teams, setups = defaultdict(list), defaultdict(list)
    for part, files in data["parts"].items():
        for name in files:
            with gzip.open(CACHE/name, "rb") as f:
                rounds, casts = pickle.load(f)
            grouped = defaultdict(list)
            for c in casts:
                grouped[c["round_id"]].append(c)
            opponents = {r.team for r in rounds}
            for r in rounds:
                row = record(r, grouped[r.round_id], m, players)
                teams[r.team].append(dict(row, side=0))
                if len(opponents) == 2:
                    teams[next(iter(opponents-{r.team}))].append(dict(row, side=5))
                if part == "train" and (setup := opening(r, m)):
                    setups[r.team].append((r.round_id, asdict(setup)))
    index = {}
    for i, name in enumerate(sorted(teams)):
        (ROOT/f"{i}.json").write_text(json.dumps(teams[name], separators=(",", ":")))
        index[name] = dict(id=i, setups=len(setups.get(name, [])))
    (ROOT/"setups.json").write_text(json.dumps(setups))
    (ROOT/"index.json").write_text(json.dumps(dict(teams=index, names=m.names,
        points=[LAYOUT[n] for n in m.names], edges=m.edges, sites={k: sorted(v) for k,v in m.sites.items()},
        plans={k: asdict(p) for k,p in plans(m).items()})))
    print(len(index), "teams,", sum(map(len, setups.values())), "training setups")


if __name__ == "__main__":
    build()
