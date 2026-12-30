"""Build defender observations. Only target_at may inspect future samples."""
from bisect import bisect_right
from math import inf
from operator import attrgetter

from .maps import aim_area, area_of
from .types import (CASTS, FRESH, KINDS, MAX_EVENTS, MEMORY, TICK, UNKNOWN,
                    GameMap, Known, Round, View)

_time = attrgetter("t")


def alive_at(r: Round, slot: int, t: float) -> bool:
    return t < r.deaths.get(slot, inf)


def last_known(r: Round, slot: int, t: float, m: GameMap) -> tuple[int, float]:
    samples = r.samples.get(slot, ())
    index = bisect_right(samples, t, key=_time)
    if not index:
        return UNKNOWN, inf
    q = samples[index - 1]
    return area_of(m, q.x, q.y), t - q.t


def target_at(r: Round, slot: int, t: float, h: float, m: GameMap) -> int | None:
    samples = r.samples.get(slot, ())
    when = t + h
    i = bisect_right(samples, when, key=_time)
    valid = (q for q in samples[max(0, i-1):i+1]
             if t < q.t <= r.deaths.get(slot, inf) and abs(q.t-when) <= 1)
    q = min(valid, key=lambda q: (abs(q.t-when), q.t), default=None)
    if q is None:
        return None
    area = area_of(m, q.x, q.y)
    return None if area == UNKNOWN else area


def known_at(r: Round, t: float, m: GameMap, sees: list[list[bool]]) -> tuple[Known, ...]:
    facts = []
    for e in r.events:
        if not t - MEMORY <= e.t <= t:
            continue
        if e.kind in CASTS and e.slot < 5:
            continue
        if e.kind not in CASTS and e.kind not in ("kill", "damage", "plant"):
            continue
        area = area_of(m, e.x, e.y)
        if area == UNKNOWN:
            continue
        aim = aim_area(m, e.x, e.y, e.ax, e.ay) if e.kind in CASTS else area
        facts.append(Known(e.t, e.kind, area, aim))

    # Search backwards for each attacker's last sighting on the round clock.
    unseen = set(range(5, 10))
    tick = int(t // TICK) * TICK
    while unseen and tick >= max(0, t - MEMORY):
        defenders = set()
        for s in range(5):
            if alive_at(r, s, tick):
                a, age = last_known(r, s, tick, m)
                if a != UNKNOWN and age <= FRESH:
                    defenders.add(a)
        if defenders:
            for s in tuple(unseen):
                if not alive_at(r, s, tick):
                    continue
                a, age = last_known(r, s, tick, m)
                if a == UNKNOWN or age >= TICK or tick-age < t-MEMORY:
                    continue
                if any(sees[d][a] for d in defenders):
                    facts.append(Known(tick-age, "sight", a, a))
                    unseen.remove(s)
        tick -= TICK
    facts.sort(key=lambda f: (f.t, KINDS.index(f.kind), f.area))
    return tuple(facts[-MAX_EVENTS:])


def view_at(r: Round, t: float, m: GameMap, sees: list[list[bool]]) -> View:
    positions = [last_known(r, s, t, m) for s in range(5)]
    return View(t, tuple(a if age <= FRESH else UNKNOWN for a, age in positions),
                tuple(min(age, FRESH) for _, age in positions),
                tuple(alive_at(r, s, t) for s in range(5)),
                tuple(p.agent for p in r.players[:5]), tuple(p.loadout for p in r.players[:5]),
                sum(alive_at(r, s, t) for s in range(5, 10)), known_at(r, t, m, sees))
