#!/usr/bin/env python3
"""Outer loop: (optional) sim rollouts -> task weights -> weighted NoMaD BC.

Step 1 — WSL with Gazebo running, for each train topomap collect episode JSON.
Step 2 — collect_task_metrics.py -> rollout_task_weights.json
Step 3 — train_gazebo_task.py (this script runs step 3 only by default).
"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TRAIN = os.path.join(ROOT, "visualnav-transformer", "train")
GAZEBO = os.path.join(ROOT, "gazebo_sim")


def main():
    py = sys.executable
    env = dict(os.environ)
    dp = os.path.join(ROOT, "visualnav-transformer", "diffusion_policy")
    env["PYTHONPATH"] = dp + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    weights = os.path.join(GAZEBO, "rollout_task_weights.json")
    if not os.path.isfile(weights):
        print(
            "MISSING", weights, "\n"
            "Run Gazebo episodes first, then:\n"
            "  python gazebo_sim/collect_task_metrics.py --episode-dir gazebo_sim/episodes\n"
            "Training will proceed with uniform weight=1.0 until weights exist."
        )

    subprocess.check_call(
        [py, "-u", "train_gazebo_task.py", "-c", "config/nomad_gazebo_task.yaml"],
        cwd=TRAIN,
        env=env,
    )


if __name__ == "__main__":
    main()