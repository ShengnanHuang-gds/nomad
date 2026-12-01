"""Step B: aggressive hard-turn WP continue-train from turnhard, then locked blend (+ optional A reject)."""
from __future__ import annotations

import csv
import glob
import json
import os
import subprocess
import sys
import time

import cv2  # noqa: F401
import numpy as np

from adaptive_blend import angle_between_deg
from eval_goal_fallback_sweep import pick_ade, rule_kw_theta, use_cm
from eval_position_noise import boot_mean, subset_index

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
RUN = "nomad_dino_wp_ctx2_hard_os5"
HARD_CSV = "logs/revalidation/hard_pairs/hard_pairs_train.csv"
OUT = "logs/revalidation/ab_mainline_hardwp"
FALLBACK_JSON = "logs/revalidation/ab_mainline_fallback/best.json"
TURNHARD_ABLATION = (
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation_per_frame.npz"
)
ATTR = "logs/revalidation/wp_oracle_attribution/attribution_per_frame.npz"


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


def latest():
    found = glob.glob(os.path.join(CWD, "logs", "nomad_d", RUN + "_*"))
    return max(found, key=os.path.getmtime) if found else None


def ablation_table(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["condition"] in ("kappa blend", "goal head (direct)", "waypoint head") and r[
                "frames"
            ] in ("all", "turn 0.30m/45deg", "B masked spread"):
                rows.append(r)
    return rows


def apply_reject(run_dir, rule):
    """Apply CV reject rule on this run's ablation_per_frame; write compare summary."""
    npz = os.path.join(run_dir, "eval_blend_ablation", "ablation_per_frame.npz")
    d = np.load(npz)
    names = [str(x) for x in d["names"].tolist()]
    ib, ig = names.index("kappa blend"), names.index("goal head (direct)")
    ade_mask = d["ade_mask"].astype(np.float64)
    ade_b = d[f"ade_{ib}"].astype(np.float64)
    ade_g = d[f"ade_{ig}"].astype(np.float64)
    wk = d["wp_kappa"].astype(np.float64)
    theta = angle_between_deg(d["goal_dir"].astype(np.float32), d["wp_dir"].astype(np.float32))
    attr = np.load(ATTR)
    turn = attr["turn_strict"].astype(bool)
    pick = rule_kw_theta(wk, theta, rule["tau_kw"], rule["tau_theta"], rule["mode"])
    ade_p = pick_ade(ade_b, ade_g, pick)
    rng = np.random.default_rng(7)
    lines = [f"reject rule {rule} frac_goal={pick.mean():.3f}", ""]
    for label, mask in (("all", np.ones(len(ade_mask), bool)), ("turn", turn)):
        idx = np.flatnonzero(mask)
        for tag, a in (("kappa", ade_b), ("goal", ade_g), ("policy", ade_p)):
            b = boot_mean(ade_mask[idx] - a[idx], subset_index(len(idx), 1000, rng))
            lines.append(f"[{label}] {tag} {100*b[0]:+.2f} [{100*b[1]:+.2f},{100*b[2]:+.2f}]")
        lines.append("")
    text = "\n".join(lines)
    open(os.path.join(OUT, "reject_on_hardwp.txt"), "w", encoding="utf-8").write(text)
    print(text, flush=True)


def write_compare(run_dir):
    th_csv = os.path.join(os.path.dirname(TURNHARD_ABLATION), "ablation.csv")
    new_csv = os.path.join(run_dir, "eval_blend_ablation", "ablation.csv")
    lines = [
        "=== Step B: hard WP os5 vs turnhard ===",
        f"run: {run_dir}",
        f"init: {INIT}",
        "recipe: hard_frame_boost=5 turn_strict_weight=5 hard_pairs_turn_only epochs=12",
        "",
        "| set | cond | turnhard | hard_os5 |",
        "|-----|------|----------|----------|",
    ]
    th = {(r["frames"], r["condition"]): r for r in ablation_table(th_csv)}
    nw = {(r["frames"], r["condition"]): r for r in ablation_table(new_csv)}
    for frames in ("all", "turn 0.30m/45deg", "B masked spread"):
        for cond in ("kappa blend", "waypoint head", "goal head (direct)"):
            a, b = th.get((frames, cond)), nw.get((frames, cond))
            if not a or not b:
                continue
            lines.append(
                f"| {frames} | {cond} | {float(a['use_cm']):+.2f} | **{float(b['use_cm']):+.2f}** |"
            )
    text = "\n".join(lines) + "\n"
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write(text)
    print(text, flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.isfile(os.path.join(CWD, HARD_CSV)):
        run([PY, "-u", "mine_hard_pairs.py", "--split", "train"])

    cmd = [
        PY,
        "-u",
        "train_goal_dino.py",
        "--target",
        "endpoint",
        "--context",
        "2",
        "--init",
        INIT,
        "--run-name",
        RUN,
        "--epochs",
        "12",
        "--hard-pairs-csv",
        HARD_CSV,
        "--hard-frame-boost",
        "5.0",
        "--hard-pairs-turn-only",
        "--turn-strict-weight",
        "5.0",
        "--hard-bearing-deg",
        "30",
        "--hard-weight",
        "2.5",
        "--turn-winding-deg",
        "45",
        "--turn-weight",
        "2.0",
        "--select-metric",
        "all",
    ]
    t0 = time.time()
    run(cmd)
    print("train min", (time.time() - t0) / 60.0, flush=True)
    rd = latest()
    if rd is None:
        raise SystemExit("missing run dir")
    open(os.path.join(OUT, "run_dir.txt"), "w", encoding="utf-8").write(rd + "\n")
    run([PY, "-u", "eval_waypoint_head.py", "--run-dir", rd, "--skip-tune"])
    run([PY, "-u", "eval_blend_ablation.py", "--run-dir", rd])
    write_compare(rd)
    if os.path.isfile(os.path.join(CWD, FALLBACK_JSON)):
        rule = json.load(open(os.path.join(CWD, FALLBACK_JSON), encoding="utf-8"))["cv_rule"]
        apply_reject(rd, rule)
    print("done", rd, flush=True)


if __name__ == "__main__":
    main()
