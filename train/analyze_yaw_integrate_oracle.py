"""GT yaw through the deploy integrator, versus the true endpoint direction.

No model weights. Uses the same per-step dyaw labels as training
(_future_dyaw_deg) and integrated_yaw_unit_direction.

Two questions:
  1. Real dyaw + equal steps: how far is the integrated direction from the endpoint?
  2. Real dyaw + the real distance of each step: does that error drop?

Also records whether yaw at the start or the end of a step matches the
direction the robot actually moved, and a turn-then-move probe. That probe is
not the deploy path.
"""
import json
import os
import pickle

import numpy as np
import torch
from tqdm import tqdm

from eval_by_distance import load_config
from train_goal_dino import (
    DFT_VAL_LIST,
    _future_dyaw_deg,
    frame_turn_strict,
    path_winding_deg,
)
from yaw_traj import integrated_yaw_unit_direction

HORIZON = 8
MIN_GOAL_M = 0.3
OUT_DIR = os.path.join("logs", "revalidation", "yaw_integrate_oracle")


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def _unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.clip(n, 1e-8, None)


def _ang_deg(a, b):
    c = np.clip((a * b).sum(-1), -1.0, 1.0)
    return np.degrees(np.arccos(c))


def _stats(err):
    err = np.asarray(err, dtype=np.float64)
    if len(err) == 0:
        return {"n": 0}
    return {
        "n": int(len(err)),
        "median": float(np.median(err)),
        "mean": float(np.mean(err)),
        "p90": float(np.percentile(err, 90)),
        "pct_gt15": float(100.0 * np.mean(err > 15)),
        "pct_gt30": float(100.0 * np.mean(err > 30)),
        "pct_gt45": float(100.0 * np.mean(err > 45)),
    }


def _integrate(dyaw_rad, step_len=None, yaw_first=False):
    parts = []
    for i in range(0, len(dyaw_rad), 8192):
        d = torch.from_numpy(dyaw_rad[i : i + 8192])
        sl = None if step_len is None else torch.from_numpy(step_len[i : i + 8192])
        with torch.no_grad():
            u = integrated_yaw_unit_direction(d, sl, yaw_first=yaw_first)
        parts.append(u.numpy())
    return np.concatenate(parts, axis=0)


def _chord_dir(local_steps, equal):
    v = local_steps.astype(np.float64, copy=True)
    nrm = np.linalg.norm(v, axis=-1, keepdims=True)
    if equal:
        good = nrm > 1e-6
        v = np.divide(v, np.clip(nrm, 1e-8, None), where=good)
        v = np.where(good, v, 0.0)
    s = v.sum(axis=1)
    return _unit(s)


def _fmt(st):
    if st.get("n", 0) == 0:
        return "n=0"
    return (
        f"n={st['n']}  med={st['median']:.2f}  mean={st['mean']:.2f}  "
        f"p90={st['p90']:.2f}  >15={st['pct_gt15']:.1f}%  >30={st['pct_gt30']:.1f}%  "
        f">45={st['pct_gt45']:.1f}%"
    )


