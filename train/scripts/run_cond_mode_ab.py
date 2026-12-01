"""A/B rollout: final G relative pos (E-oracle) vs next subgoal in ViNT (B).

Run from train/:
    python scripts/run_cond_mode_ab.py --n 80
"""
from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPERIMENTS = (
    (
        "roll_final_rel",
        ["--cond-mode", "final_rel", "--models", "E-oracle"],
    ),
    (
        "roll_next_goal_ctx",
        ["--cond-mode", "next_goal_context", "--models", "B"],
    ),
)


def main() -> None:
    p = argparse.ArgumentParser(description="Final-G relative pos vs next-goal context rollout")
    p.add_argument("--n", type=int, default=80, help="0 = all Locked in goal-group")
    p.add_argument("--goal-group", default="20-40")
    p.add_argument("--out-root", default="logs/revalidation/cond_mode_ab")
    p.add_argument("--skip-existing", action="store_true")
    p.add_argument("--exec-steps", type=int, default=2)
    p.add_argument("--success-m", type=float, default=0.5)
    p.add_argument("--num-samples", type=int, default=4)
    p.add_argument("--batch-size", type=int, default=8)
    args = p.parse_args()

    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.join(os.path.dirname(ROOT), "diffusion_policy")

    summary_lines = ["Final G relative pos (E-oracle) vs next subgoal context (B)", ""]

    for name, extra in EXPERIMENTS:
        out = os.path.join(args.out_root, name)
        summary_csv = os.path.join(out, "summary.csv")
        if args.skip_existing and os.path.isfile(summary_csv):
            print("skip", name, flush=True)
        else:
            cmd = [
                sys.executable,
                "-u",
                "eval_roll_to_goal.py",
                "--goal-group",
                args.goal_group,
                "--exec-steps",
                str(args.exec_steps),
                "--success-m",
                str(args.success_m),
                "--num-samples",
                str(args.num_samples),
                "--batch-size",
                str(args.batch_size),
                "--out",
                out,
                "--no-resume",
            ] + extra
            if args.n > 0:
                cmd.extend(["--n", str(args.n)])
            print("+", " ".join(cmd), flush=True)
            subprocess.run(cmd, cwd=ROOT, env=env, check=True)

        with open(summary_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        model_row = next(
            (r for r in rows if r.get("frames") == "all" and r.get("model") not in ("GT-exec",)),
            None,
        )
        if model_row is None:
            model_row = rows[0] if rows else {}
        succ = float(model_row.get("succ_0_5", 0) or 0)
        med = float(model_row.get("med_remain_m", 0) or 0)
        summary_lines.append(f"{name:22s}  succ@0.5={100 * succ:5.1f}%  med={med:.2f}m")

    os.makedirs(args.out_root, exist_ok=True)
    comp = os.path.join(args.out_root, "comparison_summary.txt")
    text = "\n".join(summary_lines) + "\n"
    with open(comp, "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text, flush=True)
    print("Wrote", comp, flush=True)


if __name__ == "__main__":
    main()
