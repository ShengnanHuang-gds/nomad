"""RGB + LiDAR BEV + ICP trajectory sync video from extract_4hz."""

from __future__ import annotations



import argparse

import csv

import json

from pathlib import Path



import cv2

import matplotlib



matplotlib.use("Agg")

import matplotlib.pyplot as plt

import numpy as np

import open3d as o3d





def load_xyz(root: Path, index: int) -> np.ndarray:

    return np.load(root / "lidar" / f"{index:06d}.npz")["xyz"].astype(np.float64)





def to_o3d(xyz: np.ndarray, voxel: float) -> o3d.geometry.PointCloud:

    pcd = o3d.geometry.PointCloud()

    pcd.points = o3d.utility.Vector3dVector(xyz)

    if voxel > 0:

        pcd = pcd.voxel_down_sample(voxel)

    r = max(voxel * 3, 0.5)

    pcd.estimate_normals(

        search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=r, max_nn=30)

    )

    return pcd





def icp_delta(src: o3d.geometry.PointCloud, tgt: o3d.geometry.PointCloud, max_dist: float):

    reg = o3d.pipelines.registration.registration_icp(

        src,

        tgt,

        max_dist,

        np.eye(4),

        o3d.pipelines.registration.TransformationEstimationPointToPlane(),

        o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=40),

    )

    return reg.transformation





def chain_poses(root: Path, n: int, voxel: float, icp_max: float) -> np.ndarray:

    """World-from-lidar transforms, shape (n, 4, 4)."""

    poses = np.repeat(np.eye(4)[None], n, axis=0)

    prev = to_o3d(load_xyz(root, 0), voxel)

    T = np.eye(4)

    for i in range(1, n):

        cur = to_o3d(load_xyz(root, i), voxel)

        T_delta = icp_delta(cur, prev, icp_max)

        T = T @ np.linalg.inv(T_delta)

        poses[i] = T

        prev = cur

        if i % 50 == 0:

            print(f"  icp {i}/{n-1}")

    return poses





def xy_yaw(T: np.ndarray) -> tuple[float, float, float]:

    x, y = float(T[0, 3]), float(T[1, 3])

    yaw = float(np.arctan2(T[1, 0], T[0, 0]))

    return x, y, yaw





def subsample(xyz: np.ndarray, cap: int, seed: int) -> np.ndarray:

    if xyz.shape[0] <= cap:

        return xyz

    rng = np.random.default_rng(seed)

    return xyz[rng.choice(xyz.shape[0], cap, replace=False)]





def render_frame(

    cam_bgr: np.ndarray,

    xyz: np.ndarray,

    traj_xy: np.ndarray,

    idx: int,

    pair_dt_ms: float,

    valid: str,

    xlim_bev: tuple[float, float],

    ylim_bev: tuple[float, float],

) -> np.ndarray:

    fig = plt.figure(figsize=(16, 9), dpi=100)

    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 0.8], width_ratios=[1, 1])



    ax_cam = fig.add_subplot(gs[0, 0])

    ax_cam.imshow(cv2.cvtColor(cam_bgr, cv2.COLOR_BGR2RGB))

    ax_cam.set_title(f"Camera  index={idx}  pair_dt={pair_dt_ms:.0f}ms  valid={valid}")

    ax_cam.axis("off")



    ax_lid = fig.add_subplot(gs[0, 1])

    pts = subsample(xyz, 45000, seed=idx)

    sc = ax_lid.scatter(

        pts[:, 1], pts[:, 0], c=pts[:, 2], s=0.35, cmap="viridis", alpha=0.65

    )

    ax_lid.set_xlim(ylim_bev)

    ax_lid.set_ylim(xlim_bev)

    ax_lid.set_xlabel("Y (m)")

    ax_lid.set_ylabel("X forward (m)")

    ax_lid.set_aspect("equal")

    ax_lid.set_title(f"LiDAR BEV (ego frame)  n={xyz.shape[0]}")

    ax_lid.grid(True, alpha=0.25)

    plt.colorbar(sc, ax=ax_lid, fraction=0.046, label="Z")



    ax_tr = fig.add_subplot(gs[1, :])

    if traj_xy.shape[0] >= 1:

        ax_tr.plot(traj_xy[:, 0], traj_xy[:, 1], "-", color="steelblue", lw=2, label="ICP path")

        ax_tr.scatter(traj_xy[-1, 0], traj_xy[-1, 1], c="red", s=60, zorder=5, label="now")

        if traj_xy.shape[0] >= 2:

            dx = traj_xy[-1, 0] - traj_xy[-2, 0]

            dy = traj_xy[-1, 1] - traj_xy[-2, 1]

            scale = 0.8 / (np.hypot(dx, dy) + 1e-6)

            ax_tr.arrow(

                traj_xy[-1, 0],

                traj_xy[-1, 1],

                dx * scale,

                dy * scale,

                head_width=0.15,

                head_length=0.12,

                fc="red",

                ec="red",

            )

    ax_tr.set_xlabel("World X (m)  [ICP odometry, not SLAM]")

    ax_tr.set_ylabel("World Y (m)")

    ax_tr.set_title("Route so far (top-down)")

    ax_tr.set_aspect("equal")

    ax_tr.grid(True, alpha=0.3)

    ax_tr.legend(loc="upper left", fontsize=8)



    fig.suptitle(

        "Real walk + LiDAR (extract_4hz @ 4Hz)  —  no odom in bag, path from LiDAR ICP",

        fontsize=11,

    )

    fig.tight_layout()

    fig.canvas.draw()

    buf = np.asarray(fig.canvas.buffer_rgba())

    out = cv2.cvtColor(buf, cv2.COLOR_RGBA2BGR)

    plt.close(fig)

    return out





