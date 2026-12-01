"""ViNT dataset with per-trajectory BC weights from Gazebo task metrics."""

from __future__ import annotations

import torch

from vint_train.data.vint_dataset import ViNT_Dataset


class WeightedViNT_Dataset(ViNT_Dataset):
    def __init__(
        self,
        traj_weights: dict[str, float] | None = None,
        default_weight: float = 1.0,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.traj_weights = traj_weights or {}
        self.default_weight = float(default_weight)

    def __getitem__(self, i: int):
        batch = super().__getitem__(i)
        traj_name = self.index_to_data[i][0]
        w = float(self.traj_weights.get(traj_name, self.default_weight))
        return (*batch, torch.tensor(w, dtype=torch.float32))