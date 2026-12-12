"""`leafpeek run` and `leafpeek record` limit OpenBLAS to one thread unless it is already set (part 3, spec decision 10; acceptance
criterion 13). Each case runs in a fresh Python process, so that pytest's own environment is not changed and the test can show
that importing `leafpeek.cli` does not import NumPy, which reads the setting once, when first imported."""

import json
import os
import subprocess
import sys

import pytest

SCRIPT = """
import json, os, sys
import leafpeek.cli
before = "numpy" in sys.modules
leafpeek.cli.limit_threads(json.loads(sys.argv[1]))
print(json.dumps([os.environ.get("OPENBLAS_NUM_THREADS"), before]))
"""


def limited(arguments, already=None):
    environment = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
    if already is not None:
        environment["OPENBLAS_NUM_THREADS"] = already
    done = subprocess.run([sys.executable, "-c", SCRIPT, json.dumps(arguments)], capture_output=True, timeout=60, env=environment,
                          check=True)
    value, numpy_imported = json.loads(done.stdout)
    assert not numpy_imported, "importing leafpeek.cli imported NumPy, too early for the setting to count"
    return value


@pytest.mark.parametrize("arguments", [["run"], ["record", "--seconds", "5"], ["--debug", "run"], ["run", "--page"]])
def test_run_and_record_start_openblas_with_one_thread(arguments):
    assert limited(arguments) == "1"


@pytest.mark.parametrize("arguments", [["info"], ["overlay"], [], ["--version"], ["read", "run"]])
def test_other_commands_leave_it_alone(arguments):
    assert limited(arguments) is None


def test_a_value_already_set_is_kept():
    assert limited(["run"], already="4") == "4"
    assert limited(["info"], already="2") == "2"
