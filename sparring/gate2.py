"""Replay observed attacks against simulated rotations, pairing identical defender slots."""
from collections import Counter
from dataclasses import dataclass
import json
from math import ceil

import numpy as np

from .maps import aim_area, area_of
from .policy import RulePolicy
from .sim import Rotation, Setup, advance
from .state import alive_at, last_known
from .types import CASTS, MEMORY, TICK, UNKNOWN, Known

OFFSETS = (-8, -4, 0, 4, 8)
LIMIT = .08


@dataclass
class Replay:
    setup: Setup
    site: frozenset
    hit: float
    ticks: list
    observed: dict
    start: float


def opening(r, m):
    first = [r.samples[s][0] for s in range(5) if r.samples.get(s)]
    if len(first) != 5 or max(q.t for q in first) > 6:
        return None
    areas = tuple(area_of(m, q.x, q.y) for q in first)
    if UNKNOWN in areas:
        return None
    return Setup(areas, tuple(p.agent for p in r.players[:5]), tuple(p.loadout for p in r.players[:5]))


def _observed(r, t, m):
    """Outcomes only. These samples never enter a simulated View."""
    outcome = {}
    for s in range(5):
        if not alive_at(r, s, t):
            continue
        death = r.deaths.get(s, float("inf"))
        point = min((q for q in r.samples[s] if q.t <= death and abs(q.t-t) <= 1),
                    key=lambda q: (abs(q.t-t), q.t), default=None)
        if point:
            a = area_of(m, point.x, point.y)
            if a != UNKNOWN:
                outcome[s] = a
    return outcome


def prepare_round(r, m):
    setup = opening(r, m)
    if setup is None:
        return None, "missing_setup"
    start = ceil(max(r.samples[s][0].t for s in range(5))/TICK)*TICK
    ticks, observed = [], {}
    hit = site = None
    facts = []
    for e in r.events:
        if e.kind in CASTS and e.slot < 5:
            continue
        if e.kind not in (*CASTS, "kill", "plant"):
            continue
        area = area_of(m, e.x, e.y)
        if area != UNKNOWN:
            aim = aim_area(m, e.x, e.y, e.ax, e.ay) if e.kind in CASTS else area
            facts.append(Known(e.t, e.kind, area, aim))
    for i in range(int(r.end//TICK)+1):
        t = i*TICK
        positions = {}
        attackers = [s for s in range(5, 10) if alive_at(r, s, t)]
        # A logged entry still counts if the attacker died before the next tick.
        for s in range(5, 10):
            a, age = last_known(r, s, t, m)
            if a != UNKNOWN and age < TICK:
                positions[s] = (a, t-age)
        if hit is None:
            hits = [(stamp, s, name) for s, (a, stamp) in positions.items()
                    for name, ids in m.sites.items() if a in ids]
            if hits:
                site = m.sites[min(hits)[2]]
                hit = t
                if hit < start:
                    return None, "hit_before_setup"
        positions = {s: positions[s] for s in attackers if s in positions}
        if t < start:
            continue
        dead = tuple(s for s in range(5) if not alive_at(r, s, t))
        ticks.append((t, positions, len(attackers), dead, [k for k in facts if t-MEMORY <= k.t <= t]))
        if hit is not None and t >= hit+8:
            break
    if hit is None:
        return None, "no_hit"
    for offset in OFFSETS:
        if start <= hit + offset <= r.end:
            observed[offset] = _observed(r, hit+offset, m)
    if not any(observed.values()):
        return None, "no_observations"
    return Replay(setup, site, hit, ticks, observed, start), None


def collect(rounds, m):
    cases, excluded = [], Counter()
    for r in rounds:
        case, reason = prepare_round(r, m)
        if case is None:
            excluded[reason] += 1
        else:
            cases.append(case)
    return cases, dict(excluded)


def score(cases, policy, sees, runs=10, seed=7, batch=512, horizon=None):
    """Pool matched living defender observations. Simulated deaths use the logged clock."""
    if not cases or runs < 1 or batch < 1:
        raise ValueError("Need cases, runs and a positive batch size")
    counts = {x: Counter() for x in OFFSETS}
    width = max(1, batch // runs)
    for base in range(0, len(cases), width):
        group = cases[base:base+width]
        states = [[Rotation(c.setup, np.random.default_rng([seed, base+j, i])) for i in range(runs)]
                  for j, c in enumerate(group)]
        for tick in range(max(len(c.ticks) for c in group)):
            active, views = [], []
            for case, trials in zip(group, states):
                if tick >= len(case.ticks) or (horizon is not None and tick*TICK > horizon):
                    continue
                t, positions, attackers, dead, facts = case.ticks[tick]
                offset = t - case.hit
                truth = case.observed.get(offset)
                if truth:
                    row = counts[offset]
                    row["rounds"] += 1
                    row["slots"] += len(truth)
                    row["actual"] += sum(a in case.site for a in truth.values())
                for state in trials:
                    for slot in dead:
                        state.areas[slot] = None
                    if truth:
                        row["predicted"] += sum(state.areas[s] in case.site for s in truth)
                    if tick+1 < len(case.ticks) and len(dead) < 5 and (horizon is None or (tick+1)*TICK <= horizon):
                        state.observe(t, positions, sees)
                        views.append(state.view(t, facts, attackers))
                        active.append(state)
            advance(active, views, policy)
    rows = []
    for x, c in counts.items():
        if not c["slots"]:
            raise ValueError(f"No paired observations at {x:+d}s")
        actual = c["actual"]/c["slots"]
        pred = c["predicted"]/(runs*c["slots"])
        rows.append(dict(offset=x, rounds=c["rounds"], slots=c["slots"], actual=actual,
                         predicted=pred, error=pred-actual))
    worst = max(abs(row["error"]) for row in rows)
    return dict(runs=runs, seed=seed, rows=rows, worst=worst, passed=worst <= LIMIT)


def load_net(m):
    import torch
    from .model import Net
    from .prepare import RUN
    torch.set_num_threads(3)
    torch.backends.mha.set_fastpath_enabled(False)
    ck = torch.load(RUN / "best.pt", map_location="cpu", weights_only=True)
    if ck["areas"] != list(m.names):
        raise ValueError("Checkpoint area mismatch")
    net = Net(len(m.names))
    net.load_state_dict(ck["state"])
    if torch.backends.mps.is_available():
        net.to("mps")
    return net.eval(), ck["epoch"]


def main():
    from .haven import load, games
    from .model import NetPolicy
    from .prepare import RUN
    from .evaluate import checks
    m, data = load()
    checks(data["parts"])
    net, epoch = load_net(m)
    sees = data["visibility"]
    report = dict(epoch=epoch, limit=LIMIT)
    for part in ("tune", "test"):
        files = data["parts"][part]
        cases, excluded = collect((r for rs in games(files) for r in rs), m)
        section = dict(matches=len(files), eligible=len(cases), excluded=excluded)
        report[part] = section
        print(part, section, flush=True)
        if part == "tune":
            trials = {}
            for temp in (1., .8, 1.2):
                trials[temp] = score(cases, NetPolicy(net, data["reach"], temp), sees)
                print(temp, trials[temp]["worst"], flush=True)
            section["trials"] = trials
            selected = min(trials, key=lambda temp: trials[temp]["worst"])
            report["temperature"] = selected
            (RUN / "gate2-tune.json").write_text(json.dumps(report, indent=2))
        else:
            section["model"] = score(cases, NetPolicy(net, data["reach"], selected), sees)
            section["rule"] = score(cases, RulePolicy(m), sees)
            print(json.dumps(section), flush=True)
            (RUN / "gate2.json").write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
