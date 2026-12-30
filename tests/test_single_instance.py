import subprocess
import sys

from eol_tester import single_instance

HOLD = """
import sys, time
from pathlib import Path
from eol_tester.single_instance import acquire
lock = acquire(Path(sys.argv[1]))
print("free" if lock else "taken", flush=True)
time.sleep(30)
"""


def test_only_one_copy_can_run_and_a_crash_frees_the_lock(tmp_path):
    first = subprocess.Popen([sys.executable, "-c", HOLD, str(tmp_path)], stdout=subprocess.PIPE, text=True)
    try:
        assert first.stdout.readline().strip() == "free"
        assert single_instance.acquire(tmp_path) is None
    finally:
        first.kill()
        first.wait()
        first.stdout.close()
    lock = single_instance.acquire(tmp_path)
    assert lock is not None
    lock.close()
