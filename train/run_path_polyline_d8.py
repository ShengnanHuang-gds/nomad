"""8-step (x,y) polyline WP; deploy only normalize(p8). Continue from turnhard."""
import glob, os, subprocess, sys, time
import cv2  # noqa: F401
import csv

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
RUN = "nomad_dino_wp_ctx2_pathpoly8"
OUT = "logs/revalidation/pathpoly_d8"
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


def ablation_rows(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["condition"] in ("kappa blend", "waypoint head", "goal head (direct)") and r[
                "frames"
            ] in ("all", "turn 0.30m/45deg", "B masked spread"):
                out[(r["frames"], r["condition"])] = float(r["use_cm"])
    return out


def write_compare(rd):
    th = ablation_rows(os.path.join(CWD, TURNHARD_CSV))
    nw = ablation_rows(os.path.join(rd, "eval_blend_ablation", "ablation.csv"))
    lines = [
        "=== Path polyline 8, deploy d8 vs turnhard ===",
        f"run: {rd}",
        "train: 8-step (x,y) + last-point dir | infer: normalize(p8) + vm kappa",
        "",
        "| set | cond | turnhard | pathpoly |",
        "|-----|------|----------|----------|",
    ]
    for frames in ("all", "turn 0.30m/45deg", "B masked spread"):
        for cond in ("kappa blend", "waypoint head", "goal head (direct)"):
            a, b = th.get((frames, cond)), nw.get((frames, cond))
            if a is None or b is None:
                continue
            lines.append(f"| {frames} | {cond} | {a:+.2f} | **{b:+.2f}** |")
    text = "\n".join(lines) + "\n"
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    open(os.path.join(CWD, OUT, "summary.md"), "w", encoding="utf-8").write(text)
    print(text, flush=True)


def main():
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    cmd = [
        PY, "-u", "train_goal_dino.py",
        "--target", "endpoint",
        "--context", "2",
        "--init", INIT,
        "--run-name", RUN,
        "--epochs", "12",
        "--select-metric", "all",
        "--path-steps", "8",
        "--path-lambda", "1.0",
        "--path-dir-lambda", "1.0",
        "--turn-strict-weight", "3.0",
        "--hard-bearing-deg", "30",
        "--hard-weight", "2.5",
        "--turn-winding-deg", "45",
        "--turn-weight", "2.0",
        "--curvature-tiers", "1,1.5,3",
    ]
    t0 = time.time()
    run(cmd)
    print("train min", (time.time() - t0) / 60.0, flush=True)
    rd = latest()
    if rd is None:
        raise SystemExit("missing run dir")
    open(os.path.join(CWD, OUT, "run_dir.txt"), "w", encoding="utf-8").write(rd + "\n")
    run([PY, "-u", "eval_waypoint_head.py", "--run-dir", rd, "--skip-tune"])
    run([PY, "-u", "eval_blend_ablation.py", "--run-dir", rd])
    write_compare(rd)
    print("done", rd, flush=True)


if __name__ == "__main__":
    main()
