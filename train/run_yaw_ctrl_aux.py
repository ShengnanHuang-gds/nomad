"""Continue-train control vs yaw-aux only, from the same turnhard checkpoint.

Control keeps training with no yaw loss.
A adds the per-step yaw loss and sets the integrated-direction loss to 0.
Both use 12 epochs and --select-metric all (overall val median, one goal per current frame).

dino_dir_best.pth is the best original direction head.
dino_dir_best_yawint.pth is the best integrated direction (A only).

This script does not run the downstream blend. Direction numbers come from train_log.csv.
A later rollout must pass an explicit --wp-dir-mode and its own --eval-subdir.
"""
import csv
import glob
import os
import subprocess
import sys

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
OUT = os.path.join("logs", "revalidation", "yaw_ctrl_aux")
EPOCHS = "12"

# Oracle on the same val-trajectory filter, equal-step GT yaw (degrees).
ORACLE = {
    "n": 11519,
    "all_median": 2.58,
    "all_p90": 8.02,
    "turn90_median": 7.40,
    "turn90_p90": 19.48,
    "turn90_n": 2313,
}

COMMON = [
    "--target", "endpoint",
    "--context", "2",
    "--init", INIT,
    "--epochs", EPOCHS,
    "--select-metric", "all",
    "--turn-strict-weight", "3.0",
    "--hard-bearing-deg", "30",
    "--hard-weight", "2.5",
    "--turn-winding-deg", "45",
    "--turn-weight", "2.0",
]

RUNS = [
    ("ctrl", "nomad_dino_wp_ctx2_turnhard_cont12", []),
    (
        "A",
        "nomad_dino_wp_ctx2_yawaux_only12",
        ["--yaw-aux-steps", "8", "--yaw-aux-lambda", "0.3", "--yaw-integrate-lambda", "0"],
    ),
]


def latest(prefix):
    found = glob.glob(os.path.join(CWD, "logs", "nomad_d", prefix + "_*"))
    return max(found, key=os.path.getmtime) if found else None


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


def _best_row(path, flag):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    chosen = [r for r in rows if r.get(flag) == "True"]
    return rows, (chosen[-1] if chosen else None)


def _f(row, key):
    if row is None or key not in row or row[key] == "":
        return None
    return float(row[key])


def write_summary(dirs):
    os.makedirs(OUT, exist_ok=True)
    lines = [
        "Continue-train control vs yaw-aux only.",
        f"init: {INIT}",
        "epochs: 12 | select: overall val median of that direction | turn: path winding >= 90 deg",
        "A: yaw_aux_lambda=0.3, yaw_integrate_lambda=0. Control: no yaw head.",
        "Val is one fixed goal per current frame (seed 1234), endpoint >= 0.3 m, horizon 8.",
        "Oracle below is GT yaw + equal steps on every such val frame, with no goal image.",
        (
            f"oracle n={ORACLE['n']} all med {ORACLE['all_median']:.2f} p90 {ORACLE['all_p90']:.2f} | "
            f"turn90 n={ORACLE['turn90_n']} med {ORACLE['turn90_median']:.2f} p90 {ORACLE['turn90_p90']:.2f}"
        ),
        "",
    ]
    for tag, rd in dirs.items():
        log = os.path.join(rd, "train_log.csv")
        rows, vm = _best_row(log, "best")
        _, yi = _best_row(log, "best_yawint")
        n = _f(rows[-1], "val_samples") if rows else None
        lines.append(f"=== {tag} {rd} ===")
        lines.append(f"val frames {n}")
        if vm:
            lines.append(
                f"best VM epoch {vm['epoch']}  all { _f(vm, 'val_median_deg'):.2f}  "
                f"p90 {_f(vm, 'val_p90_deg'):.2f}  far {_f(vm, 'val_far_median_deg'):.2f}  "
                f"turn90 {_f(vm, 'val_turn90_median_deg'):.2f} / {_f(vm, 'val_turn90_p90_deg'):.2f}  "
                f"n_turn {_f(vm, 'val_turn90_n')}"
            )
            if _f(vm, "val_yawint_median_deg") is not None:
                lines.append(
                    f"  same epoch integrated  all {_f(vm, 'val_yawint_median_deg'):.2f}  "
                    f"turn90 {_f(vm, 'val_yawint_turn90_median_deg'):.2f} / {_f(vm, 'val_yawint_turn90_p90_deg'):.2f}  "
                    f"yaw mae {_f(vm, 'val_yaw_step_mae_median_deg'):.2f}"
                )
        if yi:
            lines.append(
                f"best integrated epoch {yi['epoch']}  all {_f(yi, 'val_yawint_median_deg'):.2f}  "
                f"turn90 {_f(yi, 'val_yawint_turn90_median_deg'):.2f} / {_f(yi, 'val_yawint_turn90_p90_deg'):.2f}  "
                f"yaw mae {_f(yi, 'val_yaw_step_mae_median_deg'):.2f}  "
                f"VM all {_f(yi, 'val_median_deg'):.2f}"
            )
        lines.append("")
    lines.append("Later rollout, explicit mode and separate cache dir:")
    lines.append("  eval_waypoint_head.py --wp-dir-mode vm --eval-subdir eval_waypoint_vm --checkpoint dino_dir_best.pth")
    lines.append(
        "  eval_waypoint_head.py --wp-dir-mode yaw_integrated --eval-subdir eval_waypoint_yawint "
        "--checkpoint dino_dir_best_yawint.pth"
    )
    text = "\n".join(lines) + "\n"
    path = os.path.join(OUT, "summary.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(text, flush=True)


def main():
    if not os.path.isfile(os.path.join(CWD, INIT)):
        raise SystemExit(f"missing init {INIT}")
    os.makedirs(OUT, exist_ok=True)
    dirs = {}
    for tag, name, extra in RUNS:
        run([PY, "-u", "train_goal_dino.py", "--run-name", name] + COMMON + extra)
        rd = latest(name)
        if rd is None:
            raise SystemExit(f"no run dir for {name}")
        dirs[tag] = rd
        with open(os.path.join(OUT, "run_dirs.txt"), "a", encoding="utf-8") as f:
            f.write(f"{tag}\t{rd}\n")
    write_summary(dirs)


if __name__ == "__main__":
    main()
