"""DINO FT last-4 blocks from last-2 FT; Locked eval vs turnhard."""
import glob, os, subprocess, sys, time, csv
import cv2  # noqa: F401

_NOMAD_PY = r"C:\\Users\\61078\\anaconda3\\envs\\nomad_train\\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_ft_last2_2026_11_01_13_03_10/dino_dir_best.pth"
RUN = "nomad_dino_wp_ft_last4"
OUT = "logs/revalidation/dino_ft_last4"
TURNHARD_CSV = (
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation.csv"
)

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

def main():
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    cmd = [
        PY, "-u", "train_goal_dino_ft.py",
        "--init", INIT,
        "--context", "2",
        "--unfreeze-blocks", "4",
        "--epochs", "8",
        "--warmup-epochs", "1",
        "--batch-size", "16",
        "--max-batches", "4000",
        "--val-max", "1024",
        "--select-metric", "all",
        "--run-name", RUN,
        "--hard-bearing-deg", "30",
        "--hard-weight", "2.5",
        "--turn-winding-deg", "45",
        "--turn-weight", "2.0",
        "--turn-strict-weight", "3.0",
        "--curvature-tiers", "1,1.5,3",
    ]
    t0 = time.time()
    run(cmd)
    print("train min", (time.time() - t0) / 60.0, flush=True)
    rd = latest()
    if rd is None:
        raise SystemExit("missing run dir")
    open(os.path.join(CWD, OUT, "run_dir.txt"), "w", encoding="utf-8").write(rd + "\n")
    # reuse eval from last2 launcher
    from run_dino_ft_last2 import eval_locked, write_compare, ablation_rows
    # write_compare hardcodes OUT path of last2 — call eval then local summary
    rows_new = eval_locked(rd)
    th = ablation_rows(os.path.join(CWD, TURNHARD_CSV))
    lines = [
        "=== DINO FT last-4 vs turnhard ===",
        f"run: {rd}",
        "train: continue last-2 FT, unfreeze last 4 blocks | infer live FT DINO",
        "",
        "| set | cond | turnhard | dino_ft4 |",
        "|-----|------|----------|----------|",
    ]
    for frames in ("all", "turn 0.30m/45deg", "B masked spread"):
        for cond in ("kappa blend", "waypoint head", "goal head (direct)"):
            a, b = th.get((frames, cond)), rows_new.get((frames, cond))
            if a is None or b is None:
                continue
            lines.append(f"| {frames} | {cond} | {a:+.2f} | **{b:+.2f}** |")
    text = "\n".join(lines) + "\n"
    open(os.path.join(CWD, OUT, "summary.md"), "w", encoding="utf-8").write(text)
    print(text, flush=True)
    print("done", rd, flush=True)

if __name__ == "__main__":
    main()
