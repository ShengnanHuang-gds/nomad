"""Locked receding rollout on near goals, B + GT-exec."""
import os
import subprocess
import sys

import cv2  # noqa: F401

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))


def main():
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    jobs = [
        ("4-8", "logs/revalidation/roll_to_goal_near48"),
        ("9-19", "logs/revalidation/roll_to_goal_near919"),
    ]
    for group, out in jobs:
        os.makedirs(os.path.join(CWD, out), exist_ok=True)
        cmd = [
            PY, "-u", "eval_roll_to_goal.py",
            "--goal-group", group,
            "--models", "B",
            "--exec-steps", "2",
            "--success-m", "0.5",
            "--num-samples", "4",
            "--batch-size", "8",
            "--out", out,
        ]
        print("+", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=CWD, check=True, env=env)
    print("near roll done", flush=True)


if __name__ == "__main__":
    main()
