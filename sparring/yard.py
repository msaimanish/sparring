"""Yard: a made-up eight-area map and a generator of made-up rounds.

Given in full. It lets you test everything before touching licensed data, and
because we wrote the defenders' rule, we know a model can learn it.
"""
from __future__ import annotations
import math
import numpy as np
from .types import Event, GameMap, Player, Round, Sample

A_SITE, A_MAIN, MID_TOP, MID, B_SITE, B_MAIN, D_SPAWN, A_SPAWN = range(8)
YARD = GameMap(
    names=("A Site", "A Main", "Mid Top", "Mid", "B Site", "B Main", "Defender Spawn", "Attacker Spawn"),
    centres=((0, 1800), (0, 900), (900, 1800), (900, 900), (1800, 1800), (1800, 900), (900, 2700), (900, 0)),
    edges=((0, 1), (0, 2), (0, 6), (1, 7), (2, 3), (2, 4), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7)),
    sites={"A": frozenset({A_SITE}), "B": frozenset({B_SITE})},
)
HOMES = (A_SITE, A_SITE, MID_TOP, B_SITE, B_SITE)
_NB = {a: sorted({y if x == a else x for x, y in YARD.edges if a in (x, y)}) for a in range(8)}


def _step(a, goal):
    seen, frontier = {a: None}, [a]
    while frontier and goal not in seen:
        nxt = []
        for u in frontier:
            for v in _NB[u]:
                if v not in seen:
                    seen[v] = u
                    nxt.append(v)
        frontier = nxt
    while seen[goal] not in (a, None):
        goal = seen[goal]
    return goal


def make_round(match: int, number: int) -> Round:
    rng = np.random.default_rng([2026, match, number])
    team = match % 6
    players = [Player(s, f"p{team}{s}" if s < 5 else f"q{s}", "D" if s < 5 else "A", int((team + s) % 10),
                      int(rng.integers(20, 50)) * 100) for s in range(10)]
    site = int(rng.random() < 0.5)
    target, other = ((A_SITE, B_SITE), (B_SITE, A_SITE))[site]
    main, other_main = ((A_MAIN, B_MAIN), (B_MAIN, A_MAIN))[site]
    fake = rng.random() < 0.3
    t_hit = float(2 * rng.integers(7, 13))
    homes = list(HOMES)
    if rng.random() < (0.15, 0.7)[team % 2]:            # odd teams stack a site more often
        homes[2] = A_SITE if rng.random() < 0.5 else B_SITE
    where = {s: homes[s] if s < 5 else A_SPAWN for s in range(10)}
    samples = {s: [] for s in range(10)}
    events, deaths, end = [], {}, t_hit + 14.0
    signal = []                                         # (time, area) the defence reacts to
    faker = 9 if fake else None
    for k in range(int(end // 2) + 1):
        t = 2.0 * k
        for s in range(5, 10):                          # attackers follow the plan
            if s in deaths:
                continue
            m, g = (other_main, other_main) if s == faker else (main, target)
            where[s] = A_SPAWN if t < t_hit - 8 else (m if t < t_hit else g)
        if fake and t == t_hit - 8:
            events.append(_cast(rng, t, 9, "flash", other_main, other))
            signal.append((t, other))
        if t == t_hit - 4:
            for s, kind in ((5, "smoke"), (6, "flash")):
                events.append(_cast(rng, t, s, kind, main, target))
            signal.append((t, target))
        for s in range(10):                             # positions are logged only sometimes
            if s not in deaths and rng.random() < 0.55:
                cx, cy = YARD.centres[where[s]]
                samples[s].append(Sample(round(t + 1.9 * rng.random(), 2),
                                         round(cx + rng.uniform(-300, 300), 1), round(cy + rng.uniform(-300, 300), 1)))
        if t >= t_hit:                                  # fights on the site
            here = [s for s in range(5) if s not in deaths and where[s] == target]
            them = [s for s in range(5, 9) if s not in deaths]
            if here and them and rng.random() < 0.5:
                win = rng.random() < 0.5
                killer, victim = (them[0], here[0]) if win else (here[0], them[0])
                tk = round(t + 1.95, 2)
                x, y = YARD.centres[target]
                events.append(Event(tk, "kill", killer, victim, float(x), float(y)))
                deaths[victim] = tk
        live = [g for u, g in signal if t - 8 <= u <= t]
        goal = live[-1] if live else None
        for s in range(5):                              # the rule the model has to learn
            if s in deaths:
                continue
            a, u = where[s], rng.random()
            if goal is not None:
                stay_home = homes[s] != goal and s in (0, 4)   # one anchor holds each site
                if a != goal and not stay_home and u < 0.6:
                    where[s] = _step(a, goal)
            elif a != homes[s]:
                if u < 0.5:
                    where[s] = _step(a, homes[s])
            elif u < 0.05:
                where[s] = _NB[a][int(rng.integers(len(_NB[a])))]
    for s in samples:
        samples[s] = [q for q in samples[s] if q.t < deaths.get(s, math.inf)]
    events.sort(key=lambda e: (e.t, e.slot))
    return Round(f"y{match:02d}-{number:02d}", f"y{match:02d}", f"2026-{1 + match // 28:02d}-{1 + match % 28:02d}",
                 f"Team {team}", end, players, samples, deaths, events)


def _cast(rng, t, slot, kind, frm, to):
    (x, y), (gx, gy) = YARD.centres[frm], YARD.centres[to]
    x, y = x + rng.uniform(-200, 200), y + rng.uniform(-200, 200)
    d = math.hypot(gx - x, gy - y)
    return Event(round(t + 0.3 + rng.random(), 2), kind, slot, None, round(x, 1), round(y, 1),
                 round((gx - x) / d, 4), round((gy - y) / d, 4))


def make_world(matches: int = 60, rounds: int = 20) -> list[Round]:
    return [make_round(m, n) for m in range(matches) for n in range(rounds)]
