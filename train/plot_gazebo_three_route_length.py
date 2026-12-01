"""Compare path LENGTH (meters): recorded GT vs NoMaD-B vs pathact8 on hold-out 06/07."""

from __future__ import annotations

import argparse
import csv
import os
import pickle

import cv2  # noqa: F401
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from diffusers.schedulers.scheduling_ddpm import DDPMScheduler
from torchvision import transforms

from eval_by_distance import build_nomad, load_config, load_observation, sample_actions
from eval_goal_head import IMAGE_NORMALIZE, make_split_dataset, meters_per_unit
from eval_e_dino import head_predict_wp_path
from train_e_dino import load_dino_head
from train_goal_dino import go_stanford_meters_per_unit, load_cache

TRANSFORM = transforms.Compose([IMAGE_NORMALIZE])


def arc_length_m(points_m):
    """points [T,2] already in meters (robot frame)."""
    p = np.asarray(points_m, np.float64).reshape(-1, 2)
    if len(p) == 0:
        return 0.0
    q = np.vstack([np.zeros(2), p])
    return float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())


def arc_length_from_units(points_units, meters_per_unit):
    return arc_length_m(np.asarray(points_units, np.float64) * meters_per_unit)


def gt_horizon_units(traj, curr, n_steps, spacing):
    pos = np.asarray(traj["position"], np.float64)
    yaw = float(np.ravel(traj["yaw"][curr])[0])
    c, s = np.cos(yaw), np.sin(yaw)
    pts = []
    for st in range(1, n_steps + 1):
        gi = min(curr + st * spacing, len(pos) - 1)
        d = pos[gi] - pos[curr]
        local = np.array([d[0] * c + d[1] * s, -d[0] * s + d[1] * c], dtype=np.float64)
        pts.append(local)
    return np.stack(pts, axis=0)


