from pathlib import Path
p = Path(r"C:/Users/61078/Desktop/nomad/visualnav-transformer/train/eval_counterfactual_goal.py")
t = p.read_text(encoding="utf-8")
t = t.replace("dataset.load_image(", "dataset._load_image(")
p.write_text(t, encoding="utf-8")
print("ok")
