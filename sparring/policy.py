"""WP 4.2. The hand-written fallback. Rule 3.11."""
from __future__ import annotations
from .types import GameMap, View


class RulePolicy:
    def __init__(self, m: GameMap):
        raise NotImplementedError

    def probs(self, view: View, slot: int) -> list[float]:
        """Chance of each area for this defender in two seconds. Sums to 1."""
        raise NotImplementedError
