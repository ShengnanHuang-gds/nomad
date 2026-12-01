"""DINO last-2 FT with path ADE loss from pathact8. Freeze dir/kappa."""
import glob, os, subprocess, sys, time
import cv2  # noqa: F401

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
RUN = "nomad_dino_wp_ft_pathact8"
OUT = "logs/revalidation/dino_ft_pathact8"
REF = "frozen Linear vsGT=16.93 val far ADE 16.03; residual null; gate val far ADE <14"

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
        "--unfreeze-blocks", "2",
        "--epochs", "6",
        "--warmup-epochs", "1",
        "--batch-size", "16",
        "--max-batches", "2500",
        "--val-max", "1024",
        "--path-steps", "8",
        "--path-lambda", "1.0",
        "--path-smooth-lambda", "0.1",
        "--freeze-dir",
        "--head-lr", "3e-4",
        "--dino-lr", "1e-5",
        "--select-metric", "path",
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
    print("compare vs", REF, flush=True)
    print("done", rd, flush=True)

if __name__ == "__main__":
    main()
