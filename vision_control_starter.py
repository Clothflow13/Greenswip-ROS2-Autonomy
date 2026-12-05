import time
import threading
from pathlib import Path
import cv2
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from tracking import control


class VisionControlNode(Node):
    def __init__(self):
        super().__init__('vision_control_node')
        path = self.declare_parameter('video_path', str(Path(__file__).resolve().with_name('sample_path.mp4'))).value
        self.v = self.declare_parameter('max_linear_vel', 0.5).value
        self.w = self.declare_parameter('max_angular_vel', 0.8).value
        self.pub = self.create_publisher(Twist, '/cmd_vel', 1)
        self.create_subscription(Bool, '/manual_override', self.override, 10)
        self.manual = False
        self.last = 0.0
        self.turn = 0.0
        self.sample = (0.0, None, False)
        self.done = False
        self.frames = self.hits = self.moving = 0
        self.in_motion = False
        self.expected = 0
        self.last_frame = None
        self.create_timer(0.025, self.tick)
        threading.Thread(target=self.read, args=(path,), daemon=True).start()

    def read(self, path):
        cap = cv2.VideoCapture(path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        try:
            if not cap.isOpened():
                self.get_logger().error(f'Cannot open video: {path}')
                return
            self.expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.get_logger().info(f'Opened {path}, {fps:.1f} fps, expected frames: {self.expected}')
            while rclpy.ok():
                ok, frame = cap.read()
                if not ok:
                    break
                stamp = time.monotonic()
                self.frames += 1
                self.last_frame = stamp
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, (35, 60, 60), (85, 255, 255))
                m = cv2.moments(mask, binaryImage=True)
                err = None
                if m['m00'] > 500:
                    self.hits += 1
                    err = 2 * m['m10'] / m['m00'] / frame.shape[1] - 1
                self.sample = (stamp, err, False)
                time.sleep(max(0, 1 / fps - (time.monotonic() - stamp)))
        finally:
            self.sample = (0.0, None, True)
            cap.release()

    def send(self, v=0.0, w=0.0):
        cmd = Twist()
        cmd.linear.x, cmd.angular.z = float(v), float(w)
        self.turn = w
        self.pub.publish(cmd)
        if self.in_motion != (v > 0):
            self.in_motion = v > 0
            self.get_logger().info(f'Frame {self.frames}: published linear.x={v:.3f}, angular.z={w:.3f}')
        if v > 0:
            self.moving += 1

    def override(self, msg):
        self.manual = msg.data
        self.last = time.monotonic()
        self.send()
        self.get_logger().info(f'Manual override = {self.manual}, zero Twist')

    def tick(self):
        stamp, error, end = self.sample
        if end and not self.done:
            self.done = True
            self.send()
            if not self.frames:
                self.get_logger().error('No frames decoded. Zero Twist published.')
            else:
                delay = time.monotonic() - self.last_frame
                status = 'EOF' if self.frames == self.expected else 'Stream stopped; check frame count'
                self.get_logger().info(
                    f'{status}: frames={self.frames}/{self.expected}, target frames={self.hits}, '
                    f'moving commands={self.moving}, zero Twist published {delay:.3f}s after last frame')
            return
        if self.manual or end or time.monotonic() - stamp >= 0.4:
            self.send()
        elif stamp > self.last:
            self.last = stamp
            self.send(*control(error, self.turn, self.v, self.w))


def main():
    rclpy.init()
    node = VisionControlNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.send()
            rclpy.shutdown()
        node.destroy_node()


if __name__ == '__main__':
    main()
