"""Fit a tactical schematic to training matches, then audit the remaining matches."""
from collections import Counter
from dataclasses import asdict
import gzip
import json
import pickle

import numpy as np

from .dataset import split
from .grid import CACHE
from .maps import area_of
from .tables import reach, visibility
from .types import GameMap

# Dimensionless design anchors, left to right from the attackers' perspective.
# The outer plant clusters define the scale and origin for every fit.
LAYOUT = {
    "A Site": (11, 50), "B Site": (56, 50), "C Site": (99, 50),
    "A Back": (6, 39), "A Tower": (19, 36), "A Link": (36, 48),
    "A Stairs": (31, 35), "A CT": (23, 27), "D West": (38, 22),
    "Defender Spawn": (51, 17), "D East": (66, 26), "C CT": (79, 35),
    "C Link": (74, 47), "C Back": (103, 42), "C Platform": (90, 44),
    "A Default": (19, 51), "A Long": (7, 62), "A Ramp": (8, 72),
    "A Garden": (22, 78), "A Lobby": (37, 79), "A Short": (25, 59),
    "Sewer": (39, 62), "Sewer Bend": (40, 71), "B Back": (54, 40),
    "B Main": (56, 60), "Mid Courtyard": (56, 72), "Mid Boxes": (60, 79),
    "Mid Window": (47, 86), "Garden": (41, 92), "Mid Doors": (72, 74),
    "Garage": (74, 61), "Garage Window": (71, 54), "C Connector": (85, 59),
    "C Front": (99, 59), "C Long": (100, 72), "C Cubby": (100, 83),
    "C Lobby": (91, 92), "Grass": (68, 89), "Attacker Spawn": (57, 99),
    "Spawn East": (78, 99),
}

# Physical routes are separate from empirical visibility and movement.
ROUTES = [
    "A Site/A Back/A CT/D West/Defender Spawn/D East/C CT/C Platform/C Site/C Back",
    "A Site/A Default/A Tower/A Stairs/A Link/B Site/C Link/C CT",
    "A Tower/A CT/A Stairs/D West", "A Back/A Default", "A Site/A Tower",
    "Attacker Spawn/Garden/A Lobby/A Garden/A Ramp/A Long/A Site",
    "A Lobby/Sewer Bend/Sewer/A Short/A Default",
    "Garden/Mid Window/Mid Courtyard/B Main/B Site/B Back",
    "Mid Courtyard/Mid Boxes/Mid Doors/Garage/Garage Window/C Link",
    "Attacker Spawn/Grass/Mid Doors", "Grass/Mid Boxes",
    "Attacker Spawn/Spawn East/C Lobby/C Cubby/C Long/C Front/C Site",
    "Garage/C Connector/C Front", "C Connector/C Site", "C Back/C Platform",
]


def fit_map(plants):
    points = np.asarray(plants, dtype=float)
    if len(points) < 3:
        raise ValueError("Need plants on all three sites")
    x = points[:, 0]
    means = np.percentile(x, [10, 50, 90])
    for _ in range(20):
        groups = np.argmin(abs(x[:, None] - means), axis=1)
        if len(set(groups)) != 3:
            raise ValueError("Cannot separate three plant clusters")
        means = np.array([np.median(x[groups == i]) for i in range(3)])
    scale = (means[2] - means[0]) / 88
    origin = np.median(points[:, 1])
    names = tuple(LAYOUT)
    centres = tuple((float(means[2] - (u-11)*scale), float(origin + (v-50)*scale))
                    for u, v in LAYOUT.values())
    edges = set()
    for route in ROUTES:
        indices = [names.index(name) for name in route.split("/")]
        edges.update(tuple(sorted(pair)) for pair in zip(indices, indices[1:]))
    sites = {s: frozenset(names.index(n) for n in labels) for s, labels in {
        "A": ("A Site", "A Default", "A Back"), "B": ("B Site", "B Back"),
        "C": ("C Site", "C Platform", "C Back"),
    }.items()}
    return GameMap(names, centres, tuple(sorted(edges)), sites, reach_cm=1200)


def games(files):
    # Only use trusted, locally generated caches.
    for name in files:
        with gzip.open(CACHE / name, "rb") as f:
            yield pickle.load(f)[0]


def nearby_sight(m, combat):
    """Conservative proxy. Damage may come through walls or from global utility."""
    adjacent = set(m.edges) | {(b, a) for a, b in m.edges}
    return [[i == j or (visible and (i, j) in adjacent) for j, visible in enumerate(row)]
            for i, row in enumerate(combat)]


def build(files):
    # One match representative per file keeps the entire corpus out of memory.
    reps = [rs[0] for rs in games(files)]
    paths = {r.match_id: f for r, f in zip(reps, files)}
    if len(paths) != len(files):
        raise ValueError("Expected one Haven game per series")
    parts = {k: [paths[r.match_id] for r in rows] for k, rows in split(reps).items()}
    train = parts["train"]
    plants = [(e.x, e.y) for rs in games(train) for r in rs for e in r.events if e.kind == "plant"]
    m = fit_map(plants)
    centres = np.asarray(m.centres)
    stats = {}
    site_ids = set().union(*m.sites.values())
    density = np.zeros((400, 400), dtype=np.int64)
    for part, names in parts.items():
        counts = Counter()
        for rs in games(names):
            for r in rs:
                for event in r.events:
                    if event.kind == "plant":
                        counts["plants"] += 1
                        if area_of(m, event.x, event.y) in site_ids:
                            counts["plants_on_site"] += 1
            xy = np.array([(q.x, q.y) for r in rs for h in r.samples.values() for q in h])
            distances = (xy[:, 0, None]-centres[:, 0])**2 + (xy[:, 1, None]-centres[:, 1])**2
            counts.update(rounds=len(rs), samples=len(xy), unknown=int((distances.min(1)>m.reach_cm**2).sum()))
            if part == "train":
                u, v = project(m, xy[:, 0], xy[:, 1])
                density += np.histogram2d(v, u, bins=400, range=[[0, 120], [-5, 115]])[0].astype(int)
        stats[part] = dict(counts, matches=len(names))
    print(stats, flush=True)

    def training():
        for rs in games(train):
            yield from rs

    combat = visibility(training(), m)
    payload = dict(map=asdict(m) | {"sites": {k: sorted(v) for k, v in m.sites.items()}},
                   parts=parts, stats=stats, combat=combat, visibility=nearby_sight(m, combat), reach=reach(training(), m))
    np.save(CACHE / "density.npy", density)
    (CACHE / "haven.json").write_text(json.dumps(payload))
    return payload


def project(m, x, y):
    ax, ay = m.centres[m.names.index("A Site")]
    cx, _ = m.centres[m.names.index("C Site")]
    scale = (ax-cx)/88
    return 11+(ax-x)/scale, 50+(y-ay)/scale


def load():
    data = json.loads((CACHE / "haven.json").read_text())
    raw = data["map"]
    m = GameMap(tuple(raw["names"]), tuple(map(tuple, raw["centres"])), tuple(map(tuple, raw["edges"])),
                {s: frozenset(ids) for s, ids in raw["sites"].items()}, raw["reach_cm"])
    return m, data


if __name__ == "__main__":
    build(json.loads((CACHE / "all.json").read_text())["files"])
