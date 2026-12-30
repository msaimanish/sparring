from dataclasses import replace

from sparring.state import alive_at, known_at, target_at, view_at
from sparring.tables import visibility
from sparring.types import Event, Sample, UNKNOWN
from sparring.yard import A_SITE, B_SITE, MID, YARD, make_round


def point(t, area):
    return Sample(t, *YARD.centres[area])


def situation():
    return replace(make_round(0, 0), deaths={}, events=[],
                   samples={0: [point(0, A_SITE)], 5: [point(2, B_SITE)]})


def test_unseen_changes_and_future_cast_do_not_affect_view():
    r = situation()
    sees = visibility([], YARD)
    changed = replace(r, samples={0: r.samples[0], 5: [point(2, MID), point(2.1, A_SITE)]},
                      events=[Event(2.1, "flash", 5, None, 0, 1800)], deaths={0: 2.1})
    assert view_at(r, 2, YARD, sees) == view_at(changed, 2, YARD, sees)
    assert not alive_at(changed, 0, 2.1)


def test_sighting_age_limits_and_memory():
    r = situation()
    sees = visibility([], YARD)
    r.samples[5] = [point(2, A_SITE)]
    assert known_at(r, 22, YARD, sees)[0].t == 2
    assert not known_at(r, 22.01, YARD, sees)
    assert view_at(r, 4, YARD, sees).areas[0] == A_SITE
    assert view_at(r, 4.1, YARD, sees).areas[0] == UNKNOWN
    r.samples[5] = [point(5, A_SITE)]
    assert not known_at(r, 6, YARD, sees)


def test_target_tie_and_cast_filter():
    r = situation()
    r.samples[0] = [point(4, MID), point(6, A_SITE)]
    assert target_at(r, 0, 0, 5, YARD) == MID
    r.events = [Event(1, "flash", 0, None, 0, 1800), Event(2, "smoke", 5, None, 0, 1800)]
    assert [f.kind for f in known_at(r, 2, YARD, visibility([], YARD))] == ["smoke"]


def test_visibility_counts_rounds_not_damage_ticks():
    r = situation()
    r.events = [Event(2, "damage", 0, 5, 0, 1800)] * 5
    assert not visibility([r], YARD)[A_SITE][B_SITE]
    assert visibility([replace(r, round_id=str(i)) for i in range(3)], YARD)[B_SITE][A_SITE]
