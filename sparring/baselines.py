"""WP 2.1 and 2.2. The two guesses to beat. Rules 3.8 and 3.9."""
from __future__ import annotations
from .dataset import Query
from .types import GameMap, View


def stay(q: Query) -> int:
    raise NotImplementedError


def threat(view: View, m: GameMap, h: list[list[int]], window: float = 8.0) -> int:
    """The site area with the most recent evidence, or UNKNOWN."""
    raise NotImplementedError


class Similar:
    def __init__(self, train: list[Query], m: GameMap, k: int = 25):
        raise NotImplementedError

    def __call__(self, q: Query) -> int:
        raise NotImplementedError
