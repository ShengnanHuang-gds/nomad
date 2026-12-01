"""LiDAR quality report + multi-view viz for extract_4hz/*.npz (no re-record)."""

from __future__ import annotations



import argparse

import csv

import json

from pathlib import Path



import matplotlib



matplotlib.use("Agg")

import matplotlib.pyplot as plt

import numpy as np



try:

    import open3d as o3d



    HAS_O3D = True

except ImportError:

    HAS_O3D = False



RANGE_BINS = [(0, 5), (5, 10), (10, 20), (20, 40), (40, 80), (80, 1e9)]





def load_xyz(npz_path: Path) -> np.ndarray:

    return np.load(npz_path)["xyz"].astype(np.float64)





def point_stats(xyz: np.ndarray) -> dict:

    n = int(xyz.shape[0])

    if n == 0:

        return {"n": 0}

    r = np.linalg.norm(xyz, axis=1)

    z = xyz[:, 2]

    nan_inf = int((~np.isfinite(xyz)).any(axis=1).sum())

    near_zero = int((r < 0.05).sum())

    rings = {}

    for lo, hi in RANGE_BINS:

        label = f"{lo}_{hi if hi < 1e8 else 'inf'}m"

        rings[label] = int(((r >= lo) & (r < hi)).sum())

    return {

        "n": n,

        "nan_inf_rows": nan_inf,

        "near_origin_r_lt_5cm": near_zero,

        "range_m_min": float(r.min()),

        "range_m_p50": float(np.percentile(r, 50)),

        "range_m_p95": float(np.percentile(r, 95)),

        "range_m_max": float(r.max()),

        "z_m_min": float(z.min()),

        "z_m_p50": float(np.percentile(z, 50)),

        "z_m_p95": float(np.percentile(z, 95)),

        "z_m_max": float(z.max()),

        "rings": rings,

    }





def subsample(xyz: np.ndarray, max_pts: int, seed: int = 0) -> np.ndarray:

    if xyz.shape[0] <= max_pts:

        return xyz

    rng = np.random.default_rng(seed)

    idx = rng.choice(xyz.shape[0], max_pts, replace=False)

    return xyz[idx]





def save_histograms(xyz: np.ndarray, out_dir: Path, tag: str) -> None:

    r = np.linalg.norm(xyz, axis=1)

    z = xyz[:, 2]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    axes[0].hist(z, bins=80, color="steelblue", edgecolor="none")

    axes[0].set_xlabel("Z (m)")

    axes[0].set_ylabel("count")

    axes[0].set_title("Z height distribution")

    axes[0].grid(True, alpha=0.3)

    axes[1].hist(r, bins=80, color="darkorange", edgecolor="none")

    axes[1].set_xlabel("range ||xyz|| (m)")

    axes[1].set_ylabel("count")

    axes[1].set_title("Distance distribution")

    axes[1].grid(True, alpha=0.3)

    fig.suptitle(tag)

    fig.tight_layout()

    fig.savefig(out_dir / f"{tag}_hist_z_range.png", dpi=130)

    plt.close(fig)





def save_2d_projections(xyz: np.ndarray, out_dir: Path, tag: str) -> None:

    xyzs = subsample(xyz, 25000)

    x, y, z = xyzs[:, 0], xyzs[:, 1], xyzs[:, 2]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))

    sc0 = axes[0].scatter(y, x, c=z, s=0.25, cmap="viridis", alpha=0.6)

    axes[0].set_xlabel("Y (m)")

    axes[0].set_ylabel("X (m)")

    axes[0].set_title("XY BEV (color=Z)")

    axes[0].set_aspect("equal")

    plt.colorbar(sc0, ax=axes[0], fraction=0.046, label="Z")

    sc1 = axes[1].scatter(x, z, c=y, s=0.25, cmap="coolwarm", alpha=0.6)

    axes[1].set_xlabel("X (m)")

    axes[1].set_ylabel("Z (m)")

    axes[1].set_title("XZ side (color=Y)")

    plt.colorbar(sc1, ax=axes[1], fraction=0.046, label="Y")

    sc2 = axes[2].scatter(y, z, c=x, s=0.25, cmap="plasma", alpha=0.6)

    axes[2].set_xlabel("Y (m)")

    axes[2].set_ylabel("Z (m)")

    axes[2].set_title("YZ side (color=X)")

    plt.colorbar(sc2, ax=axes[2], fraction=0.046, label="X")

    for ax in axes:

        ax.grid(True, alpha=0.3)

    fig.suptitle(tag)

    fig.tight_layout()

    fig.savefig(out_dir / f"{tag}_proj_xy_xz_yz.png", dpi=130)

    plt.close(fig)





