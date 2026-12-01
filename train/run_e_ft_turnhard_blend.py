"""Fine-tune E-oracle on kappa-blend positions from frozen turnhard WP + goal heads.

Frozen: DINOv2, goal head, turnhard WP head, B distance, NoMaD vision encoder.
Trainable: E noise_pred_net only. Init from E-oracle.
"""
import glob
import os
import subprocess
import sys

PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
CWD = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join("logs", "revalidation", "e_ft_turnhard_blend")

DINO = "logs/nomad_d/nomad_dino_dir_e60_2026_10_13_19_29_06/dino_dir_best.pth"
WP = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
WP_RUN = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05"
RUN_NAME = "nomad_e_ft_oracle_turnhard_blend"


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


def latest_run():
    found = glob.glob(os.path.join(CWD, "logs", "nomad", RUN_NAME + "*"))
    # exact name first
    exact = os.path.join(CWD, "logs", "nomad", RUN_NAME)
    if os.path.isdir(exact):
        return exact
    return max(found, key=os.path.getmtime) if found else None


def main():
    os.makedirs(OUT, exist_ok=True)
    run(
        [
            PY,
            "-u",
            "train_e_dino.py",
            "--config",
            "config/nomad_e_dino_mu.yaml",
            "--init-from",
            "e_oracle",
            "--goal-pos-mode",
            "blend",
            "--dino-head",
            DINO,
            "--wp-head",
            WP,
            "--epochs",
            "10",
            "--lr",
            "3e-5",
            "--warmup-epochs",
            "1",
            "--run-name",
            RUN_NAME,
            "--num-workers",
            "0",
        ]
    )
    rd = latest_run()
    if rd is None:
        raise SystemExit("missing run dir")
    with open(os.path.join(OUT, "run_dir.txt"), "w", encoding="utf-8") as f:
        f.write(rd + "\n")
    # Eval last few emas; primary report ema_9 / ema_latest
    for ckpt in ("ema_latest.pth", "ema_9.pth", "ema_4.pth"):
        path = os.path.join(rd, ckpt)
        if not os.path.isfile(path):
            continue
        run(
            [
                PY,
                "-u",
                "eval_e_dino.py",
                "--run-dir",
                rd,
                "--checkpoint",
                ckpt,
                "--config-e-dino",
                "config/nomad_e_dino_mu.yaml",
                "--goal-pos-mode",
                "blend",
                "--dino-head",
                DINO,
                "--wp-head",
                WP,
                "--wp-run-dir",
                WP_RUN,
            ]
        )
    print("done", rd, flush=True)


if __name__ == "__main__":
    main()
