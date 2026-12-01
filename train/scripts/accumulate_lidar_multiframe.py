"""Multi-frame LiDAR merge via pairwise ICP (no SLAM pose in bag)."""

from __future__ import annotations



import argparse

import csv

import json

from pathlib import Path



import matplotlib



matplotlib.use("Agg")

import matplotlib.pyplot as plt

import numpy as np

import open3d as o3d





def load_xyz(root: Path, index: int) -> np.ndarray:

    p = root / "lidar" / f"{index:06d}.npz"

    return np.load(p)["xyz"].astype(np.float64)





def to_o3d(xyz: np.ndarray, voxel: float) -> o3d.geometry.PointCloud:

    pcd = o3d.geometry.PointCloud()

    pcd.points = o3d.utility.Vector3dVector(xyz)

    if voxel > 0:

        pcd = pcd.voxel_down_sample(voxel)

    radius = voxel * 3 if voxel > 0 else 0.5

    pcd.estimate_normals(

        search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=radius, max_nn=30)

    )

    return pcd





def icp_delta(

    source: o3d.geometry.PointCloud, target: o3d.geometry.PointCloud, max_dist: float

):

    reg = o3d.pipelines.registration.registration_icp(

        source,

        target,

        max_dist,

        np.eye(4),

        o3d.pipelines.registration.TransformationEstimationPointToPlane(),

        o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=50),

    )

    return reg.transformation, float(reg.fitness), float(reg.inlier_rmse)





def merge_frames(

    root: Path,

    indices: list[int],

    voxel: float = 0.08,

    icp_max_dist: float = 0.6,

):

    clouds_raw = [load_xyz(root, i) for i in indices]

    T_world = np.eye(4)

    poses = [T_world.copy()]

    icp_log = []



    target = to_o3d(clouds_raw[0], voxel)

    merged_pts = [clouds_raw[0]]

    merged_colors = [np.tile(np.array([[0.2, 0.6, 1.0]]), (clouds_raw[0].shape[0], 1))]



    cmap = plt.cm.tab10

    for j in range(1, len(indices)):

        src_raw = clouds_raw[j]

        src = to_o3d(src_raw, voxel)

        T_delta, fit, rmse = icp_delta(src, target, icp_max_dist)

        T_world = T_world @ np.linalg.inv(T_delta)

        poses.append(T_world.copy())

        icp_log.append(

            {

                "from_index": indices[j - 1],

                "to_index": indices[j],

                "fitness": fit,

                "inlier_rmse": rmse,

            }

        )

        src_full = o3d.geometry.PointCloud()

        src_full.points = o3d.utility.Vector3dVector(src_raw)

        src_full.transform(T_world)

        pts_w = np.asarray(src_full.points)

        merged_pts.append(pts_w)

        c = np.array(cmap(j % 10)[:3])

        merged_colors.append(np.tile(c, (pts_w.shape[0], 1)))

        target = to_o3d(np.vstack(merged_pts), voxel)



    return {

        "indices": indices,

        "merged_xyz": np.vstack(merged_pts),

        "merged_rgb": np.vstack(merged_colors),

        "naive_xyz": np.vstack(clouds_raw),

        "poses": [p.tolist() for p in poses],

        "icp_log": icp_log,

    }





