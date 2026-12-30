import json
import pathlib
import pytest
from sparring.yard import YARD, make_world

HERE = pathlib.Path(__file__).parent


@pytest.fixture(scope="session")
def answers():
    return json.loads((HERE / "answers.json").read_text())


@pytest.fixture(scope="session")
def world():
    return make_world()


@pytest.fixture(scope="session")
def parts(world):
    from sparring.dataset import split
    return split(world)


@pytest.fixture(scope="session")
def seen(parts):
    from sparring.tables import visibility
    return visibility(parts["train"], YARD)


@pytest.fixture(scope="session")
def qs(parts, seen):
    from sparring.dataset import queries
    return {k: queries(v, YARD, seen) for k, v in parts.items()}
