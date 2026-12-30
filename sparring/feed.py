"""WP 1.2. GRID feed to Round records."""
from __future__ import annotations
from typing import Callable, Iterable, Iterator
from .types import Round


def read_rounds(open_lines: Callable[[], Iterator[str]], supplement: Iterable[str], meta: dict[str, dict],
                kinds: dict[str, str], agents: dict[str, int]) -> list[Round]:
    """Read one series.

    open_lines()  gives a fresh iterator over the feed's lines; you need two passes.
    supplement    lines of the matching ability file.
    meta          game_id -> {"match_id", "date", "valid"}.
    kinds         ability id -> one of types.CASTS. Anything missing is "other".
    agents        agent id -> number. Add new agents as you meet them.
    """
    raise NotImplementedError
