"""NoMaD fine-tune weighted by Gazebo task metrics (success, path_odom_m, collision).

Rollout in sim first, then:
  python gazebo_sim/collect_task_metrics.py
  python train_gazebo_task.py -c config/nomad_gazebo_task.yaml
"""

from __future__ import annotations

import argparse
import json
import os
import time

import cv2  # noqa: F401
import torch
import torch.nn.functional as F
import tqdm
import yaml
from diffusers.schedulers.scheduling_ddpm import DDPMScheduler
from diffusers.training_utils import EMAModel
from torch.optim import AdamW
from torch.utils.data import DataLoader
from torchvision import transforms

from diffusion_policy.model.diffusion.conditional_unet1d import ConditionalUnet1D
from vint_train.data.weighted_vint_dataset import WeightedViNT_Dataset
from vint_train.models.nomad.nomad import DenseNetwork, NoMaD
from vint_train.models.nomad.nomad_vint import NoMaD_ViNT, replace_bn_with_gn
from vint_train.training.train_utils import (
    ACTION_STATS,
    append_goal_pos,
    from_numpy,
    get_delta,
    normalize_data,
)


def load_traj_weights(path: str) -> dict[str, float]:
    if not path or not os.path.isfile(path):
        print(f"WARNING: no task weights at {path}; using weight 1.0 for all trajs")
        return {}
    with open(path, encoding="utf-8") as f:
        blob = json.load(f)
    trajs = blob.get("trajectories", blob)
    out = {}
    for name, rec in trajs.items():
        if isinstance(rec, dict) and "weight" in rec:
            out[name] = float(rec["weight"])
    print(f"loaded task weights for {len(out)} trajectories from {path}")
    for k, v in sorted(out.items()):
        print(f"  {k}: w={v:.3f}")
    return out


def weighted_action_reduce(
    unreduced: torch.Tensor, action_mask: torch.Tensor, sample_w: torch.Tensor
) -> torch.Tensor:
    while unreduced.dim() > 1:
        unreduced = unreduced.mean(dim=-1)
    per = unreduced * action_mask
    w = sample_w / (sample_w.mean() + 1e-6)
    denom = (action_mask * w).sum() + 1e-2
    return (per * w).sum() / denom


