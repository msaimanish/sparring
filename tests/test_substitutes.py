import json
from pathlib import Path

from sparring.feed import read_rounds


def test_inactive_substitute_keeps_original_slots():
    lines = (Path(__file__).parent / "mini_feed.jsonl").read_text().splitlines()[3:]
    start = json.loads(lines[0])
    roster = start["events"][0]["seriesState"]["games"][0]["teams"][0]["players"]
    roster.append(dict(roster[0], id="0", participationStatus="inactive", position=None, alive=True))
    lines[0] = json.dumps(start)
    meta = {"g2": {"valid": True, "match_id": "test", "date": "2026"}}
    r, = read_rounds(lambda: iter(lines), [], meta, {}, {})
    assert len(r.players) == 10
    assert r.players[0].pid == "d0"
    assert r.deaths == {0: 8.25}


def test_rolled_back_score_drops_old_round_and_its_casts():
    lines = (Path(__file__).parent / "mini_feed.jsonl").read_text().splitlines()[3:]
    undo = json.loads(lines[-1])
    undo["events"][0]["type"] = "team-!won-round"
    retry = [lines[0], lines[-1]]
    stream = lines + [json.dumps(undo)] + retry
    meta = {"g2": {"valid": True, "match_id": "test", "date": "2026"}}
    casts = []
    r, = read_rounds(lambda: iter(stream), [], meta, {}, {}, casts=casts)
    assert r.round_id == "g2-1"
    assert not r.events and not casts