def _load_frames(config, val_trajs):
    data_config = config["datasets"]["go_stanford"]
    index_path = os.path.join(
        data_config["train"],
        f"dataset_dist_{config['distance']['min_dist_cat']}_to_{config['distance']['max_dist_cat']}"
        f"_context_{config.get('context_type', 'temporal')}_n{config['context_size']}"
        f"_slack_{data_config.get('end_slack', 0)}_pred_{config['len_traj_pred']}.pkl",
    )
    with open(index_path, "rb") as f:
        index_to_data, _goals = pickle.load(f)
    by_traj = {}
    for traj_name, curr, _max_goal in index_to_data:
        by_traj.setdefault(traj_name, set()).add(int(curr))
    spacing = int(data_config.get("waypoint_spacing", 1))
    horizon = int(config["len_traj_pred"])
    if horizon != HORIZON:
        raise ValueError(f"expected horizon {HORIZON}, config has {horizon}")
    meters_per_unit = float(data_config.get("metric_waypoint_spacing", 0.25)) * spacing

    dyaws, lengs, ends, locals, winds, stricts, is_val = [], [], [], [], [], [], []
    step_len_all, yaw_before, yaw_after, step_dyaw = [], [], [], []
    n_skip = 0
    yaw_abs_max = 0.0
    for traj_name, currs in tqdm(by_traj.items(), desc="traj"):
        with open(os.path.join(data_config["data_folder"], traj_name, "traj_data.pkl"), "rb") as f:
            traj = pickle.load(f)
        pos = np.asarray(traj["position"], dtype=np.float64).reshape(-1, 2)
        yaw = np.array([float(np.ravel(y)[0]) for y in traj["yaw"]], dtype=np.float64)
        n = min(len(pos), len(yaw))
        yaw_abs_max = max(yaw_abs_max, float(np.max(np.abs(yaw[:n]))) if n else 0.0)
        val = traj_name in val_trajs
        for curr in currs:
            if curr < 0 or curr + horizon >= n:
                n_skip += 1
                continue
            d = pos[curr + horizon] - pos[curr]
            c, s = np.cos(yaw[curr]), np.sin(yaw[curr])
            end = np.array([d[0] * c + d[1] * s, -d[0] * s + d[1] * c], dtype=np.float64)
            if np.linalg.norm(end) < MIN_GOAL_M:
                n_skip += 1
                continue
            dy = _future_dyaw_deg(traj, curr, spacing, horizon).astype(np.float32)
            leng = np.zeros(horizon, dtype=np.float32)
            local = np.zeros((horizon, 2), dtype=np.float32)
            for k in range(horizon):
                i0 = min(curr + k * spacing, n - 1)
                i1 = min(curr + (k + 1) * spacing, n - 1)
                delta = pos[i1] - pos[i0]
                leng[k] = float(np.linalg.norm(delta))
                local[k, 0] = delta[0] * c + delta[1] * s
                local[k, 1] = -delta[0] * s + delta[1] * c
                if leng[k] >= 1e-4:
                    motion = np.arctan2(delta[1], delta[0])
                    step_len_all.append(leng[k])
                    yaw_before.append(float(np.degrees(abs(_wrap(motion - yaw[i0])))))
                    yaw_after.append(float(np.degrees(abs(_wrap(motion - yaw[i1])))))
                    step_dyaw.append(abs(float(dy[k])))
            dyaws.append(dy)
            lengs.append(leng)
            ends.append(end.astype(np.float32))
            locals.append(local)
            winds.append(path_winding_deg(traj, curr, spacing, horizon))
            stricts.append(bool(frame_turn_strict(traj, curr, spacing, horizon, meters_per_unit)))
            is_val.append(val)
    print(
        f"frames kept {len(dyaws)} skipped {n_skip} spacing {spacing} "
        f"|yaw|max {yaw_abs_max:.3f} rad"
    )
    return {
        "dyaw_deg": np.stack(dyaws),
        "step_len": np.stack(lengs),
        "end": np.stack(ends),
        "local": np.stack(locals),
        "winding": np.asarray(winds, dtype=np.float64),
        "strict": np.asarray(stricts, dtype=bool),
        "is_val": np.asarray(is_val, dtype=bool),
        "step_len_all": np.asarray(step_len_all, dtype=np.float64),
        "yaw_before": np.asarray(yaw_before, dtype=np.float64),
        "yaw_after": np.asarray(yaw_after, dtype=np.float64),
        "step_dyaw": np.asarray(step_dyaw, dtype=np.float64),
    }


def _subset_table(err, mask, names):
    out = {}
    for name, m in names:
        sel = mask & m
        out[name] = {k: _stats(err[k][sel]) for k in err}
    return out


def _align_stats(before, after, dyaw, lengths):
    rows = {}
    for name, m in (
        ("steps_len>=1cm", lengths >= 0.01),
        ("turning_|dyaw|>=10deg", (lengths >= 0.01) & (dyaw >= 10)),
        ("straight_|dyaw|<5deg", (lengths >= 0.01) & (dyaw < 5)),
    ):
        if not np.any(m):
            rows[name] = {"n": 0}
            continue
        b, a = before[m], after[m]
        rows[name] = {
            "n": int(m.sum()),
            "yaw_at_step_start_med": float(np.median(b)),
            "yaw_at_step_start_p90": float(np.percentile(b, 90)),
            "yaw_at_step_end_med": float(np.median(a)),
            "yaw_at_step_end_p90": float(np.percentile(a, 90)),
        }
    return rows


def _last_dyaw_sensitivity(dyaw_rad, step_len):
    """Finite difference on the 8th dyaw. Deploy (move then turn) should be ~0."""
    n = min(4096, len(dyaw_rad))
    d0 = dyaw_rad[:n].copy()
    d1 = d0.copy()
    d1[:, -1] += 0.05
    sl = step_len[:n]
    out = {}
    for name, yaw_first, sl_use in (
        ("move_then_turn_unit", False, None),
        ("move_then_turn_true_len", False, sl),
        ("turn_then_move_unit", True, None),
        ("turn_then_move_true_len", True, sl),
    ):
        a = _integrate(d0, sl_use, yaw_first=yaw_first)
        b = _integrate(d1, sl_use, yaw_first=yaw_first)
        out[name] = float(np.median(_ang_deg(a, b)))
    return out


