"""Receding rollout to the far goal on Locked 1000.

Each cycle: predict 8 waypoints, execute 1-2, take the next GT frame's
image, repeat until the recorded (goal - start) step budget is used.
Success = pose within --success-m of the goal pose.
--pose-mode snap: stay on the recorded tape. GT-exec advances t+k.
Models rotate the executed waypoint by the dataset yaw at the current
frame, then snap to the nearest recorded frame (image, xy, yaw).

Three stacks share the same images:
  B            goal-image NoMaD, no position cond
  E-far        E-oracle + far DINO dir * B distance  (direction head only)
  E-path       pathact8 E-dino blend_path / wp_poly   (near arc + far xy)

GT-exec is a protocol check: execute dataset 8-step labels the same way.
"""

from __future__ import annotations

import argparse
import io
import csv
import os

import cv2  # noqa: F401 — before torch on Windows
import numpy as np
import torch
from PIL import Image
from tqdm import tqdm

from cache_dino_features import IMAGENET_MEAN, IMAGENET_STD, tokens as dino_tokens
from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_d_direct import E_CHECKPOINT
from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
from eval_goal_head import B_CHECKPOINT, make_split_dataset, meters_per_unit, normalize_images, write_csv
from eval_position_noise import diffuse, encode_cond, load_model
from infer_kappa_blend import DINO_HUB, DINO_POOL, DINO_SIZE
from train_e_dino import DINO_BEST, build_blend_path, load_dino_head
from vint_train.data.data_utils import IMAGE_ASPECT_RATIO, get_data_path, to_local_coords
from vint_train.training.train_utils import append_goal_pos
from yaw_traj import wp_direction_from_head

SET_NAMES = ("all", "turn 0.30m/45deg", "B masked spread")
WP_PATHACT8 = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"
E_PATH_DIR = "logs/nomad/nomad_e_ft_pathact8"
E_PATH_CKPT = "ema_latest.pth"


def wrap_rad(a):
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def last_existing_frame(data_folder, traj_name, npos):
    for tt in range(int(npos) - 1, -1, -1):
        if os.path.isfile(get_data_path(data_folder, traj_name, tt)):
            return tt
    return 0


def nearest_idx(pos, wx, wy, last_idx, look_back=2, look_ahead=16):
    n = len(pos)
    lo = max(0, int(last_idx) - look_back)
    hi = min(n, int(last_idx) + look_ahead + 1)
    d2 = (pos[lo:hi, 0] - wx) ** 2 + (pos[lo:hi, 1] - wy) ** 2
    return lo + int(np.argmin(d2))


def traj_xyyaw(traj, t):
    t = int(np.clip(t, 0, len(traj["position"]) - 1))
    xy = np.asarray(traj["position"][t], np.float64).reshape(-1)[:2]
    yaw = float(np.asarray(traj["yaw"][t]).reshape(-1)[0])
    return float(xy[0]), float(xy[1]), yaw


def final_goal_pos_units(wx, wy, yaw, gx, gy, dataset) -> np.ndarray:
    """Relative position of final goal G in current robot frame (dataset units)."""
    gpos = np.asarray([gx, gy], dtype=np.float64).reshape(2)
    curr = np.asarray([wx, wy], dtype=np.float64).reshape(2)
    local = to_local_coords(gpos, curr, float(yaw)).reshape(2)
    if getattr(dataset, "normalize", False):
        scale = float(dataset.data_config["metric_waypoint_spacing"] * dataset.waypoint_spacing)
        local = local / scale
    return local.astype(np.float32)


def integrate_pose(wx, wy, yaw, xy_units, meters, n_exec):
    """xy_units [T, 2] robot-frame cumulative waypoints in dataset units."""
    k = max(1, min(int(n_exec), xy_units.shape[0]))
    local = xy_units[k - 1] * meters
    c, s = np.cos(yaw), np.sin(yaw)
    nwx = wx + local[0] * c - local[1] * s
    nwy = wy + local[0] * s + local[1] * c
    if k >= 2:
        d = xy_units[k - 1] - xy_units[k - 2]
        dyaw = np.arctan2(d[1], d[0])
    else:
        dyaw = np.arctan2(xy_units[0, 1], xy_units[0, 0])
    return nwx, nwy, wrap_rad(yaw + dyaw)


def tape_step(pos, yaw_arr, t, n_exec, last, g, spacing=1):
    """Advance along the recorded trajectory by n_exec action steps."""
    step = max(1, int(n_exec)) * max(1, int(spacing))
    nxt = int(min(int(t) + step, last, g, len(pos) - 1))
    nxt = max(0, nxt)
    return nxt, float(pos[nxt, 0]), float(pos[nxt, 1]), float(yaw_arr[nxt])


