# AI and debugging record

Tool: ChatGPT / Codex. Initial request: “ive to do this in 1 hour” with the email and assignment PDF. The assistant inspected the supplied code, generated changes, tests and documentation. No separate technical prompts were supplied.

1. The assistant initially concluded that the first archive was complete from its filenames. Checking byte counts revealed an empty mock_nav2_server.py. The updated archive supplied 4,192 bytes before edits. Its action is FollowWaypoints, not NavigateThroughPoses.
2. The generated offline test replaced Node with object but invoked the real constructor. This raised TypeError at super().__init__. The test now bypasses ROS initialization with object.__new__ and explicitly supplies the publisher and state. The production constructor is unchanged.
3. The first resume assertion failed because the synthetic frame could share the release timestamp on Windows. The test waits 30 ms to model a fresh frame. The controller still rejects frames captured before release. Run python3 check.py to repeat the 401 steering cases and mocked stop tests.
4. Code review found time.sleep in the supplied action loop under a single-threaded spin. That can delay timer updates and cancel requests. The modified server uses a reentrant action group and three executor threads. Test by sending pause during movement and checking both the server and commander result.
5. The original sensor gives no base_link to imu_link transform and an invalid wheel pose quaternion. Compare buggy.log and fixed.log plus both hz logs from python3 measure.py. The baseline retains the original files. The revised run changes both sensor metadata and filter settings, so the comparison cannot isolate one cause. No live rate, warning or cancellation result is inferred from the code.

Offline checks do not exercise ROS, OpenCV decoding, scheduling or RViz. Preserve actual logs and the continuous recording as runtime evidence.

## Live checks on Ubuntu 22.04 / ROS 2 Humble

- The initial EKF console was silent. A separate tf2_echo check repeatedly returned: Invalid frame ID "imu_link" passed to canTransform argument source_frame - frame does not exist. Baseline output was 30.000 Hz over 611 samples. After correction the transform resolved, yaw advanced about 11.46 degrees per second and filtered output averaged 20.001 Hz over 4,835 samples. Intervals ranged from 29 to 72 ms. The original rate alone concealed the heading problem.
- The initial AI instructions started topic echo before the publisher without a message type. The CLI exited with "Could not determine the type for the passed topic". Supplying geometry_msgs/msg/Twist explicitly let it subscribe before playback. An initial override attempt arrived after EOF. A timed retry logged zero at frame 107, resumed motion at 273, detected the target in all 450 frames and reported zero 0.078 s after the last frame. The separate uninterrupted run reported 0.055 s.
- The first RViz navigation view showed a global warning. The mock now broadcasts map to mock_base_footprint at its simulated position. The next view showed Global Status OK. The first complete mission reached all three points in 7.67 s. The first interruption attempt had no confirmed publication and finished normally. Retrying with the Bool command on its own line confirmed publication and cancellation.

Commander log excerpt from the live retry:

    [INFO] [1796503012.096605848] [basic_navigator]: Following 3 goals....
    [WARN] [1796503014.889671132] [basic_navigator]: /pause_nav true: canceling active mission
    [INFO] [1796503014.891171747] [basic_navigator]: Canceling current task.
    [INFO] [1796503015.006088734] [basic_navigator]: Mission result: TaskResult.CANCELED

The 116 ms interval is from the commander's warning to its result. The publisher did not log a timestamp. End-to-end pause latency is unknown.
