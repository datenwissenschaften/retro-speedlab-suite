import signal
import subprocess
import sys

from retrospeedlab.search.policy.trainer import SIGNAL_EXIT

STOP_SECONDS = 30
SHUT_DOWN = "shut down"
# the runner stops the search's whole process group and the search then terminates the policy, so a second SIGTERM
# reaches the policy while multiprocessing still handles the first one's exit
STOPPED_TWICE = f"""
import os, signal, time
from retrospeedlab.search.policy.trainer import stopped

signal.signal(signal.SIGTERM, stopped)
try:
    os.kill(os.getpid(), signal.SIGTERM)
    time.sleep({STOP_SECONDS})
except SystemExit:
    os.kill(os.getpid(), signal.SIGTERM)
    time.sleep(0.1)
    print("{SHUT_DOWN}", flush=True)
    raise
"""


def test_a_policy_stopped_twice_finishes_its_shutdown_with_the_first_stops_exit_code() -> None:
    policy = subprocess.run(
        [sys.executable, "-c", STOPPED_TWICE], capture_output=True, text=True, timeout=STOP_SECONDS, check=False
    )

    assert policy.stdout.strip() == SHUT_DOWN
    assert policy.returncode == SIGNAL_EXIT + signal.SIGTERM
