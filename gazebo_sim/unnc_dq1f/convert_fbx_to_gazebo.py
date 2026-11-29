#!/usr/bin/env python3
"""
Convert VERSION31_CLEAN.fbx (binary FBX 7400, Z-up, meters) into a
Gazebo Harmonic (SDF 1.8 / ogre2) semantic binary-STL model set.

Zero external 3D dependencies (pure Python + NumPy).
"""
from __future__ import annotations

import argparse
import struct
import zlib
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np


def _read_prop(data: bytes, pos: int) -> tuple[Any, int]:
    t = chr(data[pos])
    pos += 1
    if t == "Y":
        return struct.unpack_from("<h", data, pos)[0], pos + 2
    if t == "C":
        return bool(data[pos]), pos + 1
    if t == "I":
        return struct.unpack_from("<i", data, pos)[0], pos + 4
    if t == "F":
        return struct.unpack_from("<f", data, pos)[0], pos + 4
    if t == "D":
        return struct.unpack_from("<d", data, pos)[0], pos + 8
    if t == "L":
        return struct.unpack_from("<q", data, pos)[0], pos + 8
    if t in ("S", "R"):
        ln = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        raw = data[pos : pos + ln]
        return (raw.decode("utf-8", "replace") if t == "S" else raw), pos + ln
    if t in ("f", "d", "l", "i", "b"):
        arr_len, enc, comp_len = struct.unpack_from("<III", data, pos)
        pos += 12
        raw = data[pos : pos + comp_len]
        pos += comp_len
        if enc == 1:
            raw = zlib.decompress(raw)
        dt = {"f": "<f4", "d": "<f8", "l": "<i8", "i": "<i4", "b": "u1"}[t]
        return np.frombuffer(raw, dtype=dt, count=arr_len), pos
    raise ValueError(f"Unsupported FBX property type: {t!r} at byte {pos - 1}")


def _parse_fbx_binary(path: Path) -> list[tuple[str, list[Any], list[Any]]]:
    data = path.read_bytes()
    if data[:21] != b"Kaydara FBX Binary  \x00":
        raise ValueError(f"{path} is not a binary FBX file")
    version = struct.unpack_from("<I", data, 23)[0]
    pos = 27
    is64 = version >= 7500
    hdr_fmt = "<QQQB" if is64 else "<IIIB"
    hdr_size = struct.calcsize(hdr_fmt)
    null_len = 25 if is64 else 13

    def read_node(p: int):
        end_off, num_props, _prop_len, name_len = struct.unpack_from(hdr_fmt, data, p)
        if end_off == 0:
            return None, p + null_len
        p += hdr_size
        name = data[p : p + name_len].decode("utf-8", "replace")
        p += name_len
        props = []
        for _ in range(num_props):
            val, p = _read_prop(data, p)
            props.append(val)
        children = []
        while p < end_off:
            ch, p = read_node(p)
            if ch is None:
                break
            children.append(ch)
        return (name, props, children), end_off

    nodes = []
    while pos < len(data) - null_len:
        node, pos = read_node(pos)
        if node is None:
            break
        nodes.append(node)
    return nodes


def _find_node(nodes: list[Any], name: str):
    for n in nodes:
        if n[0] == name:
            return n
    return None


def _rot_xyz(ang_rad: np.ndarray) -> np.ndarray:
    cx, cy, cz = np.cos(ang_rad)
    sx, sy, sz = np.sin(ang_rad)
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    return rz @ ry @ rx


def _parse_tris(polys: np.ndarray) -> np.ndarray:
    tris = []
    cur: list[int] = []
    for raw_idx in polys:
        idx = int(raw_idx)
        if idx < 0:
            cur.append(~idx)
            for i in range(1, len(cur) - 1):
                tris.append((cur[0], cur[i], cur[i + 1]))
            cur = []
        else:
            cur.append(idx)
    if not tris:
        return np.zeros((0, 3), dtype=np.int32)
    return np.asarray(tris, dtype=np.int32)


