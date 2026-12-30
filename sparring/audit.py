"""Check one decision per round against a version with the future removed."""
from collections import Counter
from dataclasses import replace
import json

from .grid import CACHE
from .haven import games, load
from .state import view_at
from .types import TICK, UNKNOWN


def prefix(r, t):
    return replace(r, end=t,
                   samples={s: [q for q in h if q.t <= t] for s, h in r.samples.items()},
                   events=[e for e in r.events if e.t <= t],
                   deaths={s: u for s, u in r.deaths.items() if u <= t})


def audit():
    m, data = load()
    sees = data["visibility"]
    matches = set()
    ids = set()
    report = {}
    for part, files in data["parts"].items():
        counts = Counter()
        for rs in games(files):
            if rs[0].match_id in matches:
                raise ValueError("Repeated match across files")
            matches.add(rs[0].match_id)
            for r in rs:
                if r.round_id in ids or r.match_id != rs[0].match_id:
                    raise ValueError("Round identity mismatch")
                ids.add(r.round_id)
                for s, samples in r.samples.items():
                    if not (0 <= samples[0].t <= samples[-1].t <= r.deaths.get(s, r.end)):
                        raise ValueError("Sample outside lifetime")
                    if any(a.t >= b.t for a, b in zip(samples, samples[1:])):
                        raise ValueError("Non-increasing sample times")
                t = int(r.end / (2*TICK))*TICK
                v = view_at(r, t, m, sees)
                if v != view_at(prefix(r, t), t, m, sees):
                    raise ValueError(f"Prefix mismatch in {r.round_id}")
                counts["views"] += 1
                counts["alive"] += sum(v.alive)
                counts["known_positions"] += sum(a != UNKNOWN and live for a, live in zip(v.areas, v.alive))
        report[part] = dict(counts)
    print(json.dumps(report))
    (CACHE / "audit.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    audit()
