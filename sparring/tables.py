"""WP 1.4. Tables learned from training rounds only. Rule 3.5."""
from __future__ import annotations
from .types import GameMap, Round


def visibility(rounds: list[Round], m: GameMap, need: int = 3) -> list[list[bool]]:
    raise NotImplementedError


def reach(rounds: list[Round], m: GameMap, need: int = 3) -> list[list[bool]]:
    raise NotImplementedError