def save_o3d_views(xyz: np.ndarray, out_dir: Path, tag: str) -> str:

    """Return method used: open3d | matplotlib3d."""

    pts = subsample(xyz, 80000)

    if HAS_O3D and pts.shape[0] > 0:

        pcd = o3d.geometry.PointCloud()

        pcd.points = o3d.utility.Vector3dVector(pts)

        z = pts[:, 2]

        z0, z1 = float(z.min()), float(z.max())

        if z1 > z0:

            t = (z - z0) / (z1 - z0)

        else:

            t = np.zeros_like(z)

        colors = plt.cm.viridis(t)[:, :3]

        pcd.colors = o3d.utility.Vector3dVector(colors)

        o3d.io.write_point_cloud(str(out_dir / f"{tag}_cloud.ply"), pcd)

        try:

            vis = o3d.visualization.Visualizer()

            vis.create_window(visible=False, width=1280, height=720)

            vis.add_geometry(pcd)

            opt = vis.get_render_option()

            opt.point_size = 1.5

            opt.background_color = np.asarray([0.05, 0.05, 0.08])

            ctr = vis.get_view_control()

            ctr.set_front([0.4, -0.6, -0.4])

            ctr.set_lookat([10, 0, 0])

            ctr.set_up([0, 0, 1])

            ctr.set_zoom(0.35)

            vis.poll_events()

            vis.update_renderer()

            vis.capture_screen_image(str(out_dir / f"{tag}_o3d_3d.png"), do_render=True)

            vis.destroy_window()

            return "open3d"

        except Exception as e:

            print(f"open3d offscreen failed ({e}), fallback matplotlib 3d")



    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401



    pts = subsample(xyz, 15000)

    fig = plt.figure(figsize=(10, 8))

    ax = fig.add_subplot(111, projection="3d")

    ax.scatter(

        pts[:, 0],

        pts[:, 1],

        pts[:, 2],

        c=pts[:, 2],

        s=0.3,

        cmap="viridis",

        alpha=0.5,

    )

    ax.set_xlabel("X")

    ax.set_ylabel("Y")

    ax.set_zlabel("Z")

    ax.set_title(f"{tag} — 3D (matplotlib subsample)")

    fig.savefig(out_dir / f"{tag}_3d_matplotlib.png", dpi=130)

    plt.close(fig)

    return "matplotlib3d"





def corpus_report(lidar_dir: Path, manifest_rows: list[dict]) -> dict:

    counts = []

    p95_ranges = []

    z_spans = []

    empty = 0

    for r in manifest_rows:

        p = lidar_dir / Path(r["lidar"]).name

        if not p.is_file():

            continue

        xyz = load_xyz(p)

        st = point_stats(xyz)

        counts.append(st["n"])

        if st["n"] == 0:

            empty += 1

            continue

        p95_ranges.append(st["range_m_p95"])

        z_spans.append(st["z_m_max"] - st["z_m_min"])

    counts_arr = np.asarray(counts, dtype=np.float64)

    return {

        "frames": len(counts),

        "empty_frames": empty,

        "points_per_frame_min": int(counts_arr.min()) if len(counts_arr) else 0,

        "points_per_frame_median": float(np.median(counts_arr)) if len(counts_arr) else 0,

        "points_per_frame_p05": float(np.percentile(counts_arr, 5)) if len(counts_arr) else 0,

        "points_per_frame_p95": float(np.percentile(counts_arr, 95)) if len(counts_arr) else 0,

        "points_per_frame_max": int(counts_arr.max()) if len(counts_arr) else 0,

        "range_p95_m_median": float(np.median(p95_ranges)) if p95_ranges else 0,

        "z_span_m_median": float(np.median(z_spans)) if z_spans else 0,

    }





