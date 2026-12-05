from tracking import control
from types import SimpleNamespace
import sys
import time
from unittest.mock import MagicMock

for i in range(-200, 201):
    v, w = control(i / 100, 0.0)
    assert 0 <= v <= 0.5 and abs(w) <= 0.8
    if abs(i) <= 5:
        assert w == 0
    else:
        assert w * i < 0 and v < 0.5
assert control(None, 0.5) == (0., 0.)
print('401 steering cases and missing target passed')

for name in ['cv2', 'rclpy', 'rclpy.node', 'geometry_msgs.msg', 'std_msgs.msg']:
    sys.modules[name] = MagicMock()
sys.modules['rclpy.node'].Node = object
from vision_control_starter import VisionControlNode
n = object.__new__(VisionControlNode)
n.v, n.w, n.turn, n.last = .5, .8, 0., 0.
n.pub = MagicMock()
n.get_logger = MagicMock()
n.manual = n.done = False
n.in_motion = False
n.frames = n.hits = n.moving = n.expected = 0

def tick(age=0., end=False):
    n.sample = time.monotonic() - age, .8, end
    n.tick()
    msg = n.pub.publish.call_args.args[0]
    return msg.linear.x, msg.angular.z

assert tick()[0] > 0
n.override(SimpleNamespace(data=True))
assert n.pub.publish.call_args.args[0].linear.x == 0
assert tick() == (0, 0)
n.override(SimpleNamespace(data=False))
time.sleep(0.03)
assert tick()[0] > 0
assert tick(.41) == (0, 0)
assert tick(end=True) == (0, 0)
print('Mock publisher: override, stale frame and EOF passed')


