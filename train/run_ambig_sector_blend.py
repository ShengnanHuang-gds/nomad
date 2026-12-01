"""Train WP + 3-sector; Locked blend uses ambiguity (dual-peak) to trust goal more."""
import glob, os, subprocess, sys, time, csv
import cv2  # noqa: F401
import numpy as np
import torch

_NOMAD_PY = r"C:\Users\61078\anaconda3\envs\nomad_train\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
INIT = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/dino_dir_best.pth"
RUN = "nomad_dino_wp_ctx2_sector3_ambig"
OUT = "logs/revalidation/ambig_sector_blend"
TURNHARD_CSV = (
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation.csv"
)
MID_DEG = 15.0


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
            if r["condition"] in (
                "kappa blend",
                "waypoint head",
                "goal head (direct)",
                "ambig suppress",
                "ambig pick-goal",
            ) and r["frames"] in ("all", "turn 0.30m/45deg", "B masked spread"):
                out[(r["frames"], r["condition"])] = float(r["use_cm"])
    return out


def softmax(x, axis=-1):
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / np.maximum(e.sum(axis=axis, keepdims=True), 1e-6)


def sector_from_dir(d, mid=MID_DEG):
    b = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    lab = np.ones(len(d), dtype=np.int64)
    lab[b > mid] = 0
    lab[b < -mid] = 2
    return lab


def sector_center_dir(sec, snap=30.0):
    # 0=left(+), 1=center(0), 2=right(-)
    deg = np.array([snap, 0.0, -snap], dtype=np.float32)[sec]
    rad = np.deg2rad(deg)
    return np.stack([np.cos(rad), np.sin(rad)], axis=1).astype(np.float32)


