"""Synthetic coverage for matched observations, batching and intervention controls."""
from dataclasses import replace

import numpy as np
import pytest

from plans import DIRECT, FAKE, LEAGUE, OWN
from sparring.compare import compare_fake
from sparring.gate2 import collect, prepare_round, score
from sparring.policy import RulePolicy
from sparring.sim import choose_setup, many, run, summary
from sparring.types import Sample
from sparring.yard import A_MAIN, A_SITE, B_SITE, HOMES, MID, YARD, make_round


class Recorder:
    def __init__(self):
        self.views = []

    def probs_all(self, view):
        self.views.append(view)
        return {s: [int(i == a) for i in range(8)] for s, a in enumerate(view.areas) if view.alive[s]}


def test_cast_between_ticks_uses_original_location(seen):
    p = replace(DIRECT, casts=((13., 5, "smoke", A_SITE),))
    policy = Recorder()
    run(p, HOMES, policy, YARD, seen, np.random.default_rng(1), T=16)
    assert not any(k.kind == "smoke" for k in policy.views[6].known)
    cast, = [k for k in policy.views[7].known if k.kind == "smoke"]
    assert (cast.area, cast.aim, cast.t) == (DIRECT.routes[5][0][1], A_SITE, 13)


def test_killed_attacker_seen_then_loses_future_cast(seen):
    p = replace(DIRECT, first="defence", casts=((18., 5, "smoke", A_SITE),))
    policy = Recorder()
    frames, contact = run(p, HOMES, policy, YARD, seen, np.random.default_rng(1), T=20)
    assert contact == (16, 0, 5, A_SITE)
    assert 5 not in frames[8][2]
    assert len([k for k in policy.views[8].known if k.kind == "sight" and k.t == 16]) == 4
    assert not any(k.kind == "smoke" for k in policy.views[9].known)


def test_paired_route_and_flash(seen):
    plans = compare_fake(DIRECT, 9, FAKE.routes[9], 8., B_SITE)
    batches = {name: many(plan, OWN, LEAGUE, RulePolicy(YARD), YARD, seen, T=22, runs=20)
               for name, plan in plans.items()}
    for (route, _), (flash, _) in zip(batches["route"], batches["flash"]):
        assert route[:5] == flash[:5]
        assert [f[2] for f in route] == [f[2] for f in flash]


def test_no_hit_not_counted_as_empty(seen):
    runs = many(DIRECT, OWN, LEAGUE, RulePolicy(YARD), YARD, seen, runs=2, T=8)
    s = summary(runs, YARD, YARD.sites["A"])
    assert s["hits"] == 0 and s["empty"] == [None]*8 and s["within"][1][0] == 0


def test_batched_policy_replays_single_streams(seen):
    torch = pytest.importorskip("torch")
    from sparring.model import Net, NetPolicy
    torch.manual_seed(7)
    torch.set_num_threads(1)
    policy = NetPolicy(Net(8, d=16, layers=1, ff=32), [[True]*8]*8)
    results = many(FAKE, OWN, LEAGUE, policy, YARD, seen, runs=6, seed=42, T=20)
    for i, expected in enumerate(results):
        rng = np.random.default_rng([42, i])
        setup = choose_setup(OWN, LEAGUE, rng)
        assert run(FAKE, setup, policy, YARD, seen, rng, T=20) == expected
    fixed = NetPolicy(policy.net, np.eye(8, dtype=bool))
    frames, _ = run(DIRECT, HOMES, fixed, YARD, seen, np.random.default_rng(2), T=20)
    assert all(d == HOMES for _, d, _ in frames)


def test_gate_matches_yard_reference(parts, seen):
    cases, excluded = collect(parts["test"], YARD)
    assert len(cases) == 149 and excluded == {"missing_setup": 91}
    a = score(cases, RulePolicy(YARD), seen, runs=2, batch=34)
    b = score(cases, RulePolicy(YARD), seen, runs=2, batch=64)
    assert a == b
    assert [round(row["actual"]*100, 1) for row in a["rows"]] == [41.1, 43.2, 66.7, 69.9, 48.3]


def test_paired_slots_and_dead_entry():
    r = make_round(0, 1)
    positions = {s: [Sample(0, *YARD.centres[MID])] for s in range(10)}
    positions[0].append(Sample(9.5, *YARD.centres[A_MAIN]))
    positions[5].append(Sample(9, *YARD.centres[A_SITE]))
    r = replace(r, samples=positions, deaths={5: 9.5}, events=[])
    case, reason = prepare_round(r, YARD)
    assert reason is None and case.hit == 10
    assert case.observed[0] == {0: A_MAIN}
    assert case.ticks[5][2] == 4 and 5 not in case.ticks[5][1]
    assert case.setup.areas == (MID,)*5
