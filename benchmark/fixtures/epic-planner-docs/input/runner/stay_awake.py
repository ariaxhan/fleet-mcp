"""Keep the Studio's sleep assertion alive while the runner owns this daemon."""

import signal
import subprocess
import time


def main():
    stopping = False
    child = None

    def stop(_signum, _frame):
        nonlocal stopping
        stopping = True
        if child is not None and child.poll() is None:
            child.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping:
        child = subprocess.Popen(['/usr/bin/caffeinate', '-dimsu'])
        print(f'holding sleep assertion: caffeinate pid {child.pid}', flush=True)
        child.wait()
        if not stopping:
            time.sleep(0.2)


if __name__ == '__main__':
    main()
