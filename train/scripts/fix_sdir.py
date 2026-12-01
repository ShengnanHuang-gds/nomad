from pathlib import Path
p = Path(r"C:/Users/61078/Desktop/nomad/visualnav-transformer/train/eval_counterfactual_goal.py")
t = p.read_text(encoding="utf-8")
old = """    delta_p = end_d - end_a
    delta_d = d_b - d_a"""
new = """    delta_p = np.asarray(end_d - end_a, dtype=np.float64).reshape(-1)
    delta_d = np.asarray(d_b - d_a, dtype=np.float64).reshape(-1)"""
if old in t:
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("ok")
