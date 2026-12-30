import json
from pathlib import Path

from sparring.feed import read_rounds

HERE = Path(__file__).parent


def test_partial_duplicate_and_missing_supplement():
    feed = [json.loads(line) for line in (HERE / "mini_feed.jsonl").read_text().splitlines()][3:]
    first = feed[1]["events"][0]
    first["seriesState"] = {"games": [{"id": "g2"}]}
    first["includesFullState"] = False
    duplicate = json.loads(json.dumps(feed[2]))
    game = duplicate["events"][0]["seriesState"]["games"][0]
    game["teams"][0]["players"][4]["position"]["x"] = 444
    feed.insert(3, duplicate)
    lines = list(map(json.dumps, feed))
    casts = []
    (r,) = read_rounds(lambda: iter(lines), [], {"g2": dict(match_id="s", date="2026", valid=True)},
                       {}, {}, casts=casts)
    assert [q.x for q in r.samples[4] if q.t == 5] == [444]
    assert [q.t for q in r.samples[0]] == [0, 8.25]
    assert not casts[0]["interpolated"]
    assert r.events[0].kind == "other" and r.events[0].ax == 0


def test_invalid_session_excluded():
    lines = (HERE / "mini_feed.jsonl").read_text().splitlines()
    assert not read_rounds(lambda: iter(lines), [], {"g2": {"valid": False}}, {}, {})
