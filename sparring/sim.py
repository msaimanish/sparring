"""WP 4.1, 4.3 and 4.4. The simulator. Rules 3.12 to 3.14."""
from __future__ import annotations
import numpy as np
from .types import GameMap, Plan

Frame = tuple[float, tuple[int | None, ...], dict[int, int]]   # time, defender areas (None if dead), attacker areas


def pick(p: list[float], u: float) -> int:
    raise NotImplementedError


def choose_setup(own: list, league: list, rng: np.random.Generator, k: int = 15):
    raise NotImplementedError


def run(plan: Plan, setup, policy, m: GameMap, sees: list[list[bool]], rng: np.random.Generator,
        T: float = 40.0) -> tuple[list[Frame], tuple | None]:
    """Frames, and the first contact as (time, defender, attacker, area) or None."""
    raise NotImplementedError


def many(plan: Plan, own: list, league: list, policy, m: GameMap, sees: list[list[bool]],
         runs: int = 200, seed: int = 1, T: float = 40.0) -> list:
    raise NotImplementedError


def summary(results: list, m: GameMap, site: frozenset[int]) -> dict:
    """{"within": {k: {seconds: share}}, "empty": [share per area]}"""
    raise NotImplementedError
