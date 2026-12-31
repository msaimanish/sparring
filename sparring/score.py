"""WP 2.3. Accuracy and honest error bars. Rule 3.10."""
from __future__ import annotations


def accuracy(pred: list[int], true: list[int]) -> float:
    if len(pred) != len(true) or not true:
        raise ValueError("Expected equally sized, nonempty inputs")
    return sum(a == b for a, b in zip(pred, true)) / len(true)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Interval for "k of n rounds". (0, 1) when n is 0."""
    if not 0 <= k <= n:
        raise ValueError("Expected 0 <= k <= n")
    if not n:
        return 0., 1.
    p = k / n
    scale = 1 + z*z/n
    centre = (p + z*z/(2*n)) / scale
    width = z * (p*(1-p)/n + z*z/(4*n*n))**0.5 / scale
    return max(0., centre-width), min(1., centre+width)


def match_interval(match_ids: list[str], right_a: list[bool], right_b: list[bool],
                   draws: int = 2000, seed: int = 7) -> tuple[float, float, float]:
    """Accuracy of a minus accuracy of b, with a 95% interval that resamples whole matches."""
    import numpy as np
    if not match_ids or not len(match_ids) == len(right_a) == len(right_b):
        raise ValueError("Expected matched nonempty samples")
    ids, inverse = np.unique(match_ids, return_inverse=True)
    diff = np.asarray(right_a, dtype=int) - np.asarray(right_b, dtype=int)
    totals = np.bincount(inverse, weights=diff)
    sizes = np.bincount(inverse)
    take = np.random.default_rng(seed).integers(0, len(ids), size=(draws, len(ids)))
    ratios = totals[take].sum(1) / sizes[take].sum(1)
    lo, hi = np.quantile(ratios, [.025, .975])
    return float(diff.mean()), float(lo), float(hi)
