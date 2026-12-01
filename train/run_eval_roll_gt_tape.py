"""GT-only: walk the recorded tape with pose-mode snap. No neural nets."""
import os
import subprocess
import sys
import cv2  # noqa: F401

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
OUT = "logs/revalidation/roll_to_goal_gt_tape"


def main():
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    cmd = [
        PY, "-u", "eval_roll_to_goal.py",
        "--dest-mode", "traj_end",
        "--max-ahead", "80",
        "--models", "none",
        "--exec-steps", "2",
        "--success-m", "0.5",
        "--batch-size", "32",
        "--budget-scale", "1.25",
        "--pose-mode", "snap",
        "--obs-mode", "time",
        "--yaw-mode", "nearest",
        "--no-resume",
        "--out", OUT,
    ]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


if __name__ == "__main__":
    main()
