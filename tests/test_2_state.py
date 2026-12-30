"""WP 1.3 to 1.5."""
import dataclasses
import pytest
from sparring.types import Sample, UNKNOWN
from sparring.yard import A_SITE, YARD


def pack(v):
    return [v.t, list(v.areas), [round(a, 2) for a in v.ages], list(v.alive), v.attackers,
            [[round(k.t, 2), k.kind, k.area, k.aim] for k in v.known]]


def test_last_known(world):
    from sparring.state import last_known
    r = dataclasses.replace(world[0], samples={0: [Sample(1.0, 0, 1800), Sample(6.0, 900, 1800)]}, deaths={})
    assert last_known(r, 0, 0.5, YARD)[0] == UNKNOWN
    assert last_known(r, 0, 1.0, YARD) == (A_SITE, 0.0)
    assert last_known(r, 0, 5.9, YARD) == (A_SITE, pytest.approx(4.9))


def test_target(world):
    from sparring.state import target_at
    r = dataclasses.replace(world[0], samples={0: [Sample(1.0, 0, 1800), Sample(6.0, 900, 1800)]}, deaths={})
    assert target_at(r, 0, 1.0, 5.0, YARD) == 2
    assert target_at(r, 0, 2.0, 5.0, YARD) == 2            # exactly one second away still counts
    assert target_at(r, 0, 2.1, 5.0, YARD) is None
    assert target_at(dataclasses.replace(r, deaths={0: 5.5}), 0, 1.0, 5.0, YARD) is None


def test_views(world, seen, answers):
    from sparring.state import view_at
    r = world[answers["view_round"]]
    for t, want in answers["views"].items():
        assert pack(view_at(r, float(t), YARD, seen)) == want


def test_the_future_never_leaks(world, seen):
    from sparring.state import view_at
    for r in world[::97]:
        t = 14.0
        cut = dataclasses.replace(r, samples={s: [q for q in v if q.t <= t] for s, v in r.samples.items()},
                                  events=[e for e in r.events if e.t <= t],
                                  deaths={s: d for s, d in r.deaths.items() if d <= t})
        assert view_at(r, t, YARD, seen) == view_at(cut, t, YARD, seen)


def test_hidden_attackers_stay_hidden(world):
    from sparring.state import view_at
    blind = [[False] * 8 for _ in range(8)]
    r = world[1]
    gone = dataclasses.replace(r, samples={s: v for s, v in r.samples.items() if s < 5})
    assert view_at(r, 14.0, YARD, blind) == view_at(gone, 14.0, YARD, blind)