def main():

    ap = argparse.ArgumentParser()

    ap.add_argument(

        "--root",

        type=Path,

        default=Path(r"D:/BaiduNetdiskDownload/all_20260928_112352/extract_4hz"),

    )

    ap.add_argument("--out", type=Path, default=None)

    ap.add_argument("--fps", type=float, default=4.0)

    ap.add_argument("--max-frames", type=int, default=0)

    ap.add_argument("--voxel-icp", type=float, default=0.12)

    ap.add_argument("--icp-max-dist", type=float, default=0.65)

    ap.add_argument("--skip-icp", action="store_true", help="Use cached poses.npy in out dir")

    args = ap.parse_args()



    root = args.root

    out_mp4 = args.out or (root / "sync_nav_video.mp4")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    poses_path = out_mp4.with_suffix(".poses.npy")

    meta_path = out_mp4.with_suffix(".meta.json")



    rows = list(csv.DictReader((root / "manifest.csv").open(encoding="utf-8")))

    n = len(rows) if args.max_frames <= 0 else min(args.max_frames, len(rows))



    if args.skip_icp and poses_path.is_file():

        poses = np.load(poses_path)

        print("loaded", poses_path)

    else:

        print(f"ICP chain for {n} frames ...")

        poses = chain_poses(root, n, args.voxel_icp, args.icp_max_dist)

        np.save(poses_path, poses)

        print("saved", poses_path)



    traj = np.array([xy_yaw(poses[i])[:2] for i in range(n)])

    path_len = float(np.sum(np.linalg.norm(np.diff(traj, axis=0), axis=1)))

    meta = {

        "frames": n,

        "fps": args.fps,

        "path_length_m_icp": path_len,

        "note": "Trajectory from chained LiDAR ICP; scale/drift possible.",

    }

    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")



    xlim_bev = (0.0, 28.0)

    ylim_bev = (-12.0, 12.0)



    writer = None

    print(f"render video -> {out_mp4}")

    for i in range(n):

        r = rows[i]

        img_p = root / r["image"]

        cam = cv2.imread(str(img_p))

        if cam is None:

            continue

        cam = cv2.resize(cam, (640, 480), interpolation=cv2.INTER_AREA)

        xyz = load_xyz(root, i)

        frame = render_frame(

            cam,

            xyz,

            traj[: i + 1],

            i,

            float(r["pair_dt_ms"]),

            r.get("valid_pair", "?"),

            xlim_bev,

            ylim_bev,

        )

        if writer is None:

            h, w = frame.shape[:2]

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")

            writer = cv2.VideoWriter(str(out_mp4), fourcc, args.fps, (w, h))

        writer.write(frame)

        if i % 50 == 0:

            print(f"  frame {i}/{n-1}")



    if writer:

        writer.release()

    print("done", out_mp4, f"duration~{n/args.fps:.1f}s path~{path_len:.1f}m")





if __name__ == "__main__":

    main()

