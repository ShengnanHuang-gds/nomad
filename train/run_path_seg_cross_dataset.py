"""Cross-dataset zero-shot: pathact8 E-dino with baseline / A / B WP heads."""
import csv
import json
import os
import subprocess
import sys

PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe" if os.path.isfile(
    r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
) else sys.executable
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = "C:/Users/61078/Desktop/nomad/recon_gnm"
OUT_ROOT = os.path.join(ROOT, "logs/revalidation/path_seg_cross")
BASE_WP = os.path.join(ROOT, "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth")
AB = os.path.join(ROOT, "logs/revalidation/path_seg_displacement_ab")

DATASETS = (("recon", f"{DATA}/recon"), ("scand", f"{DATA}/scand"), ("seattle", f"{DATA}/seattle"))
HEADS = (
    ("baseline", BASE_WP),
    ("A_control", open(os.path.join(AB, "A_control_run_dir.txt"), encoding="utf-8").read().strip() + "/dino_dir_best.pth"),
    ("B_seg025", open(os.path.join(AB, "B_seg025_run_dir.txt"), encoding="utf-8").read().strip() + "/dino_dir_best.pth"),
)


def env():
    e = os.environ.copy()
    dp = os.path.join(os.path.dirname(ROOT), "diffusion_policy")
    prev = e.get("PYTHONPATH", "")
    e["PYTHONPATH"] = dp if not prev else dp + os.pathsep + prev
    return e


def run_eval(ds_name, data_folder, head_tag, wp_head):
    out = os.path.join(OUT_ROOT, f"{ds_name}_{head_tag}")
    os.makedirs(out, exist_ok=True)
    cmd = [
        PY,
        "-u",
        "eval_recon_e_dino.py",
        "--dataset-name",
        ds_name,
        "--data-folder",
        data_folder,
        "--wp-head",
        wp_head,
        "--out-dir",
        out,
        "--n-frames",
        "200",
        "--seed",
        "0",
    ]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True, env=env())
    return out


def read_e_dino(out_dir):
    path = os.path.join(out_dir, "paired_far.csv")
    for row in csv.DictReader(open(path, encoding="utf-8")):
        if row.get("model") == "E-dino":
            return {
                "ade_cm": float(row["ade_m"]) * 100.0,
                "use_cm": float(row["ade_use_m"]) * 100.0,
                "n": int(row.get("n", 0) or 0),
            }
    return None


def main():
    os.makedirs(OUT_ROOT, exist_ok=True)
    results = []
    for ds_name, folder in DATASETS:
        for head_tag, wp in HEADS:
            out = run_eval(ds_name, folder, head_tag, wp)
            m = read_e_dino(out)
            results.append({"dataset": ds_name, "wp": head_tag, "out_dir": out, **(m or {})})
    summary_path = os.path.join(OUT_ROOT, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    lines = ["Cross-dataset E-dino (pathact8 E, far 20-40, n<=200, seed 0)", ""]
    lines.append(f"{'dataset':<8} {'wp':<12} {'ADE cm':>8} {'use cm':>8}")
    for r in results:
        lines.append(
            f"{r['dataset']:<8} {r['wp']:<12} {r.get('ade_cm', float('nan')):8.2f} {r.get('use_cm', float('nan')):8.2f}"
        )
    txt = os.path.join(OUT_ROOT, "summary.txt")
    open(txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    print("wrote", summary_path, flush=True)


if __name__ == "__main__":
    main()