def classify_mesh(name: str) -> str:
    upper = name.upper()
    if name == "DQ1F_SLAB_FLOOR_PREVIEW_001" or "SLAB_FLOOR" in upper:
        return "floor"
    if name in (
        "DQ1F3D_WALL_DOORFIX_001",
        "DQ1F_PATCH_WALL_MISSING_001",
        "DQ1F_PATCH_LINING_WALLS_001",
        "DQ1F3D_MASONRY_SOLID_001",
        "DQ1F_PATCH_MASONRY_DIFF_001",
        "DQ1F3D_PREFAB_SOLID_001",
    ) or ("WALL" in upper and "CURTAINWALL" not in upper):
        return "walls"
    if name in ("DQ1F3D_CONCRETE_COLUMNS_001", "DQ1F3D_STRUCT_COMPONENTS_001"):
        return "columns_struct"
    if name in ("DQ1F_PATCH_CURTAINWALL_GLASS_001", "DQ1F3D_GLASS_PARTITIONS_001"):
        return "glass"
    if name == "DQ1F_PATCH_CURTAINWALL_MULLIONS_001":
        return "mullions"
    if name.startswith("DQ1F_SAFE_DW_"):
        if "GLASS" in upper:
            return "dw_glass"
        if "PANEL" in upper or "LEAF" in upper:
            return "dw_leaf"
        return "dw_frame"
    if name.startswith("DQ1F_FURNPREV_"):
        return "furniture"
    if name.startswith("JZ1F_STALL_"):
        return "sanitary_stall"
    if name.startswith("JZ1F_"):
        return "sanitary_ceramic"
    return "walls"


