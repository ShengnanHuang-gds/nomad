"""Fine-tune last DINOv2 blocks + PairTokenHead from raw images (not frozen cache).

4060-friendly default: unfreeze last 2 ViT blocks (~3.5M) + head, bf16, batch 16.
Init head from a turnhard-style endpoint checkpoint. Saves dino + head together so
Locked eval can re-encode with the fine-tuned backbone.

Run from train/:
    python -u train_goal_dino_ft.py --init .../dino_dir_best.pth --context 2 --epochs 6
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pickle
import time

import cv2  # noqa: F401 — before torch on Windows
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm

from cache_dino_features import IMAGENET_MEAN, IMAGENET_STD
from eval_by_distance import load_config
from train_goal_dino import (
    CACHE_DIR,
    DFT_VAL_LIST,
    TURN90_DEG,
    build_pairs,
    draw,
    go_stanford_meters_per_unit,
    load_cache,
    load_head_checkpoint,
)
from train_goal_dir import FAR_STEPS, cos_error, direction_loss, log_i0
from yaw_traj import path_tensor_from_out
from vint_train.data.data_utils import IMAGE_ASPECT_RATIO, get_data_path
from vint_train.models.nomad.pair_token_head import PairTokenHead

DINO_HUB = "dinov2_vits14_reg"
DINO_SIZE = (224, 168)  # W, H
DINO_POOL = 2


def load_dino(device, unfreeze_blocks=2):
    model = torch.hub.load(
        "facebookresearch/dinov2", DINO_HUB, trust_repo=True, skip_validation=True
    )
    model = model.to(device)
    for p in model.parameters():
        p.requires_grad_(False)
    n = max(0, int(unfreeze_blocks))
    if n > 0:
        for blk in model.blocks[-n:]:
            for p in blk.parameters():
                p.requires_grad_(True)
        for p in model.norm.parameters():
            p.requires_grad_(True)
    return model


def dino_tokens(model, x, pool=DINO_POOL):
    """Differentiable CLS + pooled patch tokens (same layout as the frozen cache)."""
    out = model.forward_features(x)
    cls = out["x_norm_clstoken"][:, None]
    patches = out["x_norm_patchtokens"]
    b, _n, d = patches.shape
    gh, gw = x.shape[2] // 14, x.shape[3] // 14
    grid = patches.transpose(1, 2).reshape(b, d, gh, gw)
    grid = F.avg_pool2d(grid, pool).flatten(2).transpose(1, 2)
    return torch.cat([cls, grid], dim=1)


def preprocess_image(path, size=DINO_SIZE, flip=False):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w > h:
        img = img.crop(
            (
                (w - int(h * IMAGE_ASPECT_RATIO)) // 2,
                0,
                (w + int(h * IMAGE_ASPECT_RATIO)) // 2,
                h,
            )
        )
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img = img.resize(size, Image.BICUBIC)
    x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
    mean = torch.tensor(IMAGENET_MEAN).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD).view(3, 1, 1)
    return (x - mean) / std


class ImagePairBatches(Dataset):
    """Whole-batch items: raw images for curr/goal/(ctx) + endpoint targets."""

    def __init__(
        self,
        data_folder,
        keys,
        pairs,
        chosen,
        batch_size,
        flip,
        seed,
        context=0,
    ):
        self.data_folder = data_folder
        self.keys = keys
        self.pairs = pairs
        self.batches = [chosen[i : i + batch_size] for i in range(0, len(chosen), batch_size)]
        self.flip = flip
        self.seed = seed
        self.context = context

    def __len__(self):
        return len(self.batches)

    def _load(self, row, flip):
        traj, t = self.keys[int(row)]
        return preprocess_image(get_data_path(self.data_folder, traj, int(t)), flip=flip)

    def __getitem__(self, b):
        idx = self.batches[b]
        n = len(idx)
        mirrored = np.zeros(n, dtype=bool)
        if self.flip:
            mirrored = np.random.default_rng((self.seed, b)).random(n) < 0.5
        curr = torch.stack(
            [self._load(self.pairs["curr"][i], mirrored[j]) for j, i in enumerate(idx)]
        )
        goal = torch.stack(
            [self._load(self.pairs["goal"][i], mirrored[j]) for j, i in enumerate(idx)]
        )
        target = self.pairs["target"][idx].copy()
        target[mirrored, 1] *= -1.0
        steps = self.pairs["steps"][idx]
        out = [
            curr,
            goal,
            torch.from_numpy(target),
            torch.from_numpy(steps),
        ]
        if self.context > 0:
            ctx_rows = self.pairs["ctx"][idx]
            ctx = []
            for j in range(self.context):
                ctx.append(
                    torch.stack(
                        [
                            self._load(ctx_rows[k, j], mirrored[k])
                            for k in range(n)
                        ]
                    )
                )
            out.append(torch.stack(ctx, dim=1))
        if "winding" in self.pairs:
            out.append(torch.from_numpy(self.pairs["winding"][idx].astype(np.float32)))
        if "turn_strict" in self.pairs:
            out.append(torch.from_numpy(self.pairs["turn_strict"][idx].astype(np.float32)))
        if "target_path" in self.pairs:
            path = self.pairs["target_path"][idx].copy()
            path[mirrored, :, 1] *= -1.0
            out.append(torch.from_numpy(path))
        return tuple(out)


def parse_image_batch(batch, device):
    curr_img, goal_img, target, steps = batch[0], batch[1], batch[2], batch[3]
    ctx_img = winding_t = turn_strict_t = target_path = None
    for t in batch[4:]:
        if t.ndim == 5:
            ctx_img = t
        elif t.ndim == 3 and t.shape[-1] == 2:
            target_path = t
        elif t.ndim == 1:
            if winding_t is None:
                winding_t = t
            else:
                turn_strict_t = t
    return (
        curr_img.to(device, non_blocking=True),
        goal_img.to(device, non_blocking=True),
        target.to(device),
        steps.to(device),
        None if ctx_img is None else ctx_img.to(device, non_blocking=True),
        None if winding_t is None else winding_t.to(device, non_blocking=True),
        None if turn_strict_t is None else turn_strict_t.to(device, non_blocking=True),
        None if target_path is None else target_path.to(device, non_blocking=True).float(),
    )


def encode_pair(dino, curr_img, goal_img, ctx_img=None):
    parts = [curr_img, goal_img]
    if ctx_img is not None:
        for j in range(ctx_img.shape[1]):
            parts.append(ctx_img[:, j])
    stacked = torch.cat(parts, dim=0)
    tok = dino_tokens(dino, stacked).float()
    chunks = tok.chunk(len(parts), dim=0)
    curr, goal = chunks[0], chunks[1]
    ctx = None
    if ctx_img is not None:
        ctx = torch.stack(list(chunks[2:]), dim=1)
    return curr, goal, ctx


def run_epoch(
    dino,
    head,
    batches,
    device,
    optimizer=None,
    scheduler=None,
    use_nll=True,
    desc="",
    hard_bearing_deg=0.0,
    hard_weight=1.0,
    hard_far_only=True,
    turn_winding_deg=0.0,
    turn_weight=1.0,
    turn_strict_weight=0.0,
    curvature_q=(None, None),
    curvature_weights=(1.0, 1.5, 3.0),
    accum=1,
    path_lambda=0.0,
    path_smooth_lambda=0.0,
    freeze_dir=False,
    meters_per_unit=0.12,
):
    training = optimizer is not None
    head.train(training)
    dino.train(training)
    errors, far, loss_sum, nll_sum, count = [], [], 0.0, 0.0, 0
    windings = []
    path_ades = []
    hard_count = 0
    if training:
        optimizer.zero_grad(set_to_none=True)
    step_i = 0
    with torch.set_grad_enabled(training):
        for batch in tqdm(batches, desc=desc, leave=False):
            (
                curr_img,
                goal_img,
                target,
                steps_dev,
                ctx_img,
                winding_t,
                turn_strict_t,
                target_path,
            ) = parse_image_batch(batch, device)
            weight = steps_dev.float() / FAR_STEPS
            if training and turn_strict_weight > 1.0 and turn_strict_t is not None:
                weight = weight * torch.where(turn_strict_t > 0.5, turn_strict_weight, 1.0)
            if (
                training
                and turn_winding_deg > 0.0
                and turn_weight != 1.0
                and winding_t is not None
            ):
                weight = weight * torch.where(winding_t >= turn_winding_deg, turn_weight, 1.0)
            if training and curvature_q[0] is not None and winding_t is not None:
                q1, q2 = curvature_q
                w_low, w_mid, w_high = curvature_weights
                tier = torch.where(
                    winding_t >= q2,
                    torch.full_like(winding_t, w_high),
                    torch.where(
                        winding_t >= q1,
                        torch.full_like(winding_t, w_mid),
                        torch.full_like(winding_t, w_low),
                    ),
                )
                weight = weight * tier
            if hard_bearing_deg > 0.0 and hard_weight != 1.0:
                bearing_abs = torch.rad2deg(torch.atan2(target[:, 1], target[:, 0])).abs()
                hard = bearing_abs > hard_bearing_deg
                if hard_far_only:
                    hard = hard & (steps_dev >= FAR_STEPS)
                weight = weight * torch.where(hard, hard_weight, 1.0)
                hard_count += int(hard.sum().item())
            with torch.autocast("cuda", dtype=torch.bfloat16):
                curr, goal, ctx = encode_pair(dino, curr_img, goal_img, ctx_img)
                out = head(curr, goal, ctx)
                direction, kappa = out[0].float(), out[1].float()
                dir_loss, cos_err = direction_loss(direction, kappa, target, weight, use_nll)
                loss = torch.zeros((), device=device, dtype=dir_loss.dtype)
                if training and not freeze_dir:
                    loss = loss + dir_loss
                elif not training:
                    loss = loss + dir_loss
                path_pred = path_tensor_from_out(head, out)
                if path_pred is not None and target_path is not None:
                    pred_xy = path_pred.float()
                    tgt_xy = target_path.float()
                    path_ade_cm = pred_xy.sub(tgt_xy).norm(dim=-1).mean(dim=-1) * float(meters_per_unit) * 100.0
                    path_ades.append(path_ade_cm.detach().cpu().numpy())
                    if training and path_lambda > 0.0:
                        path_l1 = torch.nn.functional.smooth_l1_loss(
                            pred_xy, tgt_xy, reduction="none"
                        ).mean(dim=(1, 2))
                        loss = loss + path_lambda * (path_l1 * weight).mean()
                        if path_smooth_lambda > 0.0 and pred_xy.shape[1] >= 3:
                            d2 = pred_xy[:, 2:] - 2.0 * pred_xy[:, 1:-1] + pred_xy[:, :-2]
                            loss = loss + path_smooth_lambda * (d2.pow(2).mean(dim=(1, 2)) * weight).mean()
            if training:
                (loss / accum).backward()
                step_i += 1
                if step_i % accum == 0:
                    torch.nn.utils.clip_grad_norm_(
                        [p for p in list(dino.parameters()) + list(head.parameters()) if p.requires_grad],
                        1.0,
                    )
                    optimizer.step()
                    scheduler.step()
                    optimizer.zero_grad(set_to_none=True)
            cos_err = cos_err.detach()
            nll_sum += (-kappa.detach() * cos_err + log_i0(kappa.detach())).sum().item()
            errors.append(torch.rad2deg(torch.acos(cos_err.clamp(-1.0, 1.0))).cpu().numpy())
            far.append((steps_dev >= FAR_STEPS).cpu().numpy())
            if winding_t is not None:
                windings.append(winding_t.detach().cpu().numpy())
            loss_sum += loss.item() * len(steps_dev)
            count += len(steps_dev)
    if training and step_i % accum != 0:
        torch.nn.utils.clip_grad_norm_(
            [p for p in list(dino.parameters()) + list(head.parameters()) if p.requires_grad],
            1.0,
        )
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad(set_to_none=True)
    errors, far = np.concatenate(errors), np.concatenate(far)
    out_metrics = {
        "loss": loss_sum / max(count, 1),
        "median_deg": float(np.median(errors)),
        "p90_deg": float(np.percentile(errors, 90)),
        "far_median_deg": float(np.median(errors[far])),
        "far_mean_deg": float(errors[far].mean()),
        "vm_nll": nll_sum / max(count, 1),
        "samples": count,
    }
    if windings:
        wind = np.concatenate(windings)
        turn = wind >= TURN90_DEG
        out_metrics["turn90_n"] = int(turn.sum())
        if turn.any():
            out_metrics["turn90_median_deg"] = float(np.median(errors[turn]))
            out_metrics["turn90_p90_deg"] = float(np.percentile(errors[turn], 90))
    if hard_bearing_deg > 0.0 and hard_weight != 1.0 and count > 0:
        out_metrics["hard_frac"] = hard_count / count
    if path_ades:
        pad = np.concatenate(path_ades)
        out_metrics["path_ade_cm"] = float(pad.mean())
        out_metrics["far_path_ade_cm"] = float(pad[far].mean()) if far.any() else float(pad.mean())
    return out_metrics


def main():
    parser = argparse.ArgumentParser(description="Fine-tune DINOv2 last blocks + WP head")
    parser.add_argument("--config", default="config/nomad_b40.yaml")
    parser.add_argument("--cache-dir", default=CACHE_DIR)
    parser.add_argument("--val-list", default=DFT_VAL_LIST)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--warmup-epochs", type=int, default=1)
    parser.add_argument("--head-lr", type=float, default=1e-4)
    parser.add_argument("--dino-lr", type=float, default=1e-5)
    parser.add_argument("--weight-decay", type=float, default=0.05)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=8)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--context", type=int, default=2)
    parser.add_argument("--min-goal-m", type=float, default=0.3)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--accum", type=int, default=1)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--max-batches", type=int, default=2500, help="Train batches/epoch (0=all)")
    parser.add_argument("--val-max", type=int, default=1024, help="Val pairs cap")
    parser.add_argument("--run-name", default="nomad_dino_wp_ft_last2")
    parser.add_argument("--init", required=True, help="Endpoint head ckpt (turnhard)")
    parser.add_argument("--unfreeze-blocks", type=int, default=2)
    parser.add_argument("--hard-bearing-deg", type=float, default=30.0)
    parser.add_argument("--hard-weight", type=float, default=2.5)
    parser.add_argument("--hard-far-only", action="store_true", default=True)
    parser.add_argument("--turn-winding-deg", type=float, default=45.0)
    parser.add_argument("--turn-weight", type=float, default=2.0)
    parser.add_argument("--turn-strict-weight", type=float, default=3.0)
    parser.add_argument("--curvature-tiers", default="1,1.5,3")
    parser.add_argument("--select-metric", choices=("far", "all", "path"), default="all")
    parser.add_argument("--no-flip", action="store_true")
    parser.add_argument("--path-steps", type=int, default=0)
    parser.add_argument("--path-lambda", type=float, default=1.0)
    parser.add_argument("--path-smooth-lambda", type=float, default=0.1)
    parser.add_argument("--freeze-dir", action="store_true")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda:0")
    output_dir = os.path.join(
        "logs", "nomad_d", f"{args.run_name}_{time.strftime('%Y_%m_%d_%H_%M_%S')}"
    )
    os.makedirs(output_dir, exist_ok=True)
    print(f"output: {os.path.abspath(output_dir)}", flush=True)

    config = load_config(args.config)
    data_folder = config["datasets"]["go_stanford"]["data_folder"]
    cache_path, rows, meta = load_cache(args.cache_dir, "train")
    with open(os.path.join(cache_path, "keys.pkl"), "rb") as f:
        keys = pickle.load(f)
    with open(args.val_list) as f:
        val_trajs = {line.strip() for line in f if line.strip()}

    curvature_weights = tuple(float(x) for x in args.curvature_tiers.split(","))
    if len(curvature_weights) != 3:
        raise ValueError("--curvature-tiers needs 3 weights")

    path_steps = int(args.path_steps)
    train_pairs = build_pairs(
        config,
        "train",
        rows,
        lambda t: t not in val_trajs,
        args.min_goal_m,
        args.context,
        "endpoint",
        path_steps=path_steps,
    )
    val_pairs = build_pairs(
        config,
        "train",
        rows,
        lambda t: t in val_trajs,
        args.min_goal_m,
        args.context,
        "endpoint",
        path_steps=path_steps,
    )
    frame_w = train_pairs["winding"][train_pairs["starts"]]
    q1, q2 = np.percentile(frame_w, [33.333, 66.667])
    curvature_q = (float(q1), float(q2))
    print(
        f"curvature tiers w={curvature_weights} | tertiles {q1:.1f},{q2:.1f} | "
        f"frames train {len(train_pairs['starts'])} val {len(val_pairs['starts'])}",
        flush=True,
    )

    dino = load_dino(device, args.unfreeze_blocks)
    n_tokens = 1 + (DINO_SIZE[1] // 14 // DINO_POOL) * (DINO_SIZE[0] // 14 // DINO_POOL)
    head = PairTokenHead(
        meta["dim"],
        n_tokens,
        args.width,
        args.layers,
        args.heads,
        args.dropout,
        args.context,
        path_steps=path_steps,
    ).to(device)
    ckpt = torch.load(args.init, map_location="cpu", weights_only=False)
    skipped = load_head_checkpoint(head, ckpt["head"])
    dino_msg = "hub"
    if "dino" in ckpt:
        missing, unexpected = dino.load_state_dict(ckpt["dino"], strict=False)
        dino_msg = f"ckpt dino miss={len(missing)} unexp={len(unexpected)}"
    print(
        f"init head {args.init} ep {ckpt.get('epoch')} skipped={skipped} | dino {dino_msg} | "
        f"unfreeze last {args.unfreeze_blocks} blocks "
        f"({sum(p.numel() for p in dino.parameters() if p.requires_grad)/1e6:.2f}M dino + "
        f"{sum(p.numel() for p in head.parameters())/1e6:.2f}M head)",
        flush=True,
    )

    flip = not args.no_flip
    val_chosen = draw(val_pairs, np.random.default_rng(1234))[: args.val_max]
    val_ds = ImagePairBatches(
        data_folder, keys, val_pairs, val_chosen, min(64, args.batch_size), False, 0, args.context
    )
    val_loader = DataLoader(val_ds, batch_size=None, shuffle=False, num_workers=args.num_workers)

    dino_params = [p for p in dino.parameters() if p.requires_grad]
    if args.freeze_dir:
        frozen, path_params, enc_params = [], [], []
        for name, p in head.named_parameters():
            if name.startswith("out") or name.startswith("sector") or name.startswith("yaw_aux"):
                p.requires_grad_(False)
                frozen.append(name)
            elif "path_head" in name or "path_res" in name:
                path_params.append(p)
            else:
                enc_params.append(p)
        groups = [{"params": dino_params, "lr": args.dino_lr}]
        if path_params:
            groups.append({"params": path_params, "lr": args.head_lr})
        if enc_params:
            groups.append({"params": enc_params, "lr": min(args.head_lr, 1e-4)})
        optimizer = torch.optim.AdamW(groups, weight_decay=args.weight_decay)
        print(f"freeze_dir: frozen {len(frozen)} | dino lr={args.dino_lr:.3e} head lr={args.head_lr:.3e}", flush=True)
    else:
        optimizer = torch.optim.AdamW(
            [
                {"params": head.parameters(), "lr": args.head_lr},
                {"params": dino_params, "lr": args.dino_lr},
            ],
            weight_decay=args.weight_decay,
        )
    steps_per_epoch = math.ceil(len(train_pairs["starts"]) / args.batch_size)
    if args.max_batches > 0:
        steps_per_epoch = min(steps_per_epoch, args.max_batches)
    total = max(1, (steps_per_epoch * args.epochs + args.accum - 1) // args.accum)
    warm = max(1, steps_per_epoch // args.accum)
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer,
        lambda s: (s + 1) / warm
        if s < warm
        else 0.5 * (1.0 + math.cos(math.pi * (s - warm) / max(1, total - warm))),
    )

    hard_kw = dict(
        hard_bearing_deg=args.hard_bearing_deg,
        hard_weight=args.hard_weight,
        hard_far_only=args.hard_far_only,
        turn_winding_deg=args.turn_winding_deg,
        turn_weight=args.turn_weight,
        turn_strict_weight=args.turn_strict_weight,
        curvature_q=curvature_q,
        curvature_weights=curvature_weights,
        accum=args.accum,
        path_lambda=(args.path_lambda if path_steps > 0 else 0.0),
        path_smooth_lambda=(args.path_smooth_lambda if path_steps > 0 else 0.0),
        freeze_dir=bool(args.freeze_dir),
        meters_per_unit=go_stanford_meters_per_unit(config),
    )
    val_kw = dict(hard_kw)
    val_kw.update(
        turn_winding_deg=0.0,
        turn_weight=1.0,
        turn_strict_weight=0.0,
        curvature_q=(None, None),
        accum=1,
        path_lambda=0.0,
        path_smooth_lambda=0.0,
    )

    if args.select_metric == "path":
        select_key = "far_path_ade_cm"
    elif args.select_metric == "all":
        select_key = "median_deg"
    else:
        select_key = "far_median_deg"
    best = math.inf
    log_rows = []
    for epoch in range(args.epochs):
        t0 = time.time()
        use_nll = epoch >= args.warmup_epochs
        chosen = rng.permutation(draw(train_pairs, rng))[: steps_per_epoch * args.batch_size]
        train_ds = ImagePairBatches(
            data_folder, keys, train_pairs, chosen, args.batch_size, flip, args.seed + epoch, args.context
        )
        train_loader = DataLoader(
            train_ds, batch_size=None, shuffle=False, num_workers=args.num_workers
        )
        stage = "vm-nll" if use_nll else "1-cos"
        train = run_epoch(
            dino, head, train_loader, device, optimizer, scheduler, use_nll, f"epoch {epoch} ({stage})", **hard_kw
        )
        val = run_epoch(dino, head, val_loader, device, use_nll=True, desc="val", **val_kw)
        state = {
            "epoch": epoch,
            "head": head.state_dict(),
            "dino": dino.state_dict(),
            "args": vars(args),
            "meta": {
                **meta,
                "model": DINO_HUB,
                "width": DINO_SIZE[0],
                "height": DINO_SIZE[1],
                "pool": DINO_POOL,
                "tokens": n_tokens,
                "dim": int(dino.embed_dim),
                "unfreeze_blocks": args.unfreeze_blocks,
                "ft": True,
            },
            **val,
        }
        torch.save(state, os.path.join(output_dir, "dino_dir_last.pth"))
        selected = val[select_key] < best
        if selected:
            best = val[select_key]
            torch.save(state, os.path.join(output_dir, "dino_dir_best.pth"))
        row = {
            "epoch": epoch,
            "stage": stage,
            **{f"train_{k}": v for k, v in train.items()},
            **{f"val_{k}": v for k, v in val.items()},
            "best": selected,
            "minutes": (time.time() - t0) / 60,
        }
        log_rows.append(row)
        with open(os.path.join(output_dir, "train_log.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row.keys()))
            w.writeheader()
            w.writerows(log_rows)
        turn_msg = ""
        if "turn90_median_deg" in val:
            turn_msg = f" | turn90 {val['turn90_median_deg']:.2f}/{val['turn90_p90_deg']:.2f}"
        path_msg = ""
        if "path_ade_cm" in val:
            path_msg = (
                f" | path ADE {val['path_ade_cm']:.1f}/{val.get('far_path_ade_cm', float('nan')):.1f} cm"
            )
        print(
            f"[epoch {epoch} {stage}] median train {train['median_deg']:.1f} / val {val['median_deg']:.1f} | "
            f"far train {train['far_median_deg']:.1f} / val {val['far_median_deg']:.1f} deg | "
            f"val NLL {val['vm_nll']:.3f}{turn_msg}{path_msg}{' | best' if selected else ''} | "
            f"{row['minutes']:.1f} min",
            flush=True,
        )
    print(f"Best val {select_key} {best:.2f} -> {os.path.join(output_dir, 'dino_dir_best.pth')}", flush=True)
    with open(os.path.join(output_dir, "run_meta.json"), "w", encoding="utf-8") as f:
        json.dump({"output_dir": output_dir, "best": best, "select_key": select_key, "args": vars(args)}, f, indent=2)


if __name__ == "__main__":
    main()
