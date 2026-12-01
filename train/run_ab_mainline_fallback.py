"""Step A: deployable goal-fallback / WP-reject on turnhard kappa blend.

Tune on trajectory CV (no GT wp_err). Features: wp_kappa, goal–WP angle.
Constraint: use_all >= kappa_blend - margin. Objective: maximize turn use.
Locked report once with the CV-chosen rule (+ unconstrained oracle peek for reference).
"""
from __future__ import annotations

import csv
import json
import os
from collections import Counter

import cv2  # noqa: F401
import numpy as np

from adaptive_blend import angle_between_deg
from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
from eval_by_distance import load_config, load_paired_frames
from eval_goal_fallback_sweep import KW_GRID, THETA_GRID, pick_ade, rule_kw_theta, use_cm
from eval_goal_head import make_split_dataset, meters_per_unit
from eval_position_noise import boot_mean, subset_index

TURNHARD = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05"
ABLATION = os.path.join(TURNHARD, "eval_blend_ablation", "ablation_per_frame.npz")
ATTR = "logs/revalidation/wp_oracle_attribution/attribution_per_frame.npz"
OUT = "logs/revalidation/ab_mainline_fallback"
MARGIN = 0.05
FOLDS = 5
SEED = 0


def load_turnhard():
    d = np.load(ABLATION)
    names = [str(x) for x in d["names"].tolist()]
    ib = names.index("kappa blend")
    ig = names.index("goal head (direct)")
    ade_mask = d["ade_mask"].astype(np.float64)
    ade_b = d[f"ade_{ib}"].astype(np.float64)
    ade_g = d[f"ade_{ig}"].astype(np.float64)
    gd = d["goal_dir"].astype(np.float32)
    wd = d["wp_dir"].astype(np.float32)
    wk = d["wp_kappa"].astype(np.float64)
    theta = angle_between_deg(gd, wd).astype(np.float64)
    traj = d["traj"]
    attr = np.load(ATTR)
    turn = attr["turn_strict"].astype(bool)
    hard45 = attr["wp_bearing_err_deg"].astype(np.float64) >= 45.0
    return ade_mask, ade_b, ade_g, wk, theta, traj, turn, hard45


def sweep(ade_mask, ade_b, ade_g, wk, theta, turn_mask, margin, k_u):
    rows, best = [], None
    for mode in ("and", "kw_only", "theta_only"):
        for tk in KW_GRID:
            for tt in THETA_GRID:
                pick = rule_kw_theta(wk, theta, tk, tt, mode)
                ade = pick_ade(ade_b, ade_g, pick)
                ua = use_cm(ade_mask, ade)
                ut = use_cm(ade_mask[turn_mask], ade[turn_mask]) if turn_mask.any() else float("nan")
                feasible = ua + 1e-9 >= k_u - margin
                row = {
                    "mode": mode,
                    "tau_kw": float(tk),
                    "tau_theta": float(tt),
                    "frac_goal": float(pick.mean()),
                    "use_all": float(ua),
                    "use_turn": float(ut),
                    "feasible": bool(feasible),
                }
                rows.append(row)
                if not feasible:
                    continue
                # Prefer higher turn use; break ties with all use, then fewer fallbacks
                key = (ut, ua, -row["frac_goal"])
                if best is None or key > best["_key"]:
                    best = dict(row)
                    best["_key"] = key
    if best is not None:
        best.pop("_key", None)
    return rows, best


def cv_choose(ade_mask, ade_b, ade_g, wk, theta, traj, turn, margin):
    uniq = np.array(sorted(set(traj.tolist())))
    rng = np.random.default_rng(SEED)
    rng.shuffle(uniq)
    folds = [set(uniq[i::FOLDS].tolist()) for i in range(FOLDS)]
    chosen = []
    fold_rows = []
    for i, held in enumerate(folds):
        train = np.array([t not in held for t in traj], dtype=bool)
        # tune on train trajs only
        k_u = use_cm(ade_mask[train], ade_b[train])
        _, best = sweep(
            ade_mask[train],
            ade_b[train],
            ade_g[train],
            wk[train],
            theta[train],
            turn[train],
            margin,
            k_u,
        )
        if best is None:
            best = {"mode": "kw_only", "tau_kw": 0.0, "tau_theta": 9999.0, "frac_goal": 0.0}
        # score on held-out
        hold = np.array([t in held for t in traj], dtype=bool)
        pick = rule_kw_theta(wk[hold], theta[hold], best["tau_kw"], best["tau_theta"], best["mode"])
        ade = pick_ade(ade_b[hold], ade_g[hold], pick)
        am_h = ade_mask[hold]
        ua = use_cm(am_h, ade)
        turn_hold = turn[hold]
        ut = use_cm(am_h[turn_hold], ade[turn_hold]) if turn_hold.any() else float("nan")
        ku = use_cm(am_h, ade_b[hold])
        gu = use_cm(am_h, ade_g[hold])
        fold_rows.append(
            {
                "fold": i,
                "n": int(hold.sum()),
                "kappa": ku,
                "goal": gu,
                "policy": ua,
                "policy_turn": ut,
                **{k: best[k] for k in ("mode", "tau_kw", "tau_theta", "frac_goal")},
            }
        )
        chosen.append((best["mode"], best["tau_kw"], best["tau_theta"]))
    # majority vote on discrete rule
    mode, tk, tt = Counter(chosen).most_common(1)[0][0]
    return {"mode": mode, "tau_kw": tk, "tau_theta": tt}, fold_rows


