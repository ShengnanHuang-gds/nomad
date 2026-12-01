from pathlib import Path
p = Path(r"C:/Users/61078/Desktop/nomad/visualnav-transformer/train/eval_counterfactual_goal.py")
t = p.read_text(encoding="utf-8")
old = """def direction_consistency(pred_a: np.ndarray, pred_d: np.ndarray, d_a: np.ndarray, d_b: np.ndarray) -> float:

    end_a = pred_a.mean(axis=0)[-1]

    end_d = pred_d.mean(axis=0)[-1]"""
new = """def direction_consistency(pred_a: np.ndarray, pred_d: np.ndarray, d_a: np.ndarray, d_b: np.ndarray) -> float:

    pa = np.asarray(pred_a, dtype=np.float32).squeeze()
    pd = np.asarray(pred_d, dtype=np.float32).squeeze()
    if pa.ndim != 3 or pd.ndim != 3:
        return float("nan")
    end_a = pa.mean(axis=0)[-1]
    end_d = pd.mean(axis=0)[-1]"""
if old not in t:
    raise SystemExit("anchor missing")
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("ok")
