"""Prep splits, DINO cache, pathact8 + NoMaD B fine-tune on gazebo_sim, then eval."""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ENV = dict(os.environ)
dp = os.path.join(os.path.dirname(ROOT), "diffusion_policy")
ENV["PYTHONPATH"] = dp + (os.pathsep + ENV["PYTHONPATH"] if ENV.get("PYTHONPATH") else "")


def run(cmd, cwd=ROOT):
    print("\n>>>", " ".join(cmd), flush=True)
    subprocess.check_call(cmd, cwd=cwd, env=ENV)


def write_splits():
    base = os.path.join(ROOT, "vint_train", "data", "data_splits", "gazebo_house")
    train_dir = os.path.join(base, "train")
    test_dir = os.path.join(base, "test")
    os.makedirs(train_dir, exist_ok=True)
    os.makedirs(test_dir, exist_ok=True)
    train = [f"house_run_{i:02d}" for i in range(6)]
    test = [f"house_run_{i:02d}" for i in range(6, 8)]
    with open(os.path.join(train_dir, "traj_names.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(train) + "\n")
    with open(os.path.join(test_dir, "traj_names.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(test) + "\n")
    print(f"splits: train {len(train)} trajs (00-05), holdout 06/07, test {len(test)}")


def load_yaml_config(name):
    import yaml

    with open(os.path.join(ROOT, "config", "defaults.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(ROOT, "config", name), encoding="utf-8") as f:
        cfg.update(yaml.safe_load(f))
    return cfg


def build_index_pkl():
    from vint_train.data.vint_dataset import ViNT_Dataset

    cfg = load_yaml_config("nomad_gazebo_wp.yaml")
    data = cfg["datasets"]["go_stanford"]
    for split in ("train", "test"):
        ViNT_Dataset(
            data_folder=data["data_folder"],
            data_split_folder=data[split],
            dataset_name="go_stanford",
            image_size=cfg["image_size"],
            waypoint_spacing=data.get("waypoint_spacing", 1),
            min_dist_cat=cfg["distance"]["min_dist_cat"],
            max_dist_cat=cfg["distance"]["max_dist_cat"],
            min_action_distance=cfg["action"]["min_dist_cat"],
            max_action_distance=cfg["action"]["max_dist_cat"],
            negative_mining=data.get("negative_mining", True),
            len_traj_pred=cfg["len_traj_pred"],
            learn_angle=cfg["learn_angle"],
            context_size=cfg["context_size"],
            context_type=cfg.get("context_type", "temporal"),
            end_slack=data.get("end_slack", 0),
            goals_per_obs=data.get("goals_per_obs", 1),
            normalize=cfg["normalize"],
            goal_type=cfg.get("goal_type", "image"),
        )
        print(f"built index / LMDB for split={split}")


def main():
    os.chdir(ROOT)
    write_splits()
    build_index_pkl()
    cache_root = os.path.join("logs", "dino_cache", "dinov2_vits14_reg", "gazebo_house")
    cache_dir = os.path.join(cache_root, "dinov2_vits14_reg")
    run(
        [
            PY,
            "-u",
            "cache_dino_features.py",
            "--config",
            "config/nomad_gazebo_wp.yaml",
            "--split",
            "train",
            "--flip",
            "--cache-root",
            cache_root,
        ]
    )
    wp_run = os.path.join("logs", "nomad_d", "nomad_dino_gazebo_pathact8")
    os.makedirs(wp_run, exist_ok=True)
    run(
        [
            PY,
            "-u",
            "train_goal_dino.py",
            "--config",
            "config/nomad_gazebo_wp.yaml",
            "--cache-dir",
            cache_dir,
            "--val-list",
            "logs/revalidation/gazebo_house/val_trajectories.txt",
            "--init",
            "logs/nomad_d/nomad_dino_wp_ctx2_pathact8_2026_11_02_10_56_32/dino_dir_best.pth",
            "--context",
            "2",
            "--target",
            "endpoint",
            "--path-steps",
            "8",
            "--path-lambda",
            "1.0",
            "--path-dir-lambda",
            "1.0",
            "--select-metric",
            "path",
            "--epochs",
            "8",
            "--warmup-epochs",
            "1",
            "--lr",
            "1e-4",
            "--batch-size",
            "32",
            "--run-name",
            "nomad_dino_gazebo_pathact8",
            "--output-dir",
            wp_run,
        ]
    )
    run([PY, "-u", "train.py", "-c", "config/nomad_gazebo.yaml"])
    nomad_dirs = sorted(
        d for d in os.listdir(os.path.join("logs", "nomad")) if d.startswith("nomad_gazebo_ft_")
    )
    if not nomad_dirs:
        raise FileNotFoundError("NoMaD gazebo fine-tune run folder not found under logs/nomad/")
    b_ft = os.path.join("logs", "nomad", nomad_dirs[-1], "ema_latest.pth")
    if not os.path.isfile(b_ft):
        b_ft = os.path.join("logs", "nomad", nomad_dirs[-1], "33.pth")
    ft_best = os.path.join(wp_run, "dino_dir_best.pth")
    run(
        [
            PY,
            "-u",
            "eval_gazebo_wp.py",
            "--finetuned",
            ft_best,
            "--cache-dir",
            cache_dir,
        ]
    )
    b_base = "logs/nomad/nomad_b40_2026_09_30_07_52_31/ema_29.pth"
    for tag, ckpt in (("baseline_B", b_base), ("finetuned_B", b_ft)):
        out = f"logs/revalidation/gazebo_house/{tag}_eval"
        run(
            [
                PY,
                "-u",
                "eval_by_distance.py",
                "-c",
                "config/nomad_gazebo.yaml",
                "--checkpoint",
                ckpt,
                "--output-dir",
                out,
                "--samples-per-group",
                "0",
            ]
        )


if __name__ == "__main__":
    main()