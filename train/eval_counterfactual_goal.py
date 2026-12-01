"""Counterfactual goal sensitivity: fixed observation + diffusion noise, vary goal.

Metrics (per pair, shared noise across conditions):

  D_goal   mean step L2 between preds under goal A vs D (cm), averaged over diffusion samples

  D_mask_full  mask visual + clear pos (PathAct8)
  D_visual_ablation / D_pos_ablation  isolate visual vs positional cond

  D_alternative  A vs alternative goal C (third direction at same pose when available)

  S_dir    cos(pred_end shift, GT goal-direction shift) using mean trajectories over samples

  R_util   fraction with S_dir >= tau and D_goal >= d_min cm

PathAct8 positional conditioning:

  deploy (default) — frozen B dist + DINO dir + WP pathact8 blend_path (matches eval_e_dino deploy)

  oracle_gt        — ablation: mu uses GT goal_pos xy; path still from WP head

Pair modes:

  same_pose        — same (traj, t), groups A vs D, optional min bearing filter

  distance         — same pose, min bearing diff, maximize |step_a - step_d|

  direction        — same pose, similar step norm, maximize bearing diff

  cross_bearing    — same pose, pick D in group_d with largest bearing vs A (not hash)

Bootstrap: cluster resample by trajectory name (not i.i.d. pairs).

Run from train/ (do not run full eval until reviewed):

    python -u eval_counterfactual_goal.py --max-pairs 50 --out-dir logs/revalidation/counterfactual_smoke

"""

from __future__ import annotations

import argparse

import csv

import json

import os

from dataclasses import dataclass

import cv2  # noqa: F401 — before torch on Windows

import numpy as np

import torch

from tqdm import tqdm

from eval_by_distance import load_config, load_observation, load_paired_frames

from eval_d_direct import unit

from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets

from eval_goal_head import B_CHECKPOINT, load_frozen_nomad, make_split_dataset, meters_per_unit, normalize_images

from eval_position_noise import boot_mean, diffuse, encode_cond, load_model, subset_index

from revalidate import CACHE_ROOT

from train_e_dino import DINO_BEST, estimated_goal_pos, load_dino_head

from train_goal_dino import load_cache

from vint_train.training.train_utils import append_goal_pos

B_CONFIG = "config/nomad_b40.yaml"

PATHACT8_E_CONFIG = "config/nomad_e_dino_path.yaml"

PATHACT8_E_RUN = "logs/nomad/nomad_e_ft_pathact8"

PATHACT8_E_CKPT = "ema_latest.pth"

PATHACT8_WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"


WP_SECTOR3 = (
    "logs/nomad_d/nomad_dino_wp_ctx2_sector3_ambig_2026_11_01_18_10_29/dino_dir_best.pth"
)
WP_E60 = "logs/nomad_d/nomad_dino_wp_e60_2026_10_20_20_29_32/dino_dir_best.pth"


@dataclass(frozen=True)
class CfDeployScheme:
    label: str
    config: str
    checkpoint: str
    goal_pos_mode: str
    wp_head: str | None = None
    path_source: str = "ray"
    path_gate: str = "none"
    wp_scale: float = 1.0


SCHEMES: dict[str, CfDeployScheme] = {
    "e_dino_d2": CfDeployScheme(
        label="NoMaD + DINO direction (2D mu)",
        config="config/nomad_e_dino_mu.yaml",
        checkpoint="logs/nomad/nomad_e_dino_d2_2026_10_19_09_37_58/ema_29.pth",
        goal_pos_mode="goal",
    ),
    "e_dino_d3": CfDeployScheme(
        label="NoMaD + DINO dir + kappa (3D mu)",
        config="config/nomad_e_dino.yaml",
        checkpoint="logs/nomad/nomad_e_dino_d3_2026_10_14_00_10_38/ema_29.pth",
        goal_pos_mode="goal",
    ),
    "e_dino_blend": CfDeployScheme(
        label="NoMaD + kappa blend (DINO + WP dir)",
        config="config/nomad_e_dino_mu.yaml",
        checkpoint="logs/nomad/nomad_e_dino_d2_blend/ema_latest.pth",
        goal_pos_mode="blend",
        wp_head=WP_E60,
    ),
    "blend2": CfDeployScheme(
        label="E-FT kappa blend (sector3 WP)",
        config="config/nomad_e_dino_mu.yaml",
        checkpoint="logs/nomad/nomad_e_ft_blend2/ema_latest.pth",
        goal_pos_mode="blend",
        wp_head=WP_SECTOR3,
    ),
    "blend_path18": CfDeployScheme(
        label="E-FT blend_path 18D (sector3 WP)",
        config="config/nomad_e_dino_path.yaml",
        checkpoint="logs/nomad/nomad_e_ft_blend_path18/ema_latest.pth",
        goal_pos_mode="blend_path",
        wp_head=WP_SECTOR3,
        path_source="ray",
    ),
    "pathact8": CfDeployScheme(
        label="E-FT pathact8 (deploy stack)",
        config=PATHACT8_E_CONFIG,
        checkpoint=os.path.join(PATHACT8_E_RUN, PATHACT8_E_CKPT),
        goal_pos_mode="blend_path",
        wp_head=PATHACT8_WP,
        path_source="wp_poly",
    ),
}


