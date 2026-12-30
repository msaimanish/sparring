"""Build an offline defender-view replay from ten training rounds."""
from base64 import b64encode
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

from .grid import CACHE
from .haven import games, load
from .state import view_at
from .types import TICK


def frames(r, m, sees):
    return [asdict(view_at(r, i*TICK, m, sees)) for i in range(int(r.end//TICK)+1)]


def main():
    m, data = load()
    density = np.load(CACHE / "density.npy")
    pixels = np.clip(np.log1p(density) * 32, 0, 255).astype("uint8")
    train = data["parts"]["train"]
    sample = [train[i] for i in np.linspace(0, len(train)-1, min(len(train), 10), dtype=int)]
    rounds = []
    for rs in games(sample):
        r = next((r for r in rs if any(e.kind == "plant" for e in r.events)), rs[0])
        rounds.append(dict(team=r.team, date=r.date, number=r.round_id.split("-")[-1],
                           frames=frames(r, m, data["visibility"])))
    bundle = dict(rounds=rounds, names=m.names, edges=m.edges, centres=m.centres,
                  density=b64encode(pixels.tobytes()).decode(), stats=data["stats"])
    template = Path(__file__).with_name("replay.html").read_text()
    output = CACHE / "replay.html"
    output.write_text(template.replace("/*BUNDLE*/", json.dumps(bundle).replace("<", "\\u003c")))
    print(output.resolve())


if __name__ == "__main__":
    main()
