from dataclasses import replace

from sparring.scout import observations, report
from sparring.yard import make_round


def test_team_round_counts_and_cast_origins():
    rounds = [make_round(0, i) for i in range(5)]
    r = rounds[0]
    r.players[0] = replace(r.players[0], weapons=("operator",))
    r.players[1] = replace(r.players[1], weapons=("operator",))
    setup = dict(round_id=r.round_id, pid=r.players[0].pid, ability="alarmbot",
                 position=dict(x=1, y=2), t=-4)
    casts = [setup, setup, dict(setup, pid=r.players[6].pid), dict(setup, t=1)]
    rows = observations(rounds, casts)[r.team]
    assert sum(row[1] for row in rows) == 1
    assert rows[0][3]["alarmbot"] == [(1, 2), (1, 2)]
    assert report(rounds, casts).count("1 / 5") == 2
