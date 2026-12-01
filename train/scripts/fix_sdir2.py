from pathlib import Path
p = Path(r"C:/Users/61078/Desktop/nomad/visualnav-transformer/train/eval_counterfactual_goal.py")
t = p.read_text(encoding="utf-8")
t = t.replace(
    "    delta_p = end_d - end_a\n\n    delta_d = d_b - d_a",
    "    delta_p = np.asarray(end_d - end_a, dtype=np.float64).reshape(-1)\n\n    delta_d = np.asarray(d_b - d_a, dtype=np.float64).reshape(-1)",
)
p.write_text(t, encoding="utf-8")
print("ok")