def resolve_models_arg(models: str) -> set[str]:
    parts = [m.strip().lower() for m in models.split(",") if m.strip()]
    if not parts:
        return {"b", "pathact8"}
    if "all" in parts:
        return {"b", *SCHEMES.keys()}
    return set(parts)


def ensure_deploy_resources(args, config_b, device):
    loc_model = load_frozen_nomad(config_b, args.checkpoint_b, device)
    dino_head, _ = load_dino_head(args.dino_head, device)
    _cache, rows, _cm = load_cache(CACHE_ROOT, "test_paired")
    features = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")
    return loc_model, dino_head, rows, features


def load_scheme_models(want: set[str], device, config_b, args):
    model_specs: dict[str, tuple] = {}
    scheme_deploy: dict[str, CfDeployScheme] = {}
    wp_heads: dict[str, object] = {}

    need_pos = any(n in SCHEMES for n in want)
    loc_model = dino_head = None
    rows = features = None
    if need_pos and args.pathact8_pos_mode == "deploy":
        loc_model, dino_head, rows, features = ensure_deploy_resources(args, config_b, device)
    elif need_pos:
        _cache, rows, _cm = load_cache(CACHE_ROOT, "test_paired")
        features = np.load(os.path.join(CACHE_ROOT, "test_paired", "features.npy"), mmap_mode="r")

    for name in sorted(want):
        if name == "b":
            model_b, sched_b = load_model(config_b, args.checkpoint_b, device)
            model_specs["b"] = (model_b, sched_b, 0)
            continue
        if name not in SCHEMES:
            known = ", ".join(["b", *SCHEMES.keys(), "all"])
            raise ValueError(f"unknown model {name!r}; use: {known}")
        sch = SCHEMES[name]
        config_e = load_config(sch.config)
        pos_dim = int(config_e.get("goal_pos_dim", 0))
        ckpt = sch.checkpoint
        if name == "pathact8" and args.run_dir_e and args.checkpoint_e:
            ckpt = os.path.join(args.run_dir_e, args.checkpoint_e)
        model_e, sched_e = load_model(config_e, ckpt, device)
        model_specs[name] = (model_e, sched_e, pos_dim)
        if pos_dim > 0:
            scheme_deploy[name] = sch
            if sch.wp_head and sch.wp_head not in wp_heads:
                wp_heads[sch.wp_head], _ = load_dino_head(sch.wp_head, device)

    meta_schemes = {
        k: {
            "label": v.label,
            "config": v.config,
            "checkpoint": v.checkpoint,
            "goal_pos_mode": v.goal_pos_mode,
            "wp_head": v.wp_head,
            "path_source": v.path_source,
        }
        for k, v in scheme_deploy.items()
    }
    return model_specs, scheme_deploy, wp_heads, loc_model, dino_head, rows, features, meta_schemes


@dataclass(frozen=True)

class GoalRef:

    traj_name: str

    t: int

    group: str

    goal_time: int

@dataclass

class PairRow:

    anchor_traj: str

    anchor_t: int

    goal_a: GoalRef

    goal_d: GoalRef

    goal_c: GoalRef | None

    bearing_diff_deg: float

    step_a: float

    step_d: float

    pair_mode: str

def goal_direction_unit(dataset, traj_name: str, t: int, goal_time: int) -> np.ndarray:

    _act, goal_pos = dataset._compute_actions(dataset._get_trajectory(traj_name), t, goal_time)

    g = np.asarray(goal_pos, dtype=np.float64).reshape(-1)[:2]

    return unit(g.reshape(1, 2))[0]

def goal_step_norm(dataset, traj_name: str, t: int, goal_time: int) -> float:

    _act, goal_pos = dataset._compute_actions(dataset._get_trajectory(traj_name), t, goal_time)

    g = np.asarray(goal_pos, dtype=np.float64).reshape(-1)[:2]

    return float(np.linalg.norm(g))

def bearing_diff_deg(d_a: np.ndarray, d_b: np.ndarray) -> float:

    c = float(np.clip(np.dot(d_a, d_b), -1.0, 1.0))

    return float(np.degrees(np.arccos(c)))

def moments_to_goals(moments, groups: tuple[str, ...]) -> list[GoalRef]:

    out: list[GoalRef] = []

    for traj_name, t, goals in moments:

        for name, _lo, _hi, _k, goal_time in goals:

            if name in groups:

                out.append(GoalRef(traj_name, t, name, goal_time))

    return out

def goals_at(moments, traj_name: str, t: int) -> list[tuple[str, int]]:

    for name, tt, goals in moments:

        if name == traj_name and tt == t:

            return [(g[0], g[4]) for g in goals]

    return []

