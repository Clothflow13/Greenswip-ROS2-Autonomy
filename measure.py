import os
import signal
import subprocess as sp
import time
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
os.environ['RCUTILS_COLORIZED_OUTPUT'] = '0'
for mode in ('buggy', 'fixed'):
    print('Running', mode, flush=True)
    with open(mode + '.log', 'w') as log:
        proc = sp.Popen(['bash', 'localize.sh', mode], stdout=log,
                        stderr=sp.STDOUT, start_new_session=True)
        try:
            time.sleep(5)
            if proc.poll() is not None:
                raise RuntimeError(Path(mode + '.log').read_text()[-1500:])
            with open(mode + '_hz.log', 'w') as hz:
                sp.run(['timeout', '-s', 'INT', '15s', 'ros2', 'topic', 'hz',
                        '/odometry/filtered'], stdout=hz, stderr=sp.STDOUT,
                       env=dict(os.environ, PYTHONUNBUFFERED='1'))
        finally:
            for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(proc.pid, sig)
                except ProcessLookupError:
                    break
                time.sleep(1)
                proc.poll()
    print(Path(mode + '.log').read_text()[:800])
    print(Path(mode + '_hz.log').read_text()[-400:])
sp.run(['python3', 'report.py'], check=True)
