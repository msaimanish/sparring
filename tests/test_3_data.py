"""WP 1.4, 1.6, 2.1 to 2.3."""
import pytest
from sparring.yard import YARD


def test_tables(parts, seen, answers):
    from sparring.tables import reach
    assert seen == answers["visibility"]
    assert reach(parts["train"], YARD) == answers["reach"]


def test_split(parts):
    ids = {k: {r.match_id for r in v} for k, v in parts.items()}
    assert [len(ids[k]) for k in ("train", "tune", "test")] == [42, 6, 12]
    assert not ids["train"] & ids["test"] and not ids["train"] & ids["tune"] and not ids["tune"] & ids["test"]
    assert max(r.date for r in parts["train"]) <= min(r.date for r in parts["test"])


def test_queries(qs, answers):
    assert {k: len(v) for k, v in qs.items()} == answers["queries"]


def test_baselines(qs, answers):
    from sparring.baselines import Similar, stay
    from sparring.score import accuracy, match_interval
    te = [q for q in qs["test"] if q.y5 is not None]
    y = [q.y5 for q in te]
    assert len(te) == answers["scored"]
    a = [stay(q) for q in te]
    assert accuracy(a, y) == pytest.approx(answers["stay"], abs=1e-9)
    similar = Similar(qs["train"], YARD)
    b = [similar(q) for q in te]                          # about a minute in plain Python
    assert accuracy(b, y) == pytest.approx(answers["similar"], abs=1e-9)
    moved = [i for i, q in enumerate(te) if q.y5 != q.view.areas[q.slot]]
    assert accuracy([b[i] for i in moved], [y[i] for i in moved]) == pytest.approx(answers["similar_moved"], abs=1e-9)
    got = match_interval([q.match_id for q in te], [p == t for p, t in zip(b, y)], [p == t for p, t in zip(a, y)])
    assert got == pytest.approx(answers["interval"], abs=1e-9)


def test_wilson(answers):
    from sparring.score import wilson
    for k, n, lo, hi in answers["wilson"]:
        assert wilson(k, n) == pytest.approx((lo, hi), abs=1e-6)
