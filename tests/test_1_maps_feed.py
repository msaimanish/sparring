"""WP 1.1 and 1.2."""
import pathlib
import pytest
from sparring.types import UNKNOWN
from sparring.yard import A_MAIN, A_SITE, B_MAIN, B_SITE, MID, YARD

HERE = pathlib.Path(__file__).parent


@pytest.mark.parametrize("x,y,want", [(0, 1800, A_SITE), (450, 900, A_MAIN), (451, 900, MID), (1800, 1350, B_SITE),
                                      (-600, 1800, A_SITE), (-701, 1800, UNKNOWN)])
def test_area_of(x, y, want):
    from sparring.maps import area_of
    assert area_of(YARD, x, y) == want


def test_hops(answers):
    from sparring.maps import hops
    assert hops(YARD) == answers["hops"]


@pytest.mark.parametrize("x,y,ax,ay,want", [(0, 950, 0, 1, A_SITE), (1800, 900, 0, 1, B_SITE), (1800, 900, 1, 0, B_MAIN),
                                            (0, 900, 0, 0, A_MAIN), (900, 0, -0.7, 0.7, A_MAIN), (900, 0, 0, 1, MID)])
def test_aim_area(x, y, ax, ay, want):
    from sparring.maps import aim_area
    assert aim_area(YARD, x, y, ax, ay) == want


@pytest.fixture(scope="module")
def mini():
    from sparring.feed import read_rounds
    feed, sup = HERE / "mini_feed.jsonl", HERE / "mini_supplement.jsonl"
    meta = {g: {"match_id": "s1", "date": "2026-01-01", "valid": True} for g in ("g1", "g2")}
    return read_rounds(lambda: iter(feed.read_text().splitlines()), sup.read_text().splitlines(), meta,
                       {"sky-smoke": "smoke", "dog": "recon"}, {})


def test_rolled_back_game_is_dropped(mini):
    assert [r.round_id for r in mini] == ["g2-1"]


def test_stale_positions_are_not_samples(mini):
    r = mini[0]
    assert [q.t for q in r.samples[1]] == [0.0]            # d1 never moved and was never touched
    assert [q.t for q in r.samples[4]] == [0.0, 5.0]       # d4 did not move but was hit


def test_death_stops_samples(mini):
    r = mini[0]
    assert r.deaths == {0: 8.25}
    assert [q.t for q in r.samples[0]] == [0.0, 8.25]


def test_cast_uses_the_supplement(mini):
    smoke, dog = [e for e in mini[0].events if e.kind in ("smoke", "recon")]
    assert (smoke.t, smoke.slot, smoke.x, smoke.y, smoke.ax, smoke.ay) == (4.5, 5, 20.0, 950.0, 0.0, 1.0)
    assert (dog.kind, dog.ax, dog.ay) == ("recon", 0.0, 0.0)
    assert mini[0].end == 21.0


def test_weapons_at_round_start(mini):
    assert {p.slot: p.weapons for p in mini[0].players if p.side == "D"} == {
        0: ("vandal",), 1: ("vandal",), 2: ("vandal",), 3: ("operator",), 4: ("vandal",)}
