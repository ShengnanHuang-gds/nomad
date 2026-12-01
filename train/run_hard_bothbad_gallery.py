"""Build a locked-frame gallery for hard both_bad autopsy (no training).

Outputs logs/revalidation/hard_bothbad_gallery/
"""
from __future__ import annotations

import csv
import json
import os
import pickle
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

DATA = Path(r"C:/Users/61078/Desktop/nomad/go_stanford")
PAIRED = Path("logs/nomad/nomad_b40_2026_09_29_16_35_23/eval_epoch20_paired/paired_frames.csv")
ATTR = Path("logs/revalidation/wp_oracle_attribution/attribution_per_frame.npz")
ABL = Path(
    "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05/"
    "eval_blend_ablation/ablation_per_frame.npz"
)
OUT = Path("logs/revalidation/hard_bothbad_gallery")
SPACING = 1
HORIZON = 8


def load_far_items():
    grouped, order = {}, []
    with open(PAIRED, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["group"] != "20-40":
                continue
            key = (row["traj_name"], int(row["t"]))
            if key not in grouped:
                order.append(key)
            grouped[key] = int(row["goal_time"])
    return [(n, t, grouped[(n, t)]) for n, t in order]


def yaw0(td, t):
    return float(np.ravel(td["yaw"][t])[0])


def to_body(pts, origin, yaw):
    d = pts - origin
    c, s = np.cos(yaw), np.sin(yaw)
    return np.stack([c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1]], axis=1)


def path_kin(td, t):
    pos = np.asarray(td["position"])[:, :2]
    yaw = td["yaw"]
    idx = [min(t + i * SPACING, len(pos) - 1) for i in range(HORIZON + 1)]
    pts = pos[idx]
    chord = float(np.linalg.norm(pts[-1] - pts[0]))
    arc = float(sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)))
    yaws = [float(np.ravel(yaw[i])[0]) for i in idx]
    wind = 0.0
    for i in range(len(yaws) - 1):
        d = (yaws[i + 1] - yaws[i] + np.pi) % (2 * np.pi) - np.pi
        wind += abs(np.degrees(d))
    past = []
    for k in range(1, 4):
        t0, t1 = t - k * SPACING, t - (k - 1) * SPACING
        if t0 < 0:
            break
        d = (float(np.ravel(yaw[t1])[0]) - float(np.ravel(yaw[t0])[0]) + np.pi) % (2 * np.pi) - np.pi
        past.append(abs(np.degrees(d)))
    return {
        "chord_arc": arc / max(chord, 1e-6),
        "wind8": wind,
        "past_wind3": float(sum(past)) if past else 0.0,
        "pts": pts,
        "origin": pos[t],
        "yaw": yaw0(td, t),
        "end8": pts[-1],
    }


def load_jpg(traj, time, size=(192, 144)):
    p = DATA / traj / f"{int(time)}.jpg"
    if not p.is_file():
        img = Image.new("RGB", size, (30, 30, 30))
        ImageDraw.Draw(img).text((8, 8), "missing", fill=(200, 80, 80))
        return img
    im = Image.open(p).convert("RGB")
    return im.resize(size, Image.BILINEAR)


def caption_bar(text, w, h=28):
    bar = Image.new("RGB", (w, h), (18, 18, 18))
    ImageDraw.Draw(bar).text((6, 6), text, fill=(230, 230, 230))
    return bar


def stack_v(parts):
    w = max(p.width for p in parts)
    h = sum(p.height for p in parts)
    out = Image.new("RGB", (w, h), (0, 0, 0))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


