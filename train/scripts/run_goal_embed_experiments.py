"""Roll-to-goal: fixed far embedding vs next subgoal."""
from __future__ import annotations
import argparse
import os
import subprocess
import sys
import csv

CWD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(os.path.dirname(CWD), "diffusion_policy")
PY = sys.executable

EXPERIMENTS = [
    ("roll_embed_far", ["E-path"], ["--goal-frame", "fixed", "--dino-goal-frame", "fixed", "--vit-goal", "masked"]),
    ("roll_far_visible", ["E-path"], ["--goal-frame", "fixed", "--dino-goal-frame", "fixed", "--vit-goal", "visible"]),
    ("roll_next_subgoal", ["E-path"], ["--goal-frame", "next", "--dino-goal-frame", "next", "--vit-goal", "visible", "--goal-next-steps", "8"]),
    ("roll_next_img_far_embed", ["E-path"], ["--goal-frame", "next", "--dino-goal-frame", "fixed", "--vit-goal", "visible", "--goal-next-steps", "8"]),
    ("roll_b_far", ["B"], ["--goal-frame", "fixed"]),
    ("roll_b_next", ["B"], ["--goal-frame", "next", "--goal-next-steps", "8"]),
]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=0)
    p.add_argument("--goal-group", default="20-40")
    p.add_argument("--out-root", default="logs/revalidation/goal_embed_experiments")
    p.add_argument("--skip-existing", action="store_true")
    args = p.parse_args()
    env = os.environ.copy()
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = ROOT if not prev else ROOT + os.pathsep + prev
    os.makedirs(os.path.join(CWD, args.out_root), exist_ok=True)
    summary_lines = ["Goal embedding vs next-subgoal rollout", ""]
    for name, models, extra in EXPERIMENTS:
        out = os.path.join(args.out_root, name)
        done = os.path.join(CWD, out, "summary.csv")
        if args.skip_existing and os.path.isfile(done):
            print("skip", name, flush=True)
            continue
        cmd = [PY, "-u", "eval_roll_to_goal.py", "--goal-group", args.goal_group,
               "--models", ",".join(models), "--exec-steps", "2", "--success-m", "0.5",
               "--num-samples", "4", "--batch-size", "8", "--out", out] + extra
        if args.n > 0:
            cmd.extend(["--n", str(args.n)])
        print("+", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=CWD, check=True, env=env)
    for name, models, _ in EXPERIMENTS:
        csv_path = os.path.join(CWD, args.out_root, name, "summary.csv")
        if not os.path.isfile(csv_path):
            continue
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("frames") == "all" and row.get("model") in ("E-path", "B"):
                    summary_lines.append(
                        f"{name:28} {row['model']:6} n={row['n']:>4}  "
                        f"succ@0.5={100*float(row['succ_0_5']):5.1f}%  med={float(row['med_remain_m']):.2f}m"
                    )
                    break
    summary_path = os.path.join(CWD, args.out_root, "comparison_summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("\n".join(summary_lines) + "\n")
    print("\n".join(summary_lines), flush=True)

if __name__ == "__main__":
    main()
