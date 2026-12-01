"""Fine-tune DINO last-2 blocks + WP head; Locked kappa-blend vs turnhard."""
import glob
import os
import subprocess
import sys
import time
import csv

import cv2  # noqa: F401
import numpy as np
import torch

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
RUN = "nomad_dino_wp_ft_last2"
OUT = "logs/revalidation/dino_ft_last2"
TURNHARD_CSV = (
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation.csv"
)


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run(cmd, cwd=CWD, check=True, env=env)


def latest():
    found = glob.glob(os.path.join(CWD, "logs", "nomad_d", RUN + "_*"))
    return max(found, key=os.path.getmtime) if found else None


def ablation_rows(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["condition"] in ("kappa blend", "waypoint head", "goal head (direct)") and r[
                "frames"
            ] in ("all", "turn 0.30m/45deg", "B masked spread"):
                out[(r["frames"], r["condition"])] = float(r["use_cm"])
    return out


def write_compare(rd, rows_new):
    th = ablation_rows(os.path.join(CWD, TURNHARD_CSV))
    lines = [
        "=== DINO FT last-2 + WP head vs turnhard ===",
        f"run: {rd}",
        "train: unfreeze last 2 ViT blocks + head | infer: live FT DINO tokens → WP; frozen goal head",
        "",
        "| set | cond | turnhard | dino_ft |",
        "|-----|------|----------|---------|",
    ]
    for frames in ("all", "turn 0.30m/45deg", "B masked spread"):
        for cond in ("kappa blend", "waypoint head", "goal head (direct)"):
            a, b = th.get((frames, cond)), rows_new.get((frames, cond))
            if a is None or b is None:
                continue
            lines.append(f"| {frames} | {cond} | {a:+.2f} | **{b:+.2f}** |")
    text = "\n".join(lines) + "\n"
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    open(os.path.join(CWD, OUT, "summary.md"), "w", encoding="utf-8").write(text)
    print(text, flush=True)


def eval_locked(rd):
    """Live-encode Locked far with FT DINO; reuse frozen goal predictions."""
    os.chdir(CWD)
    from eval_by_distance import load_config, load_paired_frames
    from eval_d_direct import E_CHECKPOINT, unit
    from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
    from eval_goal_head import make_split_dataset, meters_per_unit
    from eval_position_noise import boot_mean, load_model, subset_index
    from eval_testtime import DINO_TEST_PREDICTIONS, angle_err, rollout
    from eval_waypoint_head import blend, build_positions, endpoints
    from train_goal_dino_ft import DINO_POOL, DINO_SIZE, dino_tokens, load_dino, preprocess_image
    from vint_train.data.data_utils import get_data_path
    from vint_train.models.nomad.pair_token_head import PairTokenHead

    device = torch.device("cuda:0")
    ckpt = torch.load(os.path.join(rd, "dino_dir_best.pth"), map_location=device, weights_only=False)
    args = ckpt["args"]
    meta = ckpt["meta"]
    dino = load_dino(device, unfreeze_blocks=0)
    dino.load_state_dict(ckpt["dino"], strict=True)
    dino.eval()
    head = PairTokenHead(
        meta["dim"],
        meta["tokens"],
        args["width"],
        args["layers"],
        args["heads"],
        args["dropout"],
        args["context"],
    ).to(device)
    head.load_state_dict(ckpt["head"], strict=True)
    head.eval()

    config_b = load_config("config/nomad_b40.yaml")
    dataset = make_split_dataset(config_b, "test")
    meters = meters_per_unit(dataset)
    moments = load_paired_frames(PAIRED_FRAMES)
    sets, _l, _y = frame_sets(dataset, moments, meters, SPREAD_NPZ)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    data_folder = config_b["datasets"]["go_stanford"]["data_folder"]
    context = int(args["context"])

    def encode_items(items, batch_size=16):
        dirs, kappas = [], []
        with torch.no_grad():
            for start in range(0, len(items), batch_size):
                chunk = items[start : start + batch_size]
                curr_imgs, goal_imgs, ctx_imgs = [], [], []
                for traj, t, g in chunk:
                    curr_imgs.append(preprocess_image(get_data_path(data_folder, traj, t)))
                    goal_imgs.append(preprocess_image(get_data_path(data_folder, traj, g)))
                    if context > 0:
                        past = [
                            preprocess_image(get_data_path(data_folder, traj, t - j))
                            for j in range(1, context + 1)
                        ]
                        ctx_imgs.append(torch.stack(past, dim=0))
                curr = torch.stack(curr_imgs).to(device)
                goal = torch.stack(goal_imgs).to(device)
                ctx = torch.stack(ctx_imgs).to(device) if context > 0 else None
                parts = [curr, goal] + ([ctx[:, j] for j in range(context)] if ctx is not None else [])
                tok = dino_tokens(dino, torch.cat(parts, dim=0), DINO_POOL).float()
                chunks = tok.chunk(len(parts), dim=0)
                c_tok, g_tok = chunks[0], chunks[1]
                ctx_tok = torch.stack(list(chunks[2:]), dim=1) if context > 0 else None
                out = head(c_tok, g_tok, ctx_tok)
                dirs.append(out[0].cpu().numpy())
                kappas.append(out[1].cpu().numpy())
        return np.concatenate(dirs).astype(np.float32), np.concatenate(kappas).astype(np.float32)

    wp_dir, wp_kappa = encode_items(far)
    end = endpoints(dataset, far)

    pred = dict(np.load(DINO_TEST_PREDICTIONS))
    fm = pred["group"] == "20-40"
    order = np.argsort(pred["frame_index"][fm], kind="stable")
    take = lambda key: pred[key][fm][order]
    goal_dir = take("dino_dir").astype(np.float32)
    goal_kappa = take("dino_kappa").astype(np.float32)
    steps = (take("b_dist") / meters).astype(np.float32)
    goal = (take("target") / meters).astype(np.float32)

    print(
        f"[locked] wp vs endpoint {np.median(angle_err(wp_dir, end)):.1f} deg | "
        f"goal vs endpoint {np.median(angle_err(goal_dir, end)):.1f}",
        flush=True,
    )
    pos = build_positions(goal_dir, goal_kappa, wp_dir, wp_kappa, steps, end, goal)
    model_eo, sched_eo = load_model(load_config("config/nomad_e_oracle.yaml"), E_CHECKPOINT, device)
    am, ade = rollout(model_eo, sched_eo, dataset, far, pos, device, 8, 8, 3, "dino-ft locked")

    out_dir = os.path.join(rd, "eval_blend_ablation")
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    rows_new = {}
    rng = np.random.default_rng(0)
    for set_name in ("all", "turn 0.30m/45deg", "B masked spread"):
        idx = np.flatnonzero(sets[set_name])
        boot = subset_index(len(idx), 1000, rng)
        print(f"  [{set_name}] n={len(idx)}", flush=True)
        for name in ("goal head (direct)", "waypoint head", "kappa blend"):
            dlt = boot_mean(am[idx] - ade[name][idx], boot)
            use = 100 * dlt[0]
            print(f"    {name:22s} {use:+.2f}", flush=True)
            rows.append(
                {
                    "frames": set_name,
                    "condition": name,
                    "use_cm": use,
                    "lo": 100 * dlt[1],
                    "hi": 100 * dlt[2],
                }
            )
            rows_new[(set_name, name)] = use
    with open(os.path.join(out_dir, "ablation.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(
        os.path.join(out_dir, "ablation_per_frame.npz"),
        ade_mask=am,
        wp_dir=wp_dir,
        wp_kappa=wp_kappa,
        **{f"ade_{i}": ade[k] for i, k in enumerate(pos)},
    )
    return rows_new


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--eval-only', default='', help='Skip train; eval this run dir')
    opts, _ = ap.parse_known_args()
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    if opts.eval_only.strip():
        rd = opts.eval_only.strip()
        open(os.path.join(CWD, OUT, 'run_dir.txt'), 'w', encoding='utf-8').write(rd + '\n')
        rows_new = eval_locked(rd)
        write_compare(rd, rows_new)
        print('done', rd, flush=True)
        return
    cmd = [
        PY, "-u", "train_goal_dino_ft.py",
        "--init", INIT,
        "--context", "2",
        "--unfreeze-blocks", "2",
        "--epochs", "6",
        "--warmup-epochs", "1",
        "--batch-size", "16",
        "--max-batches", "2500",
        "--val-max", "1024",
        "--select-metric", "all",
        "--run-name", RUN,
        "--hard-bearing-deg", "30",
        "--hard-weight", "2.5",
        "--turn-winding-deg", "45",
        "--turn-weight", "2.0",
        "--turn-strict-weight", "3.0",
        "--curvature-tiers", "1,1.5,3",
    ]
    t0 = time.time()
    run(cmd)
    print("train min", (time.time() - t0) / 60.0, flush=True)
    rd = latest()
    if rd is None:
        raise SystemExit("missing run dir")
    open(os.path.join(CWD, OUT, "run_dir.txt"), "w", encoding="utf-8").write(rd + "\n")
    rows_new = eval_locked(rd)
    write_compare(rd, rows_new)
    print("done", rd, flush=True)


if __name__ == "__main__":
    main()