def main():
    config = load_config("config/nomad_b40.yaml")
    with open(DFT_VAL_LIST, encoding="utf-8") as f:
        val_trajs = {line.strip() for line in f if line.strip()}
    data = _load_frames(config, val_trajs)
    dyaw = np.deg2rad(data["dyaw_deg"]).astype(np.float32)
    step_len = data["step_len"]
    end_u = _unit(data["end"].astype(np.float64))

    pred = {
        "yaw_equal": _integrate(dyaw, None, yaw_first=False),
        "yaw_true_len": _integrate(dyaw, step_len, yaw_first=False),
        "yaw_equal_turn_first": _integrate(dyaw, None, yaw_first=True),
        "yaw_true_len_turn_first": _integrate(dyaw, step_len, yaw_first=True),
        "chord_equal": _chord_dir(data["local"], equal=True),
        "chord_true_len": _chord_dir(data["local"], equal=False),
    }
    err = {k: _ang_deg(v, end_u) for k, v in pred.items()}
    mean_len = step_len.mean(axis=1)
    min_len = step_len.min(axis=1)
    ratio = np.divide(min_len, np.clip(mean_len, 1e-8, None))
    wind = data["winding"]
    groups = [
        ("all", np.ones(len(wind), dtype=bool)),
        ("winding<30", wind < 30),
        ("winding>=45", wind >= 45),
        ("winding>=90", wind >= 90),
        ("strict_turn", data["strict"]),
        ("uneven_min/mean<0.25", ratio < 0.25),
        ("even_min/mean>=0.75", ratio >= 0.75),
    ]
    report = {
        "population": {
            "config": "config/nomad_b40.yaml",
            "val_list": DFT_VAL_LIST,
            "horizon": HORIZON,
            "min_goal_m": MIN_GOAL_M,
            "n_frames": int(len(wind)),
            "n_val": int(data["is_val"].sum()),
            "n_train": int((~data["is_val"]).sum()),
            "step_len_median": float(np.median(data["step_len_all"])),
            "step_len_p10": float(np.percentile(data["step_len_all"], 10)),
            "step_len_p90": float(np.percentile(data["step_len_all"], 90)),
            "note": (
                "yaw_equal / yaw_true_len use integrated_yaw_unit_direction "
                "(move, then add dyaw). turn_first is a probe. "
                "chord_* walks each real displacement, not the yaw integrator."
            ),
        },
        "last_dyaw_plus_0.05rad_median_dir_change_deg": _last_dyaw_sensitivity(dyaw, step_len),
        "yaw_vs_motion_deg": _align_stats(
            data["yaw_before"], data["yaw_after"], data["step_dyaw"], data["step_len_all"]
        ),
        "val": _subset_table(err, data["is_val"], groups),
        "train": _subset_table(err, ~data["is_val"], groups),
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    lines = [
        "GT dyaw integrated vs true endpoint direction (degrees).",
        "yaw_equal: real yaw, unit steps, deploy order (move then turn).",
        "yaw_true_len: real yaw, real step length, same order.",
        "chord_equal: real displacement direction, unit steps (not the yaw integrator).",
        "chord_true_len: sum of real steps; should be ~0 if the body frame is consistent.",
        "",
    ]
    keys = (
        "yaw_equal",
        "yaw_true_len",
        "yaw_equal_turn_first",
        "yaw_true_len_turn_first",
        "chord_equal",
        "chord_true_len",
    )
    for split in ("val", "train"):
        lines.append(f"=== {split} ===")
        for gname, _m in groups:
            lines.append(f"[{gname}]")
            block = report[split][gname]
            for k in keys:
                lines.append(f"  {k:28s} {_fmt(block[k])}")
        lines.append("")
    lines.append("yaw vs motion heading (abs deg), steps with length>=1cm:")
    for name, row in report["yaw_vs_motion_deg"].items():
        lines.append(f"  {name}: {json.dumps(row)}")
    lines.append("last dyaw +0.05 rad, median direction change deg:")
    lines.append("  " + json.dumps(report["last_dyaw_plus_0.05rad_median_dir_change_deg"]))
    text = "\n".join(lines) + "\n"
    with open(os.path.join(OUT_DIR, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
