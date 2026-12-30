"""WP 1.6. Questions to ask the model. Rule 3.7."""
from __future__ import annotations
from dataclasses import dataclass
from .types import GameMap, Round, View


@dataclass(frozen=True)
class Query:
    round_id: str
    match_id: str
    slot: int
    view: View
    y2: int | None     # area about 2 s later
    y5: int | None     # area about 5 s later


def split(rounds: list[Round], train: float = 0.7, tune: float = 0.1) -> dict[str, list[Round]]:
    """Keys train, tune, test. Whole matches, oldest first."""
    raise NotImplementedError


def queries(rounds: list[Round], m: GameMap, sees: list[list[bool]]) -> list[Query]:
    raise NotImplementedError
