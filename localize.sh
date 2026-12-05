#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mode=${1:-fixed}
pids=()
cleanup() { for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT
trap 'exit 0' INT TERM
if [[ $mode == fixed ]]; then
  ros2 run tf2_ros static_transform_publisher --x 0 --y 0 --z 0 --roll 0 --pitch 0 --yaw 0 --frame-id base_link --child-frame-id imu_link &
  pids+=($!)
  sleep 1
  python3 mock_sensors_fixed.py &
else
  # Optionally run the unmodified baseline directly from the supplied resources.
  cd "${GREENSWIP_ORIGINAL:-.}"
  python3 mock_sensors.py &
fi
pids+=($!)
ros2 run robot_localization ekf_node --ros-args -r __node:=ekf_filter_node --params-file "ekf_$mode.yaml" &
pids+=($!)
wait -n
