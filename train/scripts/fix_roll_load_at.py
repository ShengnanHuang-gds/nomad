from pathlib import Path
P = Path(r"c:\Users\61078\Desktop\nomad\visualnav-transformer\train\eval_roll_to_goal.py")
t = P.read_text(encoding="utf-8")
old = """                    t = int(min(int(t_arr[i]), last))
                    gg = int(min(g, last))
                    obs, goal, actions, _p = load_observation(dataset, traj_name, t, gg)"""
new = """                    t = int(min(int(t_arr[i]), last))
                    gg = goal_index(traj_name, t, int(g), int(last), for_dino=False)
                    gd = goal_index(traj_name, t, int(g), int(last), for_dino=True)
                    obs, goal, actions, _p = load_observation(dataset, traj_name, t, gg)"""
if old not in t:
    raise SystemExit("load_at block missing")
t = t.replace(old, new, 1)
old2 = "                        goal_keys.append((traj_name, gg))"
new2 = "                        goal_keys.append((traj_name, gd))"
if old2 not in t:
    raise SystemExit("goal_keys missing")
t = t.replace(old2, new2, 1)
old3 = "                pred = predict_xy(model, sched, batch_obs, batch_goal, pos, pdim, args.num_samples, device, horizon)"
new3 = "                pred = predict_xy(model, sched, batch_obs, batch_goal, pos, pdim, args.num_samples, device, horizon, vit_goal_mask)"
if old3 not in t:
    raise SystemExit("predict missing")
t = t.replace(old3, new3, 1)
# goal_index has unused traj_name - ok
P.write_text(t, encoding="utf-8")
print("fixed load_at")