def pick_wrong_goal(

    dataset,

    moments,

    traj_name: str,

    t: int,

    goal_a: GoalRef,

    goal_d: GoalRef,

) -> GoalRef | None:

    cands = goals_at(moments, traj_name, t)

    d_a = goal_direction_unit(dataset, traj_name, t, goal_a.goal_time)

    best: tuple[float, GoalRef] | None = None

    for group, goal_time in cands:

        if goal_time == goal_a.goal_time or goal_time == goal_d.goal_time:

            continue

        d_c = goal_direction_unit(dataset, traj_name, t, goal_time)

        bd = bearing_diff_deg(d_a, d_c)

        ref = GoalRef(traj_name, t, group, goal_time)

        if best is None or bd > best[0]:

            best = (bd, ref)

    return best[1] if best else None

def pair_same_pose(dataset, moments, group_a: str, group_d: str, min_bearing_deg: float) -> list[PairRow]:

    by_key: dict[tuple[str, int], dict[str, GoalRef]] = {}

    for g in moments_to_goals(moments, (group_a, group_d)):

        by_key.setdefault((g.traj_name, g.t), {})[g.group] = g

    pairs: list[PairRow] = []

    for (traj, t), m in by_key.items():

        if group_a not in m or group_d not in m:

            continue

        ga, gd = m[group_a], m[group_d]

        if ga.goal_time == gd.goal_time:

            continue

        da = goal_direction_unit(dataset, traj, t, ga.goal_time)

        db = goal_direction_unit(dataset, traj, t, gd.goal_time)

        bd = bearing_diff_deg(da, db)

        if bd < min_bearing_deg:

            continue

        gc = pick_wrong_goal(dataset, moments, traj, t, ga, gd)

        pairs.append(

            PairRow(

                traj, t, ga, gd, gc, bd,

                goal_step_norm(dataset, traj, t, ga.goal_time),

                goal_step_norm(dataset, traj, t, gd.goal_time),

                "same_pose",

            )

        )

    return pairs

def pair_distance(

    dataset, moments, group_a: str, group_d: str, max_bearing_deg: float

) -> list[PairRow]:

    by_key: dict[tuple[str, int], list[GoalRef]] = {}

    for g in moments_to_goals(moments, (group_a, group_d)):

        by_key.setdefault((g.traj_name, g.t), []).append(g)

    pairs: list[PairRow] = []

    for (traj, t), gs in by_key.items():

        ga_list = [g for g in gs if g.group == group_a]

        gd_list = [g for g in gs if g.group == group_d]

        if not ga_list or not gd_list:

            continue

        best: PairRow | None = None

        for ga in ga_list:

            da = goal_direction_unit(dataset, traj, t, ga.goal_time)

            sa = goal_step_norm(dataset, traj, t, ga.goal_time)

            for gd in gd_list:

                if ga.goal_time == gd.goal_time:

                    continue

                db = goal_direction_unit(dataset, traj, t, gd.goal_time)

                bd = bearing_diff_deg(da, db)

                if bd > max_bearing_deg:

                    continue

                sd = goal_step_norm(dataset, traj, t, gd.goal_time)

                row = PairRow(

                    traj, t, ga, gd,

                    pick_wrong_goal(dataset, moments, traj, t, ga, gd),

                    bd, sa, sd, "distance",

                )

                if best is None or abs(sa - sd) > abs(best.step_a - best.step_d):

                    best = row

        if best is not None:

            pairs.append(best)

    return pairs

def pair_direction(

    dataset, moments, group_a: str, group_d: str, min_bearing_deg: float, max_step_diff: float

) -> list[PairRow]:

    by_key: dict[tuple[str, int], list[GoalRef]] = {}

    for g in moments_to_goals(moments, (group_a, group_d)):

        by_key.setdefault((g.traj_name, g.t), []).append(g)

    pairs: list[PairRow] = []

    for (traj, t), gs in by_key.items():

        ga_list = [g for g in gs if g.group == group_a]

        gd_list = [g for g in gs if g.group == group_d]

        if not ga_list or not gd_list:

            continue

        best: PairRow | None = None

        for ga in ga_list:

            da = goal_direction_unit(dataset, traj, t, ga.goal_time)

            sa = goal_step_norm(dataset, traj, t, ga.goal_time)

            for gd in gd_list:

                if ga.goal_time == gd.goal_time:

                    continue

                sd = goal_step_norm(dataset, traj, t, gd.goal_time)

                if abs(sa - sd) > max_step_diff:

                    continue

                db = goal_direction_unit(dataset, traj, t, gd.goal_time)

                bd = bearing_diff_deg(da, db)

                if bd < min_bearing_deg:

                    continue

                row = PairRow(

                    traj, t, ga, gd,

                    pick_wrong_goal(dataset, moments, traj, t, ga, gd),

                    bd, sa, sd, "direction",

                )

                if best is None or bd > best.bearing_diff_deg:

                    best = row

        if best is not None:

            pairs.append(best)

    return pairs