def birdseye(kin, gd, wd, path, title):
    fig, ax = plt.subplots(figsize=(4.2, 4.2), dpi=110)
    local = to_body(kin["pts"], kin["origin"], kin["yaw"])
    ax.plot(local[:, 0], local[:, 1], "k.-", lw=1.6, ms=4, label="GT 0..8")
    ax.scatter([0], [0], c="k", s=28, zorder=5)
    scale = max(float(np.linalg.norm(local[-1])), 0.4)
    for vec, c, lab in (
        (gd, "#1f77b4", "goal head"),
        (wd, "#d62728", "WP head"),
        (local[-1] / max(np.linalg.norm(local[-1]), 1e-6), "#2ca02c", "true d8"),
    ):
        v = np.asarray(vec, dtype=float)
        v = v / max(np.linalg.norm(v), 1e-6) * scale
        ax.arrow(0, 0, v[0], v[1], color=c, width=0.012 * scale, length_includes_head=True, alpha=0.9)
        ax.plot([], [], color=c, label=lab)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.25)
    ax.set_xlabel("forward")
    ax.set_ylabel("left")
    ax.set_title(title, fontsize=9)
    ax.legend(loc="best", fontsize=7, framealpha=0.85)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def pick_stratified(idx, chord, n=24, rng=None):
    rng = rng or np.random.default_rng(0)
    idx = np.asarray(idx)
    if len(idx) <= n:
        return idx
    ch = chord[idx]
    order = idx[np.argsort(ch)]
    lo, hi = order[: len(order) // 2], order[len(order) // 2 :]
    n_lo = n // 2
    n_hi = n - n_lo
    a = rng.choice(lo, size=min(n_lo, len(lo)), replace=False)
    b = rng.choice(hi, size=min(n_hi, len(hi)), replace=False)
    return np.sort(np.concatenate([a, b]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "detail").mkdir(exist_ok=True)
    (OUT / "thumbs").mkdir(exist_ok=True)
    items = load_far_items()
    assert len(items) == 1000, len(items)
    attr = np.load(ATTR)
    abl = np.load(ABL)
    wp_err = attr["wp_bearing_err_deg"].astype(float)
    goal_err = attr["goal_bearing_err_deg"].astype(float)
    wk = attr["wp_kappa"].astype(float)
    turn = attr["turn_strict"].astype(bool)
    gd = abl["goal_dir"].astype(float)
    wd = abl["wp_dir"].astype(float)
    names = [str(x) for x in abl["names"].tolist()]
    ib, ig = names.index("kappa blend"), names.index("goal head (direct)")
    harm = abl[f"ade_{ib}"] > abl[f"ade_{ig}"]

    hard = wp_err >= 45
    both = (goal_err >= 30) & (wp_err >= 45)
    gok = (goal_err < 15) & hard
    easy = wp_err < 15

    cache = {}

    def td_of(name):
        if name not in cache:
            cache[name] = pickle.load(open(DATA / name / "traj_data.pkl", "rb"))
        return cache[name]

    chord = np.zeros(1000)
    wind8 = np.zeros(1000)
    past3 = np.zeros(1000)
    kins = [None] * 1000
    for i, (n, t, g) in enumerate(items):
        kin = path_kin(td_of(n), t)
        kins[i] = kin
        chord[i] = kin["chord_arc"]
        wind8[i] = kin["wind8"]
        past3[i] = kin["past_wind3"]

    both_idx = np.flatnonzero(both)
    rng = np.random.default_rng(7)
    detail_both = pick_stratified(both_idx, chord, 24, rng)
    detail_easy = rng.choice(np.flatnonzero(easy), size=min(6, int(easy.sum())), replace=False)
    detail_gok = rng.choice(np.flatnonzero(gok), size=min(6, int(gok.sum())), replace=False)

    # contact sheet of all both_bad
    cols = 8
    thumb_w, thumb_h = 160, 120
    rows = int(np.ceil(len(both_idx) / cols))
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + 28)), (12, 12, 12))
    for k, i in enumerate(both_idx):
        n, t, g = items[i]
        im = load_jpg(n, t, (thumb_w, thumb_h))
        cap = caption_bar(
            f"#{i} wp{wp_err[i]:.0f} g{goal_err[i]:.0f} ca{chord[i]:.2f}",
            thumb_w,
        )
        cell = stack_v([im, cap])
        r, c = divmod(k, cols)
        sheet.paste(cell, (c * thumb_w, r * (thumb_h + 28)))
        im.save(OUT / "thumbs" / f"both_{i:04d}.jpg", quality=85)
    sheet.save(OUT / "contact_both_bad.jpg", quality=90)

    def write_detail(i, tag):
        n, t, g = items[i]
        kin = kins[i]
        t8 = min(t + HORIZON * SPACING, len(td_of(n)["position"]) - 1)
        imgs = [
            ("t-2", load_jpg(n, max(t - 2, 0))),
            ("t-1", load_jpg(n, max(t - 1, 0))),
            ("t (obs)", load_jpg(n, t)),
            ("t+8", load_jpg(n, t8)),
            ("far goal", load_jpg(n, g)),
        ]
        be_path = OUT / "detail" / f"{tag}_{i:04d}_bev.png"
        birdseye(
            kin,
            gd[i],
            wd[i],
            be_path,
            f"#{i} {n} t={t}",
        )
        bev = Image.open(be_path).convert("RGB").resize((384, 384), Image.BILINEAR)
        row = Image.new("RGB", (sum(im.width for _, im in imgs) + 8, imgs[0][1].height + 28), (8, 8, 8))
        x = 0
        for lab, im in imgs:
            cell = stack_v([im, caption_bar(lab, im.width)])
            row.paste(cell, (x, 0))
            x += cell.width + 2
        meta = (
            f"{tag} #{i}  {n}  t={t} g={g}  "
            f"wp_err={wp_err[i]:.1f} goal_err={goal_err[i]:.1f}  "
            f"wk={wk[i]:.1f}  chord_arc={chord[i]:.3f} wind8={wind8[i]:.0f} past3={past3[i]:.0f}  "
            f"turn={int(turn[i])} harm={int(harm[i])}  "
            f"label: [1 unseen | 2 ambiguous | 3 visible-but-wrong]"
        )
        canvas_w = max(row.width, bev.width + 20)
        canvas = Image.new("RGB", (canvas_w, row.height + bev.height + 40), (10, 10, 10))
        canvas.paste(caption_bar(meta, canvas_w, 36), (0, 0))
        canvas.paste(row, (0, 36))
        canvas.paste(bev, (8, 36 + row.height))
        outp = OUT / "detail" / f"{tag}_{i:04d}.jpg"
        canvas.save(outp, quality=90)
        return str(outp)

    rows_csv = []
    for i in both_idx:
        n, t, g = items[i]
        rows_csv.append(
            {
                "idx": int(i),
                "traj": n,
                "t": int(t),
                "goal_time": int(g),
                "subset": "both_bad",
                "wp_err_deg": round(float(wp_err[i]), 2),
                "goal_err_deg": round(float(goal_err[i]), 2),
                "wp_kappa": round(float(wk[i]), 2),
                "chord_arc": round(float(chord[i]), 4),
                "wind8": round(float(wind8[i]), 2),
                "past_wind3": round(float(past3[i]), 2),
                "turn_strict": int(turn[i]),
                "blend_harms": int(harm[i]),
                "detail": "",
                "primary_cause": "",
                "notes": "",
            }
        )
    detail_map = {}
    for i in detail_both:
        detail_map[int(i)] = write_detail(int(i), "both")
    for i in detail_easy:
        write_detail(int(i), "easy")
    for i in detail_gok:
        write_detail(int(i), "gok")
    for r in rows_csv:
        r["detail"] = detail_map.get(r["idx"], "")

    with open(OUT / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_csv[0].keys()))
        w.writeheader()
        w.writerows(rows_csv)

    # index of detail jpgs
    md = [
        "# Hard both-bad gallery",
        "",
        "Fill `primary_cause` in `labels.csv`: **1** unseen / **2** ambiguous / **3** visible-but-wrong.",
        "Detail panels already drawn for a stratified 24; remaining both_bad are on the contact sheet.",
        "",
        f"- both_bad (hard45 & goal_err>=30): **{int(both.sum())}**",
        f"- of which blend harms vs goal: **{int((both & harm).sum())}**",
        f"- goalOK & WP bad: **{int(gok.sum())}** (controls in detail/gok_*)",
        f"- easy WP<15: **{int(easy.sum())}** (controls in detail/easy_*)",
        "",
        "## Detail both_bad (24)",
        "",
    ]
    for i in detail_both:
        rel = f"detail/both_{int(i):04d}.jpg"
        md.append(
            f"- [#{int(i)}]({rel}) wp={wp_err[i]:.0f} goal={goal_err[i]:.0f} "
            f"ca={chord[i]:.2f} turn={int(turn[i])}"
        )
    md += ["", "## Controls", ""]
    for i in detail_gok:
        md.append(f"- [gok #{int(i)}](detail/gok_{int(i):04d}.jpg) wp={wp_err[i]:.0f} goal={goal_err[i]:.0f}")
    for i in detail_easy:
        md.append(f"- [easy #{int(i)}](detail/easy_{int(i):04d}.jpg) wp={wp_err[i]:.0f} goal={goal_err[i]:.0f}")
    (OUT / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    tax = [
        "=== Hard both_bad taxonomy (auto counts; labels.csv for human 1/2/3) ===",
        f"locked n=1000",
        f"hard45 n={int(hard.sum())}",
        f"both_bad (wp>=45 & goal>=30) n={int(both.sum())}",
        f"both_bad & blend_harms n={int((both & harm).sum())}",
        f"goalOK_wpBAD n={int(gok.sum())}",
        f"both_bad median chord_arc={float(np.median(chord[both])):.3f}  wind8={float(np.median(wind8[both])):.1f}",
        f"detail both={len(detail_both)} easy={len(detail_easy)} gok={len(detail_gok)}",
        "",
        "How to label primary_cause:",
        "  1 unseen     — bend off-screen / occluded / motion blur",
        "  2 ambiguous  — junction/corridor, two plausible near paths",
        "  3 visible    — bend is clear in t / t-1 / t+8, heads still wrong",
        "",
        "Decision: majority 1 -> observability; 2 or 3 -> denser path supervision to d8.",
    ]
    (OUT / "taxonomy.txt").write_text("\n".join(tax) + "\n", encoding="utf-8")
    json.dump(
        {
            "n_both_bad": int(both.sum()),
            "n_detail_both": int(len(detail_both)),
            "n_gok": int(gok.sum()),
            "detail_both": [int(x) for x in detail_both],
        },
        open(OUT / "meta.json", "w"),
        indent=2,
    )
    print("\n".join(tax))
    print("Saved", OUT.resolve())


if __name__ == "__main__":
    main()
