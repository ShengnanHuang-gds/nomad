"""Hold-out Gazebo house (house_run_06/07): pathact8 8-step path ADE vs init."""

from __future__ import annotations

import cv2  # noqa: F401 — before torch on Windows

import argparse
import csv
import os
import pickle

import numpy as np
import torch

from eval_by_distance import load_config
from eval_e_dino import head_predict_wp_path
from train_e_dino import load_dino_head
from train_goal_dino import go_stanford_meters_per_unit, load_cache


def path_ade_cm(pred, gt, meters):
    pred = np.asarray(pred, np.float64).reshape(-1, 2)
    gt = np.asarray(gt, np.float64).reshape(-1, 2)
    n = min(len(pred), len(gt))
    step = np.linalg.norm(pred[:n] - gt[:n], axis=1) * meters * 100.0
    return float(step.mean())


def endpoint_dir_err_deg(pred, gt):
    p = np.asarray(pred[-1], np.float64).reshape(2)
    g = np.asarray(gt[-1], np.float64).reshape(2)
    p = p / (np.linalg.norm(p) + 1e-9)
    g = g / (np.linalg.norm(g) + 1e-9)
    return float(np.degrees(np.arccos(np.clip(np.dot(p, g), -1.0, 1.0))))


def gt_path_stack(traj, curr, spacing, path_steps, meters):
    pos = np.asarray(traj["position"], np.float64)
    yaw = np.asarray([float(np.ravel(y)[0]) for y in traj["yaw"]])
    c, s = np.cos(yaw[curr]), np.sin(yaw[curr])
    pts = []
    for st in range(1, path_steps + 1):
        gi = min(curr + st * spacing, len(pos) - 1)
        d = pos[gi] - pos[curr]
        local = np.array([d[0] * c + d[1] * s, -d[0] * s + d[1] * c], np.float32)
        pts.append(local / max(meters, 1e-6))
    return np.stack(pts, axis=0)


def eval_one(head_path, cache_dir, config, device):
    cache_path, rows, _meta = load_cache(cache_dir, "train")
    with open(os.path.join(cache_path, "keys.pkl"), "rb") as f:
        keys = pickle.load(f)
    val_trajs = [
        ln.strip()
        for ln in open(
            "logs/revalidation/gazebo_house/val_trajectories.txt", encoding="utf-8"
        )
        if ln.strip()
    ]
    head, meta = load_dino_head(head_path, device)
    context = max(0, int(head.kind.shape[0]) - 2)
    path_steps = int(getattr(head, "path_steps", 0) or 8)
    spacing = 1
    horizon = int(config["len_traj_pred"])
    data_folder = config["datasets"]["go_stanford"]["data_folder"]
    meters = go_stanford_meters_per_unit(config)
    items = []
    gts = []
    for traj_name in val_trajs:
        with open(os.path.join(data_folder, traj_name, "traj_data.pkl"), "rb") as f:
            traj = pickle.load(f)
        n = len(traj["position"])
        begin = config["context_size"] * spacing
        end = n - horizon * spacing - 1
        for curr in range(begin, max(begin, end)):
            goal_t = min(curr + horizon * spacing, n - 1)
            if (traj_name, curr) not in rows or (traj_name, goal_t) not in rows:
                continue
            if context > 0:
                ok = all((traj_name, curr - j) in rows for j in range(1, context + 1))
                if not ok:
                    continue
            items.append((traj_name, curr, goal_t))
            gts.append(gt_path_stack(traj, curr, spacing, path_steps, meters))
    if not items:
        raise RuntimeError("no eval frames on hold-out trajs (cache missing?)")
    import numpy as _np

    features = _np.load(os.path.join(cache_path, "features.npy"), mmap_mode="r")
    _, _, paths = head_predict_wp_path(head, items, rows, features, device, batch_size=64)
    ades = [path_ade_cm(paths[i], gts[i], meters) for i in range(len(items))]
    dirs = [endpoint_dir_err_deg(paths[i], gts[i]) for i in range(len(items))]
    return {
        "n": len(items),
        "path_ade_cm_mean": float(np.mean(ades)),
        "path_ade_cm_median": float(np.median(ades)),
        "endpoint_dir_err_deg_mean": float(np.mean(dirs)),
        "epoch": meta.get("epoch"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/nomad_gazebo_wp.yaml")
    parser.add_argument(
        "--baseline",
        default="logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth",
    )
    parser.add_argument("--finetuned", default="")
    parser.add_argument(
        "--cache-dir",
        default="logs/dino_cache/dinov2_vits14_reg/gazebo_house/dinov2_vits14_reg",
    )
    parser.add_argument("--out", default="logs/revalidation/gazebo_house/wp_eval.csv")
    args = parser.parse_args()
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    config = load_config(args.config)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    rows_out = []
    for tag, ckpt in (("baseline_pathact8", args.baseline), ("finetuned_pathact8", args.finetuned)):
        if not ckpt:
            continue
        metrics = eval_one(ckpt, args.cache_dir, config, device)
        metrics["checkpoint"] = ckpt
        metrics["tag"] = tag
        rows_out.append(metrics)
        print(
            f"{tag}: path ADE {metrics['path_ade_cm_mean']:.2f} cm "
            f"(median {metrics['path_ade_cm_median']:.2f}) | "
            f"endpoint dir {metrics['endpoint_dir_err_deg_mean']:.1f}° | n={metrics['n']}"
        )
    if rows_out:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
            w.writeheader()
            w.writerows(rows_out)


if __name__ == "__main__":
    main()