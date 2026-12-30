"""Stream GRID series into rounds. Only the small cast supplement is indexed in memory."""
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
import json

from .types import Event, Player, Round, Sample

ACTIONS = {
    "player-damaged-player": "damage",
    "player-killed-player": "kill",
    "player-selfkilled-player": "kill",
    "player-teamkilled-player": "kill",
    "player-completed-plantBomb": "plant",
}
EQUIPMENT = {"melee", "spike", "lightshield", "heavyshield", "regenshield"}


def _start(game, meta, agents):
    teams = {team["side"]: team for team in game["teams"]}
    players = []
    for side in ("defender", "attacker"):
        # Substituted players can remain in the game state with alive=True.
        roster = [p for p in teams[side]["players"] if p.get("participationStatus") != "inactive"]
        roster.sort(key=lambda p: str(p["id"]))
        if len(roster) != 5:
            raise ValueError(f"Expected five {side}s in game {game['id']}")
        for p in roster:
            agent = agents.setdefault(p["character"]["id"], len(agents))
            weapons = tuple(i["id"] for i in p["inventory"]["items"] if i["id"] not in EQUIPMENT)
            players.append(Player(len(players), p["id"], side[0].upper(), agent, p["loadoutValue"], weapons))
    number = sum(s["type"] == "round" for s in game["segments"])
    return Round(f"{game['id']}-{number}", meta["match_id"], meta["date"],
                 teams["defender"]["name"], 0, players, {i: [] for i in range(10)})


def _sample(r, slot, t, pos, touched):
    if not pos or slot in r.deaths:
        return
    history = r.samples[slot]
    point = Sample(t, pos["x"], pos["y"])
    if history and history[-1].t == t:
        history[-1] = point
    elif touched or not history or (history[-1].x, history[-1].y) != (point.x, point.y):
        history.append(point)


def _position(entity):
    return entity.get("state", {}).get("game", {}).get("position")


def read_rounds(open_lines: Callable[[], Iterator[str]], supplement: Iterable[str], meta: dict[str, dict],
                kinds: dict[str, str], agents: dict[str, int], *, casts=None) -> list[Round]:
    """Parse complete, valid games. Optional casts receives scouting records including setup utility."""
    cancelled = {e["target"]["id"] for line in open_lines() if "series-!started-game" in line
                 for e in json.loads(line)["events"] if e["type"] == "series-!started-game"}
    valid = {gid for gid, info in meta.items() if info["valid"]} - cancelled
    extras = {c["grid_event_id"]: c["interpolated"] for c in map(json.loads, supplement)
              if c.get("grid_event_id") and c.get("quality") == "ok" and c.get("interpolated")}
    rounds = []
    pending = []
    scouting = []
    current = setup = None
    for line in open_lines():
        envelope = json.loads(line)
        now = datetime.fromisoformat(envelope["occurredAt"])
        for e in envelope["events"]:
            action = e["type"]
            game = next((g for g in reversed(e.get("seriesState", {}).get("games", []))
                         if g["id"] in valid and g.get("started", True) and not g.get("finished")), None)
            if not game:
                continue
            gid = game["id"]
            if action == "team-!won-round":
                # GRID reverses completed rounds in sequence before replaying them.
                if not rounds or not rounds[-1].round_id.startswith(gid + "-"):
                    raise ValueError(f"Unmatched score rollback in {gid}")
                removed = rounds.pop()
                if casts is not None:
                    while casts and casts[-1]["round_id"] == removed.round_id:
                        casts.pop()
                current, setup, pending = None, None, []
                continue
            if action in ("game-started-round", "round-started-freezetime"):
                current, setup, pending = None, gid, []
            if action == "round-ended-freezetime":
                r = _start(game, meta[gid], agents)
                slots = {p.pid: p.slot for p in r.players}
                scouting = [dict(c, round_id=r.round_id, t=(at-now).total_seconds())
                            for at, c in pending if setup == gid and c["pid"] in slots]
                current, start, setup, pending = gid, now, None, []
            actor, target = e["actor"], e["target"]
            pid = actor["id"]
            cast = action == "player-used-ability"
            if cast:
                extra = extras.get(e["id"], {})
                pos = extra.get("position") or _position(actor)
                record = dict(pid=pid, ability=target["id"], position=pos, interpolated=bool(extra))
                if setup == gid:
                    pending.append((now, record))
            if current != gid:
                continue
            t = (now - start).total_seconds()
            if t < 0:
                raise ValueError(f"Out-of-order timestamp in {r.round_id}")
            slot, victim = slots.get(pid), slots.get(target["id"])
            # Partial states update only the players they mention.
            for team in game.get("teams", []):
                for p in team.get("players", []):
                    s = slots.get(p["id"])
                    if s is not None:
                        _sample(r, s, t, p.get("position"), s in (slot, victim))
            if action == "team-won-round":
                r.end = t
                # Sequence numbers can advance while timestamps briefly go backwards.
                for s, history in r.samples.items():
                    unique = {q.t: q for q in history if q.t <= min(t, r.deaths.get(s, t))}
                    r.samples[s] = [unique[u] for u in sorted(unique)]
                r.events.sort(key=lambda event: event.t)
                rounds.append(r)
                if casts is not None:
                    casts.extend(scouting)
                current = None
                continue
            if slot is None or not (cast or action in ACTIONS):
                continue
            if cast:
                scouting.append(dict(record, round_id=r.round_id, t=t))
                kind = kinds.get(target["id"], "other")
                aim = extra.get("view") or {}
            else:
                kind, aim, pos = ACTIONS[action], {}, _position(actor)
            if kind == "kill" and victim is not None:
                r.deaths.setdefault(victim, t)
            if pos:
                r.events.append(Event(t, kind, slot, victim, pos["x"], pos["y"],
                                      aim.get("x", 0), aim.get("y", 0)))
    return rounds
