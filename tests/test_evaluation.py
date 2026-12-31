import pytest
import numpy as np

from sparring.baselines import teammates
from sparring.dataset import Query
from sparring.state import view_at
from sparring.types import UNKNOWN
from sparring.yard import YARD, make_round
from dataclasses import replace


def test_unknown_and_dead_teammates_do_not_match():
    view = view_at(make_round(0, 0), 0, YARD, [[False]*8]*8)
    view = replace(view, areas=(0, 2, UNKNOWN, 1, 2), alive=(True, True, True, False, True))
    assert teammates(Query("r", "m", 0, view, None, 2)) == (2, 2)


def test_matched_movement_gate():
    pytest.importorskip("torch")
    from sparring.evaluate import checks, compare
    with pytest.raises(ValueError):
        checks(dict(train=["a-one"], test=["a-two"]))
    ids = np.array(["a", "a", "b", "b"])
    moving = np.array([False, True, False, True])
    hits = dict(stay=~moving, similar=~moving, model=np.ones(4, bool), blind=~moving)
    result = compare(ids, hits, moving)
    assert result["passed"] and result["movers"]["n"] == 2
    assert result["all"]["differences"]["similar"] == (0.5, 0.5, 0.5)
    hits["blind"] = hits["model"]
    assert not compare(ids, hits, moving)["passed"]


def test_grouped_prediction_order():
    torch = pytest.importorskip("torch")
    from sparring.evaluate import predict
    from sparring.model import Net, encode
    net = Net(8, d=16, layers=1, ff=32, drop=0).eval()
    v = view_at(make_round(0, 0), 8, YARD, [[True]*8]*8)
    qs = [Query("r", "m", s, v, None, None) for s in (3, 0, 4)]
    with torch.no_grad():
        expected = torch.stack([x.argmax(-1) for x in net(encode([v], 8))], dim=-1)[0]
    assert np.array_equal(predict(net, qs), expected[[3, 0, 4]].numpy())
