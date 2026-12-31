"""Two-second simultaneous rotations with one independent RNG per trajectory."""
from __future__ import annotations
from dataclasses import dataclass, field
from math import isfinite
import numpy as np

from .types import CASTS, KINDS, MAX_EVENTS, MEMORY, TICK, UNKNOWN, GameMap, Known, Plan, View

Frame = tuple[float, tuple[int | None, ...], dict[int, int]]


def pick(p: list[float], u: float) -> int:
    total = 0.
    last = None
    for i, chance in enumerate(p):
        if chance > 0:
            last = i
            total += chance
            if total > u:
                return i
    if last is None or abs(total-1) > 1e-5:
        raise ValueError("Invalid movement probabilities")
    return last  # float32 rounding must never select an impossible move


def choose_setup(own, league, rng, k=15):
    if not league or k <= 0:
        raise ValueError("Need league setups and positive smoothing")
    pool = own if rng.random() < len(own)/(len(own)+k) else league
    return pool[int(rng.random()*len(pool))]


@dataclass(frozen=True)
class Setup:
    areas: tuple[int, ...]
    agents: tuple[int, ...] = (0,)*5
    loadouts: tuple[int, ...] = (0,)*5


@dataclass
class Rotation:
    setup: Setup
    rng: np.random.Generator
    sightings: dict = field(default_factory=dict)

    def __post_init__(self):
        self.areas = list(self.setup.areas)

    def observe(self, t, positions, sees):
        for slot, (area, timestamp) in positions.items():
            if any(d is not None and sees[d][area] for d in self.areas):
                self.sightings[slot] = Known(timestamp, "sight", area, area)

    def view(self, t, facts, attackers):
        known = [k for k in (*facts, *self.sightings.values()) if t-MEMORY <= k.t <= t]
        known.sort(key=lambda k: (k.t, KINDS.index(k.kind), k.area))
        return View(t, tuple(UNKNOWN if a is None else a for a in self.areas), (0.,)*5,
                    tuple(a is not None for a in self.areas), self.setup.agents,
                    self.setup.loadouts, attackers, tuple(known[-MAX_EVENTS:]))


def advance(states, views, policy):
    """All decisions use the same pre-move view for each independent run."""
    if not views:
        return
    if hasattr(policy, "probs_batch"):
        moves = policy.probs_batch(views)
    elif hasattr(policy, "probs_all"):
        moves = map(policy.probs_all, views)
    else:
        moves = ({s: policy.probs(v, s) for s in range(5) if v.alive[s]} for v in views)
    for state, probs in zip(states, moves, strict=True):
        state.areas = [None if a is None else pick(probs[s], state.rng.random())
                       for s, a in enumerate(state.areas)]


def _position(route, t):
    return next(a for when, a in reversed(route) if when <= t)


def _schedule(plan, m, duration):
    if not isfinite(duration) or duration < 0 or duration % TICK:
        raise ValueError("Duration must be a nonnegative multiple of two seconds")
    if plan.first not in ("none", "attack", "defence") or plan.site not in m.sites:
        raise ValueError("Invalid first contact or site")
    if set(plan.routes) != set(range(5, 10)):
        raise ValueError("Provide routes for attacker slots 5 through 9")
    for route in plan.routes.values():
        if not route or route[0][0] != 0 or any(not isfinite(t) or a not in range(len(m.names)) for t,a in route):
            raise ValueError("Routes must start at zero with valid areas")
        if any(x[0] >= y[0] for x,y in zip(route, route[1:])):
            raise ValueError("Waypoint times must increase")
    casts = {}
    for when, slot, kind, aim in plan.casts:
        if slot not in plan.routes or kind not in CASTS or aim not in range(len(m.names)) or not isfinite(when) or when < 0:
            raise ValueError("Invalid planned cast")
        origin = _position(plan.routes[slot], when)
        casts.setdefault(int(np.ceil(when/TICK)), []).append((slot, Known(when, kind, origin, aim)))
    for i in range(int(duration/TICK)+1):
        t = i*TICK
        yield t, {s: _position(plan.routes[s], t) for s in range(5, 10)}, casts.get(i, [])


class Rehearsal(Rotation):
    def __init__(self, setup, rng, m):
        if not isinstance(setup, Setup):
            setup = Setup(tuple(setup))
        if len(setup.areas) != 5 or any(a not in range(len(m.names)) for a in setup.areas):
            raise ValueError("Need five valid starting areas")
        super().__init__(setup, rng)
        self.frames, self.facts = [], []
        self.contact = self.dead = None

    def tick(self, t, positions, casts, first, sees):
        attackers = {s: a for s, a in positions.items() if s != self.dead}
        self.facts.extend(k for s, k in casts if s in attackers)
        self.observe(t, {s: (a, t) for s, a in attackers.items()}, sees)
        if self.contact is None:
            self.contact = next(((t, d, s, a) for d, a in enumerate(self.areas)
                                 for s, b in attackers.items() if a == b), None)
            if self.contact and first != "none":
                _, d, s, a = self.contact
                if first == "attack":
                    self.areas[d] = None
                else:
                    self.dead = s
                    del attackers[s]
                self.facts.append(Known(t, "kill", a, a))
        self.frames.append((t, tuple(self.areas), attackers))


def _play(plan, states, policy, m, sees, duration):
    for t, positions, casts in _schedule(plan, m, duration):
        for state in states:
            state.tick(t, positions, casts, plan.first, sees)
        if t < duration:
            views = [s.view(t, s.facts, len(s.frames[-1][2])) for s in states]
            advance(states, views, policy)
    return [(s.frames, s.contact) for s in states]


def run(plan: Plan, setup, policy, m: GameMap, sees, rng, T=40.):
    return _play(plan, [Rehearsal(setup, rng, m)], policy, m, sees, T)[0]


def many(plan: Plan, own, league, policy, m: GameMap, sees, runs=200, seed=1, T=40.):
    if runs < 1:
        raise ValueError("Need at least one run")
    states = []
    for i in range(runs):
        rng = np.random.default_rng([seed, i])
        states.append(Rehearsal(choose_setup(own, league, rng), rng, m))
    return _play(plan, states, policy, m, sees, T)


def summary(results, m, site):
    if not results:
        raise ValueError("Need at least one trajectory")
    within = {k: dict.fromkeys(range(0, 11, 2), 0) for k in range(1, 6)}
    empty = [0]*len(m.names)
    hits = 0
    for frames, contact in results:
        hit = next((t for t, _, attackers in frames if any(a in site for a in attackers.values())), None)
        # Frames are post-contact. A lone entrant can die at the hit itself.
        if contact is not None and contact[3] in site and (hit is None or contact[0] < hit):
            hit = contact[0]
        if hit is None:
            continue
        hits += 1
        arrivals = {}
        for t, defenders, _ in frames:
            if t < hit:
                continue
            if t == hit:
                for a in range(len(empty)):
                    empty[a] += a not in defenders
            for k in range(1, 1 + sum(a in site for a in defenders)):
                arrivals.setdefault(k, t-hit)
        for k, delay in arrivals.items():
            for x in within[k]:
                within[k][x] += delay <= x
    return dict(hits=hits, runs=len(results), empty=[n/hits if hits else None for n in empty],
                within={k: {x: n/len(results) for x,n in row.items()} for k,row in within.items()})
