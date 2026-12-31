"""Defensive checks for invalid telemetry and first contact."""
from dataclasses import replace

import numpy as np

from sparring.gate2 import _observed
from sparring.policy import RulePolicy
from sparring.sim import run, summary
from sparring.types import Plan, Sample
from sparring.yard import A_SITE, A_SPAWN, HOMES, YARD, make_round


def test_ignore_observation_after_death():
    r = make_round(0, 1)
    r = replace(r, samples={**r.samples, 0: [Sample(10.8, *YARD.centres[A_SITE])]}, deaths={0: 10.5})
    assert 0 not in _observed(r, 10, YARD)


def test_first_contact_on_site_counts_even_if_only_entrant_dies(seen):
    p = Plan({s: ((0, A_SITE if s == 5 else A_SPAWN),) for s in range(5, 10)}, first="defence")
    result = run(p, HOMES, RulePolicy(YARD), YARD, seen, np.random.default_rng(2), T=4)
    assert result[1] == (0, 0, 5, A_SITE)
    assert 5 not in result[0][0][2]
    metrics = summary([result], YARD, YARD.sites["A"])
    assert metrics["hits"] == 1
    assert metrics["within"][2][0] == 1


def test_post_death_sample_does_not_displace_valid_sample():
    r = make_round(0, 1)
    samples = [Sample(9.1, *YARD.centres[A_SPAWN]), Sample(10.8, *YARD.centres[A_SITE])]
    r = replace(r, samples={**r.samples, 0: samples}, deaths={0: 10.5})
    assert _observed(r, 10, YARD)[0] == A_SPAWN
