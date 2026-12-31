"""Run a paired Haven rehearsal locally, using training setups only."""
import argparse
import json
from .compare import compare_fake
from .gate2 import load_net, opening
from .haven import games, load
from .prepare import RUN
from .sim import many, summary
from .types import Plan


def plans(m):
    area = m.names.index

    def route(*points):
        return tuple((t, area(label)) for t, label in points)

    long = route((0, "A Lobby"), (4, "A Garden"), (8, "A Ramp"), (12, "A Long"), (16, "A Site"))
    short = route((0, "A Lobby"), (4, "Sewer Bend"), (8, "Sewer"), (12, "A Short"), (16, "A Default"))
    mid = route((0, "Mid Window"), (6, "Mid Courtyard"), (10, "B Main"))
    direct = Plan({5: long, 6: long, 7: short, 8: short, 9: route((0, "Mid Window"))},
                  ((14, 5, "smoke", area("A Site")), (14, 7, "flash", area("A Default"))))
    return compare_fake(direct, 9, mid, 10, area("B Site"))


def main():
    from .model import NetPolicy
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team", default="G2 Esports")
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    m, data = load()
    net, epoch = load_net(m)
    gate = json.loads((RUN / "gate2.json").read_text())
    if epoch != gate["epoch"]:
        raise ValueError("Checkpoint epoch differs from Gate 2")
    policy = NetPolicy(net, data["reach"], gate["temperature"])
    own, league = [], []
    for rs in games(data["parts"]["train"]):
        for r in rs:
            setup = opening(r, m)
            if setup:
                league.append(setup)
                if r.team == args.team:
                    own.append(setup)
    if not own:
        parser.error("No training setups for this exact team name")
    out = dict(team=args.team, own=len(own), league=len(league), seed=args.seed,
               temperature=gate["temperature"], scenarios={})
    for name, plan in plans(m).items():
        trials = many(plan, own, league, policy, m, data["visibility"], args.runs, args.seed, 30.)
        metrics = summary(trials, m, m.sites[plan.site])
        out["scenarios"][name] = dict(metrics=metrics, example=trials[0][0])
        print(name, metrics["within"][3], flush=True)
    (RUN / "rehearsal.json").write_text(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
