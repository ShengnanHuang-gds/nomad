"""Locked: is pathact8 last-pt error mostly wrong-sign or same-sign magnitude?"""
import os
import cv2  # noqa: F401
import numpy as np
import torch

from diagnose_path_vs_gt import unit
from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_e_dino import head_predict_wp_path
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset, meters_per_unit
from revalidate import CACHE_ROOT
from train_e_dino import load_dino_head
from train_goal_dino import load_cache

WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
DEAD = 15.0


def bearing_deg(xy):
    last = xy[:, -1]
    return np.degrees(np.arctan2(last[:, 1], last[:, 0]))


def ang_err(a, b):
    d = np.abs(a - b) % 360.0
    return np.minimum(d, 360.0 - d)


def summarize(name, mask, g, p, err):
    n = int(mask.sum())
    if n == 0:
        print(f"  {name}: n=0")
        return
    same = mask & (np.sign(g) == np.sign(p)) & (np.abs(p) >= DEAD)
    opp = mask & (np.sign(g) != np.sign(p)) & (np.abs(p) >= DEAD)
    pred_str = mask & (np.abs(p) < DEAD)
    print(
        f"  {name} n={n} | same-sign {100.0 * same.sum() / n:.1f}% "
        f"| opp-sign {100.0 * opp.sum() / n:.1f}% "
        f"| pred~straight {100.0 * pred_str.sum() / n:.1f}%"
    )
    print(
        f"    err med/mean  all {np.median(err[mask]):.1f}/{err[mask].mean():.1f}  "
        f"same {np.median(err[same]) if same.any() else float('nan'):.1f}  "
        f"opp {np.median(err[opp]) if opp.any() else float('nan'):.1f}"
    )


def main():
    device = torch.device("cpu")
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    meters = float(meters_per_unit(dataset))
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    gt = np.stack(
        [np.asarray(load_observation(dataset, n, t, g)[2], np.float32)[:, :2] for n, t, g in far]
    )
    _p, rows, _m = load_cache(CACHE_ROOT, "test_paired")
    feats = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    head, _ = load_dino_head(WP, device)
    wp_dir, _k, poly = head_predict_wp_path(head, far, rows, feats, device)
    poly = poly.astype(np.float32)
    g = bearing_deg(gt)
    p = bearing_deg(poly)
    err = ang_err(g, p)
    mag_only = ang_err(g, np.sign(g) * np.abs(p))
    print(f"n={len(g)} deadzone |bearing|<{DEAD}deg as straight")
    print(f"overall last-pt err median {np.median(err):.1f}  mean {err.mean():.1f}")
    print(f"if keep |pred| but force GT sign: median {np.median(mag_only):.1f}  mean {mag_only.mean():.1f}")
    print(f"GT |bearing| median {np.median(np.abs(g)):.1f}  pred {np.median(np.abs(p)):.1f}")
    summarize("all", np.ones(len(g), dtype=bool), g, p, err)
    summarize(f"|GT|>={DEAD}", np.abs(g) >= DEAD, g, p, err)
    summarize("|GT|>=30", np.abs(g) >= 30.0, g, p, err)
    summarize("|GT|>=45", np.abs(g) >= 45.0, g, p, err)
    turn = np.abs(g) >= DEAD
    opp = turn & (np.sign(g) != np.sign(p)) & (np.abs(p) >= DEAD)
    print(f"opp-sign share of total heading-error mass: {err[opp].sum() / err.sum() * 100:.1f}%")
    print(f"opp-sign share of turn-frame error mass: {err[opp].sum() / err[turn].sum() * 100:.1f}%")

if __name__ == "__main__":
    main()
