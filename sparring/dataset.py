"""WP 1.6. Questions to ask the model. Rule 3.7."""
from __future__ import annotations
from dataclasses import dataclass
from .types import GameMap, Round, View, TICK, UNKNOWN
from .state import target_at, view_at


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
    if min(train, tune) < 0 or train + tune > 1:
        raise ValueError("Invalid split fractions")
    dates = {}
    for r in rounds:
        dates[r.match_id] = min(r.date, dates.get(r.match_id, r.date))
    ids = sorted(dates, key=lambda mid: (dates[mid], mid))
    a, b = round(train * len(ids)), round((train + tune) * len(ids))
    parts = {"train": [], "tune": [], "test": []}
    keys = {mid: "train" if i < a else "tune" if i < b else "test" for i, mid in enumerate(ids)}
    for r in rounds:
        parts[keys[r.match_id]].append(r)
    return parts


def queries(rounds: list[Round], m: GameMap, sees: list[list[bool]]) -> list[Query]:
    result = []
    for r in rounds:
        for tick in range(int(r.end // TICK)):
            t = tick * TICK
            view = view_at(r, t, m, sees)
            for s in range(5):
                if not view.alive[s] or view.areas[s] == UNKNOWN:
                    continue
                y2 = target_at(r, s, t, 2, m)
                y5 = target_at(r, s, t, 5, m)
                if y2 is not None or y5 is not None:
                    result.append(Query(r.round_id, r.match_id, s, view, y2, y5))
    return result
