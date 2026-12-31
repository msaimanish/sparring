import pytest
from fastapi.testclient import TestClient
from sparring import api
from sparring.webdata import record
from sparring.types import Sample, Round, Player

client = TestClient(api.app)


def payload():
    return dict(opponent="Test", site="A", routes={str(i): [[0, 0]] for i in range(5,10)})


@pytest.mark.parametrize("bad", [
    {"routes": {}}, {"casts": [[2, 6, "flash", 40]]}, {"casts": [[1, 6, "flash", 0]]},
    {"casts": [[0, 6, "flash", 1]]*21}, {"seed": -1}, {"first": "kill"},
    {"routes": dict(payload()["routes"], **{"5": [[0,1],[0,2]]})},
    {"routes": dict(payload()["routes"], **{"6": [[0,True]]})},
    {"routes": dict(payload()["routes"], **{"10": [[0,0]]})},
])
def test_reject_invalid(bad):
    assert client.post("/run", json=payload() | bad).status_code == 422


def test_request(monkeypatch):
    monkeypatch.setattr(api, "haven", lambda: {"teams": {"Test": {}}})
    monkeypatch.setattr(api, "simulate", lambda data: {"route": api.Request.model_validate_json(data).plan().routes[5]})
    assert client.post("/run", json=payload()).json() == {"route":[[0,0]]}
    assert client.post("/run", json=payload() | {"opponent":"Other"}).status_code == 404
    assert client.get("/api/scout/-1").status_code == 404


def test_observed_expiry():
    from sparring.types import GameMap
    m = GameMap(("x",), ((0,0),), (), {})
    r = Round("id","match","","Test",10,[],{0:[Sample(2,0,0),Sample(10,0,0)]})
    assert [f[0] for f in record(r,[],m,{})["frames"]] == [-1,0,0,0,-1,0]
