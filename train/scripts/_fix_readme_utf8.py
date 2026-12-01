from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "logs" / "revalidation"

(ROOT / "pathact8_residual_export" / "README.md").write_text(
    """# pathact8 residual export (Phase 3)

Diagnose the deploy **~17.75 cm** far ADE without retraining or restoring missing historical baseline checkpoints. Existing baseline CSVs in `audit_pure_far_candidates/` remain valid for overall stats; note **checkpoint missing** where applicable.

## Preflight + 20-frame check (no GPU export)

From `visualnav-transformer/train`:

```powershell
$env:PYTHONPATH="..\\diffusion_policy"
python -u export_pathact8_residual.py --dry-run --max-frames 20 `
  --frames-csv logs/revalidation/eval_audit_pathact8_far/paired_frames_far_20-40.csv
```

## Smoke export (20 frames, after dry-run OK)

```powershell
$env:PYTHONPATH="..\\diffusion_policy"
python -u export_pathact8_residual.py --max-frames 20 `
  --frames-csv logs/revalidation/eval_audit_pathact8_far/paired_frames_far_20-40.csv `
  --out-dir logs/revalidation/pathact8_residual_export/smoke20
```

## Full Locked far 1000 (run only when ready)

```powershell
$env:PYTHONPATH="..\\diffusion_policy"
python -u export_pathact8_residual.py `
  --frames-csv logs/revalidation/eval_audit_pathact8_far/paired_frames_far_20-40.csv `
  --out-dir logs/revalidation/pathact8_residual_export/full1000
```

## Outputs

| File | Contents |
|------|----------|
| `residual_export.npz` | `wp_path_raw_m`, `wp_path_dataset`, `nav_pred_samples` `[N,S,8,2]`, `nav_pred_mean`, `gt_actions`, `mu_units`, `e_dino_pos`, dirs/kappa |
| `meta.json` | Run config, checkpoint hashes, mean ADE sanity |
| `frames.csv` | Per-row ADE (cm) for quick joins |

Stack defaults match `eval_audit_pathact8_far/eval_command.txt` (`blend_path`, `wp_poly`, `path_units=dataset`).
""",
    encoding="utf-8",
    newline="\n",
)

(ROOT / "audit_supplement" / "phase3_diagnostics" / "README.md").write_text(
    """# Phase 3 — Per-step / per-sample diagnostics

**Status:** export script added; full 1000 NPZ not run until smoke passes.

Use `train/export_pathact8_residual.py` (defaults = deploy pathact8 audit). Commands:

- Dry-run 20: see `train/logs/revalidation/pathact8_residual_export/README.md`
- Outputs: `residual_export.npz` (`nav_pred_samples`, `wp_path_*`, `gt_actions`), `meta.json`, `frames.csv`

Do not conflate with Oracle 2×2 in `eval_audit_pathact8_far/` or counterfactual D_mask metrics.

Schema sketch: `meta_schema.json` in this folder.
""",
    encoding="utf-8",
    newline="\n",
)

print("OK")
