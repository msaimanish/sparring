import numpy as np
import pytest

from sparring.haven import fit_map, project
from sparring.maps import area_of, hops
from sparring.replay import frames
from sparring.tables import visibility
from sparring.yard import YARD, make_round


def test_fit_uses_relative_coordinates_and_connects_each_area():
    plants = np.array([(4400, 0), (0, 0), (-4400, 0)] * 10)
    shifted = fit_map(plants * 2 + [800, 900])
    m = fit_map(plants)
    assert len(m.names) == len(set(m.names)) == 40
    assert max(map(max, hops(m))) < 99
    for i, point in enumerate(m.centres):
        assert area_of(m, *point) == i
        assert project(m, *point) == pytest.approx(project(shifted, *shifted.centres[i]))
    for site, point in zip("ABC", plants[:3]):
        assert area_of(m, *point) in m.sites[site]


def test_fit_rejects_missing_clusters():
    with pytest.raises(ValueError):
        fit_map([(0, 0)] * 12)


def test_replay_payload_excludes_attacker_tracks():
    r = make_round(0, 0)
    frames_out = frames(r, YARD, visibility([], YARD))
    assert [f["t"] for f in frames_out] == list(range(0, int(r.end)+1, 2))
    for f in frames_out:
        assert len(f["areas"]) == len(f["alive"]) == 5
        assert "samples" not in f and "events" not in f
        assert all(k["t"] <= f["t"] for k in f["known"])


def test_distant_combat_does_not_reveal_spawn():
    from sparring.haven import nearby_sight
    m = fit_map([(4400, 0), (0, 0), (-4400, 0)])
    all_pairs = [[True] * len(m.names) for _ in m.names]
    sees = nearby_sight(m, all_pairs)
    assert not sees[m.names.index("A Long")][m.names.index("Spawn East")]
    assert sees[m.names.index("B Site")][m.names.index("B Main")]
    assert not nearby_sight(m, [[False]*len(m.names) for _ in m.names])[0][m.names.index("A Back")]
