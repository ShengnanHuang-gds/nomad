import os
import subprocess
import sys
import cv2  # noqa: F401

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
OUT = "logs/revalidation/roll_to_goal_fullpath"
DINO = "logs/nomad_d/nomad_dino_dir_e60_2026_10_13_19_29_06/dino_dir_best.pth"
WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
RUN = "logs/nomad/nomad_e_ft_pathact8"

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
        "--models", "B,E-far,E-path",
        "--dino-head", DINO,
        "--wp-head", WP,
        "--run-dir", RUN,
        "--checkpoint", "ema_latest.pth",
        "--config-e-dino", "config/nomad_e_dino_path.yaml",
        "--exec-steps", "2",
        "--success-m", "0.5",
        "--num-samples", "4",
        "--batch-size", "8",
        "--budget-scale", "1.25",
        "--obs-mode", "time",
        "--yaw-mode", "integrate",
        "--success-any",
        "--out", OUT,
    ]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=CWD, check=True, env=env)

if __name__ == "__main__":
    main()
