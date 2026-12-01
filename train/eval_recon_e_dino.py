"""Zero-shot Locked-style eval on RECON / SCAND / Seattle (GNM-format).

Same metrics as eval_e_dino on GoStanford far frames: masked ADE improvement (use_cm),
shared noise, models B / E-oracle / E-oracle+DINO (far xy) / E-dino (pathact8 blend_path).

Online DINOv2 (no feature cache). Samples far goals 20–40 steps.

Run from train/:
    python -u eval_recon_e_dino.py --dataset-name recon
    python -u eval_recon_e_dino.py --dataset-name scand --data-folder C:/Users/61078/Desktop/nomad/recon_gnm/scand
"""

from __future__ import annotations

import argparse
import json
import os

import io

import cv2  # noqa: F401
import numpy as np
import torch
from PIL import Image
from tqdm import tqdm

from cache_dino_features import IMAGENET_MEAN, IMAGENET_STD, tokens as dino_tokens
from eval_by_distance import load_config, load_observation
from eval_d_direct import E_CHECKPOINT
from eval_e_dino import run_models
from eval_goal_head import B_CHECKPOINT, meters_per_unit, normalize_images, write_csv
from eval_position_noise import boot_mean, load_model, subset_index
from eval_recon_blend import make_recon_dataset, sample_far_items, write_split
from infer_kappa_blend import DINO_HUB, DINO_POOL, DINO_SIZE, _context_times
from train_e_dino import DINO_BEST, build_blend_path, load_dino_head
from vint_train.data.data_utils import IMAGE_ASPECT_RATIO, get_data_path
from yaw_traj import wp_direction_from_head

WP_PATHACT8 = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
E_PATH_DIR = "logs/nomad/nomad_e_ft_pathact8"
E_PATH_CKPT = "ema_latest.pth"

DATA_ROOT = "C:/Users/61078/Desktop/nomad/recon_gnm"