def save_o3d_png(xyz: np.ndarray, rgb: np.ndarray | None, path: Path):

    pcd = o3d.geometry.PointCloud()

    show = xyz

    show_rgb = rgb

    if xyz.shape[0] > 120000:

        idx = np.random.default_rng(0).choice(xyz.shape[0], 120000, replace=False)

        show = xyz[idx]

        show_rgb = rgb[idx] if rgb is not None else None

    pcd.points = o3d.utility.Vector3dVector(show)

    if show_rgb is not None:

        pcd.colors = o3d.utility.Vector3dVector(show_rgb)

    else:

        z = show[:, 2]

        z0, z1 = float(z.min()), float(z.max())

        t = (z - z0) / (z1 - z0 + 1e-9)

        pcd.colors = o3d.utility.Vector3dVector(plt.cm.viridis(t)[:, :3])

    vis = o3d.visualization.Visualizer()

    vis.create_window(visible=False, width=1280, height=720)

    vis.add_geometry(pcd)

    opt = vis.get_render_option()

    opt.point_size = 1.2

    opt.background_color = np.asarray([0.05, 0.05, 0.08])

    ctr = vis.get_view_control()

    ctr.set_front([0.5, -0.5, -0.4])

    ctr.set_lookat([8, 0, 0])

    ctr.set_up([0, 0, 1])

    ctr.set_zoom(0.35)

    vis.poll_events()

    vis.update_renderer()

    vis.capture_screen_image(str(path), do_render=True)

    vis.destroy_window()





def save_bev(xyz: np.ndarray, path: Path, title: str, max_pts: int = 80000):

    pts = xyz

    if pts.shape[0] > max_pts:

        pts = pts[np.random.default_rng(1).choice(pts.shape[0], max_pts, replace=False)]

    fig, ax = plt.subplots(figsize=(10, 8))

    sc = ax.scatter(pts[:, 1], pts[:, 0], c=pts[:, 2], s=0.15, cmap="viridis", alpha=0.55)

    ax.set_xlabel("Y (m)")

    ax.set_ylabel("X (m)")

    ax.set_aspect("equal")

    ax.set_title(f"{title} (n={xyz.shape[0]}, display<={max_pts})")

    plt.colorbar(sc, ax=ax, fraction=0.04, label="Z")

    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    fig.savefig(path, dpi=130)

    plt.close(fig)





def analyze_105m_peak(root: Path, index: int, out_dir: Path) -> dict:

    out_dir.mkdir(parents=True, exist_ok=True)

    xyz = load_xyz(root, index)

    r = np.linalg.norm(xyz, axis=1)

    band = (r >= 10.35) & (r <= 10.65)

    sub = xyz[band]

    rep = {

        "index": index,

        "band_10p35_10p65_count": int(sub.shape[0]),

        "total": int(xyz.shape[0]),

        "fraction": float(sub.shape[0] / max(xyz.shape[0], 1)),

    }

    if sub.shape[0] > 0:

        rep["x_mean"] = float(sub[:, 0].mean())

        rep["y_mean"] = float(sub[:, 1].mean())

        rep["z_mean"] = float(sub[:, 2].mean())

        rep["x_std"] = float(sub[:, 0].std())

        rep["y_std"] = float(sub[:, 1].std())

        fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

        axes[0].scatter(sub[:, 1], sub[:, 0], c=sub[:, 2], s=2, cmap="viridis", alpha=0.7)

        axes[0].set_xlabel("Y")

        axes[0].set_ylabel("X")

        axes[0].set_title("~10.5m band XY")

        axes[0].set_aspect("equal")

        axes[1].scatter(sub[:, 0], sub[:, 2], c=sub[:, 1], s=2, cmap="coolwarm", alpha=0.7)

        axes[1].set_xlabel("X")

        axes[1].set_ylabel("Z")

        axes[1].set_title("~10.5m band XZ")

        fig.suptitle(f"index {index}: range ~10.5m ({sub.shape[0]} pts)")

        fig.tight_layout()

        fig.savefig(out_dir / f"peak105_index{index:06d}.png", dpi=130)

        plt.close(fig)

    (out_dir / f"peak105_index{index:06d}.json").write_text(

        json.dumps(rep, indent=2), encoding="utf-8"

    )

    return rep





