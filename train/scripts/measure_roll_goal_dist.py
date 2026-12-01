from __future__ import annotations
import argparse
import numpy as np
from eval_by_distance import load_config, load_paired_frames
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset, meters_per_unit
from eval_roll_to_goal import traj_xyyaw

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=80)
    p.add_argument("--goal-group", default="20-40")
    args = p.parse_args()
    config = load_config("config/nomad_b40.yaml")
    dataset = make_split_dataset(config, "test")
    meters = meters_per_unit(dataset)
    spacing = int(dataset.waypoint_spacing)
    moments = load_paired_frames(PAIRED_FRAMES)
    items = [(name, t, [g[4] for g in goals if g[0] == args.goal_group][0]) for name, t, goals in moments]
    if args.n > 0:
        items = items[: args.n]
    straight_m, path_m, action_steps, rows = [], [], [], []
    for name, t0, g in items:
        traj = dataset._get_trajectory(name)
        x0, y0, _ = traj_xyyaw(traj, t0)
        xg, yg, _ = traj_xyyaw(traj, g)
        sm = float(np.hypot(xg - x0, yg - y0) * meters)
        straight_m.append(sm)
        steps = (int(g) - int(t0)) / float(spacing)
        action_steps.append(steps)
        pos = np.asarray(traj["position"], dtype=np.float64).reshape(-1, 2)
        idx = np.arange(int(t0), int(g) + 1, spacing)
        seg = pos[idx]
        if len(seg) < 2:
            pm = sm
        else:
            pm = float(np.sum(np.linalg.norm(np.diff(seg, axis=0), axis=1)) * meters)
        path_m.append(pm)
        rows.append((name, t0, g, sm, pm, steps))
    s = np.asarray(straight_m)
    pth = np.asarray(path_m)
    a = np.asarray(action_steps)
    def stats(x, label):
        print("%s: min=%.3f  p25=%.3f  med=%.3f  p75=%.3f  max=%.3f  mean=%.3f" % (label, x.min(), np.percentile(x,25), np.median(x), np.percentile(x,75), x.max(), x.mean()))
    print("Locked n=%d goal-group=%s" % (len(items), args.goal_group))
    print("meters_per_unit=%.4f  waypoint_spacing=%d" % (meters, spacing))
    stats(s, "Straight-line GT start to G (m)")
    stats(pth, "Along-traj waypoint_spacing (m)")
    stats(a, "Action steps (g-t0)/spacing")
    print("straight under 0.5m: %d / %d" % ((s < 0.5).sum(), len(s)))
    print("")
    print("First 15 episodes:")
    for i, (name, t0, g, sm, pm, st) in enumerate(rows[:15]):
        print("%3d %-24s t0=%4d g=%4d  straight=%.2fm  path=%.2fm  steps=%.0f" % (i, name, t0, g, sm, pm, st))

if __name__ == "__main__":
    main()