def load_b(checkpoint, config, device):
    model, _ = build_nomad(config)
    state = torch.load(checkpoint, map_location=device, weights_only=False)
    model.load_state_dict(state, strict=False)
    model = model.to(device).eval()
    sched = DDPMScheduler(
        num_train_timesteps=config["num_diffusion_iters"],
        beta_schedule="squaredcos_cap_v2",
        clip_sample=True,
        prediction_type="epsilon",
    )
    return model, sched


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/nomad_gazebo.yaml")
    parser.add_argument("--wp-config", default="config/nomad_gazebo_wp.yaml")
    parser.add_argument(
        "--nomad",
        default="logs/nomad/nomad_gazebo_ft_2026_11_16_14_22_52/ema_latest.pth",
    )
    parser.add_argument(
        "--pathact8",
        default="logs/nomad_d/nomad_dino_gazebo_pathact8/dino_dir_best.pth",
    )
    parser.add_argument(
        "--cache-dir",
        default="logs/dino_cache/dinov2_vits14_reg/gazebo_house/dinov2_vits14_reg",
    )
    parser.add_argument("--out-dir", default="logs/revalidation/gazebo_house/three_route_length")
    args = parser.parse_args()

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    config_b = load_config(args.config)
    config_wp = load_config(args.wp_config)
    data_folder = config_b["datasets"]["go_stanford"]["data_folder"]
    dataset = make_split_dataset(config_b, "test")
    meters = meters_per_unit(dataset)
    meters_wp = go_stanford_meters_per_unit(config_wp)
    n_steps = int(config_b["len_traj_pred"])
    spacing = int(dataset.waypoint_spacing)

    val_trajs = {
        ln.strip()
        for ln in open("logs/revalidation/gazebo_house/val_trajectories.txt", encoding="utf-8")
        if ln.strip()
    }

    cache_path, rows, _ = load_cache(args.cache_dir, "train")
    features = np.load(os.path.join(cache_path, "features.npy"), mmap_mode="r")
    wp_head, _ = load_dino_head(args.pathact8, device)

    model_b, sched = load_b(args.nomad, config_b, device)
    pred_h = n_steps
    noise_t = torch.randn((1, pred_h, 2), device=device)

    rows_out = []
    wp_items = []

    for traj_name in sorted(val_trajs):
        with open(os.path.join(data_folder, traj_name, "traj_data.pkl"), "rb") as f:
            traj = pickle.load(f)
        n = len(traj["position"])
        begin = config_b["context_size"] * spacing
        end = n - n_steps * spacing - 1
        for curr in range(begin, max(begin, end)):
            goal_t = min(curr + n_steps * spacing, n - 1)
            if (traj_name, curr) not in rows:
                continue
            gt_u = gt_horizon_units(traj, curr, n_steps, spacing)
            l_gt = arc_length_m(gt_u)

            obs, goal, _, _ = load_observation(dataset, traj_name, curr, goal_t)
            batch_obs, batch_goal = obs.unsqueeze(0), goal.unsqueeze(0)
            obs_parts = torch.split(batch_obs, 3, dim=1)
            batch_obs = torch.cat([TRANSFORM(x) for x in obs_parts], dim=1).to(device)
            batch_goal = TRANSFORM(batch_goal).to(device)
            with torch.no_grad():
                acts = sample_actions(
                    model_b,
                    sched,
                    batch_obs,
                    batch_goal,
                    0,
                    1,
                    pred_h,
                    device,
                    noise_t.expand(1, pred_h, 2).clone(),
                )
            nomad_u = acts[0, 0].cpu().numpy()
            l_no = arc_length_from_units(nomad_u, meters)

            wp_items.append((traj_name, curr, goal_t))
            rows_out.append(
                {
                    "traj": traj_name,
                    "t": curr,
                    "L_gt_m": l_gt,
                    "L_nomad_m": l_no,
                    "L_wp_m": np.nan,
                    "err_nomad_m": l_no - l_gt,
                }
            )

    _, _, wp_paths = head_predict_wp_path(wp_head, wp_items, rows, features, device, batch_size=64)
    for i, row in enumerate(rows_out):
        l_wp = arc_length_from_units(wp_paths[i], meters_wp)
        row["L_wp_m"] = l_wp
        row["err_wp_m"] = l_wp - row["L_gt_m"]

    os.makedirs(args.out_dir, exist_ok=True)
    csv_path = os.path.join(args.out_dir, "lengths.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(rows_out)

    def stats(key):
        x = np.array([r[key] for r in rows_out], dtype=np.float64)
        return float(x.mean()), float(np.median(x)), float(np.percentile(np.abs(x), 90))

    e_n = stats("err_nomad_m")
    e_w = stats("err_wp_m")

    fig, axes = plt.subplots(2, 2, figsize=(11, 9))
    gt = np.array([r["L_gt_m"] for r in rows_out])
    no = np.array([r["L_nomad_m"] for r in rows_out])
    wp = np.array([r["L_wp_m"] for r in rows_out])

    ax = axes[0, 0]
    ax.scatter(gt, no, s=12, alpha=0.5, c="#1f77b4", label="NoMaD-B")
    ax.scatter(gt, wp, s=12, alpha=0.5, c="#d62728", label="pathact8")
    lim = max(gt.max(), no.max(), wp.max()) * 1.05
    ax.plot([0, lim], [0, lim], "k--", lw=1)
    ax.set_xlabel("GT horizon length (m)")
    ax.set_ylabel("Predicted length (m)")
    ax.set_title("Length vs recorded 8-step path")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[0, 1]
    ax.boxplot(
        [no - gt, wp - gt],
        tick_labels=["NoMaD − GT", "pathact8 − GT"],
    )
    ax.axhline(0, color="k", lw=0.8)
    ax.set_ylabel("Length error (m)")
    ax.set_title("Signed length bias (positive = over-estimate)")

    ax = axes[1, 0]
    means = [gt.mean(), no.mean(), wp.mean()]
    ax.bar(["GT (recorded)", "NoMaD-B FT", "pathact8 FT"], means, color=["#2ca02c", "#1f77b4", "#d62728"])
    ax.set_ylabel("Mean path length over frames (m)")
    ax.set_title(f"Average 8-step arc length (n={len(rows_out)} frames)")

    ax = axes[1, 1]
    ax.text(
        0.05,
        0.95,
        "Hold-out: house_run_06/07\n"
        f"NoMaD length error: mean {e_n[0]:+.3f} m, |err| p90 {e_n[2]:.3f} m\n"
        f"pathact8 length error: mean {e_w[0]:+.3f} m, |err| p90 {e_w[2]:.3f} m\n\n"
        "Training today: BC / waypoint ADE,\n"
        "not length or collision directly.",
        transform=ax.transAxes,
        va="top",
        fontsize=10,
        family="monospace",
    )
    ax.axis("off")

    fig.tight_layout()
    summary = os.path.join(args.out_dir, "three_route_length_summary.png")
    fig.savefig(summary, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Example frames: three polylines + length labels (robot frame)
    pick = sorted(rows_out, key=lambda r: abs(r["err_nomad_m"]) + abs(r["err_wp_m"]), reverse=True)[:4]
    fig, axes = plt.subplots(2, 2, figsize=(10, 9))
    idx_map = {(r["traj"], r["t"]): r for r in rows_out}
    item_map = {(a[0], a[1]): i for i, a in enumerate(wp_items)}
    for ax, row in zip(axes.flat, pick):
        traj_name, curr = row["traj"], row["t"]
        with open(os.path.join(data_folder, traj_name, "traj_data.pkl"), "rb") as f:
            traj = pickle.load(f)
        gt_u = gt_horizon_units(traj, curr, n_steps, spacing)
        i = item_map[(traj_name, curr)]
        wp_u = wp_paths[i]
        goal_t = wp_items[i][2]
        obs, goal, _, _ = load_observation(dataset, traj_name, curr, goal_t)
        batch_obs, batch_goal = obs.unsqueeze(0), goal.unsqueeze(0)
        obs_parts = torch.split(batch_obs, 3, dim=1)
        batch_obs = torch.cat([TRANSFORM(x) for x in obs_parts], dim=1).to(device)
        batch_goal = TRANSFORM(batch_goal).to(device)
        with torch.no_grad():
            acts = sample_actions(
                model_b, sched, batch_obs, batch_goal, 0, 1, pred_h, device, noise_t.clone()
            )
        no_u = acts[0, 0].cpu().numpy()
        ax.plot(gt_u[:, 0], gt_u[:, 1], "g-o", ms=4, label=f"GT {row['L_gt_m']:.2f}m")
        ax.plot(no_u[:, 0], no_u[:, 1], "b--s", ms=4, label=f"NoMaD {row['L_nomad_m']:.2f}m")
        ax.plot(wp_u[:, 0], wp_u[:, 1], "r-^", ms=4, label=f"pathact8 {row['L_wp_m']:.2f}m")
        ax.plot(0, 0, "ko", ms=5)
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        ax.set_title(f"{traj_name} t={curr}")
    fig.suptitle("Three routes — arc length in legend (robot frame)", fontsize=11)
    fig.tight_layout()
    examples = os.path.join(args.out_dir, "three_route_examples.png")
    fig.savefig(examples, dpi=150, bbox_inches="tight")
    plt.close(fig)

    import shutil

    for name in ("three_route_length_summary.png", "three_route_examples.png"):
        shutil.copy(os.path.join(args.out_dir, name), os.path.join(data_folder, name))
    print("wrote", os.path.abspath(summary))
    print(
        f"mean L: GT {gt.mean():.3f} | NoMaD {no.mean():.3f} | pathact8 {wp.mean():.3f} m; "
        f"Δ NoMaD {e_n[0]:+.3f} | Δ pathact8 {e_w[0]:+.3f} m"
    )


if __name__ == "__main__":
    main()