def run_segment(root: Path, out: Path, start: int, num_frames: int, voxel: float, icp_max: float):

    rows = list(csv.DictReader((root / "manifest.csv").open(encoding="utf-8")))

    indices = list(range(start, min(start + num_frames, len(rows))))

    tag = f"start{start:04d}_n{len(indices)}"

    run_dir = out / tag

    run_dir.mkdir(parents=True, exist_ok=True)



    result = merge_frames(root, indices, voxel=voxel, icp_max_dist=icp_max)

    np.savez_compressed(

        run_dir / "merged_icp.npz", xyz=result["merged_xyz"].astype(np.float32)

    )

    np.savez_compressed(run_dir / "stack_naive.npz", xyz=result["naive_xyz"].astype(np.float32))



    pcd = o3d.geometry.PointCloud()

    pcd.points = o3d.utility.Vector3dVector(result["merged_xyz"])

    pcd.colors = o3d.utility.Vector3dVector(result["merged_rgb"])

    o3d.io.write_point_cloud(str(run_dir / "merged_icp_colored.ply"), pcd)



    save_o3d_png(result["merged_xyz"], result["merged_rgb"], run_dir / "merged_icp_3d.png")

    save_o3d_png(result["naive_xyz"], None, run_dir / "stack_naive_3d.png")

    save_bev(result["merged_xyz"], run_dir / "merged_icp_bev.png", f"ICP merged {tag}")

    save_bev(result["naive_xyz"], run_dir / "stack_naive_bev.png", f"Naive stack {tag}")



    meta = {

        "indices": indices,

        "note": "Bag topics: camera, lidar, IMU only — no SLAM/odom. ICP is a stand-in.",

        "icp_log": result["icp_log"],

        "poses_world_from_lidar_i": result["poses"],

        "merged_points": int(result["merged_xyz"].shape[0]),

    }

    (run_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return tag, run_dir, meta





def main():

    ap = argparse.ArgumentParser()

    ap.add_argument(

        "--root",

        type=Path,

        default=Path(r"D:/BaiduNetdiskDownload/all_20260928_112352/extract_4hz"),

    )

    ap.add_argument("--start", type=int, default=0)

    ap.add_argument("--num-frames", type=int, default=10)

    ap.add_argument("--segments", type=str, default="", help="e.g. 0:10,80:10,200:30")

    ap.add_argument("--voxel", type=float, default=0.08)

    ap.add_argument("--icp-max-dist", type=float, default=0.6)

    ap.add_argument("--out", type=Path, default=None)

    args = ap.parse_args()

    root = args.root

    out = args.out or (root / "lidar_multiframe")

    out.mkdir(parents=True, exist_ok=True)



    peak = analyze_105m_peak(root, 0, out / "peak105_check")



    segments: list[tuple[int, int]] = []

    if args.segments.strip():

        for part in args.segments.split(","):

            a, b = part.split(":")

            segments.append((int(a), int(b)))

    else:

        segments.append((args.start, args.num_frames))



    summaries = []

    for start, n in segments:

        tag, run_dir, meta = run_segment(

            root, out, start, n, args.voxel, args.icp_max_dist

        )

        summaries.append((tag, meta))

        print("wrote", run_dir)



    lines = [

        "Multi-frame LiDAR experiment",

        "============================",

        "",

        "SLAM pose: NOT in MCAP (/camera, /rslidar_points, /IMU_data only).",

        "Merge method: Open3D point-to-plane ICP, chained in frame-0 world.",

        "",

        "Compare per run folder:",

        "  merged_icp_bev.png  — motion-compensated stack",

        "  stack_naive_bev.png — same indices, no transform (should smear if moving)",

        "",

        "10.5m peak (frame 0):",

        json.dumps(peak, indent=2),

        "",

        "Runs:",

    ]

    for tag, meta in summaries:

        fit = [x["fitness"] for x in meta["icp_log"]]

        lines.append(

            f"  {tag}: indices {meta['indices'][0]}-{meta['indices'][-1]}, "

            f"merged_pts={meta['merged_points']}, icp_fitness_mean={np.mean(fit):.3f}"

        )

    (out / "summary.txt").write_text("\n".join(lines), encoding="utf-8")

    print("wrote", out / "summary.txt")





if __name__ == "__main__":

    main()

