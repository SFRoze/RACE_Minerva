from __future__ import annotations
import math
from dataclasses import dataclass
from typing import List

import torch
import torch.nn as nn


class PaceNet(nn.Module):
    """A simple MLP to predict lap time from engineered features.

    This is a placeholder architecture; tune hidden sizes/features later.
    """

    def __init__(self, in_dim: int, hidden: List[int] | None = None):
        super().__init__()
        hidden = hidden or [64, 64]
        layers = []
        d = in_dim
        for h in hidden:
            layers += [nn.Linear(d, h), nn.ReLU(), nn.Dropout(0.1)]
            d = h
        layers += [nn.Linear(d, 1)]
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)


@dataclass
class NNTrainConfig:
    epochs: int = 50
    lr: float = 1e-3
    weight_decay: float = 1e-4
    batch_size: int = 64


def train_pacenet(X: torch.Tensor, y: torch.Tensor, cfg: NNTrainConfig | None = None) -> PaceNet:
    cfg = cfg or NNTrainConfig()
    model = PaceNet(X.shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(cfg.epochs):
        perm = torch.randperm(X.size(0))
        for i in range(0, X.size(0), cfg.batch_size):
            idx = perm[i : i + cfg.batch_size]
            xb, yb = X[idx], y[idx]
            opt.zero_grad()
            pred = model(xb)
            loss = loss_fn(pred, yb)
            loss.backward()
            opt.step()
    return model

