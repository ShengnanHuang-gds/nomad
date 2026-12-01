"""2h sprint: hard/turn blend-harm autopsy + mid-horizon representation ceiling.

Innovation hypothesis: on turns, GT direction at step 2/4 differs from step-8
endpoint (~20 deg). Kappa-blend may need mid-path tangent, not endpoint-8.

Outputs under logs/revalidation/ab_autopsy_midhorizon/
"""
from __future__ import annotations

import csv
import json
import os
import pickle

import cv2  # noqa: F401
import numpy as np
import torch

from adaptive_blend import angle_between_deg
from analyze_wp_hard120 import path_kinematics, yaw_scalar, wrap_rad
from eval_by_distance import load_config, load_paired_frames
from eval_d_direct import E_CHECKPOINT, unit
from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
from eval_goal_head import make_split_dataset, meters_per_unit
from eval_position_noise import boot_mean, load_model, subset_index
from eval_testtime import DINO_TEST_PREDICTIONS, rollout
from eval_waypoint_head import blend, head_predict
from revalidate import CACHE_ROOT
from train_e_dino import load_dino_head, read_tokens
from train_goal_dino import load_cache

TURNHARD_ABL = (
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation_per_frame.npz"
)
ATTR = "logs/revalidation/wp_oracle_attribution/attribution_per_frame.npz"
YAW_CSV = "logs/revalidation/yaw_overlap_analysis/per_frame_yaw_overlap.csv"
MH_RUN = "logs/nomad_d/p4_ctx2_multi_horizon_248_2026_10_25_10_25_34"
OUT = "logs/revalidation/ab_autopsy_midhorizon"


def use_cm(mask, ade):
    return 100.0 * float((mask - ade).mean())


