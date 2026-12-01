p = r"c:\Users\61078\Desktop\nomad\visualnav-transformer\train\eval_counterfactual_goal.py"
t = open(p, encoding="utf-8").read()
t = t.replace(
    "goal_pos_mode=goal_pos_mode,\n        wp_head=WP_SECTOR3",
    'goal_pos_mode="blend_path",\n        wp_head=WP_SECTOR3',
    1,
)
old = '        wp_scale=wp_scale,\n\n        goal_pos_mode="blend_path",\n\n        past_rows=past_rows,'
new = '        wp_scale=wp_scale,\n\n        goal_pos_mode=goal_pos_mode,\n\n        past_rows=past_rows,'
if old not in t:
    raise SystemExit("deploy block not found")
t = t.replace(old, new, 1)
open(p, "w", encoding="utf-8").write(t)
print("fixed")
