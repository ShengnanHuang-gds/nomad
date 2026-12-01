"""Run cross-dataset eval: kappa blend + E-dino pathact8 on recon/scand/seattle."""
import os
import subprocess
import sys

PY = sys.executable
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = "C:/Users/61078/Desktop/nomad/recon_gnm"
DATASETS = (
    ("recon", f"{DATA}/recon"),
    ("scand", f"{DATA}/scand"),
    ("seattle", f"{DATA}/seattle"),
)


def run(cmd, log_path):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    with open(log_path, "w", encoding="utf-8") as log:
        p = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        raise SystemExit(p.returncode)


def main():
    for name, folder in DATASETS:
        run(
            [PY, "-u", "eval_recon_e_dino.py", "--dataset-name", name, "--data-folder", folder, "--n-frames", "200"],
            f"logs/revalidation/{name}_e_dino_run.log",
        )
    print("\nAll cross-dataset E-dino runs done.", flush=True)


if __name__ == "__main__":
    main()
