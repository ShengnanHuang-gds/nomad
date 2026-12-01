from pathlib import Path
P = Path(r"c:\Users\61078\Desktop\nomad\visualnav-transformer\train\eval_roll_to_goal.py")
t = P.read_text(encoding="utf-8")
t = t.replace(
    "    device,\n):\n    if kind == \"B\":",
    "    device,\n    vit_goal_mask: int = 0,\n):\n    if kind == \"B\":",
    1,
)
t = t.replace(
    "    no_mask = torch.zeros(batch_obs.shape[0], dtype=torch.long, device=device)\n    cond = loc_model(\"vision_encoder\", obs_img=batch_obs, goal_img=batch_goal, input_goal_mask=no_mask)",
    "    goal_mask = torch.full((batch_obs.shape[0],), vit_goal_mask, dtype=torch.long, device=device)\n    cond = loc_model(\"vision_encoder\", obs_img=batch_obs, goal_img=batch_goal, input_goal_mask=goal_mask)",
    1,
)
t = t.replace(
    "                pos = cond_pos_for(\n                    kind,\n                    loc_model,\n                    dino_head,\n                    wp_head,\n                    batch_obs,\n                    batch_goal,\n                    curr_tok,\n                    goal_tok,\n                    ctx_tok,\n                    pdim,\n                    meters,\n                    device,\n                )",
    "                pos = cond_pos_for(\n                    kind,\n                    loc_model,\n                    dino_head,\n                    wp_head,\n                    batch_obs,\n                    batch_goal,\n                    curr_tok,\n                    goal_tok,\n                    ctx_tok,\n                    pdim,\n                    meters,\n                    device,\n                    vit_goal_mask,\n                )",
    1,
)
P.write_text(t, encoding="utf-8")
print("cond_pos_for mask ok")
