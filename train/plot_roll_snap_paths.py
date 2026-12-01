"""Plot start/goal/final poses on the recorded tape after a snap roll."""
import os
import sys
import cv2  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from eval_by_distance import load_config, load_paired_frames
from eval_goal_head import make_split_dataset
from vint_train.data.data_utils import get_data_path

CWD = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(CWD, "logs/revalidation/roll_to_goal_fullpath_snap")
CFG = os.path.join(CWD, "config/nomad_b40.yaml")
PAIRED = os.path.join(CWD, "logs/revalidation")  # placeholder, overwritten


def dest_items(dataset, moments, max_ahead=80):
    seen = set()
    items = []
    for name, t, _goals in moments:
        key = (name, t)
        if key in seen:
            continue
        seen.add(key)
        npos = len(dataset._get_trajectory(name)["position"])
        dest = npos - 1
        while dest > int(t) and not os.path.isfile(get_data_path(dataset.data_folder, name, dest)):
            dest -= 1
        if max_ahead > 0:
            dest = min(dest, int(t) + int(max_ahead))
        if dest - int(t) < 8:
            continue
        items.append((name, int(t), int(dest)))
    return items


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    ckpt_path = os.path.join(out, "roll_ckpt.npz")
    per_path = os.path.join(out, "per_episode.npz")
    if not os.path.isfile(ckpt_path):
        raise SystemExit("missing " + ckpt_path)
    ck = np.load(ckpt_path, allow_pickle=False)
    models = [x.decode() if isinstance(x, bytes) else str(x) for x in ck["names"].tolist()]
    n = int(ck["n"])

    from eval_frame_sets import PAIRED_FRAMES
    config = load_config(CFG)
    dataset = make_split_dataset(config, "test")
    moments = load_paired_frames(PAIRED_FRAMES)
    items = dest_items(dataset, moments, 80)[:n]

    remain = {}
    succ = {}
    if os.path.isfile(per_path):
        per = np.load(per_path)
        for m in models + ["GT-exec"]:
            if f"remain_{m}" in per.files:
                remain[m] = per[f"remain_{m}"]
                succ[m] = per[f"succ_{m}"].astype(bool)
    if not remain:
        gx, gy = ck["gx"], ck["gy"]
        for m in models:
            remain[m] = np.hypot(ck[f"wx_{m}"] - gx, ck[f"wy_{m}"] - gy)
            succ[m] = remain[m] < 0.5
        remain["GT-exec"] = np.hypot(ck["gt_wx"] - gx, ck["gt_wy"] - gy)
        succ["GT-exec"] = remain["GT-exec"] < 0.5

    colors = {"B": "#1f77b4", "E-far": "#d62728", "E-path": "#2ca02c", "GT-exec": "#111111"}
    fig_dir = os.path.join(out, "traj_plots")
    os.makedirs(fig_dir, exist_ok=True)

    # pick 12: 4 B-success, 4 B-fail far, 4 mid
    b = remain.get("B", remain[models[0]])
    order = np.argsort(b)
    picks = []
    for arr in (order[:4], order[len(order)//2-2:len(order)//2+2], order[-4:]):
        for i in arr:
            if int(i) not in picks:
                picks.append(int(i))
    picks = picks[:12]

    fig, axes = plt.subplots(3, 4, figsize=(16, 11))
    axes = axes.ravel()
    for ax, i in zip(axes, picks):
        traj_name, t0, g = items[i]
        tr = dataset._get_trajectory(traj_name)
        pos = np.asarray(tr["position"], np.float64).reshape(-1, 2)[:, :2]
        lo = max(0, t0 - 5)
        hi = min(len(pos), g + 5)
        ax.plot(pos[lo:hi, 0], pos[lo:hi, 1], color="#bbbbbb", lw=2, zorder=1)
        ax.plot(pos[t0:g+1, 0], pos[t0:g+1, 1], color="#888888", lw=2.5, zorder=2, label="tape")
        ax.scatter(pos[t0, 0], pos[t0, 1], c="#ffffff", edgecolors="#333333", s=40, zorder=5, label="start")
        ax.scatter(ck["gx"][i], ck["gy"][i], c="gold", edgecolors="#333333", s=70, marker="*", zorder=6, label="goal")
        for m in models:
            ax.scatter(ck[f"wx_{m}"][i], ck[f"wy_{m}"][i], c=colors[m], s=36, zorder=7, label=m)
        ax.scatter(ck["gt_wx"][i], ck["gt_wy"][i], c=colors["GT-exec"], s=28, marker="x", zorder=8, label="GT")
        ax.set_aspect("equal", adjustable="datalim")
        ax.set_xticks([]); ax.set_yticks([])
        tag = "ok" if succ.get("B", np.zeros(n, bool))[i] else "miss"
        ax.set_title(f"#{i} {traj_name}\\nt0={t0} g={g} B {remain['B'][i]:.2f}m {tag}", fontsize=8)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=6, fontsize=9, frameon=False)
    fig.suptitle("Snap roll: recorded tape (gray), start, goal, final pose", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    grid = os.path.join(fig_dir, "grid12.png")
    fig.savefig(grid, dpi=140)
    plt.close(fig)
    print("saved", grid)

    # one overview: remaining vs init
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    init = ck["init"]
    for m in models + ["GT-exec"]:
        ax.scatter(init, remain[m], s=8, alpha=0.35, c=colors[m], label=m)
    ax.plot([0, init.max()], [0, init.max()], color="#aaaaaa", lw=1)
    ax.set_xlabel("start to goal (m)")
    ax.set_ylabel("final distance (m)")
    ax.set_title("Final remain vs start distance")
    ax.legend(frameon=False)
    ax.set_aspect("equal", adjustable="box")
    scat = os.path.join(fig_dir, "remain_vs_init.png")
    fig.tight_layout()
    fig.savefig(scat, dpi=140)
    plt.close(fig)
    print("saved", scat)

if __name__ == "__main__":
    main()
