"""WP 2.3. Accuracy and honest error bars. Rule 3.10."""
from __future__ import annotations


def accuracy(pred: list[int], true: list[int]) -> float:
    raise NotImplementedError


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Interval for "k of n rounds". (0, 1) when n is 0."""
    raise NotImplementedError


def match_interval(match_ids: list[str], right_a: list[bool], right_b: list[bool],
                   draws: int = 2000, seed: int = 7) -> tuple[float, float, float]:
    """Accuracy of a minus accuracy of b, with a 95% interval that resamples whole matches."""
    raise NotImplementedError
