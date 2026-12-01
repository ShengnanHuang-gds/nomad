"""BEV: GT 8-step path vs pathact8 baseline vs gazebo-finetuned (hold-out 06/07)."""

from __future__ import annotations

import argparse
import os
import pickle

import cv2  # noqa: F401
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from eval_by_distance import load_config
from eval_e_dino import head_predict_wp_path
from train_e_dino import load_dino_head
from train_goal_dino import go_stanford_meters_per_unit, load_cache


def local_to_world(origin, yaw, local_m):
    """local_m [K,2] in meters -> world xy."""
    c, s = np.cos(yaw), np.sin(yaw)
    rot = np.array([[c, -s], [s, c]], dtype=np.float64)
    return origin + local_m @ rot.T


def gt_path_world(traj, curr, spacing, path_steps, meters):
    pos = np.asarray(traj["position"], np.float64)
    yaw = float(np.ravel(traj["yaw"][curr])[0])
    origin = pos[curr].copy()
    pts = []
    for st in range(1, path_steps + 1):
        gi = min(curr + st * spacing, len(pos) - 1)
        pts.append(pos[gi])
    return np.asarray(pts, np.float64)


def pred_path_world(pred_units, origin, yaw, meters):
    local_m = np.asarray(pred_units, np.float64).reshape(-1, 2) * meters
    return local_to_world(origin, yaw, local_m)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/nomad_gazebo_wp.yaml")
    parser.add_argument(
        "--baseline",
        default="logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth",
    )
    parser.add_argument(
        "--finetuned",
        default="logs/nomad_d/nomad_dino_gazebo_pathact8/dino_dir_best.pth",
    )
    parser.add_argument(
        "--cache-dir",
        default="logs/dino_cache/dinov2_vits14_reg/gazebo_house/dinov2_vits14_reg",
    )
    parser.add_argument(
        "--out-dir",
        default="logs/revalidation/gazebo_house/path_compare",
    )
    parser.add_argument("--trajs", default="house_run_06,house_run_07")
    parser.add_argument("--stride", type=int, default=4, help="Plot every N valid frames")
    args = parser.parse_args()

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    config = load_config(args.config)
    data_folder = config["datasets"]["go_stanford"]["data_folder"]
    meters = go_stanford_meters_per_unit(config)
    horizon = int(config["len_traj_pred"])
    context_size = int(config["context_size"])

    cache_path, rows, _ = load_cache(args.cache_dir, "train")
    features = np.load(os.path.join(cache_path, "features.npy"), mmap_mode="r")

    heads = {}
    for tag, ckpt in (("baseline", args.baseline), ("finetuned", args.finetuned)):
        h, _ = load_dino_head(ckpt, device)
        heads[tag] = h
    path_steps = int(getattr(heads["baseline"], "path_steps", 0) or 8)
    context = max(0, int(heads["baseline"].kind.shape[0]) - 2)

    os.makedirs(args.out_dir, exist_ok=True)
    summary = []

    for traj_name in [t.strip() for t in args.trajs.split(",") if t.strip()]:
        with open(os.path.join(data_folder, traj_name, "traj_data.pkl"), "rb") as f:
            traj = pickle.load(f)
        pos = np.asarray(traj["position"], np.float64)
        yaw_arr = np.asarray([float(np.ravel(y)[0]) for y in traj["yaw"]])

        items, metas = [], []
        begin = context_size
        end = len(pos) - horizon - 1
        for curr in range(begin, max(begin, end)):
            goal_t = min(curr + horizon, len(pos) - 1)
            if (traj_name, curr) not in rows or (traj_name, goal_t) not in rows:
                continue
            if context > 0 and any((traj_name, curr - j) not in rows for j in range(1, context + 1)):
                continue
            items.append((traj_name, curr, goal_t))
            metas.append((curr, pos[curr], yaw_arr[curr]))

        paths = {}
        for tag, head in heads.items():
            _, _, p = head_predict_wp_path(head, items, rows, features, device, batch_size=64)
            paths[tag] = p

        fig, ax = plt.subplots(figsize=(9, 8))
        ax.plot(pos[:, 0], pos[:, 1], "-", color="#bbbbbb", lw=2, label="recorded odom")
        ax.scatter(pos[0, 0], pos[0, 1], c="k", s=40, zorder=5)
        ax.scatter(pos[-1, 0], pos[-1, 1], c="k", marker="s", s=40, zorder=5)

        ades = {"baseline": [], "finetuned": []}
        for i, (curr, origin, yaw) in enumerate(metas):
            if i % args.stride != 0:
                continue
            gt_w = gt_path_world(traj, curr, 1, path_steps, meters)
            gt_loc = (gt_w - origin) @ np.array(
                [[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]]
            )
            for tag, color, alpha in (
                ("baseline", "#d62728", 0.35),
                ("finetuned", "#1f77b4", 0.45),
            ):
                pw = pred_path_world(paths[tag][i], origin, yaw, meters)
                ax.plot(pw[:, 0], pw[:, 1], "-", color=color, alpha=alpha, lw=1.2)
                err = np.linalg.norm(pw - gt_w, axis=1).mean() * 100.0
                ades[tag].append(err)
            ax.plot(gt_w[:, 0], gt_w[:, 1], "-", color="#2ca02c", alpha=0.55, lw=1.5)

        # legend proxies
        ax.plot([], [], "-", color="#2ca02c", lw=2, label="GT next 8 waypoints")
        ax.plot([], [], "-", color="#d62728", lw=2, label=f"pathact8 init (mean {np.mean(ades['baseline']):.1f} cm)")
        ax.plot([], [], "-", color="#1f77b4", lw=2, label=f"gazebo FT (mean {np.mean(ades['finetuned']):.1f} cm)")
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.3)
        ax.set_title(f"{traj_name}: 8-step horizon overlays (every {args.stride} frames)")
        ax.legend(loc="best", fontsize=9)
        fig.savefig(os.path.join(args.out_dir, f"{traj_name}_bev_paths.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)

        # Robot-frame example frames: worst baseline improvement
        errs = []
        for i, (curr, origin, yaw) in enumerate(metas):
            gt_w = gt_path_world(traj, curr, 1, path_steps, meters)
            pb = pred_path_world(paths["baseline"][i], origin, yaw, meters)
            pf = pred_path_world(paths["finetuned"][i], origin, yaw, meters)
            eb = np.linalg.norm(pb - gt_w, axis=1).mean()
            ef = np.linalg.norm(pf - gt_w, axis=1).mean()
            errs.append((eb - ef, i, curr, eb, ef))
        errs.sort(reverse=True)
        fig, axes = plt.subplots(2, 3, figsize=(12, 8))
        for ax, (gain, i, curr, eb, ef) in zip(axes.flat, errs[:6]):
            origin = metas[i][1]
            yaw = metas[i][2]
            gt_w = gt_path_world(traj, curr, 1, path_steps, meters)
            gt_loc = (gt_w - origin) @ np.array(
                [[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]]
            )
            pb = (pred_path_world(paths["baseline"][i], origin, yaw, meters) - origin) @ np.array(
                [[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]]
            )
            pf = (pred_path_world(paths["finetuned"][i], origin, yaw, meters) - origin) @ np.array(
                [[np.cos(yaw), np.sin(yaw)], [-np.sin(yaw), np.cos(yaw)]]
            )
            ax.plot(0, 0, "ko", ms=6)
            ax.plot(gt_loc[:, 0], gt_loc[:, 1], "g-o", ms=4, label="GT")
            ax.plot(pb[:, 0], pb[:, 1], "r--o", ms=4, label=f"init {eb*100:.1f}cm")
            ax.plot(pf[:, 0], pf[:, 1], "b-o", ms=4, label=f"FT {ef*100:.1f}cm")
            ax.set_aspect("equal")
            ax.grid(True, alpha=0.3)
            ax.set_title(f"t={curr}  ΔADE={gain*100:.1f}cm")
            ax.legend(fontsize=7)
        fig.suptitle(f"{traj_name}: largest FT gains (robot frame)", fontsize=11)
        fig.tight_layout()
        fig.savefig(os.path.join(args.out_dir, f"{traj_name}_robot_top6.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)

        summary.append(
            {
                "traj": traj_name,
                "baseline_cm": float(np.mean(ades["baseline"])),
                "finetuned_cm": float(np.mean(ades["finetuned"])),
                "n_frames": len(ades["baseline"]),
            }
        )

    # Combined strip like sim_paths_compare
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for ax, row in zip(axes, summary):
        img_path = os.path.join(args.out_dir, f"{row['traj']}_bev_paths.png")
        if os.path.isfile(img_path):
            ax.imshow(plt.imread(img_path))
        ax.axis("off")
        ax.set_title(
            f"{row['traj']}: init {row['baseline_cm']:.1f}cm → FT {row['finetuned_cm']:.1f}cm"
        )
    fig.savefig(os.path.join(args.out_dir, "gazebo_wp_path_compare.png"), dpi=120, bbox_inches="tight")
    plt.close(fig)

    import shutil

    dst = os.path.join(data_folder, "gazebo_wp_path_compare.png")
    src = os.path.join(args.out_dir, "gazebo_wp_path_compare.png")
    if os.path.isfile(src):
        shutil.copy(src, dst)
        print("wrote", os.path.abspath(dst))


if __name__ == "__main__":
    main()