def write_binary_stl(path: Path, triangles: np.ndarray, header_text: str) -> int:
    if len(triangles) == 0:
        raise ValueError(f"No triangles to write for {path}")
    v0 = triangles[:, 0, :]
    v1 = triangles[:, 1, :]
    v2 = triangles[:, 2, :]
    cross = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(cross, axis=1)
    valid = norms > 1e-10
    v0 = v0[valid]
    v1 = v1[valid]
    v2 = v2[valid]
    normals = (cross[valid] / norms[valid, None]).astype(np.float32)

    count = len(v0)
    header = header_text.encode("ascii", "replace")[:80].ljust(80, b"\x00")
    rec_dtype = np.dtype(
        [
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )
    records = np.zeros(count, dtype=rec_dtype)
    records["normal"] = normals
    records["v0"] = v0.astype(np.float32)
    records["v1"] = v1.astype(np.float32)
    records["v2"] = v2.astype(np.float32)
    records["attr"] = 0

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", count))
        f.write(records.tobytes())
    return count


def convert(fbx_path: Path, meshes_dir: Path) -> None:
    nodes = _parse_fbx_binary(fbx_path)
    gs = _find_node(nodes, "GlobalSettings")
    unit_scale = 1.0
    up_axis = 2
    if gs:
        p70 = _find_node(gs[2], "Properties70")
        if p70:
            for ch in p70[2]:
                if not ch[1]:
                    continue
                if ch[1][0] == "UpAxis":
                    up_axis = int(ch[1][4])
                elif ch[1][0] == "UnitScaleFactor":
                    unit_scale = float(ch[1][4]) / 100.0
    print(f"FBX: {fbx_path} | UpAxis={up_axis} | unit_to_meters={unit_scale:.6g}")

    objs = _find_node(nodes, "Objects")
    conns = _find_node(nodes, "Connections")
    if not objs or not conns:
        raise RuntimeError("FBX missing Objects or Connections section")

    models: dict[int, dict[str, Any]] = {}
    geoms: dict[int, dict[str, Any]] = {}
    for ch in objs[2]:
        if ch[0] == "Model":
            uid = ch[1][0]
            name = ch[1][1].split("\x00")[0]
            props = {}
            mp70 = _find_node(ch[2], "Properties70")
            if mp70:
                for p in mp70[2]:
                    if p[1]:
                        props[p[1][0]] = p[1][4:]
            models[uid] = {"name": name, "props": props}
        elif ch[0] == "Geometry":
            uid = ch[1][0]
            verts = None
            polys = None
            for sub in ch[2]:
                if sub[0] == "Vertices" and sub[1]:
                    verts = sub[1][0].reshape(-1, 3)
                elif sub[0] == "PolygonVertexIndex" and sub[1]:
                    polys = sub[1][0]
            geoms[uid] = {"verts": verts, "polys": polys}

    child_to_parent: dict[int, list[int]] = defaultdict(list)
    for c in conns[2]:
        if c[0] == "C" and c[1][0] == "OO":
            child_to_parent[c[1][1]].append(c[1][2])
    model_to_geom = {
        pid: gid for gid in geoms for pid in child_to_parent[gid] if pid in models
    }

    def get_mat(m: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
        t = np.array(m["props"].get("Lcl Translation", [0.0, 0.0, 0.0])[:3], dtype=float)
        r = np.radians(np.array(m["props"].get("Lcl Rotation", [0.0, 0.0, 0.0])[:3], dtype=float))
        pr = np.radians(np.array(m["props"].get("PreRotation", [0.0, 0.0, 0.0])[:3], dtype=float))
        s = np.array(m["props"].get("Lcl Scaling", [1.0, 1.0, 1.0])[:3], dtype=float)
        gt = np.array(m["props"].get("GeometricTranslation", [0.0, 0.0, 0.0])[:3], dtype=float)
        gr = np.radians(np.array(m["props"].get("GeometricRotation", [0.0, 0.0, 0.0])[:3], dtype=float))
        gs_vec = np.array(m["props"].get("GeometricScaling", [1.0, 1.0, 1.0])[:3], dtype=float)
        mat = np.eye(4)
        mat[:3, :3] = _rot_xyz(pr) @ _rot_xyz(r) @ np.diag(s)
        mat[:3, 3] = t
        gmat = np.eye(4)
        gmat[:3, :3] = _rot_xyz(gr) @ np.diag(gs_vec)
        gmat[:3, 3] = gt
        return mat, gmat

    def world_mat(uid: int) -> np.ndarray:
        chain = []
        cur: int | None = uid
        seen = set()
        while cur in models and cur not in seen:
            seen.add(cur)
            chain.append(cur)
            parents = [p for p in child_to_parent[cur] if p in models]
            cur = parents[0] if parents else None
        mat = np.eye(4)
        for u in reversed(chain):
            mu, _ = get_mat(models[u])
            mat = mat @ mu
        _, gmat = get_mat(models[uid])
        return mat @ gmat

    cat_tris: dict[str, list[np.ndarray]] = defaultdict(list)
    flipped_count = 0

    for mid, m in sorted(models.items(), key=lambda kv: kv[1]["name"]):
        gid = model_to_geom.get(mid)
        if gid is None or geoms[gid]["verts"] is None or geoms[gid]["polys"] is None:
            continue
        verts = geoms[gid]["verts"]
        tris = _parse_tris(geoms[gid]["polys"])
        if len(tris) == 0:
            continue
        wmat = world_mat(mid)
        vw = (wmat @ np.hstack([verts, np.ones((len(verts), 1))]).T).T[:, :3]
        vw = vw * unit_scale
        if up_axis == 1:
            vw = np.column_stack([vw[:, 0], -vw[:, 2], vw[:, 1]])
        tri_pts = vw[tris]
        p0, p1, p2 = tri_pts[:, 0], tri_pts[:, 1], tri_pts[:, 2]
        signed_vol = float(np.sum(np.einsum("ij,ij->i", p0, np.cross(p1, p2))) / 6.0)
        if signed_vol < -1e-6:
            tri_pts = tri_pts[:, [0, 2, 1], :]
            flipped_count += 1
        cat = classify_mesh(m["name"])
        cat_tris[cat].append(tri_pts)

    meshes_dir.mkdir(parents=True, exist_ok=True)
    total_tris = 0
    total_bytes = 0
    all_min = np.array([np.inf, np.inf, np.inf])
    all_max = np.array([-np.inf, -np.inf, -np.inf])

    for cat in sorted(cat_tris):
        arr = np.concatenate(cat_tris[cat], axis=0)
        out_path = meshes_dir / f"{cat}.stl"
        n_written = write_binary_stl(out_path, arr, f"UNNC DQ1F Gazebo mesh: {cat}")
        sz = out_path.stat().st_size
        total_tris += n_written
        total_bytes += sz
        all_min = np.minimum(all_min, arr.reshape(-1, 3).min(axis=0))
        all_max = np.maximum(all_max, arr.reshape(-1, 3).max(axis=0))
        print(f"  {cat:<18s} -> {out_path.name:<22s} tris={n_written:6d}  size={sz/1024:7.1f} KB")

    print(
        f"Done! {len(cat_tris)} STL files, {total_tris} triangles, "
        f"{total_bytes / (1024 * 1024):.2f} MB total, flipped={flipped_count}"
    )
    print(f"Overall bounds (m): min={np.round(all_min, 3)} max={np.round(all_max, 3)}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Convert VERSION31_CLEAN.fbx to Gazebo Harmonic STL meshes.")
    parser.add_argument(
        "--fbx",
        type=Path,
        default=repo_root / "VERSION31_CLEAN.fbx",
        help="Path to clean FBX file (default: <repo_root>/VERSION31_CLEAN.fbx)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "models" / "unnc_dq1f" / "meshes",
        help="Output meshes directory",
    )
    args = parser.parse_args()
    convert(args.fbx, args.out)


if __name__ == "__main__":
    main()
