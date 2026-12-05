#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
source setup.sh
(
  sleep 4
  ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: true}"
  sleep 3
  ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: false}"
) &
sender=$!
trap 'kill "$sender" 2>/dev/null || true' EXIT
python3 vision_control_starter.py 2>&1 | tee override.log