def unit(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return (x / np.maximum(n, 1e-6)).astype(np.float32)


def blend(g_d, g_k, w_d, w_k):
    r = g_k[:, None] * g_d + w_k[:, None] * w_d
    return unit(r)


def ambig_scores(logits):
    """High score => ambiguous / dual-peak."""
    p = softmax(logits.astype(np.float64), axis=1)
    top = np.sort(p, axis=1)[:, ::-1]
    # small gap between top1 and top2, or low top1 conf
    gap = top[:, 0] - top[:, 1]
    ent = -(p * np.log(np.maximum(p, 1e-8))).sum(axis=1) / np.log(3.0)  # in [0,1]
    # dual-peak: top2 mass high and gap small
    dual = ((top[:, 0] + top[:, 1]) >= 0.75) & (gap <= 0.25)
    # continuous suppress in [0,1]
    suppress = np.clip(0.5 * ent + 0.5 * (1.0 - gap / 0.35), 0.0, 1.0)
    suppress = np.where(dual, np.maximum(suppress, 0.7), suppress).astype(np.float32)
    return suppress, dual, p


def pick_peak_by_goal(wp_dir, logits, goal_dir):
    """Among wp_dir and top-2 sector centers, pick closest to goal_dir when dual/ambig."""
    suppress, dual, p = ambig_scores(logits)
    top2 = np.argsort(p, axis=1)[:, ::-1][:, :2]
    c0 = sector_center_dir(top2[:, 0])
    c1 = sector_center_dir(top2[:, 1])
    cands = np.stack([wp_dir, c0, c1], axis=1)  # [N,3,2]
    # cosine to goal
    g = unit(goal_dir)
    dots = (cands * g[:, None, :]).sum(axis=2)
    best = dots.argmax(axis=1)
    chosen = cands[np.arange(len(cands)), best]
    # only replace when ambiguous; else keep wp
    out = wp_dir.copy()
    use = dual | (suppress >= 0.45)
    out[use] = chosen[use]
    return unit(out), suppress, dual


@torch.no_grad()
def predict_wp_sector(head, items, rows, feats, device, batch_size=256):
    from train_e_dino import read_tokens
    from yaw_traj import wp_direction_from_head

    context = max(0, int(head.kind.shape[0]) - 2)
    dirs, kappas, logits = [], [], []
    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        curr = read_tokens(feats, [rows[(c[0], c[1])] for c in chunk]).to(device).float()
        goal = read_tokens(feats, [rows[(c[0], c[2])] for c in chunk]).to(device).float()
        ctx = None
        if context > 0:
            past = [
                read_tokens(feats, [rows[(c[0], c[1] - j)] for c in chunk]).to(device).float()
                for j in range(1, context + 1)
            ]
            ctx = torch.stack(past, dim=1)
        out = head(curr, goal, ctx)
        d, k = wp_direction_from_head(head, out, "auto")
        # sector logits: 2-D tensor with n_sectors cols
        sec = None
        for item in out[2:]:
            if isinstance(item, torch.Tensor) and item.ndim == 2 and item.shape[1] == head.n_sectors:
                sec = item
                break
        if sec is None:
            raise RuntimeError("no sector logits in head output")
        dirs.append(d.cpu().numpy())
        kappas.append(k.cpu().numpy())
        logits.append(sec.cpu().numpy())
    return (
        np.concatenate(dirs).astype(np.float32),
        np.concatenate(kappas).astype(np.float32),
        np.concatenate(logits).astype(np.float32),
    )


def eval_locked(rd):
    os.chdir(CWD)
    from adaptive_blend import blend_suppress
    from eval_by_distance import load_config, load_paired_frames
    from eval_d_direct import E_CHECKPOINT
    from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
    from eval_goal_head import make_split_dataset, meters_per_unit
    from eval_position_noise import boot_mean, load_model, subset_index
    from eval_testtime import DINO_TEST_PREDICTIONS, angle_err, rollout
    from eval_waypoint_head import build_positions, endpoints
    from revalidate import CACHE_ROOT
    from train_e_dino import load_dino_head
    from train_goal_dino import load_cache

    device = torch.device("cuda:0")
    wp_head, _ = load_dino_head(os.path.join(rd, "dino_dir_best.pth"), device)
    if getattr(wp_head, "n_sectors", 0) < 3:
        raise RuntimeError("checkpoint missing sector head")

    config_b = load_config("config/nomad_b40.yaml")
    dataset = make_split_dataset(config_b, "test")
    meters = meters_per_unit(dataset)
    moments = load_paired_frames(PAIRED_FRAMES)
    sets, _l, _y = frame_sets(dataset, moments, meters, SPREAD_NPZ)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]

    _p, rows_t, _meta = load_cache(CACHE_ROOT, "test_paired")
    feats_t = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    wp_dir, wp_kappa, logits = predict_wp_sector(wp_head, far, rows_t, feats_t, device)
    end = endpoints(dataset, far)

    pred = dict(np.load(DINO_TEST_PREDICTIONS))
    fm = pred["group"] == "20-40"
    order = np.argsort(pred["frame_index"][fm], kind="stable")
    take = lambda key: pred[key][fm][order]
    goal_dir = take("dino_dir").astype(np.float32)
    goal_kappa = take("dino_kappa").astype(np.float32)
    steps = (take("b_dist") / meters).astype(np.float32)
    goal = (take("target") / meters).astype(np.float32)

    suppress, dual, probs = ambig_scores(logits)
    wp_pick, _, _ = pick_peak_by_goal(wp_dir, logits, goal_dir)
    print(
        f"[locked] wp vs end {np.median(angle_err(wp_dir, end)):.1f} | "
        f"dual-peak {100 * dual.mean():.1f}% | mean suppress {suppress.mean():.2f} | "
        f"sector top1 mean {probs.max(1).mean():.2f}",
        flush=True,
    )

    pos = {
        "true goal": goal.astype(np.float32),
        "goal head (direct)": (goal_dir * steps[:, None]).astype(np.float32),
        "waypoint head": (wp_dir * steps[:, None]).astype(np.float32),
        "kappa blend": (blend(goal_dir, goal_kappa, wp_dir, wp_kappa) * steps[:, None]).astype(np.float32),
        "ambig suppress": (
            blend_suppress(goal_dir, goal_kappa, wp_dir, wp_kappa, suppress) * steps[:, None]
        ).astype(np.float32),
        "ambig pick-goal": (
            blend(goal_dir, goal_kappa, wp_pick, wp_kappa) * steps[:, None]
        ).astype(np.float32),
    }
    # pick-goal + suppress combo
    pos["ambig pick+suppress"] = (
        blend_suppress(goal_dir, goal_kappa, wp_pick, wp_kappa, suppress) * steps[:, None]
    ).astype(np.float32)

    model_eo, sched_eo = load_model(load_config("config/nomad_e_oracle.yaml"), E_CHECKPOINT, device)
    am, ade = rollout(model_eo, sched_eo, dataset, far, pos, device, 8, 8, 3, "ambig locked")

    out_dir = os.path.join(rd, "eval_ambig_blend")
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    rows_new = {}
    rng = np.random.default_rng(0)
    names = [
        "goal head (direct)",
        "waypoint head",
        "kappa blend",
        "ambig suppress",
        "ambig pick-goal",
        "ambig pick+suppress",
    ]
    for set_name in ("all", "turn 0.30m/45deg", "B masked spread"):
        idx = np.flatnonzero(sets[set_name])
        boot = subset_index(len(idx), 1000, rng)
        print(f"  [{set_name}] n={len(idx)} dual={100 * dual[idx].mean():.1f}%", flush=True)
        for name in names:
            dlt = boot_mean(am[idx] - ade[name][idx], boot)
            use = 100 * dlt[0]
            print(f"    {name:22s} {use:+.2f}", flush=True)
            rows.append({"frames": set_name, "condition": name, "use_cm": use, "lo": 100 * dlt[1], "hi": 100 * dlt[2]})
            rows_new[(set_name, name)] = use
    with open(os.path.join(out_dir, "ablation.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(
        os.path.join(out_dir, "ambig_per_frame.npz"),
        suppress=suppress,
        dual=dual,
        sector_probs=probs,
        wp_dir=wp_dir,
        wp_pick=wp_pick,
        logits=logits,
    )
    return rows_new


def write_compare(rd, rows_new):
    th = ablation_rows(os.path.join(CWD, TURNHARD_CSV))
    lines = [
        "=== Sector ambiguity blend vs turnhard ===",
        f"run: {rd}",
        "train: turnhard + n_sectors=3 | deploy: suppress WP / pick peak by goal when dual-peak",
        "",
        "| set | cond | turnhard | ambig |",
        "|-----|------|----------|-------|",
    ]
    for frames in ("all", "turn 0.30m/45deg", "B masked spread"):
        for cond in (
            "kappa blend",
            "ambig suppress",
            "ambig pick-goal",
            "ambig pick+suppress",
            "waypoint head",
            "goal head (direct)",
        ):
            a = th.get((frames, "kappa blend" if cond.startswith("ambig") else cond))
            # for ambig conds, compare against turnhard kappa blend baseline
            if cond.startswith("ambig"):
                a = th.get((frames, "kappa blend"))
            b = rows_new.get((frames, cond))
            if a is None or b is None:
                continue
            lines.append(f"| {frames} | {cond} | {a:+.2f} | **{b:+.2f}** |")
    text = "\n".join(lines) + "\n"
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    open(os.path.join(CWD, OUT, "summary.md"), "w", encoding="utf-8").write(text)
    print(text, flush=True)


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-only", default="")
    opts, _ = ap.parse_known_args()
    os.makedirs(os.path.join(CWD, OUT), exist_ok=True)
    if opts.eval_only.strip():
        rd = opts.eval_only.strip()
        rows_new = eval_locked(rd)
        write_compare(rd, rows_new)
        print("done", rd, flush=True)
        return
    cmd = [
        PY, "-u", "train_goal_dino.py",
        "--target", "endpoint",
        "--context", "2",
        "--init", INIT,
        "--run-name", RUN,
        "--epochs", "12",
        "--select-metric", "all",
        "--n-sectors", "3",
        "--sector-lambda", "1.0",
        "--turn-strict-weight", "3.0",
        "--hard-bearing-deg", "30",
        "--hard-weight", "2.5",
        "--turn-winding-deg", "45",
        "--turn-weight", "2.0",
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
