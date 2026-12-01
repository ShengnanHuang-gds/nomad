"""Locked: Farneback mean horizontal flow vs GT 8-step heading and past yaw."""
import cv2
import numpy as np
from eval_by_distance import load_config, load_observation, load_paired_frames
from eval_frame_sets import PAIRED_FRAMES
from eval_goal_head import make_split_dataset

DEAD = 15.0


def to_gray(img_t):
    x = np.asarray(img_t, np.float32)
    if x.ndim == 3 and x.shape[0] in (1, 3):
        x = np.transpose(x, (1, 2, 0))
    if x.max() <= 1.5:
        x = x * 255.0
    x = np.clip(x, 0, 255).astype(np.uint8)
    if x.ndim == 2:
        return x
    if x.shape[2] == 1:
        return x[:, :, 0]
    return cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)


def wrap_deg(d):
    return (d + 180.0) % 360.0 - 180.0


def main():
    dataset = make_split_dataset(load_config("config/nomad_b40.yaml"), "test")
    spacing = int(dataset.waypoint_spacing)
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n, t, [g[4] for g in goals if g[0] == "20-40"][0]) for n, t, goals in moments]
    flows, bearings, past_yaws = [], [], []
    for name, t, g in far:
        obs, _goal, actions, _p = load_observation(dataset, name, t, g)
        # obs is stacked context; last 3ch is current, previous block is t-spacing
        c = obs.shape[0]
        assert c % 3 == 0, c
        nimg = c // 3
        curr = obs[(nimg - 1) * 3 : nimg * 3]
        prev = obs[(nimg - 2) * 3 : (nimg - 1) * 3] if nimg >= 2 else curr
        g0 = to_gray(prev)
        g1 = to_gray(curr)
        h, w = g1.shape
        if w > 160:
            s = 160.0 / w
            g0 = cv2.resize(g0, (160, int(h * s)))
            g1 = cv2.resize(g1, (160, int(h * s)))
        flow = cv2.calcOpticalFlowFarneback(g0, g1, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        flows.append(float(flow[..., 0].mean()))
        last = np.asarray(actions, np.float32)[-1, :2]
        bearings.append(float(np.degrees(np.arctan2(last[1], last[0]))))
        traj = dataset._get_trajectory(name)
        yaw = np.asarray(traj["yaw"], np.float64).reshape(-1)
        t0 = max(t - spacing, 0)
        dy = np.degrees(yaw[t] - yaw[t0])
        past_yaws.append(float(wrap_deg(dy)))
    f = np.asarray(flows)
    b = np.asarray(bearings)
    y = np.asarray(past_yaws)
    print(f"n={len(f)} image {tuple(g1.shape)} spacing={spacing}")
    print(f"flow_x mean/std {f.mean():.4f}/{f.std():.4f}")
    print(f"Pearson flow vs GT 8-step bearing {float(np.corrcoef(f, b)[0, 1]):.3f}")
    print(f"Pearson flow vs past yaw (t vs t-spacing) {float(np.corrcoef(f, y)[0, 1]):.3f}")
    print(f"Pearson past yaw vs 8-step bearing {float(np.corrcoef(y, b)[0, 1]):.3f}")
    # align sign: maybe flow and yaw opposite
    print(f"Pearson (-flow) vs bearing {float(np.corrcoef(-f, b)[0, 1]):.3f}")
    print(f"Pearson (-flow) vs past yaw {float(np.corrcoef(-f, y)[0, 1]):.3f}")
    for thr, label in ((0.0, "all"), (DEAD, f"|bearing|>={DEAD}"), (30.0, "|bearing|>=30")):
        sel = np.abs(b) >= thr
        sign_f = np.sign(-f)  # try camera convention
        agree = (sign_f[sel] == np.sign(b[sel])) & (np.sign(b[sel]) != 0)
        print(f"  {label} n={int(sel.sum())}  (-flow) sign-agree {100.0 * agree.mean():.1f}%")
    turn = np.abs(b) >= DEAD
    print(
        f"|flow| turn {np.abs(f[turn]).mean():.4f} vs straight {np.abs(f[~turn]).mean():.4f} "
        f"| |past_yaw| turn {np.abs(y[turn]).mean():.2f} vs straight {np.abs(y[~turn]).mean():.2f}"
    )

if __name__ == "__main__":
    main()