def report(ade_mask, ade_b, ade_g, wk, theta, turn, hard45, rule, sets, rng):
    pick = rule_kw_theta(wk, theta, rule["tau_kw"], rule["tau_theta"], rule["mode"])
    ade = pick_ade(ade_b, ade_g, pick)
    out = {"frac_goal": float(pick.mean()), "rule": rule}
    for sn in ("all", "turn 0.30m/45deg", "B masked spread"):
        idx = np.flatnonzero(sets[sn])
        for tag, a in (("kappa", ade_b), ("goal", ade_g), ("policy", ade)):
            b = boot_mean(ade_mask[idx] - a[idx], subset_index(len(idx), 1000, rng))
            out[f"{sn}|{tag}"] = {
                "use_cm": 100.0 * float(b[0]),
                "lo": 100.0 * float(b[1]),
                "hi": 100.0 * float(b[2]),
            }
    ih = np.flatnonzero(hard45)
    for tag, a in (("kappa", ade_b), ("goal", ade_g), ("policy", ade)):
        b = boot_mean(ade_mask[ih] - a[ih], subset_index(len(ih), 1000, rng))
        out[f"hard45|{tag}"] = {
            "use_cm": 100.0 * float(b[0]),
            "lo": 100.0 * float(b[1]),
            "hi": 100.0 * float(b[2]),
        }
    return out, pick


def main():
    os.makedirs(OUT, exist_ok=True)
    ade_mask, ade_b, ade_g, wk, theta, traj, turn, hard45 = load_turnhard()
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    sets, _, _ = frame_sets(dataset, load_paired_frames(PAIRED_FRAMES), meters_per_unit(dataset), SPREAD_NPZ)

    k_u = use_cm(ade_mask, ade_b)
    g_u = use_cm(ade_mask, ade_g)
    cv_rule, fold_rows = cv_choose(ade_mask, ade_b, ade_g, wk, theta, traj, turn, MARGIN)
    # also full-data constrained (optimistic peek; labeled)
    _, peek = sweep(ade_mask, ade_b, ade_g, wk, theta, turn, MARGIN, k_u)

    rng = np.random.default_rng(7)
    locked, pick = report(ade_mask, ade_b, ade_g, wk, theta, turn, hard45, cv_rule, sets, rng)
    locked_peek = None
    if peek is not None:
        locked_peek, _ = report(ade_mask, ade_b, ade_g, wk, theta, turn, hard45, peek, sets, rng)

    lines = [
        "=== Step A: turnhard WP reject / goal fallback ===",
        f"base kappa {k_u:+.2f}  goal {g_u:+.2f}  margin {MARGIN}",
        f"CV-chosen rule: {cv_rule}",
        f"frac_goal on locked: {locked['frac_goal']:.3f}",
        "",
        "--- Locked (CV rule, report once) ---",
    ]
    for sn in ("all", "turn 0.30m/45deg", "B masked spread", "hard45"):
        def fmt(tag):
            r = locked[f"{sn}|{tag}"]
            return f"{r['use_cm']:+.2f} [{r['lo']:+.2f},{r['hi']:+.2f}]"

        lines.append(
            f"[{sn}] kappa {fmt('kappa')}  goal {fmt('goal')}  policy {fmt('policy')}"
        )
    lines.append("")
    lines.append("--- 5-fold traj CV (held-out means) ---")
    for fr in fold_rows:
        lines.append(
            f"fold{fr['fold']}: n={fr['n']} kappa {fr['kappa']:+.2f} goal {fr['goal']:+.2f} "
            f"policy {fr['policy']:+.2f} turn {fr['policy_turn']:+.2f} | {fr['mode']} kw<{fr['tau_kw']} th>{fr['tau_theta']}"
        )
    if peek:
        lines.append("")
        lines.append(f"--- Optimistic full-data constrained (peek): {peek} ---")
        for sn in ("all", "turn 0.30m/45deg", "hard45"):
            r = locked_peek[f"{sn}|policy"]
            lines.append(f"[{sn}] peek policy {r['use_cm']:+.2f} [{r['lo']:+.2f},{r['hi']:+.2f}]")
    else:
        lines.append("No feasible constrained rule on full data.")

    # delta vs kappa
    d_all = locked["all|policy"]["use_cm"] - locked["all|kappa"]["use_cm"]
    d_turn = locked["turn 0.30m/45deg|policy"]["use_cm"] - locked["turn 0.30m/45deg|kappa"]["use_cm"]
    lines.append("")
    lines.append(f"CV policy - kappa: all {d_all:+.2f} cm | turn {d_turn:+.2f} cm")
    if abs(d_all) < 0.05 and d_turn < 0.15:
        lines.append("Readout: reject does not beat kappa blend under deployable features + all-use constraint.")
    elif d_all >= -0.05 and d_turn >= 0.15:
        lines.append("Readout: reject helps turn without hurting all — carry rule into Step B eval.")
    else:
        lines.append("Readout: mixed; keep kappa as default deploy, treat reject as optional.")

    text = "\n".join(lines) + "\n"
    print(text)
    open(os.path.join(OUT, "summary.txt"), "w", encoding="utf-8").write(text)
    json.dump(
        {"cv_rule": cv_rule, "peek": peek, "locked": locked, "folds": fold_rows, "margin": MARGIN},
        open(os.path.join(OUT, "best.json"), "w", encoding="utf-8"),
        indent=2,
    )
    with open(os.path.join(OUT, "cv_folds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fold_rows[0].keys()))
        w.writeheader()
        w.writerows(fold_rows)
    np.savez_compressed(os.path.join(OUT, "pick_goal.npz"), pick_goal=pick.astype(np.bool_))
    print("Saved", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
