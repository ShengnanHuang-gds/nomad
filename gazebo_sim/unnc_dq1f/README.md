# UNNC Incubator 1st Floor (DQ-1F) — Gazebo Harmonic + ROS 2 Jazzy

Ready-to-launch Gazebo Harmonic (SDF 1.8 / `ogre2`) world and semantic binary-STL model set converted from `VERSION31_CLEAN.fbx` (meters, Z-up, floor slab top at `Z = 0.0 m`) for TurtleBot3 simulation on ROS 2 Jazzy.

## Quick Start

### Launch with TurtleBot3 (GUI)

```bash
./gazebo_sim/launch_tb3_unnc_dq1f.sh
```

Defaults to `TURTLEBOT3_MODEL=burger_cam` and spawns the robot in the central atrium at `(-18.0, -16.0)`. Override spawn coordinates or model via environment variables or launch arguments:

```bash
X_POSE=-28.0 Y_POSE=-8.0 ./gazebo_sim/launch_tb3_unnc_dq1f.sh
```

### Headless Launch (Server Only)

```bash
HEADLESS=true ./gazebo_sim/launch_tb3_unnc_dq1f.sh
```

### Standalone Gazebo Preview (No ROS 2)

```bash
GZ_SIM_RESOURCE_PATH=$PWD/gazebo_sim/unnc_dq1f/models gz sim -r gazebo_sim/unnc_dq1f/worlds/unnc_dq1f.world
```

The world uses an inline directional sun and exterior safety ground plane, so no Gazebo Fuel downloads are required.

## Verified Indoor Spawn Coordinates

| Location | `x_pose` (m) | `y_pose` (m) | Notes |
| --- | ---: | ---: | --- |
| Central atrium | `-18.0` | `-16.0` | Default spawn |
| North-central corridor | `-28.0` | `-8.0` | Main corridor |
| North hall | `-27.0` | `43.0` | Northern wing |
| South atrium | `-15.0` | `-25.0` | Southern atrium |
| South office wing | `-12.0` | `-59.0` | Southern wing |

## Regenerating Meshes

If `VERSION31_CLEAN.fbx` at the repository root is updated, regenerate the 11 semantic binary STL files under `gazebo_sim/unnc_dq1f/models/unnc_dq1f/meshes/` with:

```bash
python3 gazebo_sim/unnc_dq1f/convert_fbx_to_gazebo.py
```
