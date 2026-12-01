#!/usr/bin/env python3
"""Train multi-domain DINOv2 topological distance head (PairDistanceHead).

Replaces the legacy GoStanford-only EfficientNet distance model (nomad_b40) so
localization, subgoal advancement, and goal-arrival braking share the exact same
frozen DINOv2 ViT-S/14-reg tokens already computed for goal_head & wp_head.

Domains (100% public, zero Gazebo/UNNC data):
  - GoStanford 180° fisheye
  - GoStanford 65% center-crop (narrow FOV)
  - SCAND real rectilinear indoor/outdoor
  - RECON wide outdoor
  - Seattle urban

Fast sequential-I/O design:
  - Within-trajectory pairs are read via single-pass sorted unique row fetches.
  - Cross-trajectory negatives are mined in-RAM from the already-loaded chunk
    (zero extra random disk seeks!).
  - Optional warm-start of Transformer backbone from goal_head_v2 (identical
    proj/pos/kind/cls/encoder/norm architecture).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

TRAIN_DIR = Path(__file__).resolve().parent
DP_DIR = TRAIN_DIR.parent / "diffusion_policy"
for _p in (str(DP_DIR), str(TRAIN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from vint_train.models.nomad.pair_token_head import PairDistanceHead

NOMAD_ROOT = Path("/mnt/c/Users/61078/Desktop/nomad")
CACHE_BASE = TRAIN_DIR / "logs" / "dino_cache" / "dinov2_vits14_reg"
VAL_LIST_FILE = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dft_2026_10_13_15_42_07" / "val_trajectories.txt"
DEFAULT_INIT_ENC = TRAIN_DIR / "logs" / "nomad_d" / "goal_multidomain_kcap_v2" / "dino_dir_best.pth"


def _wrap_angle_rad(a: np.ndarray) -> np.ndarray:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _fetch_rows_sequential(arr: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """Read arbitrary row indices from a memory-mapped array in a single sorted pass."""
    if len(rows) == 0:
        return np.zeros((0, arr.shape[1], arr.shape[2]), dtype=arr.dtype)
    uniq, inv = np.unique(rows, return_inverse=True)
    # Chunked sequential read keeps OS page-cache happy and avoids huge temporary copies
    vals = np.array(arr[uniq], dtype=arr.dtype)
    return vals[inv]


class DistanceDomain:
    """Memory-mapped DINO cache + stratified pair index for distance training."""

    def __init__(
        self,
        name: str,
        cache_dir: Path,
        data_folder: Path,
        max_k: int,
        step_m: float = 0.35,
        max_dist_steps: float = 25.0,
        include_trajs: set[str] | None = None,
        exclude_trajs: set[str] | None = None,
    ):
        self.name = name
        self.step_m = float(step_m)
        self.max_dist_steps = float(max_dist_steps)
        self.feats = np.load(cache_dir / "features.npy", mmap_mode="r")
        self.feats_flip = np.load(cache_dir / "features_flip.npy", mmap_mode="r")
        with (cache_dir / "keys.pkl").open("rb") as f:
            keys = pickle.load(f)

        by_traj: dict[str, list[tuple[int, int]]] = {}
        for row, (tn, t) in enumerate(keys):
            if include_trajs is not None and tn not in include_trajs:
                continue
            if exclude_trajs is not None and tn in exclude_trajs:
                continue
            by_traj.setdefault(tn, []).append((int(t), row))

        # Buckets: (curr_row, goal_row, dist_steps, traj_id)
        buckets = {k: ([], [], [], []) for k in ("close", "mid", "far", "back")}
        all_rows = []
        all_tid = []
        self.traj_records: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []

        tid = 0
        for tn, items in sorted(by_traj.items()):
            pkl = data_folder / tn / "traj_data.pkl"
            if not pkl.is_file():
                continue
            with pkl.open("rb") as f:
                traj = pickle.load(f)
            pos = np.asarray(traj["position"], dtype=np.float64).reshape(-1, 2)
            yaw = np.array([float(np.ravel(y)[0]) for y in traj["yaw"]], dtype=np.float64)
            items.sort(key=lambda x: x[0])
            ts = np.array([t for t, _ in items], dtype=np.int32)
            rows = np.array([r for _, r in items], dtype=np.int32)
            valid_t = ts < len(pos)
            ts, rows = ts[valid_t], rows[valid_t]
            if len(rows) < 4:
                continue

            p_sub = pos[ts]
            y_sub = yaw[ts]
            self.traj_records.append((rows, p_sub, y_sub))
            all_rows.append(rows)
            all_tid.append(np.full(len(rows), tid, dtype=np.int32))
            cur_tid = tid
            tid += 1

            n = len(rows)
            for dt in range(1, min(max_k + 1, n)):
                c_r = rows[:-dt]
                g_r = rows[dt:]
                d_m = np.linalg.norm(p_sub[dt:] - p_sub[:-dt], axis=1)
                dyaw = np.abs(_wrap_angle_rad(y_sub[dt:] - y_sub[:-dt]))
                d_steps = np.minimum(self.max_dist_steps, d_m / self.step_m)
                opp = dyaw > math.radians(105.0)
                if opp.any():
                    d_steps = np.where(opp, np.maximum(d_steps, 16.0), d_steps)

                m_close = (~opp) & (d_m <= 1.2)
                m_mid = (~opp) & (d_m > 1.2) & (d_m <= 4.5)
                m_far = opp | ((d_m > 4.5) & (d_m <= 9.5))

                for bname, mask in (("close", m_close), ("mid", m_mid), ("far", m_far)):
                    if mask.any():
                        cnt = int(mask.sum())
                        buckets[bname][0].append(c_r[mask])
                        buckets[bname][1].append(g_r[mask])
                        buckets[bname][2].append(d_steps[mask].astype(np.float32))
                        buckets[bname][3].append(np.full(cnt, cur_tid, dtype=np.int32))

                if dt <= max(3, max_k // 2):
                    m_back = d_m <= 5.5
                    if m_back.any():
                        d_b = np.minimum(self.max_dist_steps, (1.25 * d_m[m_back] + 0.35) / self.step_m)
                        opp_b = dyaw[m_back] > math.radians(95.0)
                        if opp_b.any():
                            d_b = np.where(opp_b, np.maximum(d_b, 16.0), d_b)
                        cnt = int(m_back.sum())
                        buckets["back"][0].append(g_r[m_back])
                        buckets["back"][1].append(c_r[m_back])
                        buckets["back"][2].append(d_b.astype(np.float32))
                        buckets["back"][3].append(np.full(cnt, cur_tid, dtype=np.int32))

        self.buckets: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
        for k, (cs, gs, ds, tids) in buckets.items():
            if cs:
                self.buckets[k] = (
                    np.concatenate(cs),
                    np.concatenate(gs),
                    np.concatenate(ds),
                    np.concatenate(tids),
                )
            else:
                self.buckets[k] = (
                    np.zeros(0, dtype=np.int32),
                    np.zeros(0, dtype=np.int32),
                    np.zeros(0, dtype=np.float32),
                    np.zeros(0, dtype=np.int32),
                )
        self.all_rows = np.concatenate(all_rows)
        self.all_tid = np.concatenate(all_tid)
        print(
            f"  [DistDomain {name:14s}] trajs={tid:4d} | "
            f"close={len(self.buckets['close'][0]):7d} mid={len(self.buckets['mid'][0]):7d} "
            f"far={len(self.buckets['far'][0]):7d} back={len(self.buckets['back'][0]):7d}",
            flush=True,
        )

    def sample_sorted_chunk(
        self,
        rng: np.random.Generator,
        n: int,
        flip: bool = True,
        ratios: tuple[float, float, float, float, float, float] = (0.24, 0.06, 0.36, 0.12, 0.10, 0.12),
    ):
        """Sample stratified chunk with single-pass sorted I/O and zero-IO in-RAM negative mining."""
        r_close, r_zero, r_mid, r_far, r_back, r_neg = ratios
        n_neg = int(round(r_neg * n))
        n_pos = n - n_neg
        pos_sum = r_close + r_zero + r_mid + r_far + r_back
        c_close = int(round(r_close / pos_sum * n_pos))
        c_zero = int(round(r_zero / pos_sum * n_pos))
        c_mid = int(round(r_mid / pos_sum * n_pos))
        c_far = int(round(r_far / pos_sum * n_pos))
        c_back = max(0, n_pos - (c_close + c_zero + c_mid + c_far))

        c_list, g_list, d_list, z_list, tid_list = [], [], [], [], []
        for bname, cnt in zip(("close", "mid", "far", "back"), (c_close, c_mid, c_far, c_back)):
            bc, bg, bd, bt = self.buckets[bname]
            if cnt <= 0 or len(bc) == 0:
                continue
            idx = rng.integers(0, len(bc), size=cnt)
            c_list.append(bc[idx])
            g_list.append(bg[idx])
            d_list.append(bd[idx])
            z_list.append(np.zeros(cnt, dtype=bool))
            tid_list.append(bt[idx])

        if c_zero > 0:
            zi = rng.integers(0, len(self.all_rows), size=c_zero)
            zr = self.all_rows[zi]
            c_list.append(zr)
            g_list.append(zr)
            d_list.append(np.zeros(c_zero, dtype=np.float32))
            z_list.append(np.ones(c_zero, dtype=bool))
            tid_list.append(self.all_tid[zi])

        c_rows = np.concatenate(c_list)
        g_rows = np.concatenate(g_list)
        d_pos = np.concatenate(d_list)
        z_pos = np.concatenate(z_list)
        t_pos = np.concatenate(tid_list)
        m_pos = len(c_rows)
        mir = (rng.random(m_pos) < 0.5) if flip else np.zeros(m_pos, dtype=bool)

        n_tok, dim = self.feats.shape[1], self.feats.shape[2]
        curr_pos = np.empty((m_pos, n_tok, dim), dtype=np.float16)
        goal_pos = np.empty((m_pos, n_tok, dim), dtype=np.float16)

        # Single-pass unique sorted reads per (orig / flip) file!
        for is_flip, arr in ((False, self.feats), (True, self.feats_flip)):
            mask = mir if is_flip else (~mir)
            if not mask.any():
                continue
            rc = c_rows[mask]
            rg = g_rows[mask]
            both = np.concatenate([rc, rg])
            fetched = _fetch_rows_sequential(arr, both)
            half = len(rc)
            curr_pos[mask] = fetched[:half]
            goal_pos[mask] = fetched[half:]

        # In-RAM cross-trajectory negatives (zero additional disk I/O!)
        if n_neg > 0 and m_pos > 1:
            i1 = rng.integers(0, m_pos, size=n_neg)
            i2 = rng.integers(0, m_pos, size=n_neg)
            same = t_pos[i1] == t_pos[i2]
            if same.any():
                # Re-roll colliding indices up to 3 times
                for _ in range(3):
                    if not same.any():
                        break
                    i2[same] = rng.integers(0, m_pos, size=int(same.sum()))
                    same = t_pos[i1] == t_pos[i2]
                # Drop any remaining collisions (only possible if single-traj domain)
                keep = ~same
                i1, i2 = i1[keep], i2[keep]
            if len(i1) > 0:
                curr = np.concatenate([curr_pos, curr_pos[i1]], axis=0)
                goal = np.concatenate([goal_pos, goal_pos[i2]], axis=0)
                d_tgt = np.concatenate([d_pos, np.full(len(i1), self.max_dist_steps, dtype=np.float32)], axis=0)
                is_zero = np.concatenate([z_pos, np.zeros(len(i1), dtype=bool)], axis=0)
                return curr, goal, d_tgt, is_zero

        return curr_pos, goal_pos, d_pos, z_pos

    def build_window_eval_cases(self, rng: np.random.Generator, n_cases: int = 250, spacing_m: float = 1.0):
        cases = []
        valid_trajs = [rec for rec in self.traj_records if len(rec[0]) >= 15]
        if not valid_trajs:
            return cases
        for _ in range(n_cases):
            rows, pos, _ = valid_trajs[int(rng.integers(0, len(valid_trajs)))]
            node_idx = [0]
            for i in range(1, len(rows)):
                if float(np.linalg.norm(pos[i] - pos[node_idx[-1]])) >= spacing_m:
                    node_idx.append(i)
            if len(node_idx) < 5:
                continue
            start_n = int(rng.integers(0, len(node_idx) - 4))
            win_idx = node_idx[start_n : start_n + 5]
            true_slot = int(rng.integers(1, 4))
            center_i = win_idx[true_slot]
            candidates = [j for j in range(max(0, center_i - 2), min(len(rows), center_i + 3)) if j != center_i]
            if not candidates:
                continue
            q_i = int(candidates[int(rng.integers(0, len(candidates)))])
            dists_m = [float(np.linalg.norm(pos[q_i] - pos[wi])) for wi in win_idx]
            true_slot = int(np.argmin(dists_m))
            cases.append((int(rows[q_i]), [int(rows[wi]) for wi in win_idx], true_slot, dists_m[true_slot]))
        return cases


def distance_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    l_lin = F.smooth_l1_loss(pred, target, beta=1.0)
    l_log = F.smooth_l1_loss(torch.log1p(pred), torch.log1p(target), beta=0.2)
    return 0.5 * l_lin + 1.8 * l_log


def warm_start_backbone(head: PairDistanceHead, ckpt_path: Path, device: torch.device) -> int:
    st = torch.load(ckpt_path, map_location=device, weights_only=False)
    src = st["head"] if isinstance(st, dict) and "head" in st else st
    dst = head.state_dict()
    loaded = 0
    for k, v in src.items():
        if k in dst and dst[k].shape == v.shape:
            dst[k] = v
            loaded += 1
    head.load_state_dict(dst, strict=True)
    return loaded


@torch.no_grad()
def evaluate_cached(head: PairDistanceHead, cached_pairs, cached_windows, device: torch.device, batch_size: int = 512):
    head.eval()
    c_arr, g_arr, d_arr = cached_pairs
    preds = []
    for s0 in range(0, len(d_arr), batch_size):
        curr = torch.from_numpy(c_arr[s0 : s0 + batch_size]).to(device, dtype=torch.float32)
        goal = torch.from_numpy(g_arr[s0 : s0 + batch_size]).to(device, dtype=torch.float32)
        preds.append(head(curr, goal).float().cpu().numpy())
    preds = np.concatenate(preds)
    abs_err = np.abs(preds - d_arr)
    close_m = d_arr <= 4.0
    neg_m = d_arr >= 24.0

    w_c, w_g, w_true = cached_windows
    top1 = 0.0
    if len(w_true) > 0:
        m = len(w_true)
        w_preds = []
        for s0 in range(0, m, 64):
            curr = torch.from_numpy(w_c[s0 : s0 + 64]).reshape(-1, 49, 384).to(device, dtype=torch.float32)
            goal = torch.from_numpy(w_g[s0 : s0 + 64]).reshape(-1, 49, 384).to(device, dtype=torch.float32)
            p = head(curr, goal).float().reshape(-1, 5).cpu().numpy()
            w_preds.append(p)
        w_preds = np.concatenate(w_preds, axis=0)
        top1 = float((np.argmin(w_preds, axis=1) == w_true).mean() * 100.0)

    return {
        "mae": float(abs_err.mean()),
        "close_mae": float(abs_err[close_m].mean()) if close_m.any() else float("nan"),
        "neg_mean": float(preds[neg_m].mean()) if neg_m.any() else float("nan"),
        "win_top1": top1,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-name", default="dist_multidomain_dino_v1")
    ap.add_argument("--init-enc-ckpt", type=Path, default=DEFAULT_INIT_ENC)
    ap.add_argument("--epochs", type=int, default=14)
    ap.add_argument("--steps-per-epoch", type=int, default=180)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--lr", type=float, default=4e-4)
    ap.add_argument("--weight-decay", type=float, default=0.05)
    ap.add_argument("--step-m", type=float, default=0.35)
    ap.add_argument("--max-dist-steps", type=float, default=25.0)
    ap.add_argument("--width", type=int, default=256)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    val_gs_set = {ln.strip() for ln in VAL_LIST_FILE.read_text().splitlines() if ln.strip()}
    with (CACHE_BASE / "scand_train" / "keys.pkl").open("rb") as f:
        scand_trajs = sorted({tn for tn, _ in pickle.load(f)})
    val_scand_set = set(scand_trajs[::10])

    print(
        f"Building multi-domain distance indices (step_m={args.step_m}m, max_dist={args.max_dist_steps})...",
        flush=True,
    )
    train_domains = [
        (0.30, DistanceDomain("gs_fisheye", CACHE_BASE / "train",                   NOMAD_ROOT / "go_stanford",         max_k=45, step_m=args.step_m, max_dist_steps=args.max_dist_steps, exclude_trajs=val_gs_set)),
        (0.28, DistanceDomain("scand",      CACHE_BASE / "scand_train",             NOMAD_ROOT / "recon_gnm" / "scand", max_k=22, step_m=args.step_m, max_dist_steps=args.max_dist_steps, exclude_trajs=val_scand_set)),
        (0.22, DistanceDomain("gs_crop65",  CACHE_BASE / "gostanford_crop65_train", NOMAD_ROOT / "go_stanford",         max_k=45, step_m=args.step_m, max_dist_steps=args.max_dist_steps, exclude_trajs=val_gs_set)),
        (0.11, DistanceDomain("recon",      CACHE_BASE / "recon_train",             NOMAD_ROOT / "recon_gnm" / "recon", max_k=30, step_m=args.step_m, max_dist_steps=args.max_dist_steps)),
        (0.09, DistanceDomain("seattle",    CACHE_BASE / "seattle_train",           NOMAD_ROOT / "recon_gnm" / "seattle", max_k=22, step_m=args.step_m, max_dist_steps=args.max_dist_steps)),
    ]
    val_gs = DistanceDomain("val_gs",    CACHE_BASE / "train",       NOMAD_ROOT / "go_stanford",         max_k=45, step_m=args.step_m, max_dist_steps=args.max_dist_steps, include_trajs=val_gs_set)
    val_sc = DistanceDomain("val_scand", CACHE_BASE / "scand_train", NOMAD_ROOT / "recon_gnm" / "scand", max_k=22, step_m=args.step_m, max_dist_steps=args.max_dist_steps, include_trajs=val_scand_set)

    def _prep_val(dom: DistanceDomain):
        rv = np.random.default_rng(12345)
        c, g, d, _ = dom.sample_sorted_chunk(rv, 3072, flip=False)
        cases = dom.build_window_eval_cases(rv, n_cases=250, spacing_m=1.0)
        if cases:
            q_rows = np.array([qr for qr, _, _, _ in cases], dtype=np.int32)
            w_rows = np.array([w for _, wrs, _, _ in cases for w in wrs], dtype=np.int32)
            both = np.concatenate([q_rows, w_rows])
            fetched = _fetch_rows_sequential(dom.feats, both)
            qf = fetched[: len(q_rows)]
            wf = fetched[len(q_rows) :].reshape(len(cases), 5, 49, 384)
            wc = np.broadcast_to(qf[:, None, :, :], (len(cases), 5, 49, 384)).copy()
            wt = np.array([ts for _, _, ts, _ in cases], dtype=np.int64)
        else:
            wc = np.zeros((0, 5, 49, 384), dtype=np.float16)
            wf = np.zeros((0, 5, 49, 384), dtype=np.float16)
            wt = np.zeros(0, dtype=np.int64)
        return (c, g, d), (wc, wf, wt)

    t_val_load = time.time()
    val_gs_p, val_gs_w = _prep_val(val_gs)
    val_sc_p, val_sc_w = _prep_val(val_sc)
    print(f"Pre-cached validation sets in {time.time() - t_val_load:.1f}s", flush=True)

    head = PairDistanceHead(
        dim_in=384,
        n_tokens=49,
        width=args.width,
        layers=args.layers,
        heads=args.heads,
        dropout=args.dropout,
        grid=(6, 8),
        use_sim_stats=True,
    ).to(device)
    n_params = sum(p.numel() for p in head.parameters())
    if args.init_enc_ckpt and args.init_enc_ckpt.is_file():
        n_loaded = warm_start_backbone(head, args.init_enc_ckpt, device)
        print(f"PairDistanceHead ({n_params / 1e6:.2f}M) warm-started {n_loaded} tensors from {args.init_enc_ckpt.name}", flush=True)
    else:
        print(f"PairDistanceHead ({n_params / 1e6:.2f}M) random init", flush=True)

    init_meta = {
        "model": "dinov2_vits14_reg",
        "width": 224,
        "height": 168,
        "pool": 2,
        "grid": [6, 8],
        "tokens": 49,
        "dim": 384,
        "flip": True,
    }
    ckpt_args = {
        "kind": "pair_distance_head_v1",
        "width": args.width,
        "layers": args.layers,
        "heads": args.heads,
        "dropout": args.dropout,
        "grid": [6, 8],
        "use_sim_stats": True,
        "step_m": args.step_m,
        "max_dist_steps": args.max_dist_steps,
        "epochs": args.epochs,
        "lr": args.lr,
        "domains": [d.name for _, d in train_domains],
        "seed": args.seed,
    }

    opt = torch.optim.AdamW(head.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs, eta_min=1e-5)

    out_dir = TRAIN_DIR / "logs" / "nomad_d" / args.run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_csv = out_dir / "train_log.csv"
    with log_csv.open("w", newline="") as f:
        csv.writer(f).writerow([
            "epoch", "lr", "train_loss",
            "gs_mae", "gs_close_mae", "gs_neg", "gs_top1",
            "sc_mae", "sc_close_mae", "sc_neg", "sc_top1",
            "score",
        ])

    n_chunks = 2
    steps_per_chunk = max(1, args.steps_per_epoch // n_chunks)
    chunk_total = steps_per_chunk * args.batch_size
    weights = [w for w, _ in train_domains]
    chunk_counts = [max(1, int(round(w * chunk_total))) for w in weights]
    chunk_counts[0] += chunk_total - sum(chunk_counts)
    print(
        f"Per-epoch={n_chunks}x{chunk_total} pairs ({steps_per_chunk * n_chunks} steps), mix:",
        [(dom.name, cnt) for (_, dom), cnt in zip(train_domains, chunk_counts)],
        flush=True,
    )

    rng = np.random.default_rng(args.seed + 2026)
    best_score = float("inf")
    t_start = time.time()

    for ep in range(1, args.epochs + 1):
        head.train()
        tot_loss, n_steps = 0.0, 0
        t_io, t_gpu = 0.0, 0.0
        for _ in range(n_chunks):
            ti0 = time.time()
            cs, gs, ds, zs = [], [], [], []
            for (_, dom), cnt in zip(train_domains, chunk_counts):
                c_np, g_np, d_np, z_np = dom.sample_sorted_chunk(rng, cnt, flip=True)
                cs.append(c_np); gs.append(g_np); ds.append(d_np); zs.append(z_np)
            c_all = np.concatenate(cs, axis=0)
            g_all = np.concatenate(gs, axis=0)
            d_all = np.concatenate(ds, axis=0)
            z_all = np.concatenate(zs, axis=0)
            t_io += time.time() - ti0

            tg0 = time.time()
            perm = rng.permutation(len(d_all))
            for s0 in range(0, len(d_all) - args.batch_size + 1, args.batch_size):
                bi = perm[s0 : s0 + args.batch_size]
                curr = torch.from_numpy(c_all[bi]).to(device, dtype=torch.float32, non_blocking=True)
                goal = torch.from_numpy(g_all[bi]).to(device, dtype=torch.float32, non_blocking=True)
                tgt = torch.from_numpy(d_all[bi]).to(device, non_blocking=True)
                is_z = torch.from_numpy(z_all[bi]).to(device, non_blocking=True)

                if is_z.any():
                    curr[is_z] = curr[is_z] + 0.06 * torch.randn_like(curr[is_z])
                if rng.random() < 0.25:
                    curr = curr + 0.025 * torch.randn_like(curr)

                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                    pred = head(curr, goal).float()
                    loss = distance_loss(pred, tgt)

                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(head.parameters(), 1.0)
                opt.step()

                tot_loss += float(loss.item())
                n_steps += 1
            t_gpu += time.time() - tg0
            del c_all, g_all, d_all, z_all

        sched.step()
        v_gs = evaluate_cached(head, val_gs_p, val_gs_w, device)
        v_sc = evaluate_cached(head, val_sc_p, val_sc_w, device)
        score = 0.25 * v_gs["mae"] + 0.25 * v_sc["mae"] + 0.75 * v_gs["close_mae"] + 0.75 * v_sc["close_mae"]
        lr_now = opt.param_groups[0]["lr"]

        with log_csv.open("a", newline="") as f:
            csv.writer(f).writerow([
                ep, f"{lr_now:.2e}", f"{tot_loss/n_steps:.4f}",
                f"{v_gs['mae']:.3f}", f"{v_gs['close_mae']:.3f}", f"{v_gs['neg_mean']:.2f}", f"{v_gs['win_top1']:.1f}",
                f"{v_sc['mae']:.3f}", f"{v_sc['close_mae']:.3f}", f"{v_sc['neg_mean']:.2f}", f"{v_sc['win_top1']:.1f}",
                f"{score:.3f}",
            ])

        marker = ""
        if score < best_score:
            best_score = score
            torch.save(
                {"head": head.state_dict(), "meta": init_meta, "args": ckpt_args, "epoch": ep, "val_gs": v_gs, "val_scand": v_sc},
                out_dir / "dino_dist_best.pth",
            )
            marker = " *BEST*"

        print(
            f"ep {ep:02d}/{args.epochs} ({time.time()-t_start:4.0f}s io={t_io:.0f}s gpu={t_gpu:.0f}s) lr={lr_now:.1e} | "
            f"loss={tot_loss/n_steps:.3f} | "
            f"GS: mae={v_gs['mae']:.2f} cl={v_gs['close_mae']:.2f} neg={v_gs['neg_mean']:.1f} top1={v_gs['win_top1']:.1f}% | "
            f"SC: mae={v_sc['mae']:.2f} cl={v_sc['close_mae']:.2f} neg={v_sc['neg_mean']:.1f} top1={v_sc['win_top1']:.1f}% | "
            f"score={score:.3f}{marker}",
            flush=True,
        )

    torch.save({"head": head.state_dict(), "meta": init_meta, "args": ckpt_args, "epoch": args.epochs}, out_dir / "dino_dist_last.pth")
    print(f"\nFinished! Best checkpoint -> {out_dir / 'dino_dist_best.pth'} (best_score={best_score:.3f})", flush=True)


if __name__ == "__main__":
    main()
