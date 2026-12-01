from pathlib import Path
p = Path(__file__).resolve().parents[1] / "eval_counterfactual_goal.py"
t = p.read_text(encoding="utf-8")
old = "PATHACT8_E_CONFIG = \"config/nomad.yaml\""
new = "PATHACT8_E_CONFIG = \"config/nomad_e_dino_path.yaml\""
if old in t:
    t = t.replace(old, new)
else:
    t = t.replace("config/nomad.yaml", "config/nomad_e_dino_path.yaml", 1)
p.write_text(t, encoding="utf-8")
print("ok")
