"""Apply scheme registry patch to eval_counterfactual_goal.py."""
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "eval_counterfactual_goal.py"

_SCHEMES_INSERT = r"""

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

"""

_COMPARE_BLOCK = """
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

"""


def main():
    text = TARGET.read_text(encoding="utf-8")
    if "SCHEMES: dict[str, CfDeployScheme]" in text:
        print("already patched")
        return
    anchor = 'PATHACT8_WP = "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth"'
    i = text.find(anchor)
    if i < 0:
        raise SystemExit("anchor missing")
    end = text.find("\n@dataclass(frozen=True)\n\nclass GoalRef:", i)
    if end < 0:
        raise SystemExit("GoalRef missing")
    insert = _SCHEMES_INSERT
    text = text[:end] + insert + text[end:]
    old = "    wp_scale,\n\n):"
    new = "    wp_scale,\n\n    goal_pos_mode: str = \"blend_path\",\n\n):"
    if old not in text:
        raise SystemExit("deploy_pos_row tail missing")
    text = text.replace(old, new, 1)
    text = text.replace('        goal_pos_mode="blend_path",', "        goal_pos_mode=goal_pos_mode,", 1)
    text = text.replace(
        '    p.add_argument("--models", default="b,pathact8", help="comma: b, pathact8")',
        '    p.add_argument("--models", default="all", help="b, all, or: e_dino_d2,e_dino_d3,e_dino_blend,blend2,blend_path18,pathact8")',
        1,
    )
    start = text.find('    want = {m.strip().lower() for m in args.models.split(",") if m.strip()}')
    end_rng = text.find("    rng = np.random.default_rng(args.seed)", start)
    if start < 0 or end_rng < 0:
        raise SystemExit("load block missing")
    new_load = (
        "    want = resolve_models_arg(args.models)\n\n"
        "    model_specs, scheme_deploy, wp_heads, loc_model, dino_head, rows, features, meta_schemes = load_scheme_models(\n"
        "        want, device, config_b, args\n"
        "    )\n"
        "    meta[\"schemes\"] = meta_schemes\n"
        "    meta[\"models\"] = sorted(model_specs.keys())\n"
        "    with open(os.path.join(args.out_dir, \"meta.json\"), \"w\", encoding=\"utf-8\") as f:\n\n"
        "        json.dump(meta, f, indent=2)\n\n"
    )
    text = text[:start] + new_load + text[end_rng:]
    early = (
        '    with open(os.path.join(args.out_dir, "meta.json"), "w", encoding="utf-8") as f:\n\n'
        "        json.dump(meta, f, indent=2)\n\n"
    )
    text = text.replace(early, "", 1)
    text = text.replace(
        '            if pos_dim > 0 and model_name == "pathact8":',
        "            sch = scheme_deploy.get(model_name)\n\n            if pos_dim > 0 and sch is not None:",
        1,
    )
    repls = [
        (
            """                    pos_a = deploy_pos_row(

                        loc_model, dino_head, wp_head, features, rows, dataset,

                        traj, t, pair.goal_a.goal_time, obs, goal_a, device, pos_dim, meters,

                        args.path_gate, args.path_source, args.wp_scale,

                    )""",
            """                    wp_h = wp_heads.get(sch.wp_head) if sch.wp_head else None

                    pos_a = deploy_pos_row(

                        loc_model, dino_head, wp_h, features, rows, dataset,

                        traj, t, pair.goal_a.goal_time, obs, goal_a, device, pos_dim, meters,

                        sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                    )""",
        ),
        (
            """                    pos_d = deploy_pos_row(

                        loc_model, dino_head, wp_head, features, rows, dataset,

                        traj, t, pair.goal_d.goal_time, obs, goal_d, device, pos_dim, meters,

                        args.path_gate, args.path_source, args.wp_scale,

                    )""",
            """                    pos_d = deploy_pos_row(

                        loc_model, dino_head, wp_h, features, rows, dataset,

                        traj, t, pair.goal_d.goal_time, obs, goal_d, device, pos_dim, meters,

                        sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                    )""",
        ),
        (
            """                        pos_c = deploy_pos_row(

                            loc_model, dino_head, wp_head, features, rows, dataset,

                            traj, t, pair.goal_c.goal_time, obs, goal_c, device, pos_dim, meters,

                            args.path_gate, args.path_source, args.wp_scale,

                        )""",
            """                        pos_c = deploy_pos_row(

                            loc_model, dino_head, wp_h, features, rows, dataset,

                            traj, t, pair.goal_c.goal_time, obs, goal_c, device, pos_dim, meters,

                            sch.path_gate, sch.path_source, sch.wp_scale, sch.goal_pos_mode,

                        )""",
        ),
    ]
    for old, new in repls:
        if old not in text:
            raise SystemExit(f"repl missing: {old[:60]!r}")
        text = text.replace(old, new, 1)
    compare_anchor = '    with open(os.path.join(args.out_dir, "summary.txt"), "w", encoding="utf-8") as f:'
    compare = _COMPARE_BLOCK
    if compare_anchor not in text:
        raise SystemExit("summary anchor missing")
    text = text.replace(compare_anchor, compare + compare_anchor, 1)
    text = text.replace(
        '                    "pathact8_pos_mode": args.pathact8_pos_mode if model_name == "pathact8" else "",',
        '                    "deploy_pos_mode": args.pathact8_pos_mode if model_name in scheme_deploy else "",',
        1,
    )
    TARGET.write_text(text, encoding="utf-8")
    print("patched", TARGET)


if __name__ == "__main__":
    main()
