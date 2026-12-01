p = r"c:\Users\61078\Desktop\nomad\visualnav-transformer\train\eval_counterfactual_goal.py"
t = open(p, encoding="utf-8").read()
old = """    context = max(0, int(wp_head.kind.shape[0]) - 2)

    past_rows = None

    if context > 0:"""
new = """    context = max(0, int(wp_head.kind.shape[0]) - 2) if wp_head is not None else 0

    past_rows = None

    if context > 0:"""
if old not in t:
    raise SystemExit("context block not found")
open(p, "w", encoding="utf-8").write(t.replace(old, new, 1))
print("ok")
