#!/usr/bin/env python3
"""
ROS 2 Jazzy + Gazebo Harmonic launch file for UNNC Incubator 1F (DQ-1F)
with TurtleBot3 (defaults to TURTLEBOT3_MODEL=burger_cam).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    IncludeLaunchDescription,
)
from launch.conditions import UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    here = os.path.dirname(os.path.abspath(__file__))
    pkg_root = os.path.dirname(here)
    models_dir = os.path.join(pkg_root, 'models')
    world = os.path.join(pkg_root, 'worlds', 'unnc_dq1f.world')

    tb3_share = get_package_share_directory('turtlebot3_gazebo')
    launch_file_dir = os.path.join(tb3_share, 'launch')
    ros_gz_sim = get_package_share_directory('ros_gz_sim')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    x_pose = LaunchConfiguration('x_pose', default='-18.0')
    y_pose = LaunchConfiguration('y_pose', default='-16.0')
    headless = LaunchConfiguration('headless', default='false')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='Use simulation (Gazebo) clock if true',
    )
    declare_x_pose = DeclareLaunchArgument(
        'x_pose', default_value='-18.0',
        description='Initial robot X coordinate in meters (default: central lobby)',
    )
    declare_y_pose = DeclareLaunchArgument(
        'y_pose', default_value='-16.0',
        description='Initial robot Y coordinate in meters (default: central lobby)',
    )
    declare_headless = DeclareLaunchArgument(
        'headless', default_value='false',
        description='Run Gazebo server without GUI client if true',
    )

    set_unnc_resources = AppendEnvironmentVariable(
        'GZ_SIM_RESOURCE_PATH', models_dir
    )
    set_tb3_resources = AppendEnvironmentVariable(
        'GZ_SIM_RESOURCE_PATH', os.path.join(tb3_share, 'models')
    )

    gzserver_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': ['-r -s -v2 ', world],
            'on_exit_shutdown': 'true',
        }.items(),
    )

    gzclient_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        condition=UnlessCondition(headless),
        launch_arguments={
            'gz_args': '-g -v2 ',
            'on_exit_shutdown': 'true',
        }.items(),
    )

    robot_state_publisher_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(launch_file_dir, 'robot_state_publisher.launch.py')
        ),
        launch_arguments={'use_sim_time': use_sim_time}.items(),
    )

    spawn_turtlebot_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(launch_file_dir, 'spawn_turtlebot3.launch.py')
        ),
        launch_arguments={
            'x_pose': x_pose,
            'y_pose': y_pose,
        }.items(),
    )

    ld = LaunchDescription()
    ld.add_action(declare_use_sim_time)
    ld.add_action(declare_x_pose)
    ld.add_action(declare_y_pose)
    ld.add_action(declare_headless)
    ld.add_action(set_unnc_resources)
    ld.add_action(set_tb3_resources)
    ld.add_action(gzserver_cmd)
    ld.add_action(gzclient_cmd)
    ld.add_action(spawn_turtlebot_cmd)
    ld.add_action(robot_state_publisher_cmd)
    return ld
