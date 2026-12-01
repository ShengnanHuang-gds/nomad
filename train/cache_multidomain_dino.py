#!/usr/bin/env python3
"""Cache frozen DINOv2 vits14_reg tokens (orig + horizontal flip) for multi-domain wp_head retraining.

Caches:
  - scand_train             (real indoor+outdoor rectilinear camera, train split only)
  - recon_train             (outdoor wide-angle Jackal, train split only)
  - seattle_train           (urban Warthog/Jackal, train split only)
  - gostanford_crop65_train (500 GoStanford train trajs center-cropped 65% to simulate narrow FOV)

Strictly excludes all test splits and the GoStanford validation list.
"""

from __future__ import annotations

import json
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

TRAIN_DIR = Path(__file__).resolve().parent
if str(TRAIN_DIR) not in sys.path:
    sys.path.insert(0, str(TRAIN_DIR))

from cache_dino_features import IMAGENET_MEAN, IMAGENET_STD, tokens as dino_tokens
from vint_train.data.data_utils import IMAGE_ASPECT_RATIO

NOMAD_ROOT = Path("/mnt/c/Users/61078/Desktop/nomad")
SPLITS_ROOT = TRAIN_DIR / "vint_train" / "data" / "data_splits"
CACHE_BASE = TRAIN_DIR / "logs" / "dino_cache" / "dinov2_vits14_reg"
LOCAL_DINO_REPO = Path("/mnt/c/Users/61078/.cache/torch/hub/facebookresearch_dinov2_main")
VAL_LIST_FILE = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dft_2026_10_13_15_42_07" / "val_trajectories.txt"

DINO_SIZE = (224, 168)  # (W, H)
DINO_POOL = 2


