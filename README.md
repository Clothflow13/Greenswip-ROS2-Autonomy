# Greenswip robotics assignment | ROS 2 Humble

Ubuntu 22.04 with RViz2. No Gazebo, URDF or colcon build. From the repository root in **each terminal**, run `source setup.sh` (domain 42). Use only the supplied mock environment.

Install once if needed:

```bash
sudo apt update
sudo apt install -y ros-humble-robot-localization ros-humble-nav2-simple-commander ros-humble-rviz2 ros-humble-tf2-ros python3-opencv python3-yaml python3-reportlab
python3 check.py
```

## A | Record before and after

Stop previous runs. Run `python3 measure.py` once. It runs each configuration separately, waits 5 seconds, samples /odometry/filtered for 15 seconds, saves buggy.log, fixed.log and matching _hz.log files and regenerates Greenswip_Report.pdf. Check both logs in full. A missing warning line is not proof that the system worked. Use actual diagnostics and rates in the form. If interrupted, stop remaining nodes before retrying.

For the live demo use separate terminals:

```bash
# Terminal 1
bash localize.sh fixed
# Terminal 2
rviz2 -d odom.rviz
# Terminal 3
ros2 topic hz /odometry/filtered
# After Ctrl+C in terminal 3
ros2 run tf2_ros tf2_echo odom imu_link
```

RViz fixed frame odom, add TF and Odometry /odometry/filtered if needed. Expect odom -> base_footprint -> base_link -> imu_link. Verify smooth circular motion and check warnings. Use bash localize.sh buggy for the untouched baseline. Stop the processes before switching.

The 20 Hz inputs motivate a 150 ms timeout. EKF integrates wheel vx, the nonholonomic vy=0 constraint and gyro wz. An aligned IMU at the base_link origin and wheel velocity variances of 0.01 are assumptions. The corrected source includes a valid yaw quaternion. The filter does not fuse pose, duplicate wheel yaw rate or biased acceleration. The trajectory is relative and can drift.

## B | Vision

Prepare the override commands before starting the 15-second video. Run each line in the indicated terminal.

```bash
# Terminal 1
ros2 topic echo /cmd_vel geometry_msgs/msg/Twist --flow-style
# Terminal 2
python3 vision_control_starter.py
# Terminal 3, during playback, then release before EOF
ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: true}"
ros2 topic pub --once /manual_override std_msgs/msg/Bool "{data: false}"
```

Look for moving commands, zero on override, motion after release and persistent zero after EOF. Ctrl+C stops the node. The largest assumption is a single dominant green target. Mask area must exceed 500 actual pixels. The signed centroid error is normalized by half-width. Positive image error commands negative yaw. Deadband is 5% of half-width. Steering uses 70% history, 30% new input. Speed falls by up to 75% as yaw approaches its limit. Missing targets stop immediately on processing. Decoding runs separately. A 25 ms timer stops stale data at 400 ms, leaving scheduling margin. This is not a hard real-time guarantee.

## C | Waypoints

```bash
# Terminal 1
python3 mock_nav2_server.py
# Terminal 2
rviz2 -d demo.rviz
# Terminal 3, after RViz has subscribed
python3 nav2_commander_task.py
# Terminal 4, about 3 seconds into the 7.5-second mission
ros2 topic pub --once /pause_nav std_msgs/msg/Bool "{data: true}"
```

Use map as fixed frame, Polygon /local_costmap/published_footprint and MarkerArray /nav2_visual_markers. Markers publish once per mission. Run first without pause to check all three points, then repeat with pause. Verify CANCELED and a stationary polygon. Restart the mock to reset the position. No lifecycle wait is needed for this action-only mock.

The centered footprint uses half-length 0.4 m and half-width 0.3 m. Forward-only Dubins search excludes unknown cells. A 1.2 m radius constrains Smac. RPP slows below 1.5 m curvature radius and disables in-place rotations. The mock reads plugin names and geometry and interpolates positions. It does not load Nav2 plugins, enforce curvature or rotate the polygon. The supplied mock was modified for concurrent cancellation and valid pose orientation.

## Recording plan

Record one continuous take with microphone. Spend 40 seconds on TF, rates and the sensor fix, 40 seconds on the override, release and EOF, and 50 seconds on the footprint, waypoints and live cancellation. Explain observed behavior in your own words. Include the generated report and debug log with the code. Review logs for personal paths before publishing.
