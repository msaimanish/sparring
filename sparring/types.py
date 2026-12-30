"""Shared data types. Given in full: every other module uses these."""
from __future__ import annotations
from dataclasses import dataclass, field

UNKNOWN = -1          # an area we cannot name
FRESH = 4.0           # seconds a logged position stays usable
MEMORY = 20.0         # seconds the defence remembers an event
TICK = 2.0            # seconds per simulator step
MAX_EVENTS = 12       # known events kept, newest last
KINDS = ("smoke", "flash", "recon", "trap", "other", "kill", "damage", "sight", "plant")
CASTS = KINDS[:5]


@dataclass(frozen=True)
class Sample:
    t: float
    x: float
    y: float


@dataclass(frozen=True)
class Player:
    slot: int          # 0-4 defenders, 5-9 attackers
    pid: str
    side: str          # "D" or "A"
    agent: int
    loadout: int
    weapons: tuple[str, ...] = ()   # carried when the round went live


@dataclass(frozen=True)
class Event:
    t: float
    kind: str          # one of KINDS except "sight"
    slot: int          # who did it
    other: int | None  # victim, for kill and damage
    x: float           # where the doer stood
    y: float
    ax: float = 0.0    # aim direction, casts only
    ay: float = 0.0


@dataclass
class Round:
    round_id: str
    match_id: str
    date: str
    team: str                         # the defending team
    end: float
    players: list[Player]
    samples: dict[int, list[Sample]]  # by slot, sorted by time
    deaths: dict[int, float] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)  # sorted by time


@dataclass(frozen=True)
class Known:
    """One thing the defence knows."""
    t: float
    kind: str
    area: int
    aim: int


@dataclass(frozen=True)
class View:
    """Everything a policy may look at. Nothing else is allowed in."""
    t: float
    areas: tuple[int, ...]     # last known area per defender slot; UNKNOWN if none
    ages: tuple[float, ...]    # seconds since that area was logged
    alive: tuple[bool, ...]
    agents: tuple[int, ...]
    loadouts: tuple[int, ...]
    attackers: int             # living attackers
    known: tuple[Known, ...]   # sorted, at most MAX_EVENTS


@dataclass(frozen=True)
class GameMap:
    names: tuple[str, ...]
    centres: tuple[tuple[float, float], ...]
    edges: tuple[tuple[int, int], ...]
    sites: dict[str, frozenset[int]]
    reach_cm: float = 700.0    # farther than this from every centre is UNKNOWN


@dataclass(frozen=True)
class Plan:
    routes: dict[int, tuple[tuple[float, int], ...]]     # attacker slot -> (time, area)
    casts: tuple[tuple[float, int, str, int], ...] = ()  # (time, slot, kind, aim area)
    site: str = "A"
    first: str = "none"        # who wins the first contact: none, attack, defence
