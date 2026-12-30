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
    raise NotImplementedError
