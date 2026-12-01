from pathlib import Path
P = Path(r"c:\Users\61078\Desktop\nomad\visualnav-transformer\train\eval_roll_to_goal.py")
t = P.read_text(encoding="utf-8")
if "--goal-frame" in t:
    print("already has goal-frame flags")
    raise SystemExit(0)

t = t.replace(
    "@torch.no_grad()\ndef predict_xy(model, scheduler, batch_obs, batch_goal, pos, pos_dim, num_samples, device, horizon):\n    cond, mask = encode_cond(model, batch_obs, batch_goal, 0, device)",
    "@torch.no_grad()\ndef predict_xy(\n    model,\n    scheduler,\n    batch_obs,\n    batch_goal,\n    pos,\n    pos_dim,\n    num_samples,\n    device,\n    horizon,\n    vit_goal_mask: int = 0,\n):\n    cond, mask = encode_cond(model, batch_obs, batch_goal, vit_goal_mask, device)",
    1,
)

insert_args = '''    parser.add_argument(
        "--goal-frame",
        default="fixed",
        choices=("fixed", "next"),
        help="fixed: goal at destination g. next: subgoal at t+goal-next-steps (capped at g).",
    )
    parser.add_argument("--goal-next-steps", type=int, default=8)
    parser.add_argument(
        "--dino-goal-frame",
        default="fixed",
        choices=("fixed", "next", "follow"),
        help="DINO goal tokens for pos. follow = same as --goal-frame.",
    )
    parser.add_argument(
        "--vit-goal",
        default="visible",
        choices=("visible", "masked"),
        help="masked: no goal pixels in ViNT (use with E pos cond).",
    )
    parser.add_argument("--obs-mode", default="time", choices=("time", "nearest"))'''

t = t.replace(
    '    parser.add_argument("--obs-mode", default="time", choices=("time", "nearest"))',
    insert_args,
    1,
)

old_print = '''    exec_steps = max(1, int(args.exec_steps))
    print(
        f"roll-to-goal dest={args.dest_mode} group={args.goal_group} max_ahead={args.max_ahead} n={n} exec={exec_steps} success<{args.success_m:.2f}m "
        f"samples={args.num_samples} meters/unit={meters:.3f} device={device} models={args.models}",
        flush=True,
    )'''

new_print = '''    exec_steps = max(1, int(args.exec_steps))
    vit_goal_mask = 1 if args.vit_goal == "masked" else 0
    dino_goal_mode = args.goal_frame if args.dino_goal_frame == "follow" else args.dino_goal_frame
    goal_next_delta = max(1, int(args.goal_next_steps)) * spacing

    def goal_index(t: int, g: int, last: int, *, for_dino: bool) -> int:
        mode = dino_goal_mode if for_dino else args.goal_frame
        if mode == "fixed":
            return int(min(g, last))
        return int(min(t + goal_next_delta, g, last))

    print(
        f"roll-to-goal dest={args.dest_mode} group={args.goal_group} max_ahead={args.max_ahead} n={n} exec={exec_steps} success<{args.success_m:.2f}m "
        f"samples={args.num_samples} meters/unit={meters:.3f} device={device} models={args.models} "
        f"goal_frame={args.goal_frame} dino_goal={dino_goal_mode} vit_goal={args.vit_goal}",
        flush=True,
    )'''

if old_print not in t:
    raise SystemExit("print block missing")
t = t.replace(old_print, new_print, 1)

old_keys = '''                for t in ts:
                    keys.append((traj_name, t))
                    keys.append((traj_name, int(g)))
                    for j in range(1, wp_context + 1):
                        keys.append((traj_name, max(0, t - j * spacing)))'''

new_keys = '''                last_i = int(min(last, g))
                for t in ts:
                    keys.append((traj_name, t))
                    keys.append((traj_name, goal_index(int(t), int(g), last_i, for_dino=True)))
                    keys.append((traj_name, goal_index(int(t), int(g), last_i, for_dino=False)))
                    for j in range(1, wp_context + 1):
                        keys.append((traj_name, max(0, t - j * spacing)))'''

if old_keys not in t:
    raise SystemExit("dino keys block missing")
t = t.replace(old_keys, new_keys, 1)

old_gg = "                    gg = int(min(g, last))\n                    obs, goal, actions, _p = load_observation(dataset, traj_name, t, gg)"
new_gg = """                    gg = goal_index(t, g, last, for_dino=False)
                    gd = goal_index(t, g, last, for_dino=True)
                    obs, goal, actions, _p = load_observation(dataset, traj_name, t, gg)"""
if old_gg not in t:
    raise SystemExit("load_at gg missing")
t = t.replace(old_gg, new_gg, 1)

old_tok = "                        goal_keys.append((traj_name, gg))"
new_tok = "                        goal_keys.append((traj_name, gd))"
if old_tok not in t:
    raise SystemExit("goal_keys missing")
t = t.replace(old_tok, new_tok, 1)

old_pred = "                pred = predict_xy(model, sched, batch_obs, batch_goal, pos, pdim, args.num_samples, device, horizon)"
new_pred = "                pred = predict_xy(model, sched, batch_obs, batch_goal, pos, pdim, args.num_samples, device, horizon, vit_goal_mask)"
if old_pred not in t:
    raise SystemExit("predict_xy call missing")
t = t.replace(old_pred, new_pred, 1)

P.write_text(t, encoding="utf-8")
print("patched roll_to_goal")
