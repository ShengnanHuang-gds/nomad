# One-off writer: run from train/  python scripts/write_export_pathact8_residual.py
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "export_pathact8_residual.py"

CONTENT = r'''"""Export pathact8 residual diagnostics: WP 8-pt, nav pred, GT. Standalone script."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone

import cv2  # noqa: F401
import numpy as np
import torch
from tqdm import tqdm

from eval_by_distance import ade_fde, load_config, load_observation, load_paired_frames
from eval_e_dino import head_predict_wp_path
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset, meters_per_unit, normalize_images
from eval_position_noise import diffuse, encode_cond, load_model
from eval_waypoint_head import blend
from revalidate import CACHE_ROOT
from train_e_dino import load_dino_head
from train_goal_dino import load_cache
from vint_train.training.train_utils import append_goal_pos
from yaw_traj import odom_feats_for_items

DEFAULT_RUN = "logs/nomad/nomad_e_ft_pathact8"
DEFAULT_CKPT = "ema_latest.pth"
DEFAULT_CONFIG = "config/nomad_e_dino_path.yaml"
DEFAULT_DINO_HEAD = "logs/nomad_d/nomad_dino_dir_e60_2026_10_13_19_29_06/dino_dir_best.pth"
DEFAULT_WP_HEAD = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
DINO_PRED = "logs/nomad_d/nomad_dino_dir_e60_2026_10_13_19_29_06/eval_dino_dir_best/predictions.npz"


def load_frame_list(path, max_frames):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append((row["traj_name"], int(row["t"]), int(row["goal_time"])))
            if max_frames > 0 and len(rows) >= max_frames:
                break
    return rows


def locked_far(max_frames):
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    return far[:max_frames] if max_frames > 0 else far


def check_paths(args):
    missing = []
    for label, path in (
        ("pathact8 ckpt", os.path.join(args.run_dir, args.checkpoint)),
        ("config", args.config_e_dino),
        ("dino head", args.dino_head),
        ("wp head", args.wp_head),
        ("dino predictions", args.dino_predictions),
        ("dino cache", os.path.join(CACHE_ROOT, "test_paired", "features.npy")),
    ):
        if not os.path.isfile(path):
            missing.append("{}: {}".format(label, path))
    return missing


def load_dino_far_arrays(pred_path, n_frames, meters):
    pred = dict(np.load(pred_path))
    fm = pred["group"] == "20-40"
    order = np.argsort(pred["frame_index"][fm], kind="stable")
    take = lambda k: pred[k][fm][order][:n_frames]
    dino_dir = take("dino_dir").astype(np.float32)
    kappa = take("dino_kappa").astype(np.float32)
    b_steps = (take("b_dist") / meters).astype(np.float32)
    return dino_dir, kappa, b_steps


def build_deploy_cond(
    dino_dir, kappa, b_steps, wp_dir, wp_kappa, wp_path_raw,
    pos_dim, path_steps, wp_scale, path_units, meters,
):
    direction = blend(dino_dir, kappa, wp_dir, wp_kappa, wp_scale=wp_scale)
    mu = (direction * b_steps[:, None]).astype(np.float32)
    path = wp_path_raw.astype(np.float32)
    if path_units == "meters":
        path = path / max(float(meters), 1e-6)
    if path.shape[1] < path_steps:
        pad = path_steps - path.shape[1]
        path = np.concatenate([path, np.repeat(path[:, -1:, :], pad, axis=1)], axis=1)
    elif path.shape[1] > path_steps:
        path = path[:, :path_steps]
    cond = np.concatenate([mu, path.reshape(len(mu), -1)], axis=1).astype(np.float32)
    if cond.shape[1] != pos_dim:
        raise ValueError("cond width {} != pos_dim {}".format(cond.shape[1], pos_dim))
    return mu, path, cond, direction.astype(np.float32)


@torch.no_grad()
def rollout_nav(model, scheduler, dataset, items, cond_pos, device, num_samples, batch_size, seed):
    horizon = dataset.len_traj_pred
    n = len(items)
    out = np.zeros((n, num_samples, horizon, 2), dtype=np.float32)
    for start in tqdm(range(0, n, batch_size), desc="nav export", leave=False):
        chunk = items[start : start + batch_size]
        obs_list, goal_list = [], []
        for traj_name, t, goal_time in chunk:
            obs, goal, _a, _p = load_observation(dataset, traj_name, t, goal_time)
            obs_list.append(obs)
            goal_list.append(goal)
        batch_obs, batch_goal = normalize_images(torch.stack(obs_list), torch.stack(goal_list), device)
        b = len(chunk)
        gen = torch.Generator(device=device)
        gen.manual_seed(int(seed + start))
        noise = torch.randn((b * num_samples, horizon, 2), device=device, generator=gen)
        cond_goal, mask_goal = encode_cond(model, batch_obs, batch_goal, 0, device)
        pos = torch.tensor(cond_pos[start : start + b], dtype=torch.float32, device=device)
        cond_goal = append_goal_pos(cond_goal, pos, mask_goal)
        pred = diffuse(model, scheduler, cond_goal, noise, num_samples, device)
        out[start : start + b] = pred[..., :2].cpu().numpy()
    return out


def main():
    p = argparse.ArgumentParser(description="Export pathact8 WP path + nav preds + GT")
    p.add_argument("--run-dir", default=DEFAULT_RUN)
    p.add_argument("--checkpoint", default=DEFAULT_CKPT)
    p.add_argument("--config-e-dino", default=DEFAULT_CONFIG)
    p.add_argument("--dino-head", default=DEFAULT_DINO_HEAD)
    p.add_argument("--wp-head", default=DEFAULT_WP_HEAD)
    p.add_argument("--dino-predictions", default=DINO_PRED)
    p.add_argument("--frames-csv", default="")
    p.add_argument("--max-frames", type=int, default=0)
    p.add_argument("--out-dir", default="logs/revalidation/pathact8_residual_export/run")
    p.add_argument("--num-samples", type=int, default=8)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--wp-scale", type=float, default=1.0)
    p.add_argument("--path-units", choices=("dataset", "meters"), default="dataset")
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    missing = check_paths(args)
    if missing:
        print("UNAVAILABLE:", file=sys.stderr)
        for m in missing:
            print(m, file=sys.stderr)
        sys.exit(2)

    if args.frames_csv:
        items = load_frame_list(args.frames_csv, args.max_frames)
        frames_source = args.frames_csv
    else:
        items = locked_far(args.max_frames)
        frames_source = PAIRED_FRAMES

    device = torch.device(args.device if torch.cuda.is_available() or "cpu" not in args.device else "cpu")
    config = load_config(args.config_e_dino)
    pos_dim = int(config.get("goal_pos_dim", 18))
    path_steps = max(1, (pos_dim - 2) // 2)
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    meters = float(meters_per_unit(dataset))
    n = len(items)

    dino_dir, kappa, b_steps = load_dino_far_arrays(args.dino_predictions, n, meters)
    _path, rows, _meta = load_cache(CACHE_ROOT, "test_paired")
    feats = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    wp_head, _ = load_dino_head(args.wp_head, device)
    odom = odom_feats_for_items(dataset, items) if int(getattr(wp_head, "odom_dim", 0) or 0) > 0 else None
    wp_dir, wp_kappa, wp_path_raw = head_predict_wp_path(wp_head, items, rows, feats, device, odom_feats=odom)
    mu, wp_path_ds, cond_pos, blend_dir = build_deploy_cond(
        dino_dir, kappa, b_steps, wp_dir, wp_kappa, wp_path_raw,
        pos_dim, path_steps, args.wp_scale, args.path_units, meters,
    )

    gt = np.zeros((n, path_steps, 2), dtype=np.float32)
    for i, (traj_name, t, goal_time) in enumerate(items):
        _o, _g, actions, _p = load_observation(dataset, traj_name, t, goal_time)
        xy = np.asarray(actions, dtype=np.float32)[:, :2]
        if xy.shape[0] < path_steps:
            xy = np.concatenate([xy, np.repeat(xy[-1:], path_steps - xy.shape[0], axis=0)], axis=0)
        gt[i] = xy[:path_steps]

    ckpt = os.path.join(args.run_dir, args.checkpoint)
    model, scheduler = load_model(config, ckpt, device)
    print("OK pathact8={}".format(ckpt))
    print("OK n={} frames from {}".format(n, frames_source))
    print("OK wp_path shape={} path_units={} m/u={:.4f}".format(wp_path_ds.shape, args.path_units, meters))
    if args.dry_run:
        print("DRY-RUN complete")
        return

    nav_pred = rollout_nav(
        model, scheduler, dataset, items, cond_pos, device,
        args.num_samples, args.batch_size, args.seed,
    )
    ade_samples = np.zeros((n, args.num_samples), dtype=np.float32)
    for i in range(n):
        ade_samples[i], _ = ade_fde(nav_pred[i], gt[i], meters)

    os.makedirs(args.out_dir, exist_ok=True)
    npz_path = os.path.join(args.out_dir, "residual_export.npz")
    np.savez_compressed(
        npz_path,
        frame_index=np.arange(n, dtype=np.int32),
        traj_name=np.array([x[0] for x in items], dtype=object),
        t=np.array([x[1] for x in items], dtype=np.int32),
        goal_time=np.array([x[2] for x in items], dtype=np.int32),
        wp_path_dataset=wp_path_ds,
        gt_actions_dataset=gt,
        nav_pred_dataset=nav_pred,
        mu_dataset=mu,
        dino_dir=dino_dir,
        wp_dir=wp_dir,
        blend_dir=blend_dir,
        b_steps=b_steps,
        ade_per_sample_m=ade_samples,
        ade_mean_m=ade_samples.mean(axis=1),
    )
    meta = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "script": "export_pathact8_residual.py",
        "run_dir": args.run_dir,
        "checkpoint": args.checkpoint,
        "n_frames": n,
        "frames_source": frames_source,
        "mean_ade_cm": float(100.0 * ade_samples.mean()),
        "deploy": {
            "goal_pos_mode": "blend_path",
            "path_source": "wp_poly",
            "path_units": args.path_units,
            "path_gate": "none",
        },
    }
    with open(os.path.join(args.out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(args.out_dir, "frames.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame_index", "traj_name", "t", "goal_time", "ade_mean_cm"])
        for i in range(n):
            ade_cm = 100.0 * float(ade_samples[i].mean())
            w.writerow([i, items[i][0], items[i][1], items[i][2], "{:.4f}".format(ade_cm)])
    print("Saved {}".format(npz_path))
    print("mean ADE cm: {:.2f}".format(100.0 * ade_samples.mean()))


if __name__ == "__main__":
    main()
'''

TARGET.write_text(CONTENT, encoding="utf-8")
print("wrote", TARGET)
