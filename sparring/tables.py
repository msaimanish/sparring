"""Empirical combat visibility and movement estimates from training rounds."""
from collections import Counter
from .maps import area_of
from .state import last_known
from .types import FRESH, UNKNOWN, GameMap, Round


def _matrix(m, counts, need):
    indices = range(len(m.centres))
    return [[a == b or counts[a, b] >= need for b in indices] for a in indices]


def visibility(rounds: list[Round], m: GameMap, need: int = 3) -> list[list[bool]]:
    counts = Counter()
    for r in rounds:
        pairs = set()
        for e in r.events:
            if e.kind not in ("kill", "damage") or e.other is None:
                continue
            a = area_of(m, e.x, e.y)
            b, age = last_known(r, e.other, e.t, m)
            if age <= FRESH and UNKNOWN not in (a, b):
                pairs.update(((a, b), (b, a)))
        counts.update(pairs)
    return _matrix(m, counts, need)


def reach(rounds: list[Round], m: GameMap, need: int = 3) -> list[list[bool]]:
    counts = Counter()
    for r in rounds:
        for s in range(5):
            samples = r.samples[s]
            areas = [area_of(m, q.x, q.y) for q in samples]
            for i, q in enumerate(samples):
                for j in range(i+1, len(samples)):
                    delta = samples[j].t - q.t
                    if delta > 2.5:
                        break
                    if delta >= 1.5 and UNKNOWN not in (areas[i], areas[j]):
                        counts[areas[i], areas[j]] += 1
    return _matrix(m, counts, need)
