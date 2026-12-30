"""WP 3.1 to 3.4. The learned policy. Chapter 5."""
from __future__ import annotations
import torch
from torch import nn
from .types import View


class Net(nn.Module):
    def __init__(self, n_areas: int, n_agents: int = 40, d: int = 128, layers: int = 4, heads: int = 4,
                 ff: int = 512, drop: float = 0.1):
        super().__init__()
        raise NotImplementedError

    def forward(self, batch: dict[str, torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor]:
        """(2-second logits, 5-second logits), each [batch, 5, n_areas]."""
        raise NotImplementedError


def encode(views: list[View], n_areas: int) -> dict[str, torch.Tensor]:
    """The ten tensors of table 5.1."""
    raise NotImplementedError


class NetPolicy:
    def __init__(self, net: Net, reach: list[list[bool]]):
        raise NotImplementedError

    def probs_all(self, view: View) -> dict[int, list[float]]:
        """Living defender slot -> chances, with unreachable areas at zero."""
        raise NotImplementedError