def load_orb(moments):
    lookup = {}
    if os.path.isfile(YAW_CSV):
        with open(YAW_CSV, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("group") != "20-40":
                    continue
                lookup[(row["traj"], int(row["t"]), int(row["goal_time"]))] = (
                    int(row["orb"]) if row["orb"] != "-1" else -1
                )
    orbs = []
    for n, t, goals in moments:
        g = [x[4] for x in goals if x[0] == "20-40"][0]
        orbs.append(lookup.get((n, t, g), -1))
    return np.asarray(orbs, dtype=np.int32)


def locked_items(moments):
    items = []
    for n, t, goals in moments:
        g = [x[4] for x in goals if x[0] == "20-40"][0]
        items.append((n, t, g))
    return items


def gt_dirs_at_steps(dataset, items, steps=(2, 4, 8)):
    """Unit body-frame chord direction from t to t+k*spacing."""
    spacing = int(dataset.waypoint_spacing)
    out = {k: [] for k in steps}
    for name, t, _g in items:
        data_path = os.path.join(dataset.data_folder, name)

        pkl = os.path.join(data_path, "traj_data.pkl")
        if not os.path.isfile(pkl):
            pkls = [f for f in os.listdir(data_path) if f.endswith(".pkl")]
            pkl = os.path.join(data_path, pkls[0])
        with open(pkl, "rb") as f:
            td = pickle.load(f)
        pos = np.asarray(td["position"])
        yaw0 = float(np.ravel(td["yaw"][t])[0])
        c, s = np.cos(yaw0), np.sin(yaw0)
        p0 = pos[t][:2].astype(np.float64)
        for k in steps:
            idx = min(t + k * spacing, len(pos) - 1)
            d = pos[idx][:2].astype(np.float64) - p0
            # to body frame
            local = np.array([c * d[0] + s * d[1], -s * d[0] + c * d[1]], dtype=np.float64)
            nrm = np.linalg.norm(local)
            if nrm < 1e-6:
                local = np.array([1.0, 0.0])
            else:
                local = local / nrm
            out[k].append(local.astype(np.float32))
    return {k: np.stack(v) for k, v in out.items()}


def kinematics_batch(dataset, items):
    spacing = int(dataset.waypoint_spacing)
    horizon = int(dataset.len_traj_pred)
    rows = []
    for name, t, g in items:
        data_path = os.path.join(dataset.data_folder, name)
        pkl = os.path.join(data_path, "traj_data.pkl")
        if not os.path.isfile(pkl):
            pkls = [f for f in os.listdir(data_path) if f.endswith(".pkl")]
            pkl = os.path.join(data_path, pkls[0])
        with open(pkl, "rb") as f:
            td = pickle.load(f)
        kin = path_kinematics(td, t, g, spacing, horizon)
        rows.append(kin)
    # path_kinematics returns dict-like fields
    keys = rows[0].keys() if isinstance(rows[0], dict) else None
    if keys is None:
        raise RuntimeError("path_kinematics format unexpected")
    return {k: np.asarray([r[k] for r in rows]) for k in keys}


def autopsy(ade_mask, ade_b, ade_g, wk, gk, theta, wp_err, goal_err, turn, hard45, orb, kin):
    harm = (ade_b - ade_g) > 0  # blend worse ADE than goal => harm
    lines = ["=== Autopsy: frames where kappa blend HARMS vs goal head ===", ""]
    for subset, mask in (
        ("all", np.ones(len(harm), bool)),
        ("turn_strict", turn),
        ("hard45", hard45),
        ("turn&hard45", turn & hard45),
        ("harm", harm),
        ("harm&turn", harm & turn),
        ("harm&hard45", harm & hard45),
    ):
        m = mask
        n = int(m.sum())
        if n < 5:
            continue
        lines.append(f"[{subset}] n={n} harm_rate={100*harm[m].mean():.1f}%")
        lines.append(
            f"  med wp_err={np.median(wp_err[m]):.1f} goal_err={np.median(goal_err[m]):.1f} "
            f"theta={np.median(theta[m]):.1f} wk={np.median(wk[m]):.1f} gk={np.median(gk[m]):.1f}"
        )
        if "path_winding_8" in kin:
            lines.append(
                f"  med wind8={np.median(kin['path_winding_8'][m]):.1f} "
                f"past_wind3={np.median(kin['past_winding_3'][m]):.1f} "
                f"chord_arc={np.median(kin['chord_arc_ratio'][m]):.3f}"
            )
        if orb is not None:
            o = orb[m]
            valid = o >= 0
            lines.append(
                f"  orb mean={o[valid].mean():.1f} low_orb(<8)={100*(o[valid]<8).mean():.1f}%" if valid.any() else "  orb n/a"
            )
        # taxonomy on this subset among harm frames
        h = m & harm
        if h.sum() >= 5:
            # 1 kappa miscal: wp bad but kappa high
            miscal = h & (wp_err >= 45) & (wk >= np.median(wk))
            # 2 geom ambiguity: high chord/arc or high wind8
            geom = h & (kin["chord_arc_ratio"] >= 1.12)
            # 3 invisible turn: future wind high, past wind low, orb low
            invis = h & (kin["path_winding_8"] >= 90) & (kin["past_winding_3"] < 25)
            if orb is not None:
                invis = invis & (orb >= 0) & (orb < 8)
            # 4 both heads bad
            both = h & (wp_err >= 45) & (goal_err >= 30)
            # 5 goal ok wp bad (classic)
            gok = h & (goal_err < 15) & (wp_err >= 45)
            lines.append(
                f"  taxonomy among harm: miscal_hiK {100*miscal.sum()/h.sum():.0f}% | "
                f"geom_chord {100*geom.sum()/h.sum():.0f}% | "
                f"invis_turn {100*invis.sum()/h.sum():.0f}% | "
                f"both_bad {100*both.sum()/h.sum():.0f}% | "
                f"goalOK_wpBAD {100*gok.sum()/h.sum():.0f}%"
            )
        lines.append("")
    # kappa calibration: corr(log wk, -wp_err) on turn
    def spearman(x, y):
        rx = x.argsort().argsort().astype(np.float64)
        ry = y.argsort().argsort().astype(np.float64)
        if rx.std() < 1e-9 or ry.std() < 1e-9:
            return float("nan")
        return float(np.corrcoef(rx, ry)[0, 1])

    lines.append("--- Kappa calibration (higher wk should mean lower wp_err) ---")
    for name, m in (("all", np.ones(len(wk), bool)), ("turn", turn), ("hard45", hard45)):
        lines.append(f"  {name}: spearman(wk, -wp_err)={spearman(wk[m], -wp_err[m]):+.3f}")
    return "\n".join(lines) + "\n", harm


def boot_report(ade_mask, ades, sets, hard45, turn, rng):
    lines = []
    for sn, idx in list(sets.items()) + [("hard45", hard45), ("turn_strict", turn)]:
        if isinstance(idx, np.ndarray) and idx.dtype == bool:
            ii = np.flatnonzero(idx)
        else:
            ii = np.flatnonzero(sets[sn]) if sn in sets else np.flatnonzero(idx)
        if len(ii) < 5:
            continue
        lines.append(f"[{sn}] n={len(ii)}")
        for name, ade in ades.items():
            b = boot_mean(ade_mask[ii] - ade[ii], subset_index(len(ii), 1000, rng))
            lines.append(f"  {name:<28} {100*b[0]:+.2f} [{100*b[1]:+.2f}, {100*b[2]:+.2f}]")
    return "\n".join(lines)


def predict_mh(run_dir, items, device):
    head, meta = load_dino_head(os.path.join(run_dir, "dino_dir_best.pth"), device)
    cache_path, rows, cmeta = load_cache(CACHE_ROOT, "test")
    feats = np.load(os.path.join(cache_path, "features.npy"), mmap_mode="r")
    # primary
    d8, k8 = head_predict(head, items, rows, feats, device)
    # aux if present
    aux = {}
    context = max(0, int(head.kind.shape[0]) - 2)
    horizons = list(getattr(head, "aux_horizons", ()) or ())
    if horizons:
        dirs = {h: [] for h in horizons}
        kaps = {h: [] for h in horizons}
        bs = 256
        with torch.no_grad():
            for start in range(0, len(items), bs):
                chunk = items[start : start + bs]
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
                if len(out) > 2 and isinstance(out[2], list):
                    for i, h in enumerate(horizons):
                        dirs[h].append(out[2][i][0].float().cpu().numpy())
                        kaps[h].append(out[2][i][1].float().cpu().numpy())
        aux = {h: (np.concatenate(dirs[h]), np.concatenate(kaps[h])) for h in horizons if dirs[h]}
    return d8, k8, aux, head


def main():
    os.makedirs(OUT, exist_ok=True)
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    abl = np.load(TURNHARD_ABL)
    names = [str(x) for x in abl["names"].tolist()]
    ib, ig = names.index("kappa blend"), names.index("goal head (direct)")
    ade_mask = abl["ade_mask"].astype(np.float64)
    ade_b = abl[f"ade_{ib}"].astype(np.float64)
    ade_g = abl[f"ade_{ig}"].astype(np.float64)
    gd = abl["goal_dir"].astype(np.float32)
    gk = abl["goal_kappa"].astype(np.float64)
    wd = abl["wp_dir"].astype(np.float32)
    wk = abl["wp_kappa"].astype(np.float64)
    theta = angle_between_deg(gd, wd)
    attr = np.load(ATTR)
    wp_err = attr["wp_bearing_err_deg"].astype(np.float64)
    goal_err = attr["goal_bearing_err_deg"].astype(np.float64)
    turn = attr["turn_strict"].astype(bool)
    hard45 = wp_err >= 45.0

    config = load_config("config/nomad_b40.yaml")
    dataset = make_split_dataset(config, "test")
    moments = load_paired_frames(PAIRED_FRAMES)
    items = locked_items(moments)
    assert len(items) == 1000
    orb = load_orb(moments)
    print("computing kinematics...", flush=True)
    kin = kinematics_batch(dataset, items)
    text, harm = autopsy(ade_mask, ade_b, ade_g, wk, gk, theta, wp_err, goal_err, turn, hard45, orb, kin)
    print(text)
    open(os.path.join(OUT, "autopsy.txt"), "w", encoding="utf-8").write(text)

    # mid-horizon GT dirs
    print("GT mid-horizon dirs...", flush=True)
    gtd = gt_dirs_at_steps(dataset, items, (2, 4, 8))
    # spread stats
    spread_lines = ["=== GT direction spread vs endpoint-8 (locked) ==="]
    for k in (2, 4):
        ang = angle_between_deg(gtd[k], gtd[8])
        for sn, m in (("all", np.ones(1000, bool)), ("turn", turn), ("hard45", hard45), ("harm", harm)):
            spread_lines.append(
                f"d{k}-d8 [{sn}] med={np.median(ang[m]):.1f} p90={np.percentile(ang[m],90):.1f}"
            )
    print("\n".join(spread_lines))

    pred = dict(np.load(DINO_TEST_PREDICTIONS))
    fm = pred["group"] == "20-40"
    order = np.argsort(pred["frame_index"][fm], kind="stable")
    steps = pred["b_dist"][fm][order].astype(np.float32)

    positions = {
        "goal head (direct)": (gd * steps[:, None]).astype(np.float32),
        "kappa blend ep8 (turnhard)": (blend(gd, gk.astype(np.float32), wd, wk.astype(np.float32)) * steps[:, None]).astype(np.float32),
        "GT d8 * B": (gtd[8] * steps[:, None]).astype(np.float32),
        "GT d4 * B": (gtd[4] * steps[:, None]).astype(np.float32),
        "GT d2 * B": (gtd[2] * steps[:, None]).astype(np.float32),
        "kappa blend GT-d4": (blend(gd, gk.astype(np.float32), gtd[4], np.full(1000, float(np.median(wk)), np.float32)) * steps[:, None]).astype(np.float32),
        "kappa blend GT-d2": (blend(gd, gk.astype(np.float32), gtd[2], np.full(1000, float(np.median(wk)), np.float32)) * steps[:, None]).astype(np.float32),
        "kappa blend GT-d8": (blend(gd, gk.astype(np.float32), gtd[8], np.full(1000, float(np.median(wk)), np.float32)) * steps[:, None]).astype(np.float32),
    }
    # use true wp kappa from attribution for GT blends (oracle kappa)
    wk_f = wk.astype(np.float32)
    positions["kappa blend GT-d4 (wk)"] = (blend(gd, gk.astype(np.float32), gtd[4], wk_f) * steps[:, None]).astype(np.float32)
    positions["kappa blend GT-d2 (wk)"] = (blend(gd, gk.astype(np.float32), gtd[2], wk_f) * steps[:, None]).astype(np.float32)
    positions["kappa blend GT-d8 (wk)"] = (blend(gd, gk.astype(np.float32), gtd[8], wk_f) * steps[:, None]).astype(np.float32)

    # deployable MH head
    if os.path.isdir(MH_RUN):
        print("MH head predict...", flush=True)
        d8p, k8p, aux, _ = predict_mh(MH_RUN, items, device)
        positions["MH primary(d8) blend"] = (blend(gd, gk.astype(np.float32), d8p, k8p) * steps[:, None]).astype(np.float32)
        for h, (dh, kh) in aux.items():
            positions[f"MH aux d{h} blend"] = (blend(gd, gk.astype(np.float32), dh, kh) * steps[:, None]).astype(np.float32)
            # also replace turnhard WP with MH aux alone for diagnosis
            positions[f"MH aux d{h} only"] = (dh * steps[:, None]).astype(np.float32)

    print("E-oracle rollout...", flush=True)
    model, scheduler = load_model(load_config("config/nomad_e_oracle.yaml"), E_CHECKPOINT, device)
    ade_mask_r, ades = rollout(
        model, scheduler, dataset, items, positions, device, num_samples=8, batch_size=64, seed=0, desc="midH"
    )
    # prefer ablation mask consistency; use rollout mask
    sets, _, _ = frame_sets(dataset, moments, meters_per_unit(dataset), SPREAD_NPZ)
    rng = np.random.default_rng(7)
    report = boot_report(ade_mask_r, ades, sets, hard45, turn, rng)
    print(report)

    # innovation readout
    def u(name, mask):
        return use_cm(ade_mask_r[mask], ades[name][mask])

    all_m = np.ones(1000, bool)
    innov = [
        "=== Innovation readout ===",
        f"turnhard kappa blend all={u('kappa blend ep8 (turnhard)', all_m):+.2f} turn={u('kappa blend ep8 (turnhard)', turn):+.2f}",
        f"GT-d8 blend (wk) all={u('kappa blend GT-d8 (wk)', all_m):+.2f} turn={u('kappa blend GT-d8 (wk)', turn):+.2f}",
        f"GT-d4 blend (wk) all={u('kappa blend GT-d4 (wk)', all_m):+.2f} turn={u('kappa blend GT-d4 (wk)', turn):+.2f}",
        f"GT-d2 blend (wk) all={u('kappa blend GT-d2 (wk)', all_m):+.2f} turn={u('kappa blend GT-d2 (wk)', turn):+.2f}",
    ]
    for h in (2, 4):
        key = f"MH aux d{h} blend"
        if key in ades:
            innov.append(f"{key} all={u(key, all_m):+.2f} turn={u(key, turn):+.2f}")
    # decide
    gap_turn = u("kappa blend GT-d4 (wk)", turn) - u("kappa blend GT-d8 (wk)", turn)
    gap_all = u("kappa blend GT-d4 (wk)", all_m) - u("kappa blend GT-d8 (wk)", all_m)
    innov.append(f"GT-d4 - GT-d8 blend: all {gap_all:+.2f} | turn {gap_turn:+.2f} cm")
    if gap_turn >= 0.25:
        innov.append(
            "FINDING: mid-horizon GT tangent beats endpoint-8 on turns — "
            "next train should target step-4 (or blend d4+d8), not more hard oversample."
        )
    else:
        innov.append(
            "FINDING: mid-horizon GT does not clearly beat endpoint-8 — "
            "bottleneck is not horizon choice; look at observability/taxonomy instead."
        )
    innov_text = "\n".join(innov) + "\n"
    print(innov_text)

    open(os.path.join(OUT, "spread.txt"), "w", encoding="utf-8").write("\n".join(spread_lines) + "\n")
    open(os.path.join(OUT, "rollout.txt"), "w", encoding="utf-8").write(report + "\n")
    open(os.path.join(OUT, "innovation.txt"), "w", encoding="utf-8").write(innov_text)
    open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8").write(text + "\n" + "\n".join(spread_lines) + "\n\n" + report + "\n\n" + innov_text)
    np.savez_compressed(
        os.path.join(OUT, "per_frame.npz"),
        ade_mask=ade_mask_r,
        harm=harm,
        **{f"ade_{k.replace(' ', '_').replace('(', '').replace(')', '').replace('*', 'x')}": v for k, v in ades.items()},
    )
    json.dump(
        {
            "gap_d4_minus_d8_all": gap_all,
            "gap_d4_minus_d8_turn": gap_turn,
            "n_harm": int(harm.sum()),
            "n_hard45": int(hard45.sum()),
        },
        open(os.path.join(OUT, "metrics.json"), "w"),
        indent=2,
    )
    print("Saved", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