def snap_step(pos, yaw_arr, t, xy_units, meters, n_exec, last, g):
    """Dataset yaw at t, predicted displacement, snap to nearest tape frame."""
    k = max(1, min(int(n_exec), xy_units.shape[0]))
    t = int(np.clip(t, 0, len(pos) - 1))
    yaw = float(yaw_arr[t])
    local = xy_units[k - 1] * meters
    c, s = np.cos(yaw), np.sin(yaw)
    nwx = float(pos[t, 0] + local[0] * c - local[1] * s)
    nwy = float(pos[t, 1] + local[0] * s + local[1] * c)
    nxt = nearest_idx(pos, nwx, nwy, t, look_back=2, look_ahead=max(16, k * 12))
    nxt = int(np.clip(nxt, 0, min(last, g, len(pos) - 1)))
    return nxt, float(pos[nxt, 0]), float(pos[nxt, 1]), float(yaw_arr[nxt])


class LiveDino:
    def __init__(self, device, half=True):
        self.device = device
        self.half = half
        self.model = torch.hub.load(
            "facebookresearch/dinov2", DINO_HUB, trust_repo=True, skip_validation=True
        )
        self.model = self.model.to(device).eval()
        if half:
            self.model = self.model.half()
        for p in self.model.parameters():
            p.requires_grad_(False)
        self.mean = torch.tensor(IMAGENET_MEAN, device=device).view(1, 3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD, device=device).view(1, 3, 1, 1)
        self.cache = {}
        self.data_folder = None
        self.dataset_ref = None

    def _preprocess(self, images):
        xs = []
        for img in images:
            img = img.convert("RGB")
            w, h = img.size
            if w > h:
                img = img.crop(
                    ((w - int(h * IMAGE_ASPECT_RATIO)) // 2, 0, (w + int(h * IMAGE_ASPECT_RATIO)) // 2, h)
                )
            img = img.resize(DINO_SIZE, Image.BICUBIC)
            x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
            xs.append(x)
        batch = torch.stack(xs, dim=0).to(self.device)
        batch = (batch - self.mean) / self.std
        if self.half:
            batch = batch.half()
        return batch

    @torch.no_grad()
    def encode_keys(self, data_folder, keys, batch_size=64, dataset=None):
        self.data_folder = data_folder
        if dataset is not None:
            self.dataset_ref = dataset
        missing = []
        seen = set()
        for k in keys:
            if k not in self.cache and k not in seen:
                missing.append(k)
                seen.add(k)
        for start in range(0, len(missing), batch_size):
            chunk = missing[start : start + batch_size]
            images = [self._open_pil(data_folder, n, t, dataset) for n, t in chunk]
            feat = dino_tokens(self.model, self._preprocess(images), DINO_POOL).float().cpu()
            for i, key in enumerate(chunk):
                self.cache[key] = feat[i]

    def _open_pil(self, data_folder, n, t, dataset=None):
        t = int(t)
        for tt in range(t, max(-1, t - 64), -1):
            path = get_data_path(data_folder, n, tt)
            if os.path.isfile(path):
                return Image.open(path).convert("RGB")
            if dataset is not None and getattr(dataset, "_image_cache", None) is not None:
                with dataset._image_cache.begin() as txn:
                    buf = txn.get(path.encode())
                if buf is not None:
                    return Image.open(io.BytesIO(bytes(buf))).convert("RGB")
        raise FileNotFoundError(get_data_path(data_folder, n, t))

    def get(self, keys, device):
        miss = [k for k in keys if k not in self.cache]
        if miss:
            if self.data_folder is None:
                raise RuntimeError("LiveDino.get before encode_keys")
            self.encode_keys(self.data_folder, miss, dataset=self.dataset_ref)
        return torch.stack([self.cache[k] for k in keys], dim=0).to(device).float()


@torch.no_grad()
def cond_pos_for(
    kind,
    loc_model,
    dino_head,
    wp_head,
    batch_obs,
    batch_goal,
    curr_tok,
    goal_tok,
    ctx_tok,
    pos_dim,
    meters,
    device,
    vit_goal_mask: int = 0,
):
    if kind == "B":
        return None
    goal_mask = torch.full((batch_obs.shape[0],), vit_goal_mask, dtype=torch.long, device=device)
    cond = loc_model("vision_encoder", obs_img=batch_obs, goal_img=batch_goal, input_goal_mask=goal_mask)
    steps = loc_model("dist_pred_net", obsgoal_cond=cond).squeeze(-1).clamp(min=0.0)
    direction, kappa = dino_head(curr_tok, goal_tok)[:2]
    mu = direction * steps.unsqueeze(-1)
    if kind == "E-far":
        return mu
    w_out = wp_head(curr_tok, goal_tok, ctx_tok)
    w_dir, w_k = wp_direction_from_head(wp_head, w_out, "auto")
    path_flat = build_blend_path(
        w_dir,
        pos_dim,
        path_gate="none",
        kappa=kappa,
        w_k=w_k,
        wp_scale=1.0,
        wp_out=w_out,
        wp_head=wp_head,
        path_source="wp_poly",
        meters_per_unit=meters,
        path_units="dataset",
    )
    out = torch.cat([mu, path_flat], dim=-1)
    if out.shape[-1] != pos_dim:
        raise ValueError(f"E-path cond width {out.shape[-1]} != {pos_dim}")
    return out


@torch.no_grad()
def predict_xy(
    model,
    scheduler,
    batch_obs,
    batch_goal,
    pos,
    pos_dim,
    num_samples,
    device,
    horizon,
    vit_goal_mask: int = 0,
    pos_append_mask: int | None = None,
):
    cond, mask = encode_cond(model, batch_obs, batch_goal, vit_goal_mask, device)
    if pos_dim > 0:
        if pos is None:
            raise ValueError("pos_dim>0 needs cond pos")
        am = mask if pos_append_mask is None else torch.full_like(mask, int(pos_append_mask))
        cond = append_goal_pos(cond, pos, am)
    noise = torch.randn((batch_obs.shape[0] * num_samples, horizon, 2), device=device)
    pred = diffuse(model, scheduler, cond, noise, num_samples, device)
    return pred.mean(dim=1)[..., :2].detach().cpu().numpy()


def pct(x, q):
    x = np.asarray(x, dtype=np.float64)
    if len(x) == 0:
        return float("nan")
    return float(np.percentile(x, q))


def summarize(name, dist, init, sets, thresh):
    rows = []
    print(f"\n[{name}]")
    print(f"{'set':<22}{'n':>6}{'succ@0.5':>10}{'succ@1.0':>10}{'med m':>8}{'p25':>7}{'p75':>7}{'med/init':>10}")
    for set_name in SET_NAMES:
        if set_name not in sets:
            continue
        idx = np.flatnonzero(sets[set_name])
        if len(idx) == 0:
            continue
        d = dist[idx]
        s05 = float((d < thresh).mean())
        s10 = float((d < 1.0).mean())
        ratio = d / np.maximum(init[idx], 1e-6)
        print(
            f"{set_name:<22}{len(idx):6d}{100 * s05:9.1f}%{100 * s10:9.1f}%"
            f"{np.median(d):8.2f}{pct(d, 25):7.2f}{pct(d, 75):7.2f}{np.median(ratio):10.2f}"
        )
        rows.append(
            {
                "model": name,
                "frames": set_name,
                "n": int(len(idx)),
                "succ_0_5": s05,
                "succ_1_0": s10,
                "med_remain_m": float(np.median(d)),
                "p25_remain_m": pct(d, 25),
                "p75_remain_m": pct(d, 75),
                "mean_remain_m": float(d.mean()),
                "med_remain_over_init": float(np.median(ratio)),
                "med_init_m": float(np.median(init[idx])),
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description="Receding rollout to far goal on Locked 1000")
    parser.add_argument("--config-b", default="config/nomad_b40.yaml")
    parser.add_argument("--config-e-oracle", default="config/nomad_e_oracle.yaml")
    parser.add_argument("--config-e-dino", default="config/nomad_e_dino_path.yaml")
    parser.add_argument("--checkpoint-b", default=B_CHECKPOINT)
    parser.add_argument("--checkpoint-e-oracle", default=E_CHECKPOINT)
    parser.add_argument("--run-dir", default=E_PATH_DIR)
    parser.add_argument("--checkpoint", default=E_PATH_CKPT)
    parser.add_argument("--dino-head", default=DINO_BEST)
    parser.add_argument("--wp-head", default=WP_PATHACT8)
    parser.add_argument("--frames", default=PAIRED_FRAMES)
    parser.add_argument("--spread", default=SPREAD_NPZ)
    parser.add_argument("--exec-steps", type=int, default=2)
    parser.add_argument("--success-m", type=float, default=0.5)
    parser.add_argument("--num-samples", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--dino-batch", type=int, default=64)
    parser.add_argument("--n", type=int, default=0, help="0 = all Locked frames in --goal-group")
    parser.add_argument("--goal-group", default="20-40", choices=("4-8", "9-19", "20-40"))
    parser.add_argument("--dest-mode", default="sampled", choices=("sampled", "traj_end"))
    parser.add_argument("--max-ahead", type=int, default=0, help="traj_end: cap destination at t+max_ahead; 0=true end")
    parser.add_argument("--models", default="B,E-far,E-path", help="comma list among B,E-far,E-path")
    parser.add_argument("--budget-scale", type=float, default=1.0, help="walk up to scale*(goal-start) steps")
    parser.add_argument(
        "--goal-frame",
        default="fixed",
        choices=("fixed", "next"),
        help="fixed: goal image/tokens at destination g. next: subgoal at t+goal-next-steps (capped at g).",
    )
    parser.add_argument(
        "--goal-next-steps",
        type=int,
        default=8,
        help="When --goal-frame next, goal frame index = t + this many action steps (x waypoint_spacing).",
    )
    parser.add_argument(
        "--dino-goal-frame",
        default="fixed",
        choices=("fixed", "next", "follow"),
        help="DINO goal tokens for pos cond. follow = same as --goal-frame.",
    )
    parser.add_argument(
        "--vit-goal",
        default="visible",
        choices=("visible", "masked"),
        help="masked: hide goal image in ViNT (embedding-only when E pos cond is on).",
    )
    parser.add_argument(
        "--cond-mode",
        default="legacy",
        choices=("legacy", "final_rel", "next_goal_context"),
        help=(
            "final_rel: append GT relative pos to fixed final G each step, goal image masked; "
            "next_goal_context: ViNT obs+next subgoal image, no appended pos (use B). "
            "legacy: --goal-frame / --vit-goal / E-path deploy as before."
        ),
    )
    parser.add_argument("--obs-mode", default="time", choices=("time", "nearest"))
    parser.add_argument("--yaw-mode", default="integrate", choices=("integrate", "nearest"))
    parser.add_argument(
        "--pose-mode",
        default="integrate",
        choices=("integrate", "snap"),
        help="integrate: accumulate xy/yaw. snap: stay on recorded tape (GT = t+k; models snap nearest).",
    )
    parser.add_argument("--success-any", action="store_true", help="success if ever within --success-m")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default="logs/revalidation/roll_to_goal")
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(args.seed)
    if device.type == "cuda":
        torch.cuda.manual_seed_all(args.seed)

    config_b = load_config(args.config_b)
    config_eo = load_config(args.config_e_oracle)
    config_ed = load_config(args.config_e_dino)
    pos_dim = int(config_ed.get("goal_pos_dim", 18))
    dataset = make_split_dataset(config_b, "test")
    meters = meters_per_unit(dataset)
    spacing = int(dataset.waypoint_spacing)
    horizon = int(dataset.len_traj_pred)
    moments = load_paired_frames(args.frames)
    sets_full, _lat, _yaw = frame_sets(dataset, moments, meters, args.spread)
    if args.dest_mode == "sampled":
        items = [(name, t, [g[4] for g in goals if g[0] == args.goal_group][0]) for name, t, goals in moments]
    else:
        seen = set()
        items = []
        for name, t, _goals in moments:
            key = (name, t)
            if key in seen:
                continue
            seen.add(key)
            npos = len(dataset._get_trajectory(name)["position"])
            dest = npos - 1
            while dest > int(t) and not os.path.isfile(get_data_path(dataset.data_folder, name, dest)):
                dest -= 1
            if args.max_ahead > 0:
                dest = min(dest, int(t) + int(args.max_ahead))
            if dest - int(t) < 8:
                continue
            items.append((name, int(t), int(dest)))
    if args.n and args.n < len(items):
        items = items[: args.n]
        sets = {k: v[: args.n] for k, v in sets_full.items()}
    else:
        sets = sets_full
    n = len(items)
    exec_steps = max(1, int(args.exec_steps))
    if args.cond_mode == "final_rel":
        eff_goal_frame = "fixed"
        vit_goal_mask = 1
        dino_goal_mode = "fixed"
    elif args.cond_mode == "next_goal_context":
        eff_goal_frame = "next"
        vit_goal_mask = 0
        dino_goal_mode = "next"
    else:
        eff_goal_frame = args.goal_frame
        vit_goal_mask = 1 if args.vit_goal == "masked" else 0
        dino_goal_mode = args.goal_frame if args.dino_goal_frame == "follow" else args.dino_goal_frame
    goal_next_delta = max(1, int(args.goal_next_steps)) * spacing
    pos_append_mask = 0 if args.cond_mode == "final_rel" else None

    def goal_index(traj_name: str, t: int, g: int, last: int, *, for_dino: bool) -> int:
        mode = dino_goal_mode if for_dino else eff_goal_frame
        if mode == "fixed":
            return int(min(g, last))
        return int(min(t + goal_next_delta, g, last))

    print(
        f"roll-to-goal dest={args.dest_mode} group={args.goal_group} max_ahead={args.max_ahead} n={n} exec={exec_steps} success<{args.success_m:.2f}m "
        f"samples={args.num_samples} meters/unit={meters:.3f} device={device} models={args.models} cond_mode={args.cond_mode} "
        f"goal_frame={eff_goal_frame} dino_goal={dino_goal_mode} vit_goal={'masked' if vit_goal_mask else 'visible'}",
        flush=True,
    )

    want = tuple(x.strip() for x in args.models.split(",") if x.strip() and x.strip().lower() != "none")
    for name in want:
        if name not in ("B", "E-far", "E-path", "E-oracle"):
            raise ValueError(f"unknown model {name}")
    if args.cond_mode == "final_rel" and any(x in want for x in ("B", "E-far", "E-path")):
        raise ValueError("cond_mode=final_rel expects --models E-oracle (GT relative pos to final G)")
    if args.cond_mode == "next_goal_context" and any(x in want for x in ("E-far", "E-path", "E-oracle")):
        raise ValueError("cond_mode=next_goal_context expects --models B (next subgoal image in ViNT)")
    need_e = any(x in want for x in ("E-far", "E-path"))
    need_oracle = "E-oracle" in want
    model_b = sched_b = loc_model = None
    if "B" in want or need_e:
        model_b, sched_b = load_model(config_b, args.checkpoint_b, device)
        loc_model = model_b
    model_eo = sched_eo = model_ed = sched_ed = None
    dino_head = wp_head = live = None
    wp_context = 0
    if "E-far" in want or need_oracle:
        model_eo, sched_eo = load_model(config_eo, args.checkpoint_e_oracle, device)
    if "E-path" in want:
        model_ed, sched_ed = load_model(config_ed, os.path.join(args.run_dir, args.checkpoint), device)
    if need_e:
        dino_head, _meta = load_dino_head(args.dino_head, device)
        wp_head, _wp_meta = load_dino_head(args.wp_head, device)
        wp_context = max(0, int(wp_head.kind.shape[0]) - 2)
        live = LiveDino(device, half=True)

    names = want
    stacks = {}
    if "B" in want:
        stacks["B"] = (model_b, sched_b, 0, "B")
    if "E-far" in want:
        stacks["E-far"] = (model_eo, sched_eo, 2, "E-far")
    if "E-path" in want:
        stacks["E-path"] = (model_ed, sched_ed, pos_dim, "E-path")
    oracle_pos_dim = int(config_eo.get("goal_pos_dim", 2)) if config_eo.get("goal_pos_oracle") else 2
    if "E-oracle" in want:
        stacks["E-oracle"] = (model_eo, sched_eo, oracle_pos_dim, "E-oracle")

    wx = {name: np.zeros(n, np.float64) for name in names}
    wy = {name: np.zeros(n, np.float64) for name in names}
    yaw = {name: np.zeros(n, np.float64) for name in names}
    gx = np.zeros(n, np.float64)
    gy = np.zeros(n, np.float64)
    init = np.zeros(n, np.float64)
    curr_t = np.zeros(n, np.int32)
    curr_t_gt = np.zeros(n, np.int32)
    t_of = {name: np.zeros(n, np.int32) for name in names}
    left = np.zeros(n, np.int32)
    gt_wx = np.zeros(n, np.float64)
    gt_wy = np.zeros(n, np.float64)
    gt_yaw = np.zeros(n, np.float64)

    for i, (traj_name, t0, g) in enumerate(items):
        traj = dataset._get_trajectory(traj_name)
        x0, y0, y0w = traj_xyyaw(traj, t0)
        xg, yg, _ = traj_xyyaw(traj, g)
        for name in names:
            wx[name][i], wy[name][i], yaw[name][i] = x0, y0, y0w
        gt_wx[i], gt_wy[i], gt_yaw[i] = x0, y0, y0w
        gx[i], gy[i] = xg, yg
        init[i] = float(np.hypot(xg - x0, yg - y0) * meters)
        curr_t[i] = int(t0)
        curr_t_gt[i] = int(t0)
        for name in names:
            t_of[name][i] = int(t0)
        frame_span = max(0, int(g) - int(t0))
        action_span = max(0, frame_span // spacing)
        if action_span == 0 and frame_span > 0:
            action_span = 1
        left[i] = max(action_span, int(round(args.budget_scale * action_span)))

    min_dist = {name: init.copy() for name in names}
    min_dist["GT-exec"] = init.copy()
    max_cycles = int(np.ceil(left.max() / float(exec_steps))) if n else 0
    print(
        f"budget action-steps median {np.median(left):.0f} max {left.max()} (frame_span/spacing={spacing}) "
        f"cycles<={max_cycles} scale={args.budget_scale} pose={args.pose_mode} obs={args.obs_mode} "
        f"yaw={args.yaw_mode} success_any={args.success_any}",
        flush=True,
    )
    traj_xy = {}
    traj_yaw = {}
    last_ok = {}

    os.makedirs(args.out, exist_ok=True)
    ckpt_path = os.path.join(args.out, "roll_ckpt.npz")
    start_cycle = 0
    if (not args.no_resume) and os.path.isfile(ckpt_path):
        ck = np.load(ckpt_path, allow_pickle=False)
        saved_names = [x.decode() if isinstance(x, bytes) else str(x) for x in ck["names"].tolist()]
        if saved_names != list(names) or int(ck["n"]) != n:
            print(f"ckpt mismatch names={saved_names} n={ck['n']}, ignore {ckpt_path}", flush=True)
        else:
            start_cycle = int(ck["cycle"]) + 1
            curr_t[:] = ck["curr_t"]
            if "curr_t_gt" in ck.files:
                curr_t_gt[:] = ck["curr_t_gt"]
            else:
                curr_t_gt[:] = ck["curr_t"]
            for name in names:
                key = f"t_{name}"
                t_of[name][:] = ck[key] if key in ck.files else ck["curr_t"]
            left[:] = ck["left"]
            gx[:] = ck["gx"]
            gy[:] = ck["gy"]
            init[:] = ck["init"]
            gt_wx[:] = ck["gt_wx"]
            gt_wy[:] = ck["gt_wy"]
            gt_yaw[:] = ck["gt_yaw"]
            for name in names:
                wx[name][:] = ck[f"wx_{name}"]
                wy[name][:] = ck[f"wy_{name}"]
                yaw[name][:] = ck[f"yaw_{name}"]
                min_dist[name][:] = ck[f"min_{name}"]
            min_dist["GT-exec"][:] = ck["min_GT-exec"]
            print(f"resume {ckpt_path} from cycle {start_cycle}/{max_cycles}", flush=True)

    folder = dataset.data_folder
    for cycle in tqdm(range(start_cycle, max_cycles), desc="roll"):
        active = np.flatnonzero(left > 0)
        if len(active) == 0:
            break
        for i in active:
            traj_name, _t0, g = items[i]
            last = last_ok.get(traj_name)
            if last is None:
                last = last_existing_frame(dataset.data_folder, traj_name, len(dataset._get_trajectory(traj_name)["position"]))
                last_ok[traj_name] = last
            curr_t[i] = int(min(int(curr_t[i]), last, int(g)))
            curr_t_gt[i] = int(min(int(curr_t_gt[i]), last, int(g)))
            for name in names:
                t_of[name][i] = int(min(int(t_of[name][i]), last, int(g)))
        snap = args.pose_mode == "snap"
        if snap:
            for i in active:
                traj_name, _t0, g = items[i]
                if traj_name not in traj_xy:
                    tr = dataset._get_trajectory(traj_name)
                    traj_xy[traj_name] = np.asarray(tr["position"], np.float64).reshape(-1, 2)[:, :2]
                    traj_yaw[traj_name] = np.asarray(tr["yaw"], np.float64).reshape(-1)
        if (not snap) and (args.obs_mode == "nearest" or args.yaw_mode == "nearest"):
            for i in active:
                traj_name, _t0, g = items[i]
                if traj_name not in traj_xy:
                    tr = dataset._get_trajectory(traj_name)
                    traj_xy[traj_name] = np.asarray(tr["position"], np.float64).reshape(-1, 2)[:, :2]
                    traj_yaw[traj_name] = np.asarray(tr["yaw"], np.float64).reshape(-1)
                pos = traj_xy[traj_name]
                # snap using B pose if present else first model; images shared, so use mean of models? use first name
                ref = names[0]
                nxt = nearest_idx(pos, wx[ref][i], wy[ref][i], curr_t[i])
                if args.obs_mode == "nearest":
                    curr_t[i] = int(nxt)
                if args.yaw_mode == "nearest":
                    y = float(traj_yaw[traj_name][int(np.clip(curr_t[i], 0, len(traj_yaw[traj_name]) - 1))])
                    for name in names:
                        yaw[name][i] = y
                    gt_yaw[i] = y

        keys = []
        if live is not None:
            for i in active:
                traj_name, _t0, g = items[i]
                ts = [int(curr_t[i]), int(curr_t_gt[i])] + [int(t_of[name][i]) for name in names]
                last = last_ok.get(traj_name, int(g))
                for t in ts:
                    keys.append((traj_name, t))
                    keys.append((traj_name, goal_index(traj_name, int(t), int(g), last, for_dino=True)))
                    keys.append((traj_name, goal_index(traj_name, int(t), int(g), last, for_dino=False)))
                    for j in range(1, wp_context + 1):
                        keys.append((traj_name, max(0, t - j * spacing)))
            live.encode_keys(folder, keys, batch_size=args.dino_batch, dataset=dataset)

        for start in range(0, len(active), args.batch_size):
            idx = active[start : start + args.batch_size]
            n_exec = np.minimum(exec_steps, left[idx])

            def load_at(t_arr):
                obs_list, goal_list, gt_xy = [], [], []
                curr_keys, goal_keys = [], []
                past_keys = [[] for _ in range(wp_context)] if wp_context else []
                for i in idx:
                    traj_name, _t0, g = items[i]
                    last = last_ok.get(traj_name)
                    if last is None:
                        last = last_existing_frame(
                            dataset.data_folder, traj_name, len(dataset._get_trajectory(traj_name)["position"])
                        )
                        last_ok[traj_name] = last
                    t = int(min(int(t_arr[i]), last))
                    gg = goal_index(traj_name, t, int(g), int(last), for_dino=False)
                    gd = goal_index(traj_name, t, int(g), int(last), for_dino=True)
                    obs, goal, actions, _p = load_observation(dataset, traj_name, t, gg)
                    obs_list.append(obs)
                    goal_list.append(goal)
                    xy = np.asarray(actions, np.float32)[:, :2]
                    if xy.shape[0] < horizon:
                        pad = np.repeat(xy[-1:, :], horizon - xy.shape[0], axis=0)
                        xy = np.concatenate([xy, pad], axis=0)
                    gt_xy.append(xy[:horizon])
                    if live is not None:
                        curr_keys.append((traj_name, t))
                        goal_keys.append((traj_name, gd))
                        for j in range(wp_context):
                            past_keys[j].append((traj_name, max(0, t - (j + 1) * spacing)))
                batch_obs, batch_goal = normalize_images(torch.stack(obs_list), torch.stack(goal_list), device)
                curr_tok = goal_tok = ctx_tok = None
                if live is not None:
                    curr_tok = live.get(curr_keys, device)
                    goal_tok = live.get(goal_keys, device)
                    if wp_context > 0:
                        ctx_tok = torch.stack([live.get(past_keys[j], device) for j in range(wp_context)], dim=1)
                return batch_obs, batch_goal, np.stack(gt_xy, axis=0), curr_tok, goal_tok, ctx_tok

            shared_obs = None if snap else load_at(curr_t)

            for name in names:
                if snap:
                    batch_obs, batch_goal, gt_xy, curr_tok, goal_tok, ctx_tok = load_at(t_of[name])
                else:
                    batch_obs, batch_goal, gt_xy, curr_tok, goal_tok, ctx_tok = shared_obs
                model, sched, pdim, kind = stacks[name]
                if kind == "E-oracle":
                    pos_rows = [
                        final_goal_pos_units(wx[name][i], wy[name][i], yaw[name][i], gx[i], gy[i], dataset)
                        for i in idx
                    ]
                    pos = torch.as_tensor(np.stack(pos_rows, axis=0), device=device, dtype=torch.float32)
                else:
                    pos = cond_pos_for(
                        kind,
                        loc_model,
                        dino_head,
                        wp_head,
                        batch_obs,
                        batch_goal,
                        curr_tok,
                        goal_tok,
                        ctx_tok,
                        pdim,
                        meters,
                        device,
                        vit_goal_mask,
                    )
                pred = predict_xy(
                    model,
                    sched,
                    batch_obs,
                    batch_goal,
                    pos,
                    pdim,
                    args.num_samples,
                    device,
                    horizon,
                    vit_goal_mask,
                    pos_append_mask,
                )
                for row, i in enumerate(idx):
                    k = int(n_exec[row])
                    traj_name, _t0, g = items[i]
                    last = last_ok[traj_name]
                    gg = int(min(g, last))
                    if snap:
                        nxt, nx, ny, nyaw = snap_step(
                            traj_xy[traj_name],
                            traj_yaw[traj_name],
                            t_of[name][i],
                            pred[row],
                            meters,
                            k,
                            last,
                            gg,
                        )
                        t_of[name][i] = nxt
                        wx[name][i], wy[name][i], yaw[name][i] = nx, ny, nyaw
                    else:
                        wx[name][i], wy[name][i], yaw[name][i] = integrate_pose(
                            wx[name][i], wy[name][i], yaw[name][i], pred[row], meters, k
                        )

            for row, i in enumerate(idx):
                k = int(n_exec[row])
                traj_name, _t0, g = items[i]
                last = last_ok[traj_name]
                gg = int(min(g, last))
                if snap:
                    nxt, nx, ny, nyaw = tape_step(
                        traj_xy[traj_name], traj_yaw[traj_name], curr_t_gt[i], k, last, gg, spacing
                    )
                    curr_t_gt[i] = nxt
                    gt_wx[i], gt_wy[i], gt_yaw[i] = nx, ny, nyaw
                    if names:
                        curr_t[i] = int(t_of[names[0]][i])
                    else:
                        curr_t[i] = nxt
                else:
                    gt_wx[i], gt_wy[i], gt_yaw[i] = integrate_pose(
                        gt_wx[i], gt_wy[i], gt_yaw[i], gt_xy[row], meters, k
                    )
                    if args.obs_mode == "time":
                        cap = int(g) if last is None else int(min(g, last))
                        curr_t[i] = int(min(cap, curr_t[i] + k * spacing))
                left[i] = int(left[i] - k)
                for name in names:
                    min_dist[name][i] = min(
                        min_dist[name][i],
                        float(np.hypot(wx[name][i] - gx[i], wy[name][i] - gy[i]) * meters),
                    )
                min_dist["GT-exec"][i] = min(
                    min_dist["GT-exec"][i],
                    float(np.hypot(gt_wx[i] - gx[i], gt_wy[i] - gy[i]) * meters),
                )
                if args.success_any:
                    reached = True
                    for name in names:
                        if min_dist[name][i] >= args.success_m:
                            reached = False
                            break
                    if reached and min_dist["GT-exec"][i] < args.success_m:
                        left[i] = 0
                    elif reached:
                        # keep rolling others; only stop this episode if ALL stacks arrived
                        pass
                    # stop episode early if every stack including GT already inside
                    if all(min_dist[name][i] < args.success_m for name in names) and min_dist["GT-exec"][i] < args.success_m:
                        left[i] = 0

        payload = {
            "cycle": np.int32(cycle),
            "n": np.int32(n),
            "names": np.array(list(names)),
            "curr_t": curr_t,
            "curr_t_gt": curr_t_gt,
            "left": left,
            "gx": gx,
            "gy": gy,
            "init": init,
            "gt_wx": gt_wx,
            "gt_wy": gt_wy,
            "gt_yaw": gt_yaw,
            "min_GT-exec": min_dist["GT-exec"],
        }
        for name in names:
            payload[f"wx_{name}"] = wx[name]
            payload[f"wy_{name}"] = wy[name]
            payload[f"yaw_{name}"] = yaw[name]
            payload[f"min_{name}"] = min_dist[name]
            payload[f"t_{name}"] = t_of[name]
        np.savez(ckpt_path, **payload)

    dist = {name: np.hypot(wx[name] - gx, wy[name] - gy) * meters for name in names}
    dist["GT-exec"] = np.hypot(gt_wx - gx, gt_wy - gy) * meters
    if args.success_any:
        used = {k: min_dist[k] for k in min_dist}
    else:
        used = dist

    os.makedirs(args.out, exist_ok=True)
    print(
        f"\nRoll-to-goal group={args.goal_group} Locked n={n}  predict 8, exec {exec_steps}, "
        f"success = dist(goal pose) < {args.success_m:.2f} m",
        flush=True,
    )
    print(
        f"start-to-goal distance median {np.median(init):.2f} m  p25 {pct(init, 25):.2f}  p75 {pct(init, 75):.2f}"
        f"  already<{args.success_m:.2f}m {100 * (init < args.success_m).mean():.1f}%",
        flush=True,
    )
    rows = []
    for name in names + ("GT-exec",):
        rows.extend(summarize(name, used[name], init, sets, args.success_m))
    write_csv(os.path.join(args.out, "summary.csv"), rows)
    np.savez_compressed(
        os.path.join(args.out, "per_episode.npz"),
        init_m=init,
        **{f"remain_{k}": dist[k] for k in dist},
        **{f"min_{k}": used[k] for k in used},
        **{f"succ_{k}": (used[k] < args.success_m).astype(np.uint8) for k in used},
    )
    lines = [
        f"Roll-to-goal group={args.goal_group} Locked n={n} exec={exec_steps} success<{args.success_m}m samples={args.num_samples} cond_mode={args.cond_mode}",
        f"init dist median {np.median(init):.3f} m",
    ]
    for name in names + ("GT-exec",):
        d = used[name]
        lines.append(
            f"{name:8s}  succ@0.5 {100 * (d < args.success_m).mean():5.1f}%  "
            f"succ@1.0 {100 * (d < 1.0).mean():5.1f}%  med {np.median(d):.3f} m"
        )
    text = "\n".join(lines) + "\n"
    with open(os.path.join(args.out, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text, flush=True)
    print(f"Saved to {os.path.abspath(args.out)}", flush=True)
    print("Roll-to-goal done", flush=True)


if __name__ == "__main__":
    main()
