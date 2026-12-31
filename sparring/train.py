"""Fit on train, choose on tune. Evaluation has its own entry point."""
from collections import defaultdict
from itertools import groupby
import json
from time import monotonic

import torch
from torch.nn.functional import cross_entropy

from .haven import load
from .model import Net, encode
from .prepare import RUN, grouped

BATCH = 256
SEED = 7


def examples(files, areas):
    chunks = defaultdict(list)
    for qs in grouped(files):
        if not qs:
            continue
        views, labels = [], []
        for _, group in groupby(qs, key=lambda q: (q.round_id, q.view.t)):
            targets = [[-100]*5 for _ in range(2)]
            for q in group:
                for j, y in enumerate((q.y2, q.y5)):
                    if y is not None:
                        targets[j][q.slot] = y
            views.append(q.view)
            labels.append(targets)
        for k, x in encode(views, areas).items():
            chunks[k].append(x)
        chunks["targets"].append(torch.tensor(labels))
    if not chunks:
        raise ValueError("No prediction questions in split")
    return {k: torch.cat(v) for k, v in chunks.items()}


def run_epoch(net, data, opt=None):
    training = opt is not None
    net.train(training)
    y = data["targets"]
    if not (y != -100).any(dim=2).any(dim=0).all().item():
        raise ValueError("Each prediction horizon needs at least one label across the split")
    n = len(y)
    order = torch.randperm(n).to(y.device) if training else torch.arange(n, device=y.device)
    totals = torch.zeros((2, 3), device=y.device)
    with torch.set_grad_enabled(training):
        for ids in order.split(BATCH):
            batch = {k: v.index_select(0, ids) for k, v in data.items()}
            if training:
                opt.zero_grad(set_to_none=True)
            loss = 0
            for h, logits in enumerate(net(batch)):
                label = batch["targets"][:, h]
                count = (label != -100).sum()
                ce = cross_entropy(logits.flatten(0, 1), label.flatten(), reduction="sum")
                loss = loss + ce / count.clamp_min(1)
                totals[h, 0] += ce.detach()
                totals[h, 1] += (logits.detach().argmax(-1) == label).sum()
                totals[h, 2] += count
            if training:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
    a, b = totals.cpu().tolist()
    return dict(loss=a[0]/a[2]+b[0]/b[2], acc2=a[1]/a[2], acc5=b[1]/b[2])


def main():
    torch.manual_seed(SEED)
    torch.backends.mha.set_fastpath_enabled(False)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    m, data = load()
    net = Net(len(m.names)).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=3e-4, weight_decay=.05)
    print(device, sum(p.numel() for p in net.parameters()), flush=True)
    train, tune = [{k: v.to(device) for k, v in examples(data["parts"][part], len(m.names)).items()}
                   for part in ("train", "tune")]
    print("views", len(train["targets"]), len(tune["targets"]), flush=True)
    best, epoch_best, history = float("inf"), 0, []
    for epoch in range(1, 13):
        start = monotonic()
        tr = run_epoch(net, train, opt)
        val = run_epoch(net, tune)
        row = dict(epoch=epoch, train=tr, tune=val, seconds=round(monotonic()-start, 2))
        print(row, flush=True)
        history.append(row)
        checkpoint = dict(epoch=epoch, seed=SEED, state=net.state_dict(), areas=list(m.names))
        torch.save(checkpoint, RUN / "latest.pt")
        if val["loss"] < best:
            best, epoch_best = val["loss"], epoch
            torch.save(checkpoint, RUN / "best.pt")
        (RUN / "training.json").write_text(json.dumps(dict(best=epoch_best, epochs=history), indent=2))
        if epoch - epoch_best >= 3:
            break


if __name__ == "__main__":
    main()