def pick_frames(manifest_rows: list[dict], extra: list[int]) -> list[int]:

    idxs = set(extra)

    if manifest_rows:

        idxs.add(0)

        idxs.add(len(manifest_rows) // 2)

        idxs.add(len(manifest_rows) - 1)

        by_n = sorted(manifest_rows, key=lambda r: int(r.get("lidar_points") or 0))

        idxs.add(int(by_n[0]["index"]))

        idxs.add(int(by_n[-1]["index"]))

        by_pair = sorted(manifest_rows, key=lambda r: float(r["pair_dt_ms"]), reverse=True)

        for r in by_pair[:2]:

            idxs.add(int(r["index"]))

    return sorted(idxs)





def visualize_frame(root: Path, index: int, out_dir: Path) -> dict:

    npz = root / "lidar" / f"{index:06d}.npz"

    tag = f"frame_{index:06d}"

    frame_out = out_dir / tag

    frame_out.mkdir(parents=True, exist_ok=True)

    xyz = load_xyz(npz)

    st = point_stats(xyz)

    st["index"] = index

    st["npz"] = str(npz)

    save_histograms(xyz, frame_out, tag)

    save_2d_projections(xyz, frame_out, tag)

    st["viz_3d"] = save_o3d_views(xyz, frame_out, tag)

    with (frame_out / f"{tag}_stats.json").open("w", encoding="utf-8") as f:

        json.dump(st, f, indent=2)

    return st





def write_summary(out_dir: Path, corpus: dict, frame_stats: list[dict]) -> None:

    lines = [

        "LiDAR quality check (extract_4hz npz)",

        "=====================================",

        "",

        "Corpus (all manifest frames):",

        json.dumps(corpus, indent=2),

        "",

        "Note: extract_mcap_sync_4hz.py drops non-finite XYZ when saving npz;",

        "NaN/Inf in npz should be 0 — check raw bag if you need pre-filter ratio.",

        "",

        "Per-frame detail dirs: lidar_quality/frame_XXXXXX/",

        "",

    ]

    for st in frame_stats:

        lines.append(

            f"  index {st['index']:6d}  n={st.get('n', 0):6d}  "

            f"range_p95={st.get('range_m_p95', 0):.2f}m  "

            f"z=[{st.get('z_m_min', 0):.2f}, {st.get('z_m_max', 0):.2f}]  "

            f"3d={st.get('viz_3d', '?')}"

        )

    (out_dir / "summary.txt").write_text("\n".join(lines), encoding="utf-8")

    (out_dir / "corpus.json").write_text(json.dumps(corpus, indent=2), encoding="utf-8")

    (out_dir / "frames.json").write_text(json.dumps(frame_stats, indent=2), encoding="utf-8")





def main():

    ap = argparse.ArgumentParser()

    ap.add_argument(

        "--root",

        type=Path,

        default=Path(r"D:/BaiduNetdiskDownload/all_20260928_112352/extract_4hz"),

    )

    ap.add_argument("--out", type=Path, default=None)

    ap.add_argument("--frames", type=str, default="", help="comma indices, default auto-pick")

    args = ap.parse_args()

    root = args.root

    out_dir = args.out or (root / "lidar_quality")

    out_dir.mkdir(parents=True, exist_ok=True)



    manifest_path = root / "manifest.csv"

    rows = list(csv.DictReader(manifest_path.open(encoding="utf-8")))

    corpus = corpus_report(root / "lidar", rows)



    if args.frames.strip():

        indices = [int(x.strip()) for x in args.frames.split(",") if x.strip()]

    else:

        indices = pick_frames(rows, extra=[0])



    frame_stats = []

    for i in indices:

        print(f"visualize {i} ...")

        frame_stats.append(visualize_frame(root, i, out_dir))



    write_summary(out_dir, corpus, frame_stats)

    print("wrote", out_dir / "summary.txt")





if __name__ == "__main__":

    main()

