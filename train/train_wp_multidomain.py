#!/usr/bin/env python3
"""Retrain DINO wp_head (PairTokenHead) across multiple camera domains + kappa calibration.

Domains:
  - GoStanford full 180° fisheye  (existing cache, wp_step=8, goal=[3..40])
  - SCAND real rectilinear        (scand_train cache, wp_step=3, goal=[2..16])
  - GoStanford 65% center-crop    (gostanford_crop65_train cache, wp_step=8, goal=[3..40])
  - RECON wide outdoor            (recon_train cache, wp_step=5, goal=[3..25])
  - Seattle urban                 (seattle_train cache, wp_step=4, goal=[2..20])

Adds smooth upper-bound regularization on kappa (`kappa_cap=20.0`) so wp_head never
explodes to kappa=100..133 and overpowers goal_head in OOD open lobbies.
Checkpoint is 100% drop-in compatible with KappaBlendBackend.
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
if str(TRAIN_DIR) not in sys.path:
    sys.path.insert(0, str(TRAIN_DIR))

from train_goal_dir import direction_loss, log_i0
from vint_train.models.nomad.pair_token_head import PairTokenHead

NOMAD_ROOT = Path("/mnt/c/Users/61078/Desktop/nomad")
CACHE_BASE = TRAIN_DIR / "logs" / "dino_cache" / "dinov2_vits14_reg"
VAL_LIST_FILE = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dft_2026_10_13_15_42_07" / "val_trajectories.txt"
DEFAULT_INIT_WP = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dino_wp_e60_2026_10_20_20_29_32" / "dino_dir_best.pth"
DEFAULT_INIT_GOAL = TRAIN_DIR / "logs" / "nomad_d" / "nomad_dino_dir_e60_2026_10_13_19_29_06" / "dino_dir_best.pth"


class DomainPairs:
    """Memory-mapped DINO cache + precomputed (curr_row, goal_row, target_xy) arrays."""

    def __init__(
        self,
        name: str,
        cache_dir: Path,
        data_folder: Path,
        wp_step: int,
        min_goal_step: int,
        max_goal_step: int,
        min_goal_m: float = 0.30,
        target_mode: str = "endpoint",
        add_backward_max: int = 0,
        include_trajs: set[str] | None = None,
        exclude_trajs: set[str] | None = None,
    ):
        self.name = name
        self.cache_dir = cache_dir
        self.meta = json.loads((cache_dir / "meta.json").read_text())
        with (cache_dir / "keys.pkl").open("rb") as f:
            keys = pickle.load(f)
        self.feats = np.load(cache_dir / "features.npy", mmap_mode="r")
        self.feats_flip = np.load(cache_dir / "features_flip.npy", mmap_mode="r")

        by_traj: dict[str, list[tuple[int, int]]] = {}
        for row, (tn, t) in enumerate(keys):
            if include_trajs is not None and tn not in include_trajs:
                continue
            if exclude_trajs is not None and tn in exclude_trajs:
                continue
            by_traj.setdefault(tn, []).append((int(t), row))

        curr_rows, goal_rows, targets = [], [], []
        n_trajs = 0
        for tn, items in sorted(by_traj.items()):
            pkl = data_folder / tn / "traj_data.pkl"
            if not pkl.is_file():
                continue
            with pkl.open("rb") as f:
                traj = pickle.load(f)
            pos = np.asarray(traj["position"], dtype=np.float64).reshape(-1, 2)
            yaw = np.array([float(np.ravel(y)[0]) for y in traj["yaw"]], dtype=np.float64)
            t2row = {t: r for t, r in items}
            max_t = len(pos) - 1
            n_trajs += 1

            for t, r_curr in items:
                c, s = math.cos(yaw[t]), math.sin(yaw[t])
                if target_mode == "endpoint":
                    if t + wp_step > max_t:
                        continue
                    d_end = pos[t + wp_step] - pos[t]
                    end_loc = np.array([d_end[0] * c + d_end[1] * s, -d_end[0] * s + d_end[1] * c], dtype=np.float32)
                    if float(np.linalg.norm(end_loc)) < min_goal_m:
                        continue

                hi = min(max_goal_step, max_t - t)
                ks = [k for k in range(min_goal_step, hi + 1) if (t + k) in t2row] if hi >= min_goal_step else []
                if target_mode == "goal" and add_backward_max > 0:
                    # Include sparse backward pairs so goal_head calibrates low kappa when goal is behind/off-route
                    lo_b = min(add_backward_max, t)
                    ks.extend([-k for k in range(3, lo_b + 1, 3) if (t - k) in t2row])
                if not ks:
                    continue
                ks_arr = np.asarray(ks, dtype=np.int64)
                dg = pos[t + ks_arr] - pos[t]
                g_dist = np.linalg.norm(dg, axis=1)
                valid = g_dist >= min_goal_m
                if not valid.any():
                    continue
                ks_valid = ks_arr[valid]
                curr_rows.append(np.full(len(ks_valid), r_curr, dtype=np.int32))
                goal_rows.append(np.array([t2row[t + int(k)] for k in ks_valid], dtype=np.int32))
                if target_mode == "endpoint":
                    targets.append(np.tile(end_loc[None, :], (len(ks_valid), 1)))
                else:
                    dg_v = dg[valid]
                    gx_loc = dg_v[:, 0] * c + dg_v[:, 1] * s
                    gy_loc = -dg_v[:, 0] * s + dg_v[:, 1] * c
                    targets.append(np.stack([gx_loc, gy_loc], axis=1).astype(np.float32))

        self.curr_rows = np.concatenate(curr_rows)
        self.goal_rows = np.concatenate(goal_rows)
        self.targets = np.concatenate(targets)
        self.n_pairs = len(self.curr_rows)
        print(
            f"  [Domain {name:20s}] {n_trajs:4d} trajs | {self.n_pairs:8d} pairs | "
            f"wp_step={wp_step}, goal=[{min_goal_step}..{max_goal_step}]",
            flush=True,
        )

    def sample_sorted_chunk(self, rng: np.random.Generator, n: int, flip: bool = True):
        """Sample n i.i.d. pairs, read in sorted-row order (sequential I/O), return float16 arrays."""
        idx = rng.integers(0, self.n_pairs, size=n)
        c_rows = self.curr_rows[idx]
        g_rows = self.goal_rows[idx]
        tgt = self.targets[idx].copy()
        mir = (rng.random(n) < 0.5) if flip else np.zeros(n, dtype=bool)

        order = np.argsort(c_rows, kind="mergesort")
        c_rows = c_rows[order]
        g_rows = g_rows[order]
        tgt = tgt[order]
        mir = mir[order]

        n_tok, dim = self.feats.shape[1], self.feats.shape[2]
        curr = np.empty((n, n_tok, dim), dtype=np.float16)
        goal = np.empty((n, n_tok, dim), dtype=np.float16)

        no_m = ~mir
        if no_m.any():
            curr[no_m] = self.feats[c_rows[no_m]]
            goal[no_m] = self.feats[g_rows[no_m]]
        if mir.any():
            curr[mir] = self.feats_flip[c_rows[mir]]
            goal[mir] = self.feats_flip[g_rows[mir]]
            tgt[mir, 1] *= -1.0
        return curr, goal, tgt


@torch.no_grad()
def evaluate_domain(head: PairTokenHead, dom: DomainPairs, device: torch.device, max_samples: int = 4096, batch_size: int = 512):
    head.eval()
    rng = np.random.default_rng(12345)
    n = min(dom.n_pairs, max_samples)
    idx = rng.choice(dom.n_pairs, size=n, replace=False) if dom.n_pairs > n else np.arange(dom.n_pairs)
    idx = np.sort(idx)

    errs, kappas = [], []
    for start in range(0, n, batch_size):
        sl = idx[start : start + batch_size]
        curr = torch.from_numpy(np.array(dom.feats[dom.curr_rows[sl]], dtype=np.float32)).to(device)
        goal = torch.from_numpy(np.array(dom.feats[dom.goal_rows[sl]], dtype=np.float32)).to(device)
        tgt = torch.from_numpy(dom.targets[sl]).to(device)
        out = head(curr, goal)
        pred_dir, kappa = out[0].float(), out[1].float()
        tgt_dir = F.normalize(tgt, dim=-1)
        cos = (pred_dir * tgt_dir).sum(dim=-1).clamp(-1.0, 1.0)
        ang = torch.rad2deg(torch.acos(cos))
        errs.append(ang.cpu().numpy())
        kappas.append(kappa.cpu().numpy())

    errs = np.concatenate(errs)
    kappas = np.concatenate(kappas)
    return {
        "mae": float(errs.mean()),
        "med": float(np.median(errs)),
        "p90": float(np.percentile(errs, 90)),
        "k_med": float(np.median(kappas)),
        "k_p90": float(np.percentile(kappas, 90)),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-name", default="wp_multidomain_kcap_v1")
    ap.add_argument("--target", choices=("endpoint", "goal"), default="endpoint")
    ap.add_argument("--add-backward-max", type=int, default=0)
    ap.add_argument("--init-ckpt", type=Path, default=None)
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--steps-per-epoch", type=int, default=320)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--weight-decay", type=float, default=0.05)
    ap.add_argument("--kappa-cap", type=float, default=20.0)
    ap.add_argument("--kappa-cap-weight", type=float, default=0.005)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    if args.init_ckpt is None:
        args.init_ckpt = DEFAULT_INIT_GOAL if args.target == "goal" else DEFAULT_INIT_WP

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    val_gs_set = {ln.strip() for ln in VAL_LIST_FILE.read_text().splitlines() if ln.strip()}

    # Hold out 8 trajs (~10%) of scand_train as internal multi-domain val (official scand/test remains 100% untouched)
    with (CACHE_BASE / "scand_train" / "keys.pkl").open("rb") as f:
        scand_trajs = sorted({tn for tn, _ in pickle.load(f)})
    val_scand_set = set(scand_trajs[::10])  # deterministic 8 trajs

    print(f"Building multi-domain pair indices (target={args.target}, back_max={args.add_backward_max})...", flush=True)
    min_g = 1 if args.target == "goal" else 3
    min_g_sc = 1 if args.target == "goal" else 2
    train_domains = [
        (0.40, DomainPairs("gs_fisheye",  CACHE_BASE / "train",                   NOMAD_ROOT / "go_stanford",         wp_step=8, min_goal_step=min_g,    max_goal_step=40, target_mode=args.target, add_backward_max=args.add_backward_max, exclude_trajs=val_gs_set)),
        (0.28, DomainPairs("scand",       CACHE_BASE / "scand_train",             NOMAD_ROOT / "recon_gnm" / "scand", wp_step=3, min_goal_step=min_g_sc, max_goal_step=16, target_mode=args.target, add_backward_max=args.add_backward_max, exclude_trajs=val_scand_set)),
        (0.18, DomainPairs("gs_crop65",   CACHE_BASE / "gostanford_crop65_train", NOMAD_ROOT / "go_stanford",         wp_step=8, min_goal_step=min_g,    max_goal_step=40, target_mode=args.target, add_backward_max=args.add_backward_max, exclude_trajs=val_gs_set)),
        (0.09, DomainPairs("recon",       CACHE_BASE / "recon_train",             NOMAD_ROOT / "recon_gnm" / "recon", wp_step=5, min_goal_step=min_g,    max_goal_step=25, target_mode=args.target, add_backward_max=args.add_backward_max)),
        (0.05, DomainPairs("seattle",     CACHE_BASE / "seattle_train",           NOMAD_ROOT / "recon_gnm" / "seattle", wp_step=4, min_goal_step=min_g_sc, max_goal_step=20, target_mode=args.target, add_backward_max=args.add_backward_max)),
    ]
    val_gs = DomainPairs("val_gs_fisheye", CACHE_BASE / "train", NOMAD_ROOT / "go_stanford", wp_step=8, min_goal_step=min_g, max_goal_step=40, target_mode=args.target, include_trajs=val_gs_set)
    val_scand = DomainPairs("val_scand", CACHE_BASE / "scand_train", NOMAD_ROOT / "recon_gnm" / "scand", wp_step=3, min_goal_step=min_g_sc, max_goal_step=16, target_mode=args.target, include_trajs=val_scand_set)

    # Exact PairTokenHead compatible with KappaBlendBackend
    head = PairTokenHead(dim_in=384, n_tokens=49, width=256, layers=4, heads=8, dropout=0.1, context=0).to(device)
    init_meta = {"model": "dinov2_vits14_reg", "width": 224, "height": 168, "pool": 2, "grid": [6, 8], "tokens": 49, "dim": 384, "flip": True}
    if args.init_ckpt and args.init_ckpt.is_file():
        st = torch.load(args.init_ckpt, map_location=device, weights_only=False)
        head.load_state_dict(st["head"], strict=True)
        print(f"Warm-started PairTokenHead from {args.init_ckpt}", flush=True)

    # Pre-cache fixed val tensors in RAM (~280 MB total) so validation takes 0.2s/epoch
    def _prep_val(dom: DomainPairs, max_samples: int = 4096):
        r_v = np.random.default_rng(12345)
        n = min(dom.n_pairs, max_samples)
        idx = np.sort(r_v.choice(dom.n_pairs, size=n, replace=False) if dom.n_pairs > n else np.arange(dom.n_pairs))
        c = np.array(dom.feats[dom.curr_rows[idx]], dtype=np.float16)
        g = np.array(dom.feats[dom.goal_rows[idx]], dtype=np.float16)
        t = dom.targets[idx].astype(np.float32)
        return c, g, t

    @torch.no_grad()
    def _eval_cached(cached, batch_size: int = 512):
        head.eval()
        c_arr, g_arr, t_arr = cached
        errs, kappas = [], []
        for s0 in range(0, len(t_arr), batch_size):
            curr = torch.from_numpy(c_arr[s0 : s0 + batch_size]).to(device, dtype=torch.float32)
            goal = torch.from_numpy(g_arr[s0 : s0 + batch_size]).to(device, dtype=torch.float32)
            tgt = torch.from_numpy(t_arr[s0 : s0 + batch_size]).to(device)
            out = head(curr, goal)
            pred_dir, kappa = out[0].float(), out[1].float()
            cos = (pred_dir * F.normalize(tgt, dim=-1)).sum(dim=-1).clamp(-1.0, 1.0)
            errs.append(torch.rad2deg(torch.acos(cos)).cpu().numpy())
            kappas.append(kappa.cpu().numpy())
        errs = np.concatenate(errs)
        kappas = np.concatenate(kappas)
        return {
            "mae": float(errs.mean()),
            "med": float(np.median(errs)),
            "p90": float(np.percentile(errs, 90)),
            "k_med": float(np.median(kappas)),
            "k_p90": float(np.percentile(kappas, 90)),
        }

    val_gs_cached = _prep_val(val_gs, 4096)
    val_scand_cached = _prep_val(val_scand, 4096)

    # Baseline eval before epoch 1
    b_gs = _eval_cached(val_gs_cached)
    b_sc = _eval_cached(val_scand_cached)
    print(
        f"[INIT] val_gs MAE={b_gs['mae']:.1f}° (med={b_gs['med']:.1f}°, k_med={b_gs['k_med']:.1f}, k_p90={b_gs['k_p90']:.1f}) | "
        f"val_scand MAE={b_sc['mae']:.1f}° (med={b_sc['med']:.1f}°, k_med={b_sc['k_med']:.1f}, k_p90={b_sc['k_p90']:.1f})",
        flush=True,
    )

    opt = torch.optim.AdamW(head.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs, eta_min=1e-5)

    out_dir = TRAIN_DIR / "logs" / "nomad_d" / args.run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    log_csv = out_dir / "train_log.csv"
    with log_csv.open("w", newline="") as f:
        csv.writer(f).writerow(["epoch", "lr", "train_loss", "train_vm", "train_kcap", "val_gs_mae", "val_gs_kmed", "val_scand_mae", "val_scand_kmed", "score"])

    # Compute fixed per-domain counts per chunk (2 chunks/epoch -> sequential disk I/O!)
    n_chunks = 2
    steps_per_chunk = max(1, args.steps_per_epoch // n_chunks)
    chunk_total = steps_per_chunk * args.batch_size
    weights = [w for w, _ in train_domains]
    chunk_counts = [max(1, int(round(w * chunk_total))) for w in weights]
    chunk_counts[0] += chunk_total - sum(chunk_counts)
    print(f"Per-epoch={n_chunks}x{chunk_total} pairs ({steps_per_chunk * n_chunks} steps), chunk mix:",
          [(dom.name, cnt) for (_, dom), cnt in zip(train_domains, chunk_counts)], flush=True)

    rng = np.random.default_rng(args.seed + 100)
    best_score = float("inf")
    t_start = time.time()

    ckpt_args = {
        "width": 256,
        "layers": 4,
        "heads": 8,
        "dropout": 0.1,
        "context": 0,
        "target": args.target,
        "epochs": args.epochs,
        "lr": args.lr,
        "kappa_cap": args.kappa_cap,
        "kappa_cap_weight": args.kappa_cap_weight,
        "domains": [d.name for _, d in train_domains],
        "seed": args.seed,
    }

    for ep in range(1, args.epochs + 1):
        head.train()
        tot_loss, tot_vm, tot_kcap, n_steps = 0.0, 0.0, 0.0, 0
        for _ in range(n_chunks):
            cs, gs, ts = [], [], []
            for (_, dom), cnt in zip(train_domains, chunk_counts):
                c_np, g_np, t_np = dom.sample_sorted_chunk(rng, cnt, flip=True)
                cs.append(c_np); gs.append(g_np); ts.append(t_np)
            c_all = np.concatenate(cs, axis=0)
            g_all = np.concatenate(gs, axis=0)
            t_all = np.concatenate(ts, axis=0)
            perm = rng.permutation(len(t_all))

            for s0 in range(0, len(t_all) - args.batch_size + 1, args.batch_size):
                bi = perm[s0 : s0 + args.batch_size]
                curr = torch.from_numpy(c_all[bi]).to(device, dtype=torch.float32, non_blocking=True)
                goal = torch.from_numpy(g_all[bi]).to(device, dtype=torch.float32, non_blocking=True)
                tgt = torch.from_numpy(t_all[bi]).to(device, non_blocking=True)

                out = head(curr, goal)
                pred_dir, kappa = out[0].float(), out[1].float()
                w_ones = torch.ones(curr.shape[0], device=device)
                vm_loss, _ = direction_loss(pred_dir, kappa, tgt, w_ones, use_nll=True)
                kcap_loss = args.kappa_cap_weight * F.relu(kappa - args.kappa_cap).pow(2).mean()
                loss = vm_loss + kcap_loss

                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(head.parameters(), 1.0)
                opt.step()

                tot_loss += float(loss.item())
                tot_vm += float(vm_loss.item())
                tot_kcap += float(kcap_loss.item())
                n_steps += 1
            del c_all, g_all, t_all

        sched.step()
        v_gs = _eval_cached(val_gs_cached)
        v_sc = _eval_cached(val_scand_cached)
        score = 0.5 * v_gs["mae"] + 0.5 * v_sc["mae"]
        lr_now = opt.param_groups[0]["lr"]

        with log_csv.open("a", newline="") as f:
            csv.writer(f).writerow([
                ep, f"{lr_now:.2e}",
                f"{tot_loss/n_steps:.4f}",
                f"{tot_vm/n_steps:.4f}",
                f"{tot_kcap/n_steps:.4f}",
                f"{v_gs['mae']:.2f}", f"{v_gs['k_med']:.1f}",
                f"{v_sc['mae']:.2f}", f"{v_sc['k_med']:.1f}",
                f"{score:.2f}",
            ])

        marker = ""
        if score < best_score:
            best_score = score
            torch.save({"head": head.state_dict(), "meta": init_meta, "args": ckpt_args, "epoch": ep, "val_gs": v_gs, "val_scand": v_sc}, out_dir / "dino_dir_best.pth")
            marker = " *BEST*"

        print(
            f"ep {ep:02d}/{args.epochs} ({time.time()-t_start:5.0f}s) lr={lr_now:.1e} | "
            f"loss={tot_loss/n_steps:.3f} (vm={tot_vm/n_steps:.3f}, kcap={tot_kcap/n_steps:.3f}) | "
            f"GS: {v_gs['mae']:4.1f}° (k={v_gs['k_med']:4.1f}/{v_gs['k_p90']:4.1f}) | "
            f"SCAND: {v_sc['mae']:4.1f}° (k={v_sc['k_med']:4.1f}/{v_sc['k_p90']:4.1f}) | score={score:.2f}{marker}",
            flush=True,
        )

    torch.save({"head": head.state_dict(), "meta": init_meta, "args": ckpt_args, "epoch": args.epochs}, out_dir / "dino_dir_last.pth")
    print(f"\nFinished! Best checkpoint -> {out_dir / 'dino_dir_best.pth'} (best_score={best_score:.2f}°)", flush=True)


if __name__ == "__main__":
    main()
