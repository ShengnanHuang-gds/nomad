from pathlib import Path



p = Path(__file__).resolve().parents[1] / "eval_counterfactual_goal.py"

t = p.read_text(encoding="utf-8")



t = t.replace('"D_alternative_cm": d_wrong,', '"D_alternative_cm": d_alternative,')



if "pair_diag = write_pair_diagnostics" not in t:

    t = t.replace(

        "    pairs = build_pairs(dataset, moments, args)",

        "    pair_diag = write_pair_diagnostics(dataset, moments, args, args.out_dir)\n"

        "    pairs = build_pairs(dataset, moments, args)",

        1,

    )



ab = """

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

"""



if "D_visual_ablation_cm" not in t:

    old = "            d_mask = trajectory_d_cm(pred_a, pred_mask, meters)\n\n            s_dir = direction_consistency"

    new = "            d_mask = trajectory_d_cm(pred_a, pred_mask, meters)\n" + ab + "\n            s_dir = direction_consistency"

    if old not in t:

        raise SystemExit("ablation anchor missing")

    t = t.replace(old, new)

    t = t.replace(

        '"D_mask_cm": d_mask,',

        '"D_mask_cm": d_mask_full,\n'

        '                    "D_mask_full_cm": d_mask_full,\n'

        '                    "D_visual_ablation_cm": d_visual,\n'

        '                    "D_pos_ablation_cm": d_pos,',

    )



if '"checkpoints"' not in t:

    t = t.replace(

        '    meta = {\n        "n_pairs": len(pairs),',

        '    meta = {\n'

        '        "seed": args.seed,\n'

        '        "num_samples": args.num_samples,\n'

        '        "meters_per_dataset_unit": meters,\n'

        '        "checkpoints": {\n'

        '            "b": args.checkpoint_b,\n'

        '            "pathact8_e": os.path.join(args.run_dir_e, args.checkpoint_e),\n'

        '            "dino_head": args.dino_head,\n'

        '            "wp_head": args.wp_head,\n'

        '        },\n'

        '        "configs": {"b": args.config_b, "e": args.config_e},\n'

        '        "pair_diagnostics_file": os.path.join(args.out_dir, "pair_diagnostics.json"),\n'

        '        "n_pairs": len(pairs),',

    )



p.write_text(t, encoding="utf-8")

print("applied fixes to", p)