class LiveDino:
    def __init__(self, device, half=True):
        self.device = device
        self.half = half
        self.model = torch.hub.load(
            "facebookresearch/dinov2", DINO_HUB, trust_repo=True, skip_validation=True
        )
        self.model = self.model.to(device).eval()
        if half:
            self.model = self.model.half()
        for p in self.model.parameters():
            p.requires_grad_(False)
        self.mean = torch.tensor(IMAGENET_MEAN, device=device).view(1, 3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD, device=device).view(1, 3, 1, 1)
        self.cache = {}
        self.data_folder = None
        self.dataset_ref = None

    def _preprocess(self, images):
        xs = []
        for img in images:
            img = img.convert("RGB")
            w, h = img.size
            if w > h:
                img = img.crop(
                    ((w - int(h * IMAGE_ASPECT_RATIO)) // 2, 0, (w + int(h * IMAGE_ASPECT_RATIO)) // 2, h)
                )
            img = img.resize(DINO_SIZE, Image.BICUBIC)
            x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
            xs.append(x)
        batch = torch.stack(xs, dim=0).to(self.device)
        batch = (batch - self.mean) / self.std
        if self.half:
            batch = batch.half()
        return batch

    @torch.no_grad()
    def encode_keys(self, data_folder, keys, batch_size=64, dataset=None):
        self.data_folder = data_folder
        if dataset is not None:
            self.dataset_ref = dataset
        missing = []
        seen = set()
        for k in keys:
            if k not in self.cache and k not in seen:
                missing.append(k)
                seen.add(k)
        for start in range(0, len(missing), batch_size):
            chunk = missing[start : start + batch_size]
            images = [self._open_pil(data_folder, n, t, dataset) for n, t in chunk]
            feat = dino_tokens(self.model, self._preprocess(images), DINO_POOL).float().cpu()
            for i, key in enumerate(chunk):
                self.cache[key] = feat[i]

    def _open_pil(self, data_folder, n, t, dataset=None):
        t = int(t)
        for tt in range(t, max(-1, t - 64), -1):
            path = get_data_path(data_folder, n, tt)
            if os.path.isfile(path):
                return Image.open(path).convert("RGB")
            if dataset is not None and getattr(dataset, "_image_cache", None) is not None:
                with dataset._image_cache.begin() as txn:
                    buf = txn.get(path.encode())
                if buf is not None:
                    return Image.open(io.BytesIO(bytes(buf))).convert("RGB")
        raise FileNotFoundError(get_data_path(data_folder, n, t))

    def get(self, keys, device):
        miss = [k for k in keys if k not in self.cache]
        if miss:
            if self.data_folder is None:
                raise RuntimeError("LiveDino.get before encode_keys")
            self.encode_keys(self.data_folder, miss, dataset=self.dataset_ref)
        return torch.stack([self.cache[k] for k in keys], dim=0).to(device).float()


@torch.no_grad()
def cond_pos_for(
    kind,
    loc_model,
    dino_head,
    wp_head,
    batch_obs,
    batch_goal,
    curr_tok,
    goal_tok,
    ctx_tok,
    pos_dim,
    meters,
    device,
):
    if kind == "B":
        return None
    no_mask = torch.zeros(batch_obs.shape[0], dtype=torch.long, device=device)
    cond = loc_model("vision_encoder", obs_img=batch_obs, goal_img=batch_goal, input_goal_mask=no_mask)
    steps = loc_model("dist_pred_net", obsgoal_cond=cond).squeeze(-1).clamp(min=0.0)
    direction, kappa = dino_head(curr_tok, goal_tok)[:2]
    mu = direction * steps.unsqueeze(-1)
    if kind == "E-far":
        return mu
    w_out = wp_head(curr_tok, goal_tok, ctx_tok)
    w_dir, w_k = wp_direction_from_head(wp_head, w_out, "auto")
    path_flat = build_blend_path(
        w_dir,
        pos_dim,
        path_gate="none",
        kappa=kappa,
        w_k=w_k,
        wp_scale=1.0,
        wp_out=w_out,
        wp_head=wp_head,
        path_source="wp_poly",
        meters_per_unit=meters,
        path_units="dataset",
    )
    out = torch.cat([mu, path_flat], dim=-1)
    if out.shape[-1] != pos_dim:
        raise ValueError(f"E-path cond width {out.shape[-1]} != {pos_dim}")
    return out


def _collect_dino_keys(dataset, items, wp_context):
    keys = []
    seen = set()
    ws = dataset.waypoint_spacing

    def add(n, t):
        k = (n, int(t))
        if k not in seen:
            seen.add(k)
            keys.append(k)

    for traj_name, t, g in items:
        add(traj_name, t)
        add(traj_name, g)
        for j in range(1, wp_context + 1):
            add(traj_name, max(0, t - j * ws))
    return keys


@torch.no_grad()
def precompute_cond(dataset, items, live, loc_b, dino_head, wp_head, wp_context, pos_dim, device, batch_size):
    """Returns cond_pos arrays in dataset units for each model key."""
    n = len(items)
    clean = np.zeros((n, 2), dtype=np.float32)
    mu_far = np.zeros((n, 2), dtype=np.float32)
    e_path = np.zeros((n, pos_dim), dtype=np.float32)
    meters = meters_per_unit(dataset)

    for start in tqdm(range(0, n, batch_size), desc="cond", leave=False):
        chunk = items[start : start + batch_size]
        obs_l, goal_l = [], []
        curr_keys, goal_keys = [], []
        past_keys = [[] for _ in range(wp_context)]
        for traj_name, t, g in chunk:
            obs, goal, _a, true_pos = load_observation(dataset, traj_name, t, g)
            obs_l.append(obs)
            goal_l.append(goal)
            clean[start + len(obs_l) - 1] = np.asarray(true_pos[:2], dtype=np.float32)
            curr_keys.append((traj_name, t))
            goal_keys.append((traj_name, g))
            ctx = _context_times(dataset, t)
            for j in range(wp_context):
                past_keys[j].append((traj_name, ctx[-(j + 2)] if len(ctx) >= j + 2 else ctx[0]))

        batch_obs, batch_goal = normalize_images(torch.stack(obs_l), torch.stack(goal_l), device)
        curr_tok = live.get(curr_keys, device)
        goal_tok = live.get(goal_keys, device)
        ctx_tok = None
        if wp_context > 0:
            ctx_tok = torch.stack([live.get(past_keys[j], device) for j in range(wp_context)], dim=1)

        mu = cond_pos_for(
            "E-far", loc_b, dino_head, wp_head, batch_obs, batch_goal,
            curr_tok, goal_tok, ctx_tok, pos_dim, meters, device,
        )
        mu_far[start : start + len(chunk)] = mu.cpu().numpy()

        full = cond_pos_for(
            "E-path", loc_b, dino_head, wp_head, batch_obs, batch_goal,
            curr_tok, goal_tok, ctx_tok, pos_dim, meters, device,
        )
        e_path[start : start + len(chunk)] = full.cpu().numpy()

    return clean, mu_far, e_path


def main():
    parser = argparse.ArgumentParser(description="Cross-dataset E-dino / pathact8 eval")
    parser.add_argument("--data-folder", default="")
    parser.add_argument("--dataset-name", default="recon", choices=("recon", "scand", "seattle"))
    parser.add_argument("--split-root", default=None)
    parser.add_argument("--config-b", default="config/nomad_b40.yaml")
    parser.add_argument("--config-e-oracle", default="config/nomad_e_oracle.yaml")
    parser.add_argument("--config-e-dino", default="config/nomad_e_dino_path.yaml")
    parser.add_argument("--checkpoint-b", default=B_CHECKPOINT)
    parser.add_argument("--checkpoint-e-oracle", default=E_CHECKPOINT)
    parser.add_argument("--run-dir", default=E_PATH_DIR)
    parser.add_argument("--checkpoint", default=E_PATH_CKPT)
    parser.add_argument("--dino-head", default=DINO_BEST)
    parser.add_argument("--wp-head", default=WP_PATHACT8)
    parser.add_argument("--n-frames", type=int, default=200)
    parser.add_argument("--num-samples", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--dino-batch", type=int, default=64)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args()

    if not args.data_folder:
        args.data_folder = f"{DATA_ROOT}/{args.dataset_name}"
    if args.split_root is None:
        args.split_root = f"vint_train/data/data_splits/{args.dataset_name}"
    if not args.out_dir:
        args.out_dir = f"logs/revalidation/{args.dataset_name}_e_dino"

    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    os.makedirs(args.out_dir, exist_ok=True)

    config_b = load_config(args.config_b)
    config_eo = load_config(args.config_e_oracle)
    config_ed = load_config(args.config_e_dino)
    pos_dim = int(config_ed.get("goal_pos_dim", 18))

    if getattr(args, "refresh_split", False):
        write_split(args.data_folder, args.split_root, test_frac=0.3, seed=args.seed)
    dataset = make_recon_dataset(
        config_b, args.data_folder, os.path.join(args.split_root, "test"), dataset_name=args.dataset_name
    )
    meters = meters_per_unit(dataset)
    items = sample_far_items(dataset, args.n_frames, seed=args.seed + 1)
    print(f"{args.dataset_name}: n={len(items)} meters_per_unit={meters:.4f} folder={args.data_folder}")

    dino_head, _ = load_dino_head(args.dino_head, device)
    wp_head, _ = load_dino_head(args.wp_head, device)
    wp_context = max(0, int(wp_head.kind.shape[0]) - 2)

    live = LiveDino(device, half=True)
    keys = _collect_dino_keys(dataset, items, wp_context)
    live.encode_keys(dataset.data_folder, keys, batch_size=args.dino_batch, dataset=dataset)

    model_b, sched_b = load_model(config_b, args.checkpoint_b, device)
    clean, mu_far, e_path = precompute_cond(
        dataset, items, live, model_b, dino_head, wp_head, wp_context, pos_dim, device, args.batch_size
    )
    model_eo, sched_eo = load_model(config_eo, args.checkpoint_e_oracle, device)
    model_ed, sched_ed = load_model(config_ed, os.path.join(args.run_dir, args.checkpoint), device)
    models = {
        "B": (model_b, sched_b, 0),
        "E-oracle": (model_eo, sched_eo, 2),
        "E-oracle+DINO": (model_eo, sched_eo, 2),
        "E-dino": (model_ed, sched_ed, pos_dim),
    }
    cond_pos = {
        "B": None,
        "E-oracle": clean,
        "E-oracle+DINO": mu_far,
        "E-dino": e_path,
    }

    torch.manual_seed(args.seed)
    if device.type == "cuda":
        torch.cuda.manual_seed_all(args.seed)
    ade, fde, ade_mask, fde_mask = run_models(
        models, dataset, items, cond_pos, device, args.num_samples, args.batch_size
    )

    rng = np.random.default_rng(args.seed + 2)
    boot = subset_index(len(items), args.bootstrap, rng)
    oracle_use = float((ade_mask["E-oracle"] - ade["E-oracle"]).mean())
    rows = []
    print(f"\n[{args.dataset_name} far] use = masked ADE - ADE (cm), kept vs E-oracle use")
    print(f"{'model':<16}{'ADE cm':>8}{'use cm':>24}{'kept':>7}")
    for name in models:
        use = boot_mean(ade_mask[name] - ade[name], boot)
        kept = use[0] / oracle_use if oracle_use > 0 else float("nan")
        print(f"{name:<16}{100 * ade[name].mean():8.2f}{100 * use[0]:+8.2f} [{100 * use[1]:+.2f},{100 * use[2]:+.2f}]{100 * kept:6.0f}%")
        rows.append(
            {
                "dataset": args.dataset_name,
                "model": name,
                "n": len(items),
                "ade_m": float(ade[name].mean()),
                "ade_use_m": use[0],
                "ade_use_lo": use[1],
                "ade_use_hi": use[2],
                "kept_vs_oracle": kept,
            }
        )

    write_csv(os.path.join(args.out_dir, "paired_far.csv"), rows)
    meta = {
        "dataset_name": args.dataset_name,
        "data_folder": args.data_folder,
        "n_frames": len(items),
        "meters_per_unit": meters,
        "wp_head": args.wp_head,
        "e_run": args.run_dir,
        "note": "zero-shot GoStanford B/heads/E-path on GNM recon; online DINO",
    }
    with open(os.path.join(args.out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    np.savez_compressed(
        os.path.join(args.out_dir, "per_frame.npz"),
        **{f"ade_{k}": ade[k] for k in models},
        **{f"ade_mask_{k}": ade_mask[k] for k in models},
    )
    print(f"Saved {os.path.abspath(args.out_dir)}")


if __name__ == "__main__":
    main()
