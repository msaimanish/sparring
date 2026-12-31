"""Rule-based rotation baseline."""
from .baselines import threat
from .maps import hops, neighbours
from .types import UNKNOWN, GameMap, View


class RulePolicy:
    def __init__(self, m: GameMap):
        self.m = m
        self.h = hops(m)
        self.links = neighbours(m)
        self.sites = {min(group): group for group in m.sites.values()}
        self.on_site = set().union(*m.sites.values())

    def probs_all(self, view: View):
        goal = threat(view, self.m, self.h)
        return {s: self._move(view, s, goal) for s, alive in enumerate(view.alive) if alive}

    def probs(self, view: View, slot: int) -> list[float]:
        return self._move(view, slot, threat(view, self.m, self.h))

    def _move(self, view, slot, goal):
        a = view.areas[slot]
        if a == UNKNOWN:
            raise ValueError("A simulated defender needs a known area")
        p = [0.] * len(self.links)
        p[a] = 1.
        anchor = a in self.on_site and not any(view.alive[i] and view.areas[i] == a for i in range(slot))
        if goal == UNKNOWN or anchor or a in self.sites[goal] or not self.links[a]:
            return p
        dest = min(self.links[a], key=lambda b: (min(self.h[b][c] for c in self.sites[goal]), b))
        p[a], p[dest] = .35, .65
        return p
