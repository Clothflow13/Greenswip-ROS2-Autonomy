from pathlib import Path
import re
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

def read(name):
    p = Path(name + '.log')
    return p.read_text(errors='replace') if p.exists() else ''

def evidence(mode):
    rate = re.findall(r'average rate:\s*([0-9.]+)', read(mode + '_hz'))
    lines = [s for s in read(mode).splitlines() if re.search(r'WARN|ERROR|FATAL|Warning|Traceback', s)]
    return (rate[-1] + ' Hz' if rate else 'No rate captured',
            lines[0] if lines else ('No warning line captured' if rate else 'Run measure.py in ROS 2'))

c = canvas.Canvas('Greenswip_Report.pdf', pagesize=(595,842))
c.setTitle('Greenswip | ROS 2 engineering report')
c.setFillColorRGB(.04,.16,.24)
c.rect(0,722,595,120,fill=1,stroke=0)
c.setFillColorRGB(1,1,1)
c.setFont('Helvetica-Bold',22)
c.drawString(40,782,'ROS 2 localization and control')
c.setFont('Helvetica',11)
c.drawString(40,750,'Sanjna Patankar   /   VESIT Mumbai     |     Greenswip internship assignment')
y = 690
def section(title):
    global y
    c.setFillColorRGB(.02,.36,.37)
    c.setFont('Helvetica-Bold',14)
    c.drawString(40,y,title)
    y -= 21

def body(s, size=10.5):
    global y
    c.setFillColorRGB(.09,.17,.23)
    c.setFont('Helvetica',size)
    for line in simpleSplit(s,'Helvetica',size,512):
        c.drawString(40,y,line)
        y -= size + 4
    y -= 7

section('01    Localization and sensor fusion')
body('The mock publisher runs every 50 ms. A 10 ms timeout is shorter than one sample interval. The revised 150 ms timeout allows three periods. A static, aligned base_link to imu_link transform completes the chain from odom through base_footprint and base_link.')
body('The planar filter uses forward speed, zero lateral speed and IMU yaw rate. This avoids double-counting wheel pose and twist, and excludes the constant acceleration bias. The revised mock supplies a unit yaw quaternion and assumed wheel velocity variances of 0.01 (m/s) squared. Velocity integration can drift.')
section('02    Runtime evidence   /   filtered odometry')
for mode, label in [('fixed','Revised')]:
    rate, warning = evidence(mode)
    body(label + '   |   ' + rate + '   |   First diagnostic line',10)
    body(warning[:420],9)
body('Manual baseline: 30.000 Hz over 611 samples (intervals 0.030 to 0.036 s). The EKF terminal was silent. The separate TF check repeatedly reported the following message.',9.5)
body('[INFO] [1796501296.845109354] [tf2_echo]: Waiting for transform base_link ->  imu_link: Invalid frame ID "imu_link" passed to canTransform argument source_frame - frame does not exist',9)
body('Yaw changed from 1.248 to 1.168 degrees over 11 s despite a reported 0.2 rad/s turn rate. A steady output rate alone does not establish correct fusion.',9.5)
body('Revised run: base_link to imu_link resolved after discovery. Yaw advanced from 156.043 to 167.506 to 178.962 degrees at one-second intervals, consistent with 0.2 rad/s. Output averaged 20.001 Hz over 4,835 samples with 29 to 72 ms intervals, matching the mean sensor rate but showing uneven spacing.',9.5)
section('03    Perception and stopping behavior')
body('The green mask centroid gives a normalized horizontal offset. A 5% half-width deadband suppresses center jitter. Steering retains 70% of its previous value and forward speed drops with turn magnitude. Limits are 0.5 m/s and 0.8 rad/s. Override and EOF send zero. A 25 ms timer checks frame age against 400 ms independently of decoding.')
body('Live override test: target detected in 450/450 frames. Both commands went to zero at frame 107 and motion resumed at frame 273 after release. At EOF the node reported zero within 0.078 s of the last frame. The 0.5 s limit was met for EOF. A live stream stall was not tested.',9.5)
section('04    Navigation and interruption')
body('Hybrid-A* uses forward Dubins motion, a 1.2 m minimum radius and known space only. Regulated Pure Pursuit uses velocity-scaled lookahead without in-place rotation. The centered footprint is 0.8 by 0.6 m. The mock interpolates positions and does not validate real planner feasibility.')
body('The mock reached all three waypoints in 7.67 s. RViz showed OK after adding map to mock_base_footprint. A second test sent /pause_nav during motion. The commander returned CANCELED 0.116 s after its cancellation warning. This interval excludes message delivery to the commander.',9.5)
section('05    Verification and AI assistance')
body('ChatGPT/Codex assisted with implementation and tests. Offline checks covered 401 steering inputs, lost target, override, resumption, stale frames and EOF using a mock publisher. These checks do not establish live ROS timing. See DEBUG_LOG.md for failures and reproduction steps.')
print('Report lower margin:',y)
c.save()

