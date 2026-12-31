"""Synthetic regressions for the pre-simulator review."""
import numpy as np
import pytest
from dataclasses import replace
import json

from sparring.dataset import split

torch = pytest.importorskip("torch")

from sparring.evaluate import compare
from sparring.model import Net, encode
from sparring.state import view_at
from sparring.train import run_epoch
from sparring.yard import YARD, make_round


def test_missing_horizon_cannot_select_checkpoint():
    view = view_at(make_round(1, 1), 2, YARD, [[False] * 8] * 8)
    data = encode([view], 8)
    data["targets"] = torch.full((1, 2, 5), -100, dtype=torch.long)
    data["targets"][0, 0, 0] = 0
    with pytest.raises(ValueError, match="horizon"):
        run_epoch(Net(8, d=16, layers=1, ff=32), data)


@pytest.mark.filterwarnings("error")
def test_no_movers_cannot_pass_gate():
    hits = {k: np.array([True, False]) for k in ("blind", "model", "stay", "similar")}
    hits["model"] = np.ones(2, bool)
    result = compare(np.array(["one", "one"]), hits, np.zeros(2, bool))
    assert result["all"]["n"] == 2 and result["all"]["accuracy"]["model"] == 1
    assert result["movers"] == dict(n=0, matches=0, accuracy={}, differences={})
    assert result["gates"] == dict(overall=True, movers=False, information=False)
    assert not result["passed"]
    json.dumps(result, allow_nan=False)


def test_same_day_split_orders_whole_series_by_id():
    r = make_round(0, 0)
    rounds = [replace(r, match_id=i, round_id=str(j)) for j, i in enumerate("cbaba")]
    parts = split(rounds, train=1/3, tune=1/3)
    assert {key: [q.match_id for q in group] for key, group in parts.items()} == {
        "train": ["a", "a"], "tune": ["b", "b"], "test": ["c"]
    }


@pytest.mark.filterwarnings("error")
@pytest.mark.parametrize("y2,y5", [(0, None), (None, 0)])
def test_only_one_horizon_available(y2, y5):
    from sparring.evaluate import summarize
    result = summarize([("series", y2, y5, 1, 1, 0, 0, 1)])
    assert result["two_seconds"]["n"] == int(y2 is not None)
    assert result["two_seconds"]["model"] == (None if y2 is None else 1.)
    assert result["all"]["n"] == int(y5 is not None)
    if y5 is None:
        assert not any(result["gates"].values())
    else:
        assert result["all"]["accuracy"]["model"] == 1.
    json.dumps(result, allow_nan=False)
