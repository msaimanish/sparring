"""Paired evaluation on held-out series, after checkpoint selection."""
from dataclasses import replace
from itertools import chain
import json

import numpy as np
import torch

from .baselines import Similar, stay
from .haven import load
from .model import Net, encode
from .prepare import RUN, grouped
from .score import match_interval


def checks(parts):
    ids = [name.split("-")[0] for files in parts.values() for name in files]
    if len(ids) != len(set(ids)):
        raise ValueError("Series overlap between splits")


@torch.no_grad()
def predict(net, questions, blind=False):
    """Group by round and clock, then gather outputs in original question order."""
    views, indices, slots = [], [], []
    previous = None
    for q in questions:
        key = (q.round_id, q.view.t)
        if key != previous:
            views.append(replace(q.view, known=()) if blind else q.view)
            previous = key
        indices.append(len(views)-1)
        slots.append(q.slot)
    device = next(net.parameters()).device
    answers = []
    for start in range(0, len(views), 256):
        batch = encode(views[start:start+256], net.n_areas)
        logits = net({k: x.to(device) for k, x in batch.items()})
        answers.append(torch.stack([h.argmax(-1) for h in logits], dim=-1).cpu())
    return torch.cat(answers).numpy()[indices, slots]


def compare(ids, hits, moving):
    stats = {}
    for name, mask in (("all", np.ones_like(moving, dtype=bool)), ("movers", moving)):
        matches = ids[mask].tolist()
        if not matches:
            # No evidence for this group. Keep other scores, but never pass its gates.
            stats[name] = dict(n=0, matches=0, accuracy={}, differences={})
            continue
        acc = {k: float(v[mask].mean()) for k, v in hits.items()}
        diffs = {k: match_interval(matches, hits["model"][mask], v[mask])
                 for k, v in hits.items() if k != "model"}
        stats[name] = dict(n=len(matches), matches=len(set(matches)), accuracy=acc, differences=diffs)
    overall = stats["all"]["differences"]
    moves = stats["movers"]["differences"]
    gates = dict(overall=bool(overall) and all(overall[k][0] >= .03 and overall[k][1] > 0 for k in ("stay", "similar")),
                 movers=bool(moves) and moves["similar"][0] > 0,
                 information=bool(moves) and moves["blind"][1] > 0)
    return dict(**stats, gates=gates, passed=all(gates.values()))


def main():
    torch.set_num_threads(3)
    torch.backends.mha.set_fastpath_enabled(False)
    m, data = load()
    parts = data["parts"]
    checks(parts)
    ck = torch.load(RUN / "best.pt", map_location="cpu", weights_only=True)
    if ck["areas"] != list(m.names):
        raise ValueError("Map changed since training")
    net = Net(len(m.names))
    net.load_state_dict(ck["state"])
    net.eval()
    if torch.backends.mps.is_available():
        net.to("mps")
    similar = Similar(chain.from_iterable(grouped(parts["train"])), m)
    print("Training-only similarity index ready", flush=True)
    rows = []
    for qs in grouped(parts["test"]):
        if not qs:
            continue
        full = predict(net, qs)
        blind = predict(net, qs, True)
        for q, (p2, p5), (_, b5) in zip(qs, full, blind, strict=True):
            rows.append((q.match_id, q.y2, q.y5, stay(q), similar(q) if q.y5 is not None else None,
                         p2, p5, b5))
    result = summarize(rows)
    result["epoch"] = ck["epoch"]
    report = json.dumps(result, indent=2, allow_nan=False)
    print(report)
    (RUN / "results.json").write_text(report)


def summarize(rows):
    if not rows:
        raise ValueError("No held-out prediction questions")
    ids, y2, y5, current, nearby, p2, p5, b5 = map(np.asarray, zip(*rows))
    use = np.array([y is not None for y in y5])  # area 0 is valid
    hits = {k: v[use] == y5[use] for k, v in
            dict(stay=current, similar=nearby, model=p5, blind=b5).items()}
    result = compare(ids[use], hits, y5[use] != current[use])
    use2 = np.array([y is not None for y in y2])
    result["two_seconds"] = dict(
        n=int(use2.sum()),
        model=float((p2[use2] == y2[use2]).mean()) if use2.any() else None,
        stay=float((current[use2] == y2[use2]).mean()) if use2.any() else None,
    )
    return result


if __name__ == "__main__":
    main()
