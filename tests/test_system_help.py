"""The tests' system-specific helpers (tests/system_help.py)."""

import subprocess
import sys

from system_help import alive


def test_alive_is_true_for_a_running_program_and_false_once_it_has_ended():
    program = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        assert alive(program.pid)
    finally:
        program.kill()
        program.wait(10)
    assert not alive(program.pid)
