from plans import DIRECT, FAKE
from sparring.compare import compare_fake
from sparring.yard import B_SITE


def test_route_then_flash():
    plans = compare_fake(DIRECT, 9, FAKE.routes[9], 8, B_SITE)
    assert plans["direct"] == DIRECT
    assert plans["route"].casts == DIRECT.casts
    assert plans["route"].routes == plans["flash"].routes
    assert plans["flash"] == FAKE
    assert plans["direct"].routes[9] != plans["route"].routes[9]