def pair_cross_bearing(dataset, moments, group_a: str, group_d: str, min_bearing_deg: float) -> list[PairRow]:

    """Same (traj, t): pick goal D in group_d with largest bearing vs A."""

    by_key: dict[tuple[str, int], dict[str, GoalRef]] = {}

    for g in moments_to_goals(moments, (group_a, group_d)):

        by_key.setdefault((g.traj_name, g.t), {})[g.group] = g

    pairs: list[PairRow] = []

    for (traj, t), m in by_key.items():

        if group_a not in m:

            continue

        ga = m[group_a]

        da = goal_direction_unit(dataset, traj, t, ga.goal_time)

        best_gd: GoalRef | None = None

        best_bd = -1.0

        for name, gd in m.items():

            if name != group_d:

                continue

            if gd.goal_time == ga.goal_time:

                continue

            db = goal_direction_unit(dataset, traj, t, gd.goal_time)

            bd = bearing_diff_deg(da, db)

            if bd >= min_bearing_deg and bd > best_bd:

                best_bd, best_gd = bd, gd

        if best_gd is None:

            continue

        gc = pick_wrong_goal(dataset, moments, traj, t, ga, best_gd)

        pairs.append(

            PairRow(

                traj, t, ga, best_gd, gc, best_bd,

                goal_step_norm(dataset, traj, t, ga.goal_time),

                goal_step_norm(dataset, traj, t, best_gd.goal_time),

                "cross_bearing",

            )

        )

    return pairs

def distribution_summary(values) -> dict:

    arr = np.asarray(values, dtype=np.float64)

    if arr.size == 0:

        return {"n": 0}

    return {

        "n": int(arr.size),

        "mean": float(arr.mean()),

        "p25": float(np.percentile(arr, 25)),

        "p50": float(np.median(arr)),

        "p75": float(np.percentile(arr, 75)),

        "min": float(arr.min()),

        "max": float(arr.max()),

    }

def summarize_pair_list(pairs: list[PairRow]) -> dict:

    if not pairs:

        return {"n_pairs": 0}

    bd = [p.bearing_diff_deg for p in pairs]

    sd = [abs(p.step_a - p.step_d) for p in pairs]

    return {

        "n_pairs": len(pairs),

        "bearing_diff_deg": distribution_summary(bd),

        "abs_step_diff_dataset_units": distribution_summary(sd),

        "step_a": distribution_summary([p.step_a for p in pairs]),

        "step_d": distribution_summary([p.step_d for p in pairs]),

    }

def write_pair_diagnostics(dataset, moments, args, out_dir: str) -> dict:

    """Report candidate counts before max_pairs cap (distance / direction / same_pose)."""

    diag = {}

    for mode in ("same_pose", "distance", "direction", "cross_bearing"):

        saved = args.pair_mode

        args.pair_mode = mode

        try:

            if mode == "same_pose":

                raw = pair_same_pose(dataset, moments, args.group_a, args.group_d, args.min_bearing_deg)

            elif mode == "distance":

                raw = pair_distance(dataset, moments, args.group_a, args.group_d, args.max_bearing_deg)

            elif mode == "direction":

                raw = pair_direction(

                    dataset, moments, args.group_a, args.group_d, args.min_bearing_deg, args.max_step_diff

                )

            else:

                raw = pair_cross_bearing(dataset, moments, args.group_a, args.group_d, args.min_bearing_deg)

            diag[mode] = summarize_pair_list(raw)

        finally:

            args.pair_mode = saved

    path = os.path.join(out_dir, "pair_diagnostics.json")

    with open(path, "w", encoding="utf-8") as f:

        json.dump(diag, f, indent=2)

    return diag

def build_pairs(dataset, moments, args) -> list[PairRow]:

    mode = args.pair_mode

    if mode == "same_pose":

        raw = pair_same_pose(dataset, moments, args.group_a, args.group_d, args.min_bearing_deg)

    elif mode == "distance":

        raw = pair_distance(dataset, moments, args.group_a, args.group_d, args.max_bearing_deg)

    elif mode == "direction":

        raw = pair_direction(

            dataset, moments, args.group_a, args.group_d, args.min_bearing_deg, args.max_step_diff

        )

    elif mode == "cross_bearing":

        raw = pair_cross_bearing(dataset, moments, args.group_a, args.group_d, args.min_bearing_deg)

    else:

        raise ValueError(f"unknown pair_mode: {mode}")

    if args.max_pairs > 0:

        raw = raw[: args.max_pairs]

    return raw

def load_goal_image(dataset, ref: GoalRef):

    return dataset._load_image(ref.traj_name, ref.goal_time).float()

@torch.no_grad()

def diffuse_xy(

    model,

    scheduler,

    batch_obs,

    batch_goal,

    goal_mask,

    noise,

    num_samples,

    device,

    pos_row=None,

    pos_dim=0,

    pos_on_mask=True,

):

    """pos_on_mask=False: masked goal image but keep positional conditioning (visual ablation)."""

    cond, mask_flag = encode_cond(model, batch_obs, batch_goal, goal_mask, device)

    if pos_dim > 0:

        if pos_row is None:

            raise ValueError("pos_dim>0 requires pos_row")

        pos = torch.tensor(pos_row, dtype=torch.float32, device=device)

        if pos.ndim == 1:

            pos = pos.unsqueeze(0)

        zeros = torch.zeros_like(pos)

        if goal_mask == 0:

            cond = append_goal_pos(cond, pos, mask_flag)

        else:

            use = pos if pos_on_mask else zeros

            cond = append_goal_pos(cond, use, mask_flag)

    pred = diffuse(model, scheduler, cond, noise, num_samples, device)

    return pred[..., :2].detach().cpu().numpy().astype(np.float32)

