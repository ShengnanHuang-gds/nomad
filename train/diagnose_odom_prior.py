"""Locked: no-train kinematic prior = constant past yaw-rate rolled 8 steps."""
import cv2  # noqa: F401
import numpy as np
import torch
from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset, meters_per_unit
from yaw_traj import integrated_yaw_unit_direction, wrap_rad

STEPS = 8


def unit(x):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.maximum(n, 1e-6)


def heading_err(pred_xy, gt_xy):
    p = unit(pred_xy[:, -1])
    g = unit(gt_xy[:, -1])
    ang = np.degrees(np.arccos(np.clip((p * g).sum(-1), -1, 1)))
    return float(np.median(ang)), float(ang.mean())


def path_ade_cm(pred_xy, gt_xy, meters):
    return float(np.linalg.norm(pred_xy - gt_xy, axis=-1).mean(axis=1).mean() * meters * 100)


def rollout(dyaw_rad, steps=STEPS):
    d = torch.from_numpy(np.asarray(dyaw_rad, np.float32)).view(-1, 1).expand(-1, steps).contiguous()
    psi = torch.zeros(d.shape[0])
    xs, ys = [], []
    x = torch.zeros(d.shape[0])
    y = torch.zeros(d.shape[0])
    for i in range(steps):
        x = x + torch.cos(psi)
        y = y + torch.sin(psi)
        psi = psi + d[:, i]
        xs.append(x.clone())
        ys.append(y.clone())
    xy = torch.stack([torch.stack(xs, 1), torch.stack(ys, 1)], dim=-1).numpy()
    last = integrated_yaw_unit_direction(d).numpy()
    return xy, last


def past_rates(dataset, items):
    spacing = int(dataset.waypoint_spacing)
    r1 = np.zeros(len(items), np.float32)
    r2 = np.zeros(len(items), np.float32)
    for i, (name, t, _g) in enumerate(items):
        yaw = np.asarray(dataset._get_trajectory(name)["yaw"], np.float64).reshape(-1)
        t = min(int(t), len(yaw) - 1)
        y0 = float(yaw[t])
        t1 = t - spacing
        if t1 >= 0:
            r1[i] = wrap_rad(y0 - float(yaw[t1]))
        t2 = t - 2 * spacing
        if t2 >= 0:
            r2[i] = wrap_rad(y0 - float(yaw[t2])) / 2.0
        else:
            r2[i] = r1[i]
    return r1, r2


def main():
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    meters = float(meters_per_unit(dataset))
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    gt = np.stack([np.asarray(load_observation(dataset, n, t, g)[2], np.float32)[:, :2] for n, t, g in far])
    r1, r2 = past_rates(dataset, far)
    gdir = unit(gt[:, -1])
    gt_bearing = np.degrees(np.arctan2(gdir[:, 1], gdir[:, 0]))
    print(f"n={len(far)} spacing={int(dataset.waypoint_spacing)} meters/unit={meters:.3f}")
    print(f"Pearson past1deg vs GT 8-step bearing {float(np.corrcoef(np.degrees(r1), gt_bearing)[0,1]):.3f}")
    print(f"Pearson past2avg vs GT 8-step bearing {float(np.corrcoef(np.degrees(r2), gt_bearing)[0,1]):.3f}")
    print("Locked last-pt heading median/mean | path ADE cm")
    for name, rate in (("const last-step yaw", r1), ("const 2-step mean yaw", r2), ("straight", np.zeros_like(r1))):
        xy, _last = rollout(rate, gt.shape[1])
        med, mean = heading_err(xy, gt)
        ade = path_ade_cm(xy, gt, meters)
        print(f"  {name:<22} heading {med:.1f}/{mean:.1f}  ADE {ade:.2f}")
    print("gate: vs pathact8 10.2/19.4 ADE~16")
    print("done")


if __name__ == "__main__":
    main()
