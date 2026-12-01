"""Write house train/test splits (00-05 / 06-07) and rebuild ViNT LMDB index."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from run_gazebo_finetune import build_index_pkl, load_yaml_config, write_splits


def main():
    os.chdir(ROOT)
    write_splits()
    _ = load_yaml_config("nomad_gazebo_task.yaml")
    build_index_pkl()
    print("done: splits + LMDB ready for train_gazebo_task.py")


if __name__ == "__main__":
    main()