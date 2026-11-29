#!/usr/bin/env bash
set -eo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
export GZ_IP="${GZ_IP:-127.0.0.1}"
export GZ_RELAY="${GZ_RELAY:-$GZ_IP}"
export TURTLEBOT3_MODEL="${TURTLEBOT3_MODEL:-burger_cam}"
export GZ_SIM_RESOURCE_PATH="$SCRIPT_DIR/unnc_dq1f/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"

exec ros2 launch "$SCRIPT_DIR/unnc_dq1f/launch/unnc_dq1f_tb3.launch.py" \
  "x_pose:=${X_POSE:--18.0}" \
  "y_pose:=${Y_POSE:--16.0}" \
  "headless:=${HEADLESS:-false}" \
  "$@"
