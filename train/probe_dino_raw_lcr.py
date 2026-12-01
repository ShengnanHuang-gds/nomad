"""Prove where heading lives: linear probe on RAW DINO tokens (before transformer).

cls = DINO CLS only
lcr = left/center/right mean of DINO patches (no transformer mix)
"""
import os
import cv2  # noqa: F401
import numpy as np
import torch
import torch.nn as nn
from tqdm import tqdm

from eval_by_distance import load_config
from train_goal_dir import FAR_STEPS, cos_error
from train_goal_dino import (
    CACHE_DIR,
    DFT_VAL_LIST,
    PairBatches,
    build_pairs,
    draw,
    load_cache,
    loader,
)

GW = 8
DEAD_FAR = FAR_STEPS


class Probe(nn.Module):
    def __init__(self, dim, mode):
        super().__init__()
        self.mode = mode
        self.lin = nn.Linear(dim if mode == "cls" else dim * 3, 2)

    def feat(self, curr):
        if self.mode == "cls":
            return curr[:, 0]
        grid = curr[:, 1:].reshape(curr.size(0), -1, GW, curr.size(-1))
        left = grid[:, :, :3].mean(dim=(1, 2))
        mid = grid[:, :, 3:5].mean(dim=(1, 2))
        right = grid[:, :, 5:].mean(dim=(1, 2))
        return torch.cat([left, mid, right], dim=-1)

    def forward(self, curr):
        return nn.functional.normalize(self.lin(self.feat(curr)), dim=-1, eps=1e-6)


def run_epoch(model, load, device, train, opt=None):
    model.train(train)
    errs, far, n = [], [], 0
    for batch in load:
        curr, _g, target, steps = batch[0].to(device).float(), batch[1], batch[2].to(device).float(), batch[3].to(device)
        pred = model(curr)
        tgt = nn.functional.normalize(target, dim=-1, eps=1e-6)
        loss = (1.0 - (pred * tgt).sum(-1)).mean()
        if train:
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
        cos = cos_error(pred.detach(), target).clamp(-1, 1)
        errs.append(torch.rad2deg(torch.acos(cos)).cpu().numpy())
        far.append((steps >= DEAD_FAR).cpu().numpy())
        n += len(steps)
    e, f = np.concatenate(errs), np.concatenate(far)
    return float(np.median(e[f])) if f.any() else float(np.median(e))


def main():
    device = torch.device("cpu")
    config = load_config("config/nomad_b40.yaml")
    cache_path, rows, meta = load_cache(CACHE_DIR, "train")
    print("cache", meta.get("tokens"), meta.get("dim"), cache_path)
    with open(DFT_VAL_LIST) as f:
        val_trajs = {line.strip() for line in f if line.strip()}
    print("val trajs", len(val_trajs))
    train_pairs = build_pairs(config, "train", rows, lambda t: t not in val_trajs, 0.3, 0, "endpoint")
    val_pairs = build_pairs(config, "train", rows, lambda t: t in val_trajs, 0.3, 0, "endpoint")
    rng = np.random.default_rng(0)
    dim = int(meta["dim"])
    for mode in ("cls", "lcr"):
        model = Probe(dim, mode).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
        best = 1e9
        for ep in range(6):
            tr = loader(cache_path, train_pairs, draw(train_pairs, rng), 256, True, ep, 0, 0)
            va = loader(cache_path, val_pairs, draw(val_pairs, np.random.default_rng(1234)), 256, False, 0, 0, 0)
            run_epoch(model, tr, device, True, opt)
            val_far = run_epoch(model, va, device, False)
            best = min(best, val_far)
            print(f"[{mode}] ep {ep} val far heading {val_far:.2f} deg  best {best:.2f}", flush=True)
        print(f"DONE {mode} best val far {best:.2f} deg  (CLS pathact8 transformer was 9.2)", flush=True)

if __name__ == "__main__":
    main()
