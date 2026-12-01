"""Locked eval for continue-train vs yaw-aux, both with --wp-dir-mode vm."""
import csv
import os
import subprocess
import sys

PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
CWD = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join("logs", "revalidation", "yaw_ctrl_aux")

CTRL = "logs/nomad_d/nomad_dino_wp_ctx2_turnhard_cont12_2026_10_27_19_01_07"
AUX = "logs/nomad_d/nomad_dino_wp_ctx2_yawaux_only12_2026_10_27_19_34_49"
TURNHARD = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05"

RUNS = [
    ("ctrl", CTRL),
    ("A_yawaux", AUX),
]


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


def _read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _locked_rows(run_dir, subdir="eval_waypoint_vm"):
    rows = _read_csv(os.path.join(run_dir, subdir, "waypoint_eval.csv"))
    return [r for r in rows if r.get("set") == "locked"]


def _use(rows, frames, condition):
    for r in rows:
        if r.get("frames") == frames and r.get("condition") == condition:
            return float(r["use_cm"]), r.get("lo"), r.get("hi")
    return None, None, None


def write_summary():
    os.makedirs(OUT, exist_ok=True)
    lines = [
        "Clean locked eval: continue-train vs yaw-aux only.",
        "Both use --wp-dir-mode vm and dino_dir_best.pth (original direction head).",
        "yaw_integrate_lambda=0 for A; ctrl has no yaw head.",
        "Reference turnhard (different ckpt, prior protocol): kappa blend ~+2.93 / turn ~+3.91.",
        "",
    ]
    for tag, rd in RUNS + [("turnhard_ref", TURNHARD)]:
        sub = "eval_waypoint_vm" if tag != "turnhard_ref" else "eval_waypoint"
        rows = _locked_rows(rd, sub) if tag != "turnhard_ref" else _read_csv(
            os.path.join(rd, "eval_waypoint", "waypoint_eval.csv")
        )
        if tag == "turnhard_ref":
            rows = [r for r in rows if r.get("set") == "locked"]
        lines.append(f"=== {tag} {rd} ===")
        if not rows:
            lines.append("  (no locked csv yet)")
            lines.append("")
            continue
        for frames in ("all", "turn 0.30m/45deg"):
            for cond in ("kappa blend", "waypoint head", "goal head (direct)"):
                u, lo, hi = _use(rows, frames, cond)
                if u is None:
                    continue
                if lo not in (None, "") and hi not in (None, ""):
                    lines.append(
                        f"  [{frames}] {cond:22s} {u:+.2f} [{float(lo):+.2f}, {float(hi):+.2f}] cm"
                    )
                else:
                    lines.append(f"  [{frames}] {cond:22s} {u:+.2f} cm")
        lines.append("")
    path = os.path.join(OUT, "locked_summary.txt")
    text = "\n".join(lines) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(text, flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for tag, rd in RUNS:
        if not os.path.isfile(os.path.join(CWD, rd, "dino_dir_best.pth")):
            raise SystemExit(f"missing best in {rd}")
        run(
            [
                PY,
                "-u",
                "eval_waypoint_head.py",
                "--run-dir",
                rd,
                "--checkpoint",
                "dino_dir_best.pth",
                "--wp-dir-mode",
                "vm",
                "--eval-subdir",
                "eval_waypoint_vm",
                "--skip-tune",
            ]
        )
        run(
            [
                PY,
                "-u",
                "eval_blend_ablation.py",
                "--run-dir",
                rd,
                "--checkpoint",
                "dino_dir_best.pth",
                "--wp-dir-mode",
                "vm",
                "--waypoint-npz",
                os.path.join(rd, "eval_waypoint_vm", "locked_per_frame.npz"),
                "--out-subdir",
                "eval_blend_ablation_vm",
            ]
        )
        with open(os.path.join(OUT, "locked_run_dirs.txt"), "a", encoding="utf-8") as f:
            f.write(f"{tag}\t{rd}\teval_waypoint_vm\n")
    write_summary()


if __name__ == "__main__":
    main()
