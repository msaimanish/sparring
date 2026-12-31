"""Permutation-equivariant prediction of defender areas at two horizons."""
import numpy as np
import torch
from torch import nn

from .types import FRESH, KINDS, MAX_EVENTS, MEMORY, View


class Net(nn.Module):
    def __init__(self, n_areas: int, n_agents: int = 40, d: int = 128, layers: int = 4, heads: int = 4,
                 ff: int = 512, drop: float = 0.1):
        super().__init__()
        self.n_areas = n_areas
        self.area = nn.Embedding(n_areas + 1, d)
        self.aim = nn.Embedding(n_areas + 1, d)
        self.agent = nn.Embedding(n_agents, d)
        self.kind = nn.Embedding(len(KINDS), d)
        self.role = nn.Embedding(3, d)
        self.defender = nn.Linear(3, d)
        self.elapsed = nn.Linear(1, d)
        self.clock = nn.Linear(4, d)
        layer = nn.TransformerEncoderLayer(d, heads, ff, drop, activation="gelu",
                                           batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d)
        self.two = nn.Linear(d, n_areas)
        self.five = nn.Linear(d, n_areas)

    def forward(self, batch):
        b = batch
        defenders = self.area(b["area"]) + self.agent(b["agent"]) + self.defender(b["dnum"]) + self.role.weight[0]
        events = (self.kind(b["kind"]) + self.area(b["earea"]) + self.aim(b["eaim"])
                  + self.elapsed(b["enum"]) + self.role.weight[1])
        clock = self.clock(b["clock"])[:, None] + self.role.weight[2]
        x = torch.cat((defenders, events, clock), dim=1)
        mask = nn.functional.pad(~b["emask"], (5, 1), value=False)
        h = self.norm(self.encoder(x, src_key_padding_mask=mask)[:, :5])
        return self.two(h), self.five(h)


def encode(views: list[View], n_areas: int) -> dict[str, torch.Tensor]:
    n = len(views)
    area = np.full((n, 5), n_areas, dtype=np.int64)
    agent = np.empty_like(area)
    dnum = np.empty((n, 5, 3), np.float32)
    kind = np.zeros((n, MAX_EVENTS), np.int64)
    earea = np.full_like(kind, n_areas)
    eaim = earea.copy()
    enum = np.zeros((n, MAX_EVENTS, 1), np.float32)
    emask = np.zeros(kind.shape, bool)
    clock = np.empty((n, 4), np.float32)
    for i, v in enumerate(views):
        agent[i] = v.agents
        for s, a in enumerate(v.areas):
            if v.alive[s] and a >= 0:
                area[i, s] = a
            dnum[i, s] = (v.ages[s] / FRESH, v.loadouts[s] / 5000, v.alive[s])
        for j, k in enumerate(v.known):
            kind[i, j] = KINDS.index(k.kind)
            if k.area >= 0:
                earea[i, j] = k.area
            if k.aim >= 0:
                eaim[i, j] = k.aim
            enum[i, j, 0] = (v.t-k.t) / MEMORY
            emask[i, j] = True
        clock[i] = (v.t/100, any(k.kind == "plant" for k in v.known), v.attackers/5, sum(v.alive)/5)
    arrays = dict(area=area, agent=agent, dnum=dnum, dalive=dnum[:, :, 2].astype(bool),
                  kind=kind, earea=earea, eaim=eaim, enum=enum, emask=emask, clock=clock)
    return {name: torch.from_numpy(value) for name, value in arrays.items()}


class NetPolicy:
    """Mask unreachable destinations before sampling the two-second head."""
    def __init__(self, net: Net, reach: list[list[bool]], temperature=1.):
        self.net = net.eval()
        if not np.isfinite(temperature) or temperature <= 0:
            raise ValueError("Temperature must be positive")
        self.temperature = temperature
        self.reach = torch.tensor(reach, dtype=torch.bool)
        if self.reach.shape != (net.n_areas, net.n_areas) or not self.reach.diagonal().all():
            raise ValueError("Every area must allow staying put")

    @torch.inference_mode()
    def probs_batch(self, views):
        if not views:
            return []
        batch = encode(views, self.net.n_areas)
        device = next(self.net.parameters()).device
        logits = self.net({k: v.to(device) for k, v in batch.items()})[0].cpu()
        mask = self.reach[batch["area"].clamp_max(self.net.n_areas - 1)]
        mask |= (batch["area"] == self.net.n_areas).unsqueeze(-1)
        probs = (logits / self.temperature).masked_fill(~mask, -torch.inf).softmax(-1).tolist()
        return [{s: row[s] for s, alive in enumerate(v.alive) if alive}
                for v, row in zip(views, probs, strict=True)]

    def probs_all(self, view: View) -> dict[int, list[float]]:
        return self.probs_batch([view])[0]
