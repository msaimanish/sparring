"""WP 1.3 to 1.5. What was known, and when. Rules 3.3 to 3.6."""
from __future__ import annotations
from .types import GameMap, Known, Round, View


def alive_at(r: Round, slot: int, t: float) -> bool:
    raise NotImplementedError


def last_known(r: Round, slot: int, t: float, m: GameMap) -> tuple[int, float]:
    """(area, age) of the last sample at or before t. (UNKNOWN, inf) if there is none."""
    raise NotImplementedError


def target_at(r: Round, slot: int, t: float, h: float, m: GameMap) -> int | None:
    """The answer the model is scored on. None means: do not score this one."""
    raise NotImplementedError


def known_at(r: Round, t: float, m: GameMap, sees: list[list[bool]]) -> tuple[Known, ...]:
    raise NotImplementedError


def view_at(r: Round, t: float, m: GameMap, sees: list[list[bool]]) -> View:
    raise NotImplementedError
