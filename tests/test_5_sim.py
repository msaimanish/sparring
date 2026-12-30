"""WP 4.1 to 4.4. Uses the rule policy, so it needs no trained model."""
import numpy as np
import pytest
from sparring.yard import HOMES, YARD
from plans import DIRECT, FAKE, LEAGUE, OWN


def frames_json(frames):
    return [[t, list(d), [a[s] for s in sorted(a)]] for t, d, a in frames]


def test_pick():
    from sparring.sim import pick
    assert [pick([0.0, 0.35, 0.0, 0.65], u) for u in (0.0, 0.3499, 0.35, 0.9999999)] == [1, 1, 3, 3]


def test_rule_policy(answers, seen):
    from sparring.policy import RulePolicy
    from sparring.sim import run
    frames, contact = run(FAKE, HOMES, RulePolicy(YARD), YARD, seen, np.random.default_rng([1, 0]), 24.0)
    assert frames_json(frames) == answers["trace"]
    assert list(contact) == answers["contact"]


@pytest.mark.parametrize("name,plan", [("direct", DIRECT), ("fake", FAKE)])
def test_two_hundred_runs(name, plan, answers, seen):
    from sparring.policy import RulePolicy
    from sparring.sim import many, summary
    s = summary(many(plan, OWN, LEAGUE, RulePolicy(YARD), YARD, seen, T=32.0), YARD, YARD.sites["A"])
    want = answers["runs"][name]
    for k in (1, 2, 3):
        assert [s["within"][k][x] for x in (0, 2, 4, 6, 8, 10)] == pytest.approx(want["within"][str(k)])
    assert s["empty"] == pytest.approx(want["empty"])


def test_same_seed_same_runs(seen):
    from sparring.policy import RulePolicy
    from sparring.sim import many
    a, b = (many(FAKE, OWN, LEAGUE, RulePolicy(YARD), YARD, seen, runs=5, seed=9) for _ in range(2))
    assert a == b


def test_first_fight(answers, seen):
    import dataclasses
    from sparring.policy import RulePolicy
    from sparring.sim import run
    for who in ("attack", "defence"):
        f, c = run(dataclasses.replace(DIRECT, first=who), HOMES, RulePolicy(YARD), YARD, seen, np.random.default_rng([1, 0]), 24.0)
        assert [sum(d is not None for d in f[-1][1]), len(f[-1][2])] == ([4, 5] if who == "attack" else [5, 4])


def test_everyone_moves_at_once(seen):
    from sparring.sim import run

    class Copycat:                                         # go where the defender before you is standing now
        def probs(self, view, slot):
            return [float(a == view.areas[max(slot - 1, 0)]) for a in range(8)]

    frames, _ = run(DIRECT, (0, 2, 3, 4, 5), Copycat(), YARD, seen, np.random.default_rng(0), 2.0)
    assert frames[1][1] == (0, 0, 2, 3, 4)
