"""Patch eval_counterfactual_goal.py: cluster bootstrap, D_alternative, cond ablation, pair diagnostics."""

from __future__ import annotations



import json

import re

from pathlib import Path



ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "eval_counterfactual_goal.py"





def collapse_blank_lines(text: str) -> str:

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text





OLD_BOOT = '''def boot_cluster_mean(values: np.ndarray, clusters: np.ndarray, n_boot: int, rng: np.random.Generator):

    values = np.asarray(values, dtype=np.float64)

    uniq = np.unique(clusters)

    if len(values) == 0:

        return float("nan"), float("nan"), float("nan")

    mean = float(values.mean())

    if n_boot <= 0 or len(uniq) < 2:

        return mean, mean, mean

    boots = []

    for _ in range(n_boot):

        pick = rng.choice(uniq, size=len(uniq), replace=True)

        mask = np.isin(clusters, pick)

        boots.append(values[mask].mean())

    lo, hi = np.quantile(boots, [0.025, 0.975])

    return mean, float(lo), float(hi)'''



NEW_BOOT = '''def boot_cluster_mean(values: np.ndarray, clusters: np.ndarray, n_boot: int, rng: np.random.Generator):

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

    return mean, float(lo), float(hi)'''





OLD_DIFFUSE_SIG = '''def diffuse_xy(model, scheduler, batch_obs, batch_goal, goal_mask, noise, num_samples, device, pos_row=None, pos_dim=0):'''



NEW_DIFFUSE = '''def diffuse_xy(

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

    """pos_on_mask=False: masked goal image but keep positional conditioning (visual ablation)."""'''





OLD_DIFFUSE_ELSE = '''        if goal_mask == 0:

            cond = append_goal_pos(cond, pos, mask_flag)

        else:

            cond = append_goal_pos(cond, zeros, mask_flag)'''



NEW_DIFFUSE_ELSE = '''        if goal_mask == 0:

            cond = append_goal_pos(cond, pos, mask_flag)

        else:

            use = pos if pos_on_mask else zeros

            cond = append_goal_pos(cond, use, mask_flag)'''





DIAG_BLOCK = '''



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

'''





def main():

    text = TARGET.read_text(encoding="utf-8")

    text = collapse_blank_lines(text)



    if "def write_pair_diagnostics" not in text:

        anchor = "def build_pairs(dataset, moments, args)"

        text = text.replace(anchor, DIAG_BLOCK.strip() + "\n\n\n" + anchor)



    if OLD_BOOT.replace("\n", "\n\n") in text:

        text = text.replace(OLD_BOOT.replace("\n", "\n\n"), NEW_BOOT)

    elif OLD_BOOT in text:

        text = text.replace(OLD_BOOT, NEW_BOOT)

    else:

        raise SystemExit("boot_cluster_mean block not found")



    text = text.replace("D_wrong", "D_alternative")

    text = text.replace("wrong goal", "alternative goal")

    text = text.replace("Third direction", "Third on-traj goal")



    if "pos_on_mask" not in text:

        text = text.replace(OLD_DIFFUSE_SIG, NEW_DIFFUSE)

        text = text.replace(OLD_DIFFUSE_ELSE, NEW_DIFFUSE_ELSE)



    # Main: diagnostics + richer meta + conditioning ablations

    if "write_pair_diagnostics" not in text.split("def main")[1][:2500]:

        text = text.replace(

            "    pairs = build_pairs(dataset, moments, args)\n    if not pairs:",

            "    pair_diag = write_pair_diagnostics(dataset, moments, args, args.out_dir)\n"

            "    pairs = build_pairs(dataset, moments, args)\n    if not pairs:",

        )



    if '"checkpoints"' not in text:

        text = text.replace(

            '    meta = {\n        "n_pairs": len(pairs),',

            '    meta = {\n        "seed": args.seed,\n        "num_samples": args.num_samples,\n'

            '        "meters_per_dataset_unit": meters,\n        "units": "ADE-style distances in cm; '

            'steps in dataset units",\n        "checkpoints": {\n            "b": args.checkpoint_b,\n'

            '            "pathact8_e": os.path.join(args.run_dir_e, args.checkpoint_e),\n'

            '            "dino_head": args.dino_head,\n            "wp_head": args.wp_head,\n        },\n'

            '        "configs": {"b": args.config_b, "e": args.config_e},\n'

            '        "pair_diagnostics_preview": pair_diag,\n        "n_pairs": len(pairs),',

        )



    # Conditioning ablation preds (after pred_mask line)

    ablation_snippet = '''

            d_visual = d_pos = d_mask_full = d_mask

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

                d_mask_full = d_mask

            elif pos_dim == 0:

                d_visual = d_mask

                d_pos = trajectory_d_cm(pred_a, pred_d, meters) * 0.0  # B has no pos cond

                d_mask_full = d_mask

'''

    if "D_visual_ablation_cm" not in text:

        text = text.replace(

            "            d_mask = trajectory_d_cm(pred_a, pred_mask, meters)\n            s_dir = direction_consistency",

            "            d_mask = trajectory_d_cm(pred_a, pred_mask, meters)\n" + ablation_snippet.strip()

            + "\n            s_dir = direction_consistency",

        )

        text = text.replace(

            '"D_mask_cm": d_mask,\n                    "D_alternative_cm": d_wrong,',

            '"D_mask_cm": d_mask_full,\n                    "D_mask_full_cm": d_mask_full,\n'

            '                    "D_visual_ablation_cm": d_visual,\n                    "D_pos_ablation_cm": d_pos,\n'

            '                    "D_alternative_cm": d_alternative,',

        )

        text = text.replace("d_wrong = float", "d_alternative = float")

        text = text.replace("d_wrong = trajectory", "d_alternative = trajectory")



    # Fix summary bootstrap for S_dir: align clusters with finite sd

    text = text.replace(

        "sd_m, sd_lo, sd_hi = boot_cluster_mean(sd[np.isfinite(sd)], cl[np.isfinite(sd)], args.bootstrap, rng)",

        "fin = np.isfinite(sd)\n            sd_m, sd_lo, sd_hi = boot_cluster_mean(sd[fin], cl[fin], args.bootstrap, rng)",

    )



    doc_fix = (

        "  D_alternative  A vs third on-traj goal C when available\n"

        "  D_visual_ablation / D_pos_ablation / D_mask_full  conditioning ablation vs full A\n"

    )

    if "D_visual_ablation" not in text.split('"""')[1]:

        text = text.replace("  D_wrong", "  D_alternative", 1)

        text = text.replace(

            "  D_mask   same for goal A vs masked goal",

            "  D_mask_full  mask visual + clear pos (PathAct8)\n"

            "  D_visual_ablation / D_pos_ablation  isolate visual vs positional cond",

            1,

        )



    TARGET.write_text(collapse_blank_lines(text), encoding="utf-8")

    print("patched", TARGET)





if __name__ == "__main__":

    main()

