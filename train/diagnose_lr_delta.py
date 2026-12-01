"""Locked: left-right DINO patch change vs GT 8-step endpoint sign."""
import os
import cv2  # noqa: F401
import numpy as np
from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset
from revalidate import CACHE_ROOT
from train_goal_dino import load_cache

GH, GW = 6, 8
DEAD = 15.0


def bearing_deg(xy):
    last = xy[:, -1]
    return np.degrees(np.arctan2(last[:, 1], last[:, 0]))


def main():
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    gt = np.stack(
        [np.asarray(load_observation(dataset, n, t, g)[2], np.float32)[:, :2] for n, t, g in far]
    )
    g = bearing_deg(gt)
    _p, rows, meta = load_cache(CACHE_ROOT, "test_paired")
    feats = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    print("meta", {k: meta.get(k) for k in ("tokens", "height", "width", "pool") if k in meta})
    print("feat", feats.shape)
    scores, ok = [], []
    missing = 0
    for name, t, _g in far:
        k0 = (name, t)
        k1 = (name, t - 1)
        if k0 not in rows or k1 not in rows:
            missing += 1
            scores.append(np.nan)
            ok.append(False)
            continue
        a = np.asarray(feats[rows[k0]], np.float32)
        b = np.asarray(feats[rows[k1]], np.float32)
        pa = a[1:].reshape(GH, GW, -1)
        pb = b[1:].reshape(GH, GW, -1)
        d = np.abs(pa - pb)
        left = float(d[:, : GW // 2].mean())
        right = float(d[:, GW // 2 :].mean())
        scores.append(right - left)
        ok.append(True)
    s = np.asarray(scores, np.float64)
    m = np.asarray(ok, bool)
    print(f"n={len(g)} with_past={int(m.sum())} missing_t-1={missing}")
    sm, gm = s[m], g[m]
    pear = float(np.corrcoef(sm, gm)[0, 1])
    sp = float(np.corrcoef(sm, np.sign(gm))[0, 1])
    print(f"Pearson score vs GT bearing {pear:.3f}")
    print(f"Pearson score vs GT sign {sp:.3f}")
    for thr, label in ((0.0, "all"), (DEAD, f"|GT|>={DEAD}"), (30.0, "|GT|>=30"), (45.0, "|GT|>=45")):
        sel = m & (np.abs(g) >= thr)
        n = int(sel.sum())
        if n == 0:
            continue
        agree = (np.sign(s[sel]) == np.sign(g[sel])) & (s[sel] != 0)
        print(f"  {label} n={n}  sign-agree {100.0 * agree.mean():.1f}%  (chance ~50%)")
    turn = m & (np.abs(g) >= DEAD)
    print(
        f"turn-frame Pearson {float(np.corrcoef(s[turn], g[turn])[0, 1]):.3f} "
        f"| mean |score| turn {np.abs(s[turn]).mean():.4f} vs straight {np.abs(s[m & (np.abs(g) < DEAD)]).mean():.4f}"
    )

if __name__ == "__main__":
    main()
