"""Five-second baselines. No future information is used to choose neighbours."""
from collections import Counter, defaultdict

import numpy as np

from .dataset import Query
from .maps import hops
from .types import CASTS, UNKNOWN, GameMap, View


def stay(q: Query) -> int:
    return q.view.areas[q.slot]


def threat(view: View, m: GameMap, h: list[list[int]], window: float = 8.0) -> int:
    counts, latest = Counter(), {}
    for k in view.known:
        if k.kind not in (*CASTS, "sight", "plant") or k.aim == UNKNOWN or not 0 <= view.t-k.t <= window:
            continue
        site = min(m.sites.values(), key=lambda group: (min(h[k.aim][a] for a in group), min(group)))
        key = min(site)
        counts[key] += 1
        latest[key] = max(latest.get(key, -1), k.t)
    return min(counts, key=lambda s: (-counts[s], -latest[s], s), default=UNKNOWN)


def teammates(q):
    return tuple(a for s, a in enumerate(q.view.areas)
                 if s != q.slot and q.view.alive[s] and a != UNKNOWN)


class Similar:
    def __init__(self, train, m: GameMap, k: int = 25):
        self.m, self.h, self.k = m, hops(m), k
        groups = defaultdict(list)
        for q in train:
            if q.y5 is not None:
                nearby = teammates(q)
                groups[stay(q)].append((int(q.view.t), threat(q.view, m, self.h), q.y5,
                                        *nearby, *([UNKNOWN] * (4-len(nearby)))))
        self.index = {}
        for a, rows in groups.items():
            arr = np.array(rows, dtype=np.int32)
            # Last column of the histogram represents UNKNOWN via negative indexing.
            hist = np.zeros((len(rows), len(m.names)+1), dtype=np.int8)
            for col in arr[:, 3:].T:
                hist[np.arange(len(rows)), col] += 1
            self.index[a] = arr[:, 0].copy(), arr[:, 1], arr[:, 2], hist.T.copy()

    def __call__(self, q: Query) -> int:
        a = stay(q)
        if a not in self.index:
            return a
        times, threats, labels, hist = self.index[a]
        delta = np.abs(times - int(q.view.t))
        idx = np.flatnonzero(delta <= 6)
        if not len(idx):
            return a
        overlap = sum(np.minimum(hist[area, idx], n) for area, n in Counter(teammates(q)).items())
        # Integer distances in twelfths. Stable sorting preserves training order.
        mismatch = threats[idx] != threat(q.view, self.m, self.h)
        dist = 2*delta[idx] + 12 - 3*overlap + 24*mismatch
        top = idx[np.argsort(dist, kind="stable")[:self.k]]
        return int(np.bincount(labels[top]).argmax())