class MultiDomainFrameDataset(Dataset):
    def __init__(self, data_folder: Path, keys: list[tuple[str, int]], crop_frac: float = 1.0):
        self.data_folder = data_folder
        self.keys = keys
        self.crop_frac = float(crop_frac)
        self.mean = torch.tensor(IMAGENET_MEAN, dtype=torch.float32).view(3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD, dtype=torch.float32).view(3, 1, 1)

    def __len__(self):
        return len(self.keys)

    def __getitem__(self, idx: int):
        traj_name, t = self.keys[idx]
        img = Image.open(self.data_folder / traj_name / f"{t}.jpg").convert("RGB")
        w, h = img.size
        # Optional central zoom crop to simulate narrower pinhole FOV (removes fisheye border)
        if self.crop_frac < 0.999:
            nw = max(16, int(round(w * self.crop_frac)))
            nh = max(16, int(round(h * self.crop_frac)))
            x0 = (w - nw) // 2
            y0 = (h - nh) // 2
            img = img.crop((x0, y0, x0 + nw, y0 + nh))
            w, h = img.size
        if w > h:
            cw = int(h * IMAGE_ASPECT_RATIO)
            if cw < w:
                img = img.crop(((w - cw) // 2, 0, (w + cw) // 2, h))
        img = img.resize(DINO_SIZE, Image.BICUBIC)
        x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
        x = (x - self.mean) / self.std
        return x


def collect_keys(
    data_folder: Path,
    split_file: Path,
    exclude: set[str] | None = None,
    max_trajs: int = 0,
) -> list[tuple[str, int]]:
    names = [ln.strip() for ln in split_file.read_text().splitlines() if ln.strip()]
    if exclude:
        names = [n for n in names if n not in exclude]
    if max_trajs > 0 and len(names) > max_trajs:
        idxs = np.linspace(0, len(names) - 1, max_trajs, dtype=int)
        names = [names[i] for i in idxs]

    keys: list[tuple[str, int]] = []
    ok_trajs = 0
    for tn in names:
        td = data_folder / tn
        pkl = td / "traj_data.pkl"
        if not pkl.is_file():
            continue
        with pkl.open("rb") as f:
            n = len(pickle.load(f)["position"])
        if n < 10:
            continue
        # Quick verify first and last jpg exist
        if not (td / "0.jpg").is_file() or not (td / f"{n - 1}.jpg").is_file():
            continue
        # Verify all jpgs exist
        if not all((td / f"{t}.jpg").is_file() for t in range(n)):
            continue
        keys.extend((tn, t) for t in range(n))
        ok_trajs += 1
    print(f"  collected {ok_trajs} complete trajs, {len(keys)} frames from {data_folder}", flush=True)
    return keys


@torch.no_grad()
def build_cache(
    dino: torch.nn.Module,
    device: torch.device,
    cache_name: str,
    data_folder: Path,
    keys: list[tuple[str, int]],
    crop_frac: float = 1.0,
    batch_size: int = 128,
):
    out_dir = CACHE_BASE / cache_name
    meta_file = out_dir / "meta.json"
    if meta_file.is_file():
        prev = json.loads(meta_file.read_text())
        if prev.get("frames") == len(keys) and prev.get("flip") is True:
            print(f"[SKIP] {cache_name} already cached ({len(keys)} frames)", flush=True)
            return

    out_dir.mkdir(parents=True, exist_ok=True)
    n = len(keys)
    n_tokens = 1 + (DINO_SIZE[1] // 14 // DINO_POOL) * (DINO_SIZE[0] // 14 // DINO_POOL)
    dim = 384
    feats = np.lib.format.open_memmap(out_dir / "features.npy", mode="w+", dtype=np.float16, shape=(n, n_tokens, dim))
    feats_flip = np.lib.format.open_memmap(out_dir / "features_flip.npy", mode="w+", dtype=np.float16, shape=(n, n_tokens, dim))

    ds = MultiDomainFrameDataset(data_folder, keys, crop_frac=crop_frac)
    dl = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=4, pin_memory=True)

    t0 = time.time()
    offset = 0
    for step, x in enumerate(dl):
        b = x.shape[0]
        x = x.to(device, non_blocking=True).half()
        tok = dino_tokens(dino, x, DINO_POOL).half().cpu().numpy()
        tok_f = dino_tokens(dino, torch.flip(x, dims=[-1]), DINO_POOL).half().cpu().numpy()
        feats[offset : offset + b] = tok
        feats_flip[offset : offset + b] = tok_f
        offset += b
        if (step + 1) % 40 == 0 or offset == n:
            dt = time.time() - t0
            print(f"  [{cache_name}] {offset}/{n} ({offset / max(dt, 1e-3):.0f} fps)", flush=True)

    feats.flush()
    feats_flip.flush()
    with (out_dir / "keys.pkl").open("wb") as f:
        pickle.dump(keys, f)
    meta = {
        "model": "dinov2_vits14_reg",
        "width": DINO_SIZE[0],
        "height": DINO_SIZE[1],
        "pool": DINO_POOL,
        "grid": [DINO_SIZE[1] // 14 // DINO_POOL, DINO_SIZE[0] // 14 // DINO_POOL],
        "tokens": n_tokens,
        "dim": dim,
        "flip": True,
        "frames": n,
        "crop_frac": crop_frac,
        "data_folder": str(data_folder),
    }
    meta_file.write_text(json.dumps(meta, indent=2))
    print(f"[DONE] {cache_name}: {n} frames saved in {time.time() - t0:.1f}s -> {out_dir}", flush=True)


def main():
    os.environ.setdefault("TORCH_HOME", "/mnt/c/Users/61078/.cache/torch")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Loading dinov2_vits14_reg on {device}...", flush=True)
    if LOCAL_DINO_REPO.is_dir():
        dino = torch.hub.load(str(LOCAL_DINO_REPO), "dinov2_vits14_reg", source="local")
    else:
        dino = torch.hub.load("facebookresearch/dinov2", "dinov2_vits14_reg", trust_repo=True, skip_validation=True)
    dino = dino.to(device).eval().half()
    for p in dino.parameters():
        p.requires_grad_(False)

    val_exclude = set()
    if VAL_LIST_FILE.is_file():
        val_exclude = {ln.strip() for ln in VAL_LIST_FILE.read_text().splitlines() if ln.strip()}

    jobs = [
        ("scand_train",             NOMAD_ROOT / "recon_gnm" / "scand",   SPLITS_ROOT / "scand" / "train" / "traj_names.txt",       None,        0,   1.0),
        ("recon_train",             NOMAD_ROOT / "recon_gnm" / "recon",   SPLITS_ROOT / "recon" / "train" / "traj_names.txt",       None,        0,   1.0),
        ("seattle_train",           NOMAD_ROOT / "recon_gnm" / "seattle", SPLITS_ROOT / "seattle" / "train" / "traj_names.txt",     None,        0,   1.0),
        ("gostanford_crop65_train", NOMAD_ROOT / "go_stanford",           SPLITS_ROOT / "go_stanford" / "train" / "traj_names.txt", val_exclude, 500, 0.65),
    ]

    for cache_name, folder, split_file, excl, max_t, crop_f in jobs:
        print(f"\n=== Preparing {cache_name} (crop={crop_f}) ===", flush=True)
        keys = collect_keys(folder, split_file, exclude=excl, max_trajs=max_t)
        build_cache(dino, device, cache_name, folder, keys, crop_frac=crop_f, batch_size=128)


if __name__ == "__main__":
    main()
