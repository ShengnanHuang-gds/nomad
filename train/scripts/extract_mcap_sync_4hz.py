"""Extract camera @ 4 Hz with nearest /rslidar_points synced to each camera stamp."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import struct
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

CAM_TOPIC = "/camera/image_raw"
LIDAR_TOPIC = "/rslidar_points"

# sensor_msgs/PointField datatype
_PF_FLOAT32 = 7
_PF_FLOAT64 = 8


def header_stamp_ns(msg, fallback_log_time: int) -> int:
    try:
        h = msg.header
        sec = int(getattr(h.stamp, "sec", 0) or 0)
        nsec = int(getattr(h.stamp, "nanosec", 0) or 0)
        t = sec * 1_000_000_000 + nsec
        return t if t > 0 else int(fallback_log_time)
    except Exception:
        return int(fallback_log_time)


def pick_sync_time(msg, log_time: int, time_source: str) -> int:
    if time_source == "log_time":
        return int(log_time)
    hdr = header_stamp_ns(msg, log_time)
    if time_source == "header":
        return hdr
    # auto: prefer header when it looks valid
    return hdr if hdr > 0 else int(log_time)


def index_topics(mcap_path: Path, time_source: str, dec: DecoderFactory):
    """Pass 1: (log_time, sync_time) per message; sync_time used for matching."""
    cam: list[tuple[int, int]] = []
    lidar: list[tuple[int, int]] = []
    with mcap_path.open("rb") as f:
        for schema, channel, message in make_reader(f).iter_messages():
            log_t = int(message.log_time)
            if channel.topic == CAM_TOPIC:
                msg = dec.decoder_for(channel.message_encoding, schema)(message.data)
                cam.append((log_t, pick_sync_time(msg, log_t, time_source)))
            elif channel.topic == LIDAR_TOPIC:
                msg = dec.decoder_for(channel.message_encoding, schema)(message.data)
                lidar.append((log_t, pick_sync_time(msg, log_t, time_source)))
    cam.sort(key=lambda x: x[1])
    lidar.sort(key=lambda x: x[1])
    return cam, lidar


def nearest_on_sync(entries: list[tuple[int, int]], t: int) -> tuple[int, int, int]:
    """Return (log_time, sync_time, abs_delta_ns) for nearest sync_time to t."""
    if not entries:
        return -1, -1, 10**18
    sync = [e[1] for e in entries]
    i = int(np.searchsorted(sync, t))
    best_i, best_d = len(entries) - 1, abs(sync[-1] - t)
    for j in (i - 1, i):
        if 0 <= j < len(entries):
            d = abs(sync[j] - t)
            if d < best_d:
                best_d, best_i = d, j
    log_t, sync_t = entries[best_i]
    return log_t, sync_t, best_d


def grid_times(sync_ts: list[int], hz: float):
    if not sync_ts:
        return []
    t0, t1 = sync_ts[0], sync_ts[-1]
    step = int(round(1e9 / hz))
    out = []
    t = t0
    while t <= t1:
        out.append(t)
        t += step
    return out


def ros_image_to_bgr(msg) -> np.ndarray:
    h, w = int(msg.height), int(msg.width)
    step = int(msg.step) if int(getattr(msg, "step", 0) or 0) > 0 else w * 3
    data = bytes(msg.data)
    enc = (msg.encoding.decode() if isinstance(msg.encoding, bytes) else (msg.encoding or "")).lower()
    if enc in ("rgb8", "bgr8"):
        row_len = step
        channels = 3
        buf = np.frombuffer(data, dtype=np.uint8)
        if row_len == w * channels:
            arr = buf.reshape(h, w, channels)
        else:
            arr = np.vstack([buf[i * row_len : i * row_len + w * channels] for i in range(h)]).reshape(h, w, channels)
        return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR) if enc == "rgb8" else arr.copy()
    if enc in ("mono8",):
        buf = np.frombuffer(data, dtype=np.uint8)
        if step == w:
            gray = buf.reshape(h, w)
        else:
            gray = np.vstack([buf[i * step : i * step + w] for i in range(h)])
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    if enc in ("jpeg", "jpg", "png") or enc.startswith("jpeg") or enc.startswith("png"):
        img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"imdecode failed encoding={msg.encoding}")
        return img
    raise ValueError(f"unsupported image encoding: {msg.encoding}")


def _field_dtype(field, bigendian: bool):
    endian = ">" if bigendian else "<"
    dt = int(field.datatype)
    if dt == _PF_FLOAT32:
        return endian + "f"
    if dt == _PF_FLOAT64:
        return endian + "d"
    raise ValueError(f"unsupported PointField datatype {dt} for {field.name}")


def pc2_to_xyz(msg) -> np.ndarray:
    point_step = int(msg.point_step)
    row_step = int(msg.row_step)
    width = int(msg.width)
    height = int(msg.height)
    if width * height == 0:
        return np.zeros((0, 3), np.float32)
    bigendian = bool(getattr(msg, "is_bigendian", False))
    names = [f.name for f in msg.fields]
    ix, iy, iz = names.index("x"), names.index("y"), names.index("z")
    fx, fy, fz = msg.fields[ix], msg.fields[iy], msg.fields[iz]
    fmt_x = _field_dtype(fx, bigendian)
    fmt_y = _field_dtype(fy, bigendian)
    fmt_z = _field_dtype(fz, bigendian)
    ox, oy, oz = int(fx.offset), int(fy.offset), int(fz.offset)
    raw = memoryview(bytes(msg.data))
    pts = []
    for row in range(height):
        row_base = row * row_step
        for col in range(width):
            base = row_base + col * point_step
            pts.append(
                (
                    struct.unpack_from(fmt_x, raw, base + ox)[0],
                    struct.unpack_from(fmt_y, raw, base + oy)[0],
                    struct.unpack_from(fmt_z, raw, base + oz)[0],
                )
            )
    out = np.asarray(pts, dtype=np.float32)
    return out[np.isfinite(out).all(axis=1)]


def main():
    p = argparse.ArgumentParser(description="MCAP: 4 Hz camera + lidar synced to camera stamp")
    p.add_argument("--mcap", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--hz", type=float, default=4.0)
    p.add_argument("--max-frames", type=int, default=0)
    p.add_argument(
        "--time-source",
        choices=("auto", "header", "log_time"),
        default="auto",
        help="Matching clock: sensor header.stamp (auto/log_time fallback) or MCAP log_time",
    )
    p.add_argument(
        "--max-pair-dt-ms",
        type=float,
        default=150.0,
        help="Mark valid_pair=0 when |cam_time - lidar_time| exceeds this (ms)",
    )
    args = p.parse_args()

    mcap_path = Path(args.mcap)
    out = Path(args.out)
    img_dir = out / "images"
    lid_dir = out / "lidar"
    img_dir.mkdir(parents=True, exist_ok=True)
    lid_dir.mkdir(parents=True, exist_ok=True)

    dec = DecoderFactory()
    print("Indexing timestamps (decode headers)...", flush=True)
    cam_entries, lidar_entries = index_topics(mcap_path, args.time_source, dec)
    print(f"  camera {len(cam_entries)}  lidar {len(lidar_entries)}", flush=True)

    cam_sync = [e[1] for e in cam_entries]
    grid = grid_times(cam_sync, args.hz)
    if args.max_frames > 0:
        grid = grid[: args.max_frames]
    print(f"  grid @ {args.hz} Hz -> {len(grid)} samples  time_source={args.time_source}", flush=True)

    need_cam: dict[int, list[int]] = defaultdict(list)
    need_lidar: dict[int, list[int]] = defaultdict(list)
    rows = []
    for k, g in enumerate(grid):
        cam_log, ct, cd = nearest_on_sync(cam_entries, g)
        lid_log, lt, ld = nearest_on_sync(lidar_entries, ct)  # lidar to actual camera time
        pair_ms = abs(ct - lt) / 1e6
        need_cam[cam_log].append(k)
        need_lidar[lid_log].append(k)
        rows.append(
            {
                "index": k,
                "grid_time_ns": g,
                "cam_time_ns": ct,
                "lidar_time_ns": lt,
                "cam_log_time_ns": cam_log,
                "lidar_log_time_ns": lid_log,
                "cam_dt_ms": cd / 1e6,
                "lidar_dt_ms": ld / 1e6,
                "pair_dt_ms": pair_ms,
                "valid_pair": int(pair_ms <= args.max_pair_dt_ms),
            }
        )

    got_cam: set[int] = set()
    got_lid: set[int] = set()
    print("Decoding selected messages...", flush=True)
    with mcap_path.open("rb") as f:
        for schema, channel, message in make_reader(f).iter_messages():
            log_t = int(message.log_time)
            if channel.topic == CAM_TOPIC and log_t in need_cam and log_t not in got_cam:
                msg = dec.decoder_for(channel.message_encoding, schema)(message.data)
                img = ros_image_to_bgr(msg)
                first = need_cam[log_t][0]
                out_jpg = img_dir / f"{first:06d}.jpg"
                cv2.imwrite(str(out_jpg), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                for k in need_cam[log_t]:
                    dst = img_dir / f"{k:06d}.jpg"
                    if k != first:
                        shutil.copy2(out_jpg, dst)
                    rows[k]["image"] = f"images/{k:06d}.jpg"
                got_cam.add(log_t)
            elif channel.topic == LIDAR_TOPIC and log_t in need_lidar and log_t not in got_lid:
                msg = dec.decoder_for(channel.message_encoding, schema)(message.data)
                xyz = pc2_to_xyz(msg)
                first = need_lidar[log_t][0]
                out_npz = lid_dir / f"{first:06d}.npz"
                np.savez_compressed(out_npz, xyz=xyz)
                for k in need_lidar[log_t]:
                    dst = lid_dir / f"{k:06d}.npz"
                    if k != first:
                        shutil.copy2(out_npz, dst)
                    rows[k]["lidar"] = f"lidar/{k:06d}.npz"
                    rows[k]["lidar_points"] = int(xyz.shape[0])
                got_lid.add(log_t)
            if len(got_cam) >= len(need_cam) and len(got_lid) >= len(need_lidar):
                break

    fields = [
        "index",
        "grid_time_ns",
        "cam_time_ns",
        "lidar_time_ns",
        "cam_log_time_ns",
        "lidar_log_time_ns",
        "cam_dt_ms",
        "lidar_dt_ms",
        "pair_dt_ms",
        "valid_pair",
        "image",
        "lidar",
        "lidar_points",
    ]
    manifest = out / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as mf:
        w = csv.DictWriter(mf, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    n_cam_slots = sum(len(v) for v in need_cam.values())
    n_lid_slots = sum(len(v) for v in need_lidar.values())
    dup_cam = n_cam_slots - len(need_cam)
    dup_lid = n_lid_slots - len(need_lidar)
    valid_n = sum(int(r["valid_pair"]) for r in rows)
    bad_pair = len(rows) - valid_n
    pair_ms = np.array([float(r["pair_dt_ms"]) for r in rows], dtype=np.float64)

    summary = {
        "time_source": args.time_source,
        "hz": args.hz,
        "n_grid": len(rows),
        "unique_camera_messages": len(need_cam),
        "unique_lidar_messages": len(need_lidar),
        "camera_reuse_frames": dup_cam,
        "lidar_reuse_frames": dup_lid,
        "valid_pair_count": valid_n,
        "invalid_pair_count": bad_pair,
        "max_pair_dt_ms": args.max_pair_dt_ms,
        "pair_dt_ms_median": float(np.median(pair_ms)),
        "pair_dt_ms_p95": float(np.percentile(pair_ms, 95)),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Saved {len(rows)} rows -> {out}", flush=True)
    print(
        f"  unique cam {len(got_cam)}/{len(need_cam)} (reuse {dup_cam}) | "
        f"unique lidar {len(got_lid)}/{len(need_lidar)} (reuse {dup_lid})",
        flush=True,
    )
    print(
        f"  valid_pair {valid_n}/{len(rows)}  pair_dt_ms med {summary['pair_dt_ms_median']:.2f} "
        f"p95 {summary['pair_dt_ms_p95']:.2f}",
        flush=True,
    )
    if bad_pair:
        print(f"  note: {bad_pair} rows valid_pair=0 (pair_dt_ms > {args.max_pair_dt_ms})", flush=True)


if __name__ == "__main__":
    main()
