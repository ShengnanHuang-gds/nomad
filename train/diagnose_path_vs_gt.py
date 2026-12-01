"""Locked-1000: predicted 8-step vs GT ViNT actions (dataset units)."""
import argparse
import os

import cv2  # noqa: F401
import numpy as np
import torch

from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_e_dino import head_predict_wp_path
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset, meters_per_unit
from revalidate import CACHE_ROOT
from train_e_dino import load_dino_head
from train_goal_dino import load_cache
from yaw_traj import ODOM_YAW_SCALE_DEG, odom_feats_for_items

DEFAULT_WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathpoly8_2026_11_01_11_40_42/dino_dir_best.pth"


def unit(x):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.maximum(n, 1e-6)


def path_ade(a, b, meters):
    return np.linalg.norm(a - b, axis=-1).mean(axis=1) * meters * 100


def turn_deg(path):
    d = np.diff(path, axis=1)
    u = unit(d)
    c = np.clip((u[:, :-1] * u[:, 1:]).sum(-1), -1, 1)
    return np.degrees(np.arccos(c)).sum(axis=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wp", default=DEFAULT_WP)
    parser.add_argument("--units", choices=("meters", "dataset"), default="meters")
    args = parser.parse_args()
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    meters = float(meters_per_unit(dataset))
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    gt = np.stack(
        [np.asarray(load_observation(dataset, n, t, g)[2], np.float32)[:, :2] for n, t, g in far]
    )
    _p, rows, _m = load_cache(CACHE_ROOT, "test_paired")
    feats = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    head, _ = load_dino_head(args.wp, device)
    odom = odom_feats_for_items(dataset, far) if int(getattr(head, "odom_dim", 0) or 0) > 0 else None
    wp_dir, _k, poly_raw = head_predict_wp_path(head, far, rows, feats, device, odom_feats=odom)
    vm_dirs = []
    from eval_e_dino import read_tokens
    context = max(0, int(head.kind.shape[0]) - 2)
    with torch.no_grad():
        for start in range(0, len(far), 256):
            chunk = far[start : start + 256]
            curr = read_tokens(feats, [rows[(c[0], c[1])] for c in chunk]).to(device).float()
            goal = read_tokens(feats, [rows[(c[0], c[2])] for c in chunk]).to(device).float()
            ctx = None
            if context > 0:
                past = [
                    read_tokens(feats, [rows[(c[0], c[1] - j)] for c in chunk]).to(device).float()
                    for j in range(1, context + 1)
                ]
                ctx = torch.stack(past, dim=1)
            odom_t = None
            if odom is not None:
                odom_t = torch.from_numpy(odom[start : start + 256]).to(device)
            out = head(curr, goal, ctx, odom=odom_t)
            d = out[0].float()
            vm_dirs.append((d / d.norm(dim=-1, keepdim=True).clamp(min=1e-6)).cpu().numpy())
    vm_dir = np.concatenate(vm_dirs, axis=0).astype(np.float32)
    poly = poly_raw.astype(np.float32)
    if args.units == "meters":
        poly = poly / meters
    if poly.shape[1] != gt.shape[1]:
        k = min(poly.shape[1], gt.shape[1])
        poly, gt = poly[:, :k], gt[:, :k]
    t = np.arange(1, gt.shape[1] + 1, dtype=np.float32)[None, :, None]
    ray = wp_dir[:, None, :] * t
    print(f"wp={args.wp}")
    print(f"n={len(far)} meters/unit={meters:.3f} steps={gt.shape[1]} units={args.units}")
    print("path ADE vs GT (cm) | mean turn deg | vs-ray ADE cm")
    for name, p in (("GT", gt), ("ray", ray), ("path", poly)):
        ade = path_ade(p, gt, meters).mean() if name != "GT" else 0.0
        vs_ray = path_ade(p, ray, meters).mean()
        print(f"  {name:<10} vsGT={ade:6.2f}  turn={turn_deg(p).mean():5.1f}  vsRay={vs_ray:6.2f}")
    gdir = unit(gt[:, -1])
    for name, p in (("ray", ray), ("path", poly)):
        pdir = unit(p[:, -1])
        ang = np.degrees(np.arccos(np.clip((pdir * gdir).sum(-1), -1, 1)))
        print(f"  {name} last-pt heading err median {np.median(ang):.1f} deg  mean {ang.mean():.1f}")
    vm_ang = np.degrees(np.arccos(np.clip((unit(vm_dir) * gdir).sum(-1), -1, 1)))
    auto_ang = np.degrees(np.arccos(np.clip((unit(wp_dir) * gdir).sum(-1), -1, 1)))
    print(f"  VM dir (frozen out[0]) vs GT endpoint  median {np.median(vm_ang):.1f}  mean {vm_ang.mean():.1f}")
    print(f"  deploy wp_dir (auto/path-last) vs GT    median {np.median(auto_ang):.1f}  mean {auto_ang.mean():.1f}")
    if odom is not None:
        gt_bearing = np.degrees(np.arctan2(gdir[:, 1], gdir[:, 0]))
        past1 = odom[:, 0] * ODOM_YAW_SCALE_DEG
        r = float(np.corrcoef(past1, gt_bearing)[0, 1]) if len(past1) > 1 else float("nan")
        print(
            f"  odom dim={int(head.odom_dim)} |past1| median {np.median(np.abs(past1)):.1f} deg  "
            f"vs GT 8-step bearing Pearson {r:.3f}"
        )


if __name__ == "__main__":
    main()