def train_nomad_task_weighted(
    model,
    ema_model,
    optimizer,
    dataloader,
    transform,
    device,
    noise_scheduler,
    goal_mask_prob,
    alpha,
    epoch: int,
    print_log_freq: int = 50,
    goal_pos_oracle: bool = False,
):
    model.train()
    total = 0.0
    n = 0
    goal_mask_prob = torch.clip(torch.tensor(goal_mask_prob), 0, 1)
    for i, data in enumerate(tqdm.tqdm(dataloader, desc=f"task epoch {epoch}", leave=False)):
        *base, sample_w = data
        (
            obs_image,
            goal_image,
            actions,
            distance,
            goal_pos,
            _dataset_idx,
            action_mask,
        ) = base
        sample_w = sample_w.to(device)
        action_mask = action_mask.to(device)

        obs_images = torch.split(obs_image, 3, dim=1)
        batch_obs = torch.cat([transform(obs) for obs in obs_images], dim=1).to(device)
        batch_goal = transform(goal_image).to(device)
        B = actions.shape[0]

        goal_mask = (torch.rand((B,)) < goal_mask_prob).long().to(device)
        obsgoal_cond = model(
            "vision_encoder",
            obs_img=batch_obs,
            goal_img=batch_goal,
            input_goal_mask=goal_mask,
        )
        goal_pos = goal_pos.to(device)
        diffusion_cond = (
            append_goal_pos(obsgoal_cond, goal_pos, goal_mask)
            if goal_pos_oracle
            else obsgoal_cond
        )
        distance = distance.float().to(device)

        deltas = get_delta(actions)
        ndeltas = normalize_data(deltas, ACTION_STATS)
        naction = from_numpy(ndeltas).to(device)

        dist_pred = model("dist_pred_net", obsgoal_cond=obsgoal_cond)
        dist_err = F.mse_loss(dist_pred.squeeze(-1), distance, reduction="none")
        gm = 1 - goal_mask.float()
        dist_loss = (dist_err * gm * sample_w).sum() / ((gm * sample_w).sum() + 1e-2)

        noise = torch.randn(naction.shape, device=device)
        timesteps = torch.randint(
            0, noise_scheduler.config.num_train_timesteps, (B,), device=device
        ).long()
        noisy_action = noise_scheduler.add_noise(naction, noise, timesteps)
        noise_pred = model(
            "noise_pred_net", sample=noisy_action, timestep=timesteps, global_cond=diffusion_cond
        )
        diffusion_loss = weighted_action_reduce(
            F.mse_loss(noise_pred, noise, reduction="none"),
            action_mask,
            sample_w,
        )
        loss = alpha * dist_loss + (1 - alpha) * diffusion_loss

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        ema_model.step(model)

        total += loss.item()
        n += 1
        if i % print_log_freq == 0:
            print(
                f"(epoch {epoch}) batch {i}/{len(dataloader)-1} "
                f"loss={loss.item():.4f} dist={dist_loss.item():.4f} diff={diffusion_loss.item():.4f} "
                f"w_mean={sample_w.mean().item():.3f}"
            )
    return total / max(1, n)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config", default="config/nomad_gazebo_task.yaml")
    cli = parser.parse_args()

    with open("config/defaults.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    with open(cli.config, encoding="utf-8") as f:
        config.update(yaml.safe_load(f))

    config["run_name"] += "_" + time.strftime("%Y_%m_%d_%H_%M_%S")
    config["project_folder"] = os.path.join("logs", config["project_name"], config["run_name"])
    os.makedirs(config["project_folder"], exist_ok=True)

    weights = load_traj_weights(config.get("task_weights_path", ""))
    default_w = float(config.get("default_traj_weight", 1.0))

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    transform = transforms.Compose(
        [transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])]
    )

    data_config = config["datasets"]["go_stanford"]
    train_ds = WeightedViNT_Dataset(
        traj_weights=weights,
        default_weight=default_w,
        data_folder=data_config["data_folder"],
        data_split_folder=data_config["train"],
        dataset_name="go_stanford",
        image_size=config["image_size"],
        waypoint_spacing=data_config.get("waypoint_spacing", 1),
        min_dist_cat=config["distance"]["min_dist_cat"],
        max_dist_cat=config["distance"]["max_dist_cat"],
        min_action_distance=config["action"]["min_dist_cat"],
        max_action_distance=config["action"]["max_dist_cat"],
        negative_mining=data_config.get("negative_mining", True),
        len_traj_pred=config["len_traj_pred"],
        learn_angle=config["learn_angle"],
        context_size=config["context_size"],
        context_type=config.get("context_type", "temporal"),
        end_slack=data_config.get("end_slack", 0),
        goals_per_obs=data_config.get("goals_per_obs", 1),
        normalize=config["normalize"],
        goal_type=config.get("goal_type", "image"),
    )
    loader = DataLoader(
        train_ds,
        batch_size=config["batch_size"],
        shuffle=True,
        num_workers=config.get("num_workers", 0),
        pin_memory=torch.cuda.is_available(),
    )

    vision_encoder = NoMaD_ViNT(
        obs_encoding_size=config["encoding_size"],
        context_size=config["context_size"],
        mha_num_attention_heads=config["mha_num_attention_heads"],
        mha_num_attention_layers=config["mha_num_attention_layers"],
        mha_ff_dim_factor=config["mha_ff_dim_factor"],
    )
    vision_encoder = replace_bn_with_gn(vision_encoder)
    noise_pred_net = ConditionalUnet1D(
        input_dim=2,
        global_cond_dim=config["encoding_size"],
        down_dims=config["down_dims"],
        cond_predict_scale=config["cond_predict_scale"],
    )
    model = NoMaD(
        vision_encoder=vision_encoder,
        noise_pred_net=noise_pred_net,
        dist_pred_net=DenseNetwork(embedding_dim=config["encoding_size"]),
    ).to(device)

    load_ckpt = config.get("load_run")
    if load_ckpt:
        ckpt_dir = os.path.join("logs", load_ckpt.replace("/", os.sep))
        ep = int(config["load_epoch"])
        ckpt_path = os.path.join(ckpt_dir, f"{ep}.pth")
        if not os.path.isfile(ckpt_path):
            ckpt_path = os.path.join(ckpt_dir, "ema_latest.pth")
        sd = torch.load(ckpt_path, map_location=device)
        model.load_state_dict(sd, strict=False)
        print(f"init from {ckpt_path}")

    optimizer = AdamW(model.parameters(), lr=float(config["lr"]))
    noise_scheduler = DDPMScheduler(
        num_train_timesteps=config["num_diffusion_iters"],
        beta_schedule="squaredcos_cap_v2",
        clip_sample=True,
        prediction_type="epsilon",
    )
    ema = EMAModel(model=model, power=0.75)

    for epoch in range(int(config["epochs"])):
        avg = train_nomad_task_weighted(
            model,
            ema,
            optimizer,
            loader,
            transform,
            device,
            noise_scheduler,
            config["goal_mask_prob"],
            float(config["alpha"]),
            epoch,
            print_log_freq=config.get("print_log_freq", 20),
        )
        print(f"[task epoch {epoch}] mean loss {avg:.4f}")
        sd = ema.averaged_model.state_dict()
        torch.save(sd, os.path.join(config["project_folder"], f"{epoch}.pth"))
        torch.save(sd, os.path.join(config["project_folder"], "ema_latest.pth"))

    meta = {
        "task_weights_path": config.get("task_weights_path"),
        "trajectory_weights": weights,
        "objective": "weighted_BC from success, path_odom_m, collision",
    }
    with open(os.path.join(config["project_folder"], "task_train_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("FINISHED task-weighted training ->", config["project_folder"])


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()