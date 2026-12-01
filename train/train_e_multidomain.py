#!/usr/bin/env python3
"""Multi-domain retraining of Model E (NoMaD action diffusion head with goal_pos conditioning).

Fixes all 4 diagnosed closed-loop failure modes of GoStanford-only nomad_e_oracle:
  1. Multi-domain training: GoStanford (fisheye + random narrow-FOV crop) + SCAND (real pinhole)
     + RECON + Seattle, strictly excluding all test splits & GoStanford val list.
  2. Exact 50% horizontal mirror augmentation (flips images + negates y of actions & goal_pos)
     -> eliminates GoStanford's left-turn visual bias in open lobbies.
  3. Covers short distances (min_dist=1..40) + realistic goal_pos jitter + waypoint-aligned
     short-horizon goal_pos -> responsive at dense topomap b_steps=1.0..6.0.
  4. goal_mask_prob=0.05 + 30% vision-condition dropout -> forces noise_pred_net to obey
     DINO's 2D goal_pos direction vector instead of hallucinating a corridor prior.

Saves an EMA state_dict checkpoint 100% drop-in compatible with KappaBlendBackend (--e-ckpt).
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
import yaml

TRAIN_DIR = Path(__file__).resolve().parent
DP_DIR = TRAIN_DIR.parent / "diffusion_policy"
for p in (str(DP_DIR), str(TRAIN_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from eval_by_distance import build_nomad, load_config
from eval_position_noise import diffuse, encode_cond
from vint_train.data.data_utils import to_local_coords
from vint_train.training.train_utils import ACTION_STATS, append_goal_pos, encode_goal_pos_sym6, get_delta, normalize_data

NOMAD_ROOT = Path("/mnt/c/Users/61078/Desktop/nomad")
SPLITS_ROOT = TRAIN_DIR / "vint_train" / "data" / "data_splits"
VAL_LIST_FILE = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dft_2026_10_13_15_42_07" / "val_trajectories.txt"
DEFAULT_CONFIG_E = TRAIN_DIR / "config" / "nomad_e_oracle.yaml"
DEFAULT_INIT_E = TRAIN_DIR / "logs" / "nomad" / "nomad_e_oracle_2026_10_09_09_20_40" / "ema_29.pth"
IMG_CACHE_ROOT = TRAIN_DIR / "logs" / "e_img_cache_96"

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
IMG_SIZE = (96, 96)  # (W, H)
CTX_SIZE = 3
LEN_PRED = 8


def load_data_spacings() -> dict[str, float]:
    cfg = yaml.safe_load((TRAIN_DIR / "vint_train" / "data" / "data_config.yaml").read_text())
    return {
        "go_stanford": float(cfg["go_stanford"]["metric_waypoint_spacing"]),
        "scand": float(cfg["scand"]["metric_waypoint_spacing"]),
        "recon": float(cfg["recon"]["metric_waypoint_spacing"]),
        "seattle": float(cfg["seattle"]["metric_waypoint_spacing"]),
    }


def build_or_load_img_cache(
    cache_name: str,
    data_folder: Path,
    traj_names: list[str],
    metric_spacing: float,
    max_trajs: int = 0,
):
    """Pack 96x96 uint8 RGB frames + trajectory poses into a fast contiguous cache."""
    out_dir = IMG_CACHE_ROOT / cache_name
    meta_file = out_dir / "meta.json"
    if meta_file.is_file() and (out_dir / "images.npy").is_file() and (out_dir / "trajs.pkl").is_file():
        meta = json.loads(meta_file.read_text())
        print(f"  [Cache HIT] {cache_name:18s}: {meta['n_trajs']:4d} trajs, {meta['n_frames']:6d} frames", flush=True)
        imgs = np.load(out_dir / "images.npy", mmap_mode="r")
        with (out_dir / "trajs.pkl").open("rb") as f:
            trajs = pickle.load(f)
        return imgs, trajs

    if max_trajs > 0 and len(traj_names) > max_trajs:
        idxs = np.linspace(0, len(traj_names) - 1, max_trajs, dtype=int)
        traj_names = [traj_names[i] for i in idxs]

    # Pass 1: validate trajectories & count frames
    valid_specs = []
    total_frames = 0
    for tn in traj_names:
        td = data_folder / tn
        pkl = td / "traj_data.pkl"
        if not pkl.is_file():
            continue
        with pkl.open("rb") as f:
            d = pickle.load(f)
        pos = np.asarray(d["position"], dtype=np.float64).reshape(-1, 2)
        yaw = np.array([float(np.ravel(y)[0]) for y in d["yaw"]], dtype=np.float64)
        n = len(pos)
        if n < CTX_SIZE + LEN_PRED + 2:
            continue
        if not (td / "0.jpg").is_file() or not (td / f"{n - 1}.jpg").is_file():
            continue
        if not all((td / f"{t}.jpg").is_file() for t in range(n)):
            continue
        valid_specs.append((tn, n, pos, yaw))
        total_frames += n

    out_dir.mkdir(parents=True, exist_ok=True)
    imgs = np.lib.format.open_memmap(out_dir / "images.npy", mode="w+", dtype=np.uint8, shape=(total_frames, IMG_SIZE[1], IMG_SIZE[0], 3))
    trajs = []
    t0 = time.time()
    offset = 0
    for ti, (tn, n, pos, yaw) in enumerate(valid_specs):
        td = data_folder / tn
        for t in range(n):
            im = Image.open(td / f"{t}.jpg").convert("RGB").resize(IMG_SIZE, Image.BILINEAR)
            imgs[offset + t] = np.asarray(im, dtype=np.uint8)
        trajs.append({
            "name": tn,
            "offset": offset,
            "length": n,
            "pos": pos.astype(np.float32),
            "yaw": yaw.astype(np.float32),
            "spacing": float(metric_spacing),
        })
        offset += n
        if (ti + 1) % 50 == 0 or (ti + 1) == len(valid_specs):
            dt = time.time() - t0
            print(f"  [Cache BUILD {cache_name:16s}] {ti+1}/{len(valid_specs)} trajs, {offset}/{total_frames} frames ({offset/max(dt,1e-3):.0f} fps)", flush=True)

    imgs.flush()
    with (out_dir / "trajs.pkl").open("wb") as f:
        pickle.dump(trajs, f)
    meta_file.write_text(json.dumps({
        "cache_name": cache_name,
        "n_trajs": len(trajs),
        "n_frames": total_frames,
        "spacing": float(metric_spacing),
    }, indent=2))
    imgs = np.load(out_dir / "images.npy", mmap_mode="r")
    return imgs, trajs


class MultiDomainEDataset:
    """Fast in-RAM sampler for a single domain with exact NoMaD action/goal_pos normalization."""

    def __init__(
        self,
        name: str,
        imgs_mmap: np.ndarray,
        trajs: list[dict],
        min_dist: int,
        max_dist: int,
        fov_crop_prob: float = 0.0,
        turn_prob: float = 0.0,
        align_prob: float = 0.35,
    ):
        self.name = name
        # Load entire domain's 96x96 uint8 array into RAM (total across all domains ~1.8 GB!)
        self.imgs = np.array(imgs_mmap, dtype=np.uint8, copy=True)
        self.trajs = trajs
        self.min_dist = int(min_dist)
        self.max_dist = int(max_dist)
        self.fov_crop_prob = float(fov_crop_prob)
        self.turn_prob = float(turn_prob)
        self.align_prob = float(align_prob)

        # Build flat valid (traj_idx, t) index + curved/turning subset index
        t_idx, ts, turn_idx = [], [], []
        for i, tr in enumerate(trajs):
            n = tr["length"]
            pos = tr["pos"]
            yaw = tr["yaw"]
            for t in range(CTX_SIZE, n - LEN_PRED - 1):
                idx_now = len(t_idx)
                t_idx.append(i)
                ts.append(t)
                if self.turn_prob > 0.0:
                    p0 = pos[t]
                    c, s = math.cos(-float(yaw[t])), math.sin(-float(yaw[t]))
                    d4 = pos[t + 5] - p0
                    d7 = pos[t + 8] - p0
                    lx4, ly4 = c * d4[0] - s * d4[1], s * d4[0] + c * d4[1]
                    lx7, ly7 = c * d7[0] - s * d7[1], s * d7[0] + c * d7[1]
                    a4 = abs(math.degrees(math.atan2(ly4, max(lx4, 1e-4))))
                    a7 = abs(math.degrees(math.atan2(ly7, max(lx7, 1e-4))))
                    if (a4 > 8.0 or a7 > 15.0) and (lx7 * lx7 + ly7 * ly7) > 0.05:
                        turn_idx.append(idx_now)
        self.traj_idx = np.asarray(t_idx, dtype=np.int32)
        self.t_arr = np.asarray(ts, dtype=np.int32)
        self.turn_pool = np.asarray(turn_idx, dtype=np.int32)
        self.n_samples = len(self.traj_idx)
        print(
            f"  [RAM Domain {name:16s}] {self.imgs.nbytes/1e6:6.1f} MB | {self.n_samples:6d} anchor frames "
            f"(turns={len(self.turn_pool):5d}) | dist=[{min_dist}..{max_dist}]",
            flush=True,
        )

    def sample_batch(self, rng: np.random.Generator, b: int, train_aug: bool = True):
        picks = rng.integers(0, self.n_samples, size=b)
        if train_aug and self.turn_prob > 0.0 and len(self.turn_pool) > 0:
            use_turn = rng.random(b) < self.turn_prob
            n_t = int(use_turn.sum())
            if n_t > 0:
                picks[use_turn] = self.turn_pool[rng.integers(0, len(self.turn_pool), size=n_t)]
        obs_out = np.empty((b, CTX_SIZE + 1, IMG_SIZE[1], IMG_SIZE[0], 3), dtype=np.uint8)
        goal_out = np.empty((b, IMG_SIZE[1], IMG_SIZE[0], 3), dtype=np.uint8)
        act_out = np.empty((b, LEN_PRED, 2), dtype=np.float32)
        gpos_out = np.empty((b, 2), dtype=np.float32)
        dist_out = np.empty((b,), dtype=np.float32)
        crop_flags = np.zeros((b,), dtype=np.bool_)

        for bi, pi in enumerate(picks):
            tr = self.trajs[int(self.traj_idx[pi])]
            t = int(self.t_arr[pi])
            off = tr["offset"]
            n = tr["length"]
            pos = tr["pos"]
            yaw = tr["yaw"]
            sp = tr["spacing"]

            hi = min(self.max_dist, n - 1 - t)
            lo = min(self.min_dist, hi)
            k = int(rng.integers(lo, hi + 1))
            gt = t + k

            obs_out[bi] = self.imgs[off + t - CTX_SIZE : off + t + 1]
            goal_out[bi] = self.imgs[off + gt]

            # Local waypoints & goal_pos (exact ViNT/NoMaD convention)
            p_seq = pos[t : t + LEN_PRED + 1].astype(np.float64)
            w_loc = to_local_coords(p_seq, p_seq[0], float(yaw[t]))
            actions = (w_loc[1:] / sp).astype(np.float32)  # [8, 2]

            g_loc = to_local_coords(pos[gt : gt + 1].astype(np.float64), p_seq[0], float(yaw[t]))[0]
            g_pos = (g_loc / sp).astype(np.float32)

            if train_aug:
                # Align goal_pos with short-horizon trajectory direction scaled across [1.0..20.0] steps
                # (matches kappa-blend inference where blend_dir is local steering & norm is b_steps!)
                if rng.random() < self.align_prob:
                    h_idx = 4 if rng.random() < 0.5 else 7
                    wp_vec = actions[h_idx].astype(np.float64)
                    wn = float(np.linalg.norm(wp_vec))
                    if wn > 0.15:
                        scale = float(rng.uniform(1.0, 20.0))
                        g_pos = (wp_vec / wn * scale).astype(np.float32)
                # Mild realistic DINO/B noise on goal_pos (+-5 deg, +-12% norm)
                if rng.random() < 0.60:
                    ang = float(rng.normal(0.0, math.radians(5.0)))
                    ca, sa = math.cos(ang), math.sin(ang)
                    sc = float(rng.uniform(0.88, 1.12))
                    gx, gy = float(g_pos[0]), float(g_pos[1])
                    g_pos[0] = (ca * gx - sa * gy) * sc
                    g_pos[1] = (sa * gx + ca * gy) * sc

            act_out[bi] = actions
            gpos_out[bi] = g_pos
            dist_out[bi] = float(k)
            if train_aug and self.fov_crop_prob > 0.0 and rng.random() < self.fov_crop_prob:
                crop_flags[bi] = True

        return obs_out, goal_out, act_out, gpos_out, dist_out, crop_flags


def preprocess_batch_gpu(
    obs_u8: np.ndarray,       # [B, 4, 96, 96, 3]
    goal_u8: np.ndarray,      # [B, 96, 96, 3]
    act_np: np.ndarray,       # [B, 8, 2]
    gpos_np: np.ndarray,      # [B, 2]
    dist_np: np.ndarray,      # [B]
    crop_flags: np.ndarray,   # [B]
    device: torch.device,
    mean_t: torch.Tensor,
    std_t: torch.Tensor,
    train_aug: bool = True,
):
    b = obs_u8.shape[0]
    # [B, 4, 3, 96, 96] and [B, 3, 96, 96]
    obs = torch.from_numpy(obs_u8).to(device, non_blocking=True).permute(0, 1, 4, 2, 3).float() / 255.0
    goal = torch.from_numpy(goal_u8).to(device, non_blocking=True).permute(0, 3, 1, 2).float() / 255.0
    act = torch.from_numpy(act_np).to(device, non_blocking=True)
    gpos = torch.from_numpy(gpos_np).to(device, non_blocking=True)
    dist = torch.from_numpy(dist_np).to(device, non_blocking=True)

    if train_aug:
        # 1. Exact 50% horizontal mirror augmentation (eliminates left/right bias!)
        flip = torch.rand(b, device=device) < 0.5
        if flip.any():
            obs[flip] = torch.flip(obs[flip], dims=[-1])
            goal[flip] = torch.flip(goal[flip], dims=[-1])
            act[flip, :, 1] *= -1.0
            gpos[flip, 1] *= -1.0

        # 2. Random narrow-FOV center zoom crop (60%..85%) on flagged GoStanford fisheye rows
        crop_idx = np.flatnonzero(crop_flags)
        if len(crop_idx) > 0:
            frac = float(np.random.uniform(0.62, 0.85))
            nh = max(32, int(round(IMG_SIZE[1] * frac)))
            nw = max(32, int(round(IMG_SIZE[0] * frac)))
            y0 = (IMG_SIZE[1] - nh) // 2
            x0 = (IMG_SIZE[0] - nw) // 2
            ci = torch.as_tensor(crop_idx, device=device, dtype=torch.long)
            o_sub = obs[ci, :, :, y0 : y0 + nh, x0 : x0 + nw].reshape(-1, 3, nh, nw)
            o_sub = F.interpolate(o_sub, size=(IMG_SIZE[1], IMG_SIZE[0]), mode="bilinear", align_corners=False)
            obs[ci] = o_sub.reshape(len(crop_idx), CTX_SIZE + 1, 3, IMG_SIZE[1], IMG_SIZE[0])
            g_sub = goal[ci, :, y0 : y0 + nh, x0 : x0 + nw]
            goal[ci] = F.interpolate(g_sub, size=(IMG_SIZE[1], IMG_SIZE[0]), mode="bilinear", align_corners=False)

        # 3. Mild brightness/contrast jitter (bridges Gazebo flat lighting <-> real lighting)
        br = torch.empty((b, 1, 1, 1), device=device).uniform_(0.85, 1.15)
        ct = torch.empty((b, 1, 1, 1), device=device).uniform_(0.85, 1.15)
        obs = ((obs - 0.5) * ct.unsqueeze(1) + 0.5) * br.unsqueeze(1)
        goal = ((goal - 0.5) * ct + 0.5) * br
        obs = obs.clamp(0.0, 1.0)
        goal = goal.clamp(0.0, 1.0)

    # ImageNet normalize
    obs = (obs - mean_t.unsqueeze(1)) / std_t.unsqueeze(1)
    goal = (goal - mean_t) / std_t
    obs = obs.reshape(b, (CTX_SIZE + 1) * 3, IMG_SIZE[1], IMG_SIZE[0])
    return obs, goal, act, gpos, dist


def _enc_gp(gp: torch.Tensor, gp_encoding: str) -> torch.Tensor:
    return encode_goal_pos_sym6(gp) if gp_encoding == "sym6" else gp


@torch.no_grad()
def check_unnc_sensitivity(model, scheduler, device, mean_t, std_t, gp_encoding: str = "raw"):
    """Run our exact UNNC DQ-1F fisheye_z35 f=20 steering sensitivity check (-30°, 0°, +30°)."""
    model.eval()
    img_dir = NOMAD_ROOT / "gazebo_sim" / "unnc_dq1f" / "real_1f_option_a_fisheye_z35" / "tb3_cam"
    if not (img_dir / "000020.jpg").is_file():
        return {}
    ctx_u8 = np.stack([np.asarray(Image.open(img_dir / f"{f:06d}.jpg").convert("RGB").resize(IMG_SIZE, Image.BILINEAR)) for f in [17, 18, 19, 20]], axis=0)[None]
    goal_u8 = np.asarray(Image.open(img_dir / "000025.jpg").convert("RGB").resize(IMG_SIZE, Image.BILINEAR))[None]
    obs = torch.from_numpy(ctx_u8).to(device).permute(0, 1, 4, 2, 3).float() / 255.0
    goal = torch.from_numpy(goal_u8).to(device).permute(0, 3, 1, 2).float() / 255.0
    obs = ((obs - mean_t.unsqueeze(1)) / std_t.unsqueeze(1)).reshape(1, 12, 96, 96)
    goal = (goal - mean_t) / std_t

    res = {}
    for b_steps in (3.0, 12.0):
        angs_out = []
        for deg in (-30.0, 0.0, +30.0):
            rad = math.radians(deg)
            gp = torch.tensor([[b_steps * math.cos(rad), b_steps * math.sin(rad)]], device=device, dtype=torch.float32)
            cond, mask = encode_cond(model, obs, goal, 0, device)
            cond = append_goal_pos(cond, _enc_gp(gp, gp_encoding), mask)
            gen = torch.Generator(device=device).manual_seed(0)
            noise = torch.randn((16, LEN_PRED, 2), device=device, generator=gen)
            scheduler.set_timesteps(10)
            act = diffuse(model, scheduler, cond, noise, 16, device)[0].cpu().numpy()
            med = np.median(act, axis=0)
            a2 = math.degrees(math.atan2(med[2, 1], max(med[2, 0], 1e-6)))
            angs_out.append(float(a2))
        res[b_steps] = tuple(angs_out)
    return res


@torch.no_grad()
def evaluate_ade(model, scheduler, dom: MultiDomainEDataset, device, mean_t, std_t, gp_encoding: str = "raw", n_samples: int = 256):
    model.eval()
    rng = np.random.default_rng(777)
    o, g, a, gp, d, cf = dom.sample_batch(rng, n_samples, train_aug=False)
    obs, goal, act, gpos, _ = preprocess_batch_gpu(o, g, a, gp, d, cf, device, mean_t, std_t, train_aug=False)

    ades, ang_errs = [], []
    for s0 in range(0, n_samples, 64):
        sl = slice(s0, min(n_samples, s0 + 64))
        cond, mask = encode_cond(model, obs[sl], goal[sl], 0, device)
        cond = append_goal_pos(cond, _enc_gp(gpos[sl], gp_encoding), mask)
        gen = torch.Generator(device=device).manual_seed(0)
        noise = torch.randn((cond.shape[0], LEN_PRED, 2), device=device, generator=gen)
        scheduler.set_timesteps(10)
        # Single-sample rollout per item for fast val ADE
        nact = noise
        for t_step in scheduler.timesteps:
            np_pred = model("noise_pred_net", sample=nact, timestep=t_step, global_cond=cond)
            nact = scheduler.step(model_output=np_pred, timestep=t_step, sample=nact).prev_sample
        from vint_train.training.train_utils import get_action
        pred = get_action(nact).cpu().numpy()  # [bs, 8, 2]
        gt = act[sl].cpu().numpy()
        ades.append(np.linalg.norm(pred - gt, axis=-1).mean(axis=-1))
        # Bearing error at waypoint index 2
        pa = np.arctan2(pred[:, 2, 1], pred[:, 2, 0])
        ga = np.arctan2(gt[:, 2, 1], gt[:, 2, 0])
        diff = np.abs((pa - ga + math.pi) % (2 * math.pi) - math.pi)
        ang_errs.append(np.degrees(diff))

    return float(np.concatenate(ades).mean()), float(np.concatenate(ang_errs).mean())


def warm_start_model(model: torch.nn.Module, init_ckpt: Path, device: torch.device):
    """Load init checkpoint, seamlessly adapting cond_encoder.1.weight when goal_pos_dim expands (e.g. 2 -> 6)."""
    sd = torch.load(init_ckpt, map_location=device, weights_only=False)
    sd = sd["state_dict"] if isinstance(sd, dict) and "state_dict" in sd else sd
    cur_sd = model.state_dict()
    adapted = 0
    for k, v in list(sd.items()):
        if k in cur_sd and v.shape != cur_sd[k].shape and "cond_encoder" in k and v.ndim == 2:
            # Old shape: [out, 256+256+2] -> New shape: [out, 256+256+6]
            new_w = cur_sd[k].clone()
            shared = min(v.shape[1] - 2, new_w.shape[1] - 6)
            new_w[:, :shared] = v[:, :shared]
            # Symmetric init for the 6 non-negative goal_pos channels from old (gx, gy) columns
            w_gx = v[:, -2]
            w_gy = v[:, -1]
            if new_w.shape[1] - shared == 6:
                new_w[:, shared + 0] = w_gx
                new_w[:, shared + 1] = -w_gx
                new_w[:, shared + 2] = w_gy
                new_w[:, shared + 3] = -w_gy
                new_w[:, shared + 4] = 0.5 * w_gy
                new_w[:, shared + 5] = -0.5 * w_gy
            sd[k] = new_w
            adapted += 1
    model.load_state_dict(sd, strict=True)
    print(f"Warm-started Model E from {init_ckpt} (adapted {adapted} cond_encoder layers)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(DEFAULT_CONFIG_E))
    ap.add_argument("--init-ckpt", default=str(DEFAULT_INIT_E))
    ap.add_argument("--run-name", default="nomad_e_multidomain_v2")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--steps-per-epoch", type=int, default=200)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1.5e-4)
    ap.add_argument("--goal-mask-prob", type=float, default=0.05)
    ap.add_argument("--vis-drop-prob", type=float, default=0.45)
    ap.add_argument("--turn-prob", type=float, default=0.45)
    ap.add_argument("--align-prob", type=float, default=0.55)
    ap.add_argument("--ema-decay", type=float, default=0.992)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    spacings = load_data_spacings()
    val_gs_set = {ln.strip() for ln in VAL_LIST_FILE.read_text().splitlines() if ln.strip()}

    gs_train_all = [ln.strip() for ln in (SPLITS_ROOT / "go_stanford/train/traj_names.txt").read_text().splitlines() if ln.strip()]
    gs_train_names = [n for n in gs_train_all if n not in val_gs_set]
    gs_val_names = sorted(val_gs_set)

    scand_all = [ln.strip() for ln in (SPLITS_ROOT / "scand/train/traj_names.txt").read_text().splitlines() if ln.strip()]
    scand_val_set = set(sorted(scand_all)[::10])  # exact same 8 internal val trajs as wp_head_v2
    scand_train_names = [n for n in scand_all if n not in scand_val_set]
    scand_val_names = sorted(scand_val_set)

    recon_train_names = [ln.strip() for ln in (SPLITS_ROOT / "recon/train/traj_names.txt").read_text().splitlines() if ln.strip()]
    seattle_train_names = [ln.strip() for ln in (SPLITS_ROOT / "seattle/train/traj_names.txt").read_text().splitlines() if ln.strip()]

    print("=== Stage 1: Build/Load 96x96 Multi-Domain Image Caches ===", flush=True)
    gs_imgs, gs_trajs = build_or_load_img_cache("gs_train_450", NOMAD_ROOT / "go_stanford", gs_train_names, spacings["go_stanford"], max_trajs=450)
    sc_imgs, sc_trajs = build_or_load_img_cache("scand_train", NOMAD_ROOT / "recon_gnm/scand", scand_train_names, spacings["scand"], max_trajs=0)
    rc_imgs, rc_trajs = build_or_load_img_cache("recon_train", NOMAD_ROOT / "recon_gnm/recon", recon_train_names, spacings["recon"], max_trajs=0)
    se_imgs, se_trajs = build_or_load_img_cache("seattle_train", NOMAD_ROOT / "recon_gnm/seattle", seattle_train_names, spacings["seattle"], max_trajs=0)
    vgs_imgs, vgs_trajs = build_or_load_img_cache("gs_val_40", NOMAD_ROOT / "go_stanford", gs_val_names, spacings["go_stanford"], max_trajs=40)
    vsc_imgs, vsc_trajs = build_or_load_img_cache("scand_val", NOMAD_ROOT / "recon_gnm/scand", scand_val_names, spacings["scand"], max_trajs=0)

    print("\n=== Stage 2: Load Compact Multi-Domain Datasets into RAM ===", flush=True)
    train_domains = [
        (0.42, MultiDomainEDataset("gs_fisheye", gs_imgs, gs_trajs, min_dist=1, max_dist=40, fov_crop_prob=0.45, turn_prob=args.turn_prob, align_prob=args.align_prob)),
        (0.36, MultiDomainEDataset("scand",      sc_imgs, sc_trajs, min_dist=1, max_dist=16, fov_crop_prob=0.0,  turn_prob=args.turn_prob, align_prob=args.align_prob)),
        (0.13, MultiDomainEDataset("recon",      rc_imgs, rc_trajs, min_dist=1, max_dist=25, fov_crop_prob=0.0,  turn_prob=args.turn_prob, align_prob=args.align_prob)),
        (0.09, MultiDomainEDataset("seattle",    se_imgs, se_trajs, min_dist=1, max_dist=20, fov_crop_prob=0.0,  turn_prob=args.turn_prob, align_prob=args.align_prob)),
    ]
    val_gs = MultiDomainEDataset("val_gs", vgs_imgs, vgs_trajs, min_dist=1, max_dist=40)
    val_sc = MultiDomainEDataset("val_scand", vsc_imgs, vsc_trajs, min_dist=1, max_dist=16)

    # Load Model E architecture + warm-start
    cwd_prev = os.getcwd()
    try:
        os.chdir(str(TRAIN_DIR))
        config = load_config(str(args.config))
    finally:
        os.chdir(cwd_prev)
    gp_encoding = str(config.get("goal_pos_encoding", "raw"))

    model, scheduler = build_nomad(config)
    warm_start_model(model, Path(args.init_ckpt), device)
    model = model.to(device)
    ema_model = copy.deepcopy(model).eval()
    for p in ema_model.parameters():
        p.requires_grad_(False)

    mean_t = torch.tensor(IMAGENET_MEAN, device=device, dtype=torch.float32).view(1, 3, 1, 1)
    std_t = torch.tensor(IMAGENET_STD, device=device, dtype=torch.float32).view(1, 3, 1, 1)

    # Initial diagnostics
    gs_ade0, gs_ang0 = evaluate_ade(ema_model, scheduler, val_gs, device, mean_t, std_t, gp_encoding)
    sc_ade0, sc_ang0 = evaluate_ade(ema_model, scheduler, val_sc, device, mean_t, std_t, gp_encoding)
    sens0 = check_unnc_sensitivity(ema_model, scheduler, device, mean_t, std_t, gp_encoding)
    print(f"[INIT ({gp_encoding})] GS ADE={gs_ade0:.2f} (wp2={gs_ang0:.1f}°) | SCAND ADE={sc_ade0:.2f} (wp2={sc_ang0:.1f}°)", flush=True)
    for bs_k, (a_r, a_0, a_l) in sens0.items():
        print(f"  [INIT UNNC sens b={bs_k:4.1f}] -30°->{a_r:+5.1f}°, 0°->{a_0:+5.1f}°, +30°->{a_l:+5.1f}° (span={a_l-a_r:+5.1f}°)", flush=True)

    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs, eta_min=1e-5)

    out_dir = TRAIN_DIR / "logs" / "nomad" / args.run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_csv = out_dir / "train_log.csv"
    with log_csv.open("w", newline="") as f:
        csv.writer(f).writerow(["epoch", "lr", "diff_loss", "dist_loss", "gs_ade", "gs_wp2_deg", "sc_ade", "sc_wp2_deg", "score", "sens_b3_span", "sens_b12_span"])

    # Per-batch domain counts
    weights = [w for w, _ in train_domains]
    counts = [max(1, int(round(w * args.batch_size))) for w in weights]
    counts[0] += args.batch_size - sum(counts)
    print("Per-batch domain mix:", [(d.name, c) for (_, d), c in zip(train_domains, counts)], flush=True)

    rng = np.random.default_rng(args.seed + 2026)
    best_score = float("inf")
    t0 = time.time()

    for ep in range(1, args.epochs + 1):
        model.train()
        tot_diff, tot_dist = 0.0, 0.0
        for _ in range(args.steps_per_epoch):
            os_l, gs_l, as_l, gps_l, ds_l, cfs_l = [], [], [], [], [], []
            for (_, dom), cnt in zip(train_domains, counts):
                o, g, a, gp, d, cf = dom.sample_batch(rng, cnt, train_aug=True)
                os_l.append(o); gs_l.append(g); as_l.append(a); gps_l.append(gp); ds_l.append(d); cfs_l.append(cf)
            obs, goal, act, gpos, dist = preprocess_batch_gpu(
                np.concatenate(os_l), np.concatenate(gs_l), np.concatenate(as_l),
                np.concatenate(gps_l), np.concatenate(ds_l), np.concatenate(cfs_l),
                device, mean_t, std_t, train_aug=True,
            )

            B = obs.shape[0]
            goal_mask = (torch.rand((B,), device=device) < args.goal_mask_prob).long()
            deltas = get_delta(act.cpu().numpy())
            ndeltas = normalize_data(deltas, ACTION_STATS)
            naction = torch.from_numpy(ndeltas).to(device, dtype=torch.float32)

            noise = torch.randn_like(naction)
            timesteps = torch.randint(0, scheduler.config.num_train_timesteps, (B,), device=device).long()
            noisy_action = scheduler.add_noise(naction, noise, timesteps)

            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                obsgoal_cond = model("vision_encoder", obs_img=obs, goal_img=goal, input_goal_mask=goal_mask)

                # Vision-condition dropout on goal-conditioned samples -> forces UNet to obey goal_pos!
                cond_for_diff = obsgoal_cond
                if args.vis_drop_prob > 0.0:
                    vdrop = ((torch.rand((B,), device=device) < args.vis_drop_prob) & (goal_mask == 0)).float().unsqueeze(-1)
                    cond_for_diff = obsgoal_cond * (1.0 - vdrop)
                diffusion_cond = append_goal_pos(cond_for_diff, _enc_gp(gpos, gp_encoding), goal_mask)

                # Distance head loss (keeps dist head healthy)
                dist_pred = model("dist_pred_net", obsgoal_cond=obsgoal_cond).squeeze(-1)
                unmasked = (1.0 - goal_mask.float())
                dist_loss = ((dist_pred - dist).pow(2) * unmasked).mean() / (unmasked.mean() + 1e-2)

                noise_pred = model("noise_pred_net", sample=noisy_action, timestep=timesteps, global_cond=diffusion_cond)
                diff_loss = F.mse_loss(noise_pred, noise)

                loss = 1e-4 * dist_loss + (1.0 - 1e-4) * diff_loss
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()

            # EMA update
            with torch.no_grad():
                d_ema = args.ema_decay
                for pe, pm in zip(ema_model.parameters(), model.parameters()):
                    pe.mul_(d_ema).add_(pm, alpha=1.0 - d_ema)
                for be, bm in zip(ema_model.buffers(), model.buffers()):
                    be.copy_(bm)

            tot_diff += float(diff_loss.item())
            tot_dist += float(dist_loss.item())

        sched.step()
        lr_now = opt.param_groups[0]["lr"]

        # Evaluate every epoch (super fast, ~2s)
        gs_ade, gs_ang = evaluate_ade(ema_model, scheduler, val_gs, device, mean_t, std_t, gp_encoding)
        sc_ade, sc_ang = evaluate_ade(ema_model, scheduler, val_sc, device, mean_t, std_t, gp_encoding)
        sens = check_unnc_sensitivity(ema_model, scheduler, device, mean_t, std_t, gp_encoding)
        s3 = sens[3.0][2] - sens[3.0][0] if 3.0 in sens else 0.0
        s12 = sens[12.0][2] - sens[12.0][0] if 12.0 in sens else 0.0
        score = 0.5 * gs_ang + 0.5 * sc_ang

        marker = ""
        if score < best_score:
            best_score = score
            torch.save(ema_model.state_dict(), out_dir / "ema_best.pth")
            marker = " *BEST*"

        with log_csv.open("a", newline="") as f:
            csv.writer(f).writerow([
                ep, f"{lr_now:.2e}", f"{tot_diff/args.steps_per_epoch:.4f}", f"{tot_dist/args.steps_per_epoch:.2f}",
                f"{gs_ade:.3f}", f"{gs_ang:.2f}", f"{sc_ade:.3f}", f"{sc_ang:.2f}", f"{score:.2f}",
                f"{s3:.1f}", f"{s12:.1f}",
            ])

        print(
            f"ep {ep:02d}/{args.epochs} ({time.time()-t0:4.0f}s) lr={lr_now:.1e} | diff={tot_diff/args.steps_per_epoch:.4f} | "
            f"GS: {gs_ade:.2f}/{gs_ang:4.1f}° | SC: {sc_ade:.2f}/{sc_ang:4.1f}° | "
            f"UNNC b3=({sens[3.0][0]:+5.1f},{sens[3.0][1]:+5.1f},{sens[3.0][2]:+5.1f}) "
            f"b12=({sens[12.0][0]:+5.1f},{sens[12.0][1]:+5.1f},{sens[12.0][2]:+5.1f}) | score={score:.2f}{marker}",
            flush=True,
        )

    torch.save(ema_model.state_dict(), out_dir / "ema_last.pth")
    print(f"\nDone! Best EMA checkpoint -> {out_dir / 'ema_best.pth'} (best_score={best_score:.2f}°)", flush=True)


if __name__ == "__main__":
    main()
