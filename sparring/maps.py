"""WP 1.1. Areas, distances and aim."""
from __future__ import annotations
from .types import GameMap


def area_of(m: GameMap, x: float, y: float) -> int:
    """Index of the nearest area centre. Ties go to the smaller index. UNKNOWN if farther than m.reach_cm."""
    raise NotImplementedError


def neighbours(m: GameMap) -> list[tuple[int, ...]]:
    """Sorted neighbours of every area. Edges work both ways."""
    raise NotImplementedError


def hops(m: GameMap) -> list[list[int]]:
    """Fewest edges between every pair of areas. 99 if there is no path."""
    raise NotImplementedError


def aim_area(m: GameMap, x: float, y: float, ax: float, ay: float) -> int:
    """The neighbour the player aims at, or their own area. Rule 3.2."""
    raise NotImplementedError
