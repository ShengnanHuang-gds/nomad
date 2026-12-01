"""Locked probe: GT-sign on pred heading, and B last heading, into pathact8 E."""
import os, subprocess, sys
import cv2  # noqa: F401

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
DINO = "logs/nomad_d/nomad_dino_dir_e60_2026_10_13_19_29_06/dino_dir_best.pth"
WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
RD = "logs/nomad/nomad_e_ft_pathact8"

def main():
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    cmd = [
        PY, "-u", "eval_e_dino.py",
        "--run-dir", RD,
        "--checkpoint", "ema_latest.pth",
        "--config-e-dino", "config/nomad_e_dino_path.yaml",
        "--goal-pos-mode", "blend_path",
        "--path-source", "wp_poly",
        "--path-units", "dataset",
        "--path-gate", "none",
        "--probe-sign-bhead",
        "--dino-head", DINO,
        "--wp-head", WP,
        "--wp-run-dir", os.path.dirname(WP),
    ]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=CWD, check=True, env=env)
    print("done", os.path.join(RD, "eval_ema_latest_signb"), flush=True)

if __name__ == "__main__":
    main()