def trajectory_d_cm(pred_a: np.ndarray, pred_b: np.ndarray, meters: float) -> float:

    """pred: [S, T, 2] in dataset units."""

    diff = pred_a - pred_b

    per = np.linalg.norm(diff, axis=-1).mean(axis=-1)

    return float(per.mean() * meters * 100.0)

def direction_consistency(pred_a: np.ndarray, pred_d: np.ndarray, d_a: np.ndarray, d_b: np.ndarray) -> float:

    pa = np.asarray(pred_a, dtype=np.float32).squeeze()
    pd = np.asarray(pred_d, dtype=np.float32).squeeze()
    if pa.ndim != 3 or pd.ndim != 3:
        return float("nan")
    end_a = pa.mean(axis=0)[-1]
    end_d = pd.mean(axis=0)[-1]

    delta_p = np.asarray(end_d - end_a, dtype=np.float64).reshape(-1)

    delta_d = np.asarray(d_b - d_a, dtype=np.float64).reshape(-1)

    na = float(np.linalg.norm(delta_p))

    nb = float(np.linalg.norm(delta_d))

    if na < 1e-8 or nb < 1e-8:

        return float("nan")

    return float(np.dot(delta_p, delta_d) / (na * nb))

def oracle_pos_row(dataset, traj: str, t: int, goal_time: int, wp_head, rows, features, device, pos_dim, meters, path_gate, path_source, wp_scale):

    _act, gp = dataset._compute_actions(dataset._get_trajectory(traj), t, goal_time)

    mu = np.asarray(gp[:2], dtype=np.float32).reshape(1, 2)

    items = [(traj, t, goal_time)]

    from eval_e_dino import head_predict_wp_path

    _wd, _wk, wp_path = head_predict_wp_path(wp_head, items, rows, features, device)

    path_steps = max(1, (pos_dim - 2) // 2)

    path = wp_path[0].astype(np.float32)

    if path.shape[0] < path_steps:

        pad = path_steps - path.shape[0]

        path = np.concatenate([path, np.repeat(path[-1:], pad, axis=0)], axis=0)

    path = path[:path_steps].reshape(-1)

    row = np.concatenate([mu.reshape(-1), path], axis=0)

    if row.shape[0] != pos_dim:

        raise ValueError(f"oracle pos width {row.shape[0]} != {pos_dim}")

    return row.astype(np.float32)

def deploy_pos_row(

    loc_model,

    dino_head,

    wp_head,

    features,

    rows,

    dataset,

    traj: str,

    t: int,

    goal_time: int,

    obs,

    goal_img,

    device,

    pos_dim,

    meters,

    path_gate,

    path_source,

    wp_scale,

    goal_pos_mode: str = "blend_path",

):

    batch_obs, batch_goal = normalize_images(obs.unsqueeze(0), goal_img.unsqueeze(0), device)

    curr_rows = np.array([rows[(traj, t)]], dtype=np.int64)

    goal_rows = np.array([rows[(traj, goal_time)]], dtype=np.int64)

    context = max(0, int(wp_head.kind.shape[0]) - 2) if wp_head is not None else 0

    past_rows = None

    if context > 0:

        past = [rows[(traj, t - j)] for j in range(1, context + 1)]

        past_rows = torch.tensor([past], dtype=torch.long, device=device)

    pos = estimated_goal_pos(

        loc_model,

        dino_head,

        features,

        batch_obs,

        batch_goal,

        curr_rows,

        goal_rows,

        pos_dim,

        device,

        wp_head=wp_head,

        wp_scale=wp_scale,

        goal_pos_mode=goal_pos_mode,

        past_rows=past_rows,

        path_gate=path_gate,

        path_source=path_source,

        meters_per_unit=meters,

        path_units="dataset",

    )

    return pos[0].detach().cpu().numpy().astype(np.float32)

def boot_cluster_mean(values: np.ndarray, clusters: np.ndarray, n_boot: int, rng: np.random.Generator):

    """Cluster bootstrap: resample trajectory IDs with replacement, concatenate all pair rows."""

    values = np.asarray(values, dtype=np.float64)

    clusters = np.asarray(clusters)

    if len(values) == 0:

        return float("nan"), float("nan"), float("nan")

    mean = float(values.mean())

    uniq = np.unique(clusters)

    if n_boot <= 0 or len(uniq) < 2:

        return mean, mean, mean

    by_traj = {u: np.flatnonzero(clusters == u) for u in uniq}

    boots = []

    for _ in range(n_boot):

        picked = rng.choice(uniq, size=len(uniq), replace=True)

        idx = np.concatenate([by_traj[t] for t in picked])

        boots.append(float(values[idx].mean()))

    lo, hi = np.quantile(boots, [0.025, 0.975])

    return mean, float(lo), float(hi)

def main():

    p = argparse.ArgumentParser(description="Counterfactual goal sensitivity eval")

    p.add_argument("--frames", default=PAIRED_FRAMES)

    p.add_argument("--spread", default=SPREAD_NPZ)

    p.add_argument("--out-dir", default="logs/revalidation/counterfactual_goal")

    p.add_argument("--pair-mode", choices=("same_pose", "distance", "direction", "cross_bearing"), default="same_pose")

    p.add_argument("--group-a", default="20-40")

    p.add_argument("--group-d", default="4-8")

    p.add_argument("--min-bearing-deg", type=float, default=25.0)

    p.add_argument("--max-bearing-deg", type=float, default=15.0, help="distance mode: require bearing <= this")

    p.add_argument("--max-step-diff", type=float, default=2.0, help="direction mode: |step_a-step_d| in dataset units")

    p.add_argument("--max-pairs", type=int, default=0, help="0 = all pairs")

    p.add_argument("--models", default="all", help="b, all, or: e_dino_d2,e_dino_d3,e_dino_blend,blend2,blend_path18,pathact8")

    p.add_argument("--config-b", default=B_CONFIG)

    p.add_argument("--checkpoint-b", default=B_CHECKPOINT)

    p.add_argument("--config-e", default=PATHACT8_E_CONFIG)

    p.add_argument("--run-dir-e", default=PATHACT8_E_RUN)

    p.add_argument("--checkpoint-e", default=PATHACT8_E_CKPT)

    p.add_argument("--dino-head", default=DINO_BEST)

    p.add_argument("--wp-head", default=PATHACT8_WP)

    p.add_argument("--pathact8-pos-mode", choices=("deploy", "oracle_gt"), default="deploy")

    p.add_argument("--path-gate", default="none")

    p.add_argument("--path-source", default="wp_poly")

    p.add_argument("--wp-scale", type=float, default=1.0)

    p.add_argument("--util-s-dir", type=float, default=0.3)

    p.add_argument("--util-d-cm", type=float, default=1.0)

    p.add_argument("--num-samples", type=int, default=8)

    p.add_argument("--seed", type=int, default=0)

    p.add_argument("--bootstrap", type=int, default=1000)

    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

    config_b = load_config(args.config_b)

    dataset = make_split_dataset(config_b, "test")

    meters = meters_per_unit(dataset)

    horizon = dataset.len_traj_pred

    moments = load_paired_frames(args.frames)

    sets, _lat, _yaw = frame_sets(dataset, moments, meters, args.spread)

    moment_index = {(traj, t): i for i, (traj, t, _g) in enumerate(moments)}

    pair_diag = write_pair_diagnostics(dataset, moments, args, args.out_dir)
    pairs = build_pairs(dataset, moments, args)

    if not pairs:

        raise RuntimeError("no pairs passed filters; relax --min-bearing-deg or groups")

    meta = {

        "n_pairs": len(pairs),

        "pair_mode": args.pair_mode,

        "group_a": args.group_a,

        "group_d": args.group_d,

        "pathact8_pos_mode": args.pathact8_pos_mode,

        "note_mixed_default": (

            "same_pose with 20-40 vs 4-8 confounds distance and bearing; "

            "use --pair-mode distance or direction to disentangle"

        ),

        "util": {"S_dir_min": args.util_s_dir, "D_goal_cm_min": args.util_d_cm},

        "metrics": "D_goal/D_mask/D_alternative use mean over diffusion samples then steps; S_dir uses mean traj endpoints",

    }

    want = resolve_models_arg(args.models)

    model_specs, scheme_deploy, wp_heads, loc_model, dino_head, rows, features, meta_schemes = load_scheme_models(
        want, device, config_b, args
    )
    meta["schemes"] = meta_schemes
    meta["models"] = sorted(model_specs.keys())
    with open(os.path.join(args.out_dir, "meta.json"), "w", encoding="utf-8") as f:

        json.dump(meta, f, indent=2)

    rng = np.random.default_rng(args.seed)

    per_rows: list[dict] = []

    for pi, pair in enumerate(tqdm(pairs, desc="pairs")):

        traj, t = pair.anchor_traj, pair.anchor_t

        obs, _g0, _a0, _gp0 = load_observation(dataset, traj, t, pair.goal_a.goal_time)

        d_a = goal_direction_unit(dataset, traj, t, pair.goal_a.goal_time)

        d_d = goal_direction_unit(dataset, traj, t, pair.goal_d.goal_time)

        goal_a = load_goal_image(dataset, pair.goal_a)

        goal_d = load_goal_image(dataset, pair.goal_d)

        goal_c = load_goal_image(dataset, pair.goal_c) if pair.goal_c else None

        batch_obs, batch_ga = normalize_images(obs.unsqueeze(0), goal_a.unsqueeze(0), device)

        noise = torch.randn((args.num_samples, horizon, 2), device=device)

        common = {

            "pair_id": pi,

            "traj_name": traj,

            "t": t,

            "pair_mode": pair.pair_mode,

            "group_a": pair.goal_a.group,

            "group_d": pair.goal_d.group,

            "bearing_diff_deg": pair.bearing_diff_deg,

            "step_a": pair.step_a,

            "step_d": pair.step_d,

            "turn_loose": bool(

                sets["turn 0.30m/45deg"][moment_index[(traj, t)]]

            )

            if (traj, t) in moment_index

            else False,

        }

        for model_name, (model, scheduler, pos_dim) in model_specs.items():

            pos_a = pos_d = pos_c = None

            sch = scheme_deploy.get(model_name)

            if pos_dim > 0 and sch is not None:

                if args.pathact8_pos_mode == "deploy":

                    wp_h = wp_heads.get(sch.wp_head) if sch.wp_head else None

                    pos_a = deploy_pos_row(

                        loc_model, dino_head, wp_h, features, rows, dataset,

                        traj, t, pair.goal_a.goal_time, obs, goal_a, device, pos_dim, meters,

                        sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                    )

                    pos_d = deploy_pos_row(

                        loc_model, dino_head, wp_h, features, rows, dataset,

                        traj, t, pair.goal_d.goal_time, obs, goal_d, device, pos_dim, meters,

                        sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                    )

                    if pair.goal_c and goal_c is not None:

                        pos_c = deploy_pos_row(

                            loc_model, dino_head, wp_h, features, rows, dataset,

                            traj, t, pair.goal_c.goal_time, obs, goal_c, device, pos_dim, meters,

                            sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                        )

                else:

                    pos_a = oracle_pos_row(

                        dataset, traj, t, pair.goal_a.goal_time, wp_head, rows, features, device,

                        pos_dim, meters, args.path_gate, args.path_source, args.wp_scale,

                    )

                    pos_d = oracle_pos_row(

                        dataset, traj, t, pair.goal_d.goal_time, wp_head, rows, features, device,

                        pos_dim, meters, args.path_gate, args.path_source, args.wp_scale,

                    )

                    if pair.goal_c:

                        pos_c = oracle_pos_row(

                            dataset, traj, t, pair.goal_c.goal_time, wp_head, rows, features, device,

                            pos_dim, meters, args.path_gate, args.path_source, args.wp_scale,

                        )

            pred_a = diffuse_xy(

                model, scheduler, batch_obs, batch_ga, 0, noise, args.num_samples, device, pos_a, pos_dim

            )

            _, batch_gd = normalize_images(obs.unsqueeze(0), goal_d.unsqueeze(0), device)

            pred_d = diffuse_xy(

                model, scheduler, batch_obs, batch_gd, 0, noise, args.num_samples, device, pos_d, pos_dim

            )

            pred_mask = diffuse_xy(model, scheduler, batch_obs, batch_ga, 1, noise, args.num_samples, device, pos_a, pos_dim)

            d_goal = trajectory_d_cm(pred_a, pred_d, meters)

            d_mask = trajectory_d_cm(pred_a, pred_mask, meters)


            d_mask_full = d_mask

            d_visual = float("nan")

            d_pos = float("nan")

            if pos_dim > 0 and pos_a is not None:

                zeros_pos = np.zeros_like(pos_a)

                pred_visual_ab = diffuse_xy(

                    model, scheduler, batch_obs, batch_ga, 1, noise, args.num_samples, device,

                    pos_a, pos_dim, pos_on_mask=False,

                )

                pred_pos_ab = diffuse_xy(

                    model, scheduler, batch_obs, batch_ga, 0, noise, args.num_samples, device,

                    zeros_pos, pos_dim,

                )

                d_visual = trajectory_d_cm(pred_a, pred_visual_ab, meters)

                d_pos = trajectory_d_cm(pred_a, pred_pos_ab, meters)


            s_dir = direction_consistency(pred_a, pred_d, d_a, d_d)

            util = int(not np.isnan(s_dir) and s_dir >= args.util_s_dir and d_goal >= args.util_d_cm)

            d_alternative = float("nan")

            if pair.goal_c and goal_c is not None and pos_c is not None:

                _, batch_gc = normalize_images(obs.unsqueeze(0), goal_c.unsqueeze(0), device)

                pred_c = diffuse_xy(model, scheduler, batch_obs, batch_gc, 0, noise, args.num_samples, device, pos_c, pos_dim)

                d_alternative = trajectory_d_cm(pred_a, pred_c, meters)

            elif pair.goal_c and goal_c is not None and pos_dim == 0:

                _, batch_gc = normalize_images(obs.unsqueeze(0), goal_c.unsqueeze(0), device)

                pred_c = diffuse_xy(model, scheduler, batch_obs, batch_gc, 0, noise, args.num_samples, device, None, 0)

                d_alternative = trajectory_d_cm(pred_a, pred_c, meters)

            per_rows.append(

                {

                    **common,

                    "model": model_name,

                    "D_goal_cm": d_goal,

                    "D_mask_cm": d_mask_full,
                    "D_mask_full_cm": d_mask_full,
                    "D_visual_ablation_cm": d_visual,
                    "D_pos_ablation_cm": d_pos,

                    "D_alternative_cm": d_alternative,

                    "S_direction": s_dir,

                    "R_util": util,

                    "deploy_pos_mode": args.pathact8_pos_mode if model_name in scheme_deploy else "",

                }

            )

    csv_path = os.path.join(args.out_dir, "per_pair.csv")

    with open(csv_path, "w", newline="", encoding="utf-8") as f:

        w = csv.DictWriter(f, fieldnames=list(per_rows[0].keys()))

        w.writeheader()

        w.writerows(per_rows)

    clusters = np.array([r["traj_name"] for r in per_rows])

    summary_lines = [

        "Counterfactual goal eval summary",

        f"pairs={len(pairs)} pair_mode={args.pair_mode} pathact8_pos={args.pathact8_pos_mode}",

        "",

    ]

    summary_csv: list[dict] = []

    for model_name in model_specs:

        sub = [r for r in per_rows if r["model"] == model_name]

        for tag, mask_fn in (

            ("all", lambda r: True),

            ("straight", lambda r: not r["turn_loose"]),

            ("turn_loose", lambda r: r["turn_loose"]),

        ):

            ss = [r for r in sub if mask_fn(r)]

            if not ss:

                continue

            idx = np.arange(len(ss))

            cl = np.array([r["traj_name"] for r in ss])

            dg = np.array([r["D_goal_cm"] for r in ss])

            dm = np.array([r["D_mask_cm"] for r in ss])

            sd = np.array([r["S_direction"] for r in ss], dtype=np.float64)

            ru = np.array([r["R_util"] for r in ss], dtype=np.float64)

            dg_m, dg_lo, dg_hi = boot_cluster_mean(dg, cl, args.bootstrap, rng)

            dm_m, dm_lo, dm_hi = boot_cluster_mean(dm, cl, args.bootstrap, rng)

            fin = np.isfinite(sd)
            sd_m, sd_lo, sd_hi = boot_cluster_mean(sd[fin], cl[fin], args.bootstrap, rng)

            ru_m, ru_lo, ru_hi = boot_cluster_mean(ru, cl, args.bootstrap, rng)

            line = (

                f"{model_name:10} [{tag:12}] n={len(ss):4d}  "

                f"D_goal={dg_m:.2f}[{dg_lo:.2f},{dg_hi:.2f}]cm  "

                f"D_mask={dm_m:.2f}[{dm_lo:.2f},{dm_hi:.2f}]cm  "

                f"S_dir={sd_m:+.3f}[{sd_lo:+.3f},{sd_hi:+.3f}]  "

                f"R_util={100*ru_m:.1f}[{100*ru_lo:.1f},{100*ru_hi:.1f}]%"

            )

            summary_lines.append(line)

            summary_csv.append(

                {

                    "model": model_name,

                    "subset": tag,

                    "n": len(ss),

                    "D_goal_mean": dg_m,

                    "D_goal_lo": dg_lo,

                    "D_goal_hi": dg_hi,

                    "D_mask_mean": dm_m,

                    "R_util_mean": ru_m,

                }

            )


    if "b" in model_specs and len(model_specs) > 1:
        summary_lines.append("")
        summary_lines.append("=== vs Original B (delta; lower dD_goal => more goal-sensitive than B) ===")
        b_rows = {r["pair_id"]: r for r in per_rows if r["model"] == "b"}
        for model_name in model_specs:
            if model_name == "b":
                continue
            sub = [r for r in per_rows if r["model"] == model_name]
            paired = [r for r in sub if r["pair_id"] in b_rows]
            if not paired:
                continue
            dg = np.array([r["D_goal_cm"] - b_rows[r["pair_id"]]["D_goal_cm"] for r in paired])
            dm = np.array([r["D_mask_cm"] - b_rows[r["pair_id"]]["D_mask_cm"] for r in paired])
            ru = np.array([r["R_util"] - b_rows[r["pair_id"]]["R_util"] for r in paired])
            cl = np.array([r["traj_name"] for r in paired])
            dg_m, dg_lo, dg_hi = boot_cluster_mean(dg, cl, args.bootstrap, rng)
            dm_m, dm_lo, dm_hi = boot_cluster_mean(dm, cl, args.bootstrap, rng)
            ru_m, ru_lo, ru_hi = boot_cluster_mean(ru, cl, args.bootstrap, rng)
            summary_lines.append(
                f"{model_name:14} [all         ] n={len(paired):4d}  "
                f"dD_goal={dg_m:+.2f}[{dg_lo:+.2f},{dg_hi:+.2f}]cm  "
                f"dD_mask={dm_m:+.2f}[{dm_lo:+.2f},{dm_hi:+.2f}]cm  "
                f"dR_util={100*ru_m:+.1f}[{100*ru_lo:+.1f},{100*ru_hi:+.1f}]pp"
            )
            summary_csv.append(
                {
                    "model": f"{model_name}_vs_b",
                    "subset": "all",
                    "n": len(paired),
                    "D_goal_mean": dg_m,
                    "D_goal_lo": dg_lo,
                    "D_goal_hi": dg_hi,
                    "D_mask_mean": dm_m,
                    "R_util_mean": ru_m,
                }
            )

    with open(os.path.join(args.out_dir, "summary.txt"), "w", encoding="utf-8") as f:

        f.write("\n".join(summary_lines) + "\n")

    with open(os.path.join(args.out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:

        w = csv.DictWriter(f, fieldnames=list(summary_csv[0].keys()))

        w.writeheader()

        w.writerows(summary_csv)

    print("\n".join(summary_lines))

    print(f"Wrote {csv_path}")

if __name__ == "__main__":

    main()

