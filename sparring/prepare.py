"""Prepare local prediction questions one match at a time."""
from concurrent.futures import ProcessPoolExecutor
import pickle

from .dataset import queries
from .grid import CACHE
from .haven import load, games

RUN = CACHE / "prediction"
QUESTIONS = RUN / "questions"


def prepare(name):
    m, data = load()
    rounds = next(games([name]))
    qs = queries(rounds, m, data["visibility"])
    dest = QUESTIONS / (name + ".pkl")
    with dest.open("wb") as f:
        pickle.dump(qs, f, protocol=5)
    return len(qs)


def grouped(names):
    for name in names:
        with (QUESTIONS / (name + ".pkl")).open("rb") as f:
            yield pickle.load(f)


if __name__ == "__main__":
    QUESTIONS.mkdir(parents=True, exist_ok=True)
    _, data = load()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for part, names in data["parts"].items():
            print(part, sum(pool.map(prepare, names)), flush=True)
