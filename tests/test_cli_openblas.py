"""Every `leafpeek` command but `host-process` limits NumPy's OpenBLAS to one thread unless it is already set (the
OpenBLAS-for-every-command item; first decided for `run` and `record` in part 3, spec decision 10). The cases that check the
setting each run in a fresh Python process, so that each sees a clean environment and the test can show that importing
`leafpeek.cli` does not import NumPy, which reads the setting once, when first imported. Tests that call `main` in pytest's
own process set it there too; tests/conftest.py puts it back after each test."""

from __future__ import annotations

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


EVERY_COMMAND = """
import json, os, sys
import leafpeek.cli
numpy_first = "numpy" in sys.modules
seen = {}
for name in [entry[0] for entry in leafpeek.cli._commands()]:  # this imports NumPy, so it comes after the check above
    os.environ.pop("OPENBLAS_NUM_THREADS", None)
    leafpeek.cli.limit_threads([name])
    seen[name] = os.environ.get("OPENBLAS_NUM_THREADS")
print(json.dumps({"numpy_first": numpy_first, "seen": seen}))
"""


def test_every_registered_command_but_host_process_starts_openblas_with_one_thread():
    """Reads the names the parser registers, so a command added later is covered without editing this test."""
    environment = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
    done = subprocess.run([sys.executable, "-c", EVERY_COMMAND], capture_output=True, timeout=60, env=environment, check=True)
    found = json.loads(done.stdout.decode().strip().splitlines()[-1])
    assert not found["numpy_first"], "importing leafpeek.cli imported NumPy, too early for the setting to count"
    seen = found["seen"]
    assert len(seen) >= 19 and "host-process" in seen, "the registered commands were not all read"
    assert seen["host-process"] is None
    assert {name: value for name, value in seen.items() if name != "host-process"} == {name: "1" for name in seen if name != "host-process"}


@pytest.mark.parametrize("arguments, expected", [([], "1"), (["--version"], "1"), (["--debug", "run"], "1"), (["run", "--page"], "1"),
                                                 (["record", "--seconds", "5"], "1"), (["read", "host-process"], "1"),
                                                 (["browser-app"], "1"), (["host-process", "players/17"], None),
                                                 (["--debug", "host-process"], None)])
def test_argument_shapes(arguments, expected):
    assert limited(arguments) == expected


def test_a_value_already_set_is_kept():
    assert limited(["browser-share"], already="4") == "4"
    assert limited(["host-process"], already="2") == "2"


def test_no_top_level_option_takes_a_value():
    """`limit_threads` takes the first argument not starting with `-` as the command. That holds only while no option of the
    parser itself (before the command) takes a value: `leafpeek --option value run` would take `value` for the command."""
    import argparse

    from leafpeek.cli import build_parser

    options = [action for action in build_parser()._actions if not isinstance(action, argparse._SubParsersAction)]
    assert options, "the parser's own options were not found"
    assert {action.dest: action.nargs for action in options} == {action.dest: 0 for action in options}


def test_main_in_pytest_s_process_sets_the_setting(monkeypatch):
    """`main` sets the setting in whichever process calls it, pytest's included; the next test checks it was put back."""
    monkeypatch.delenv("OPENBLAS_NUM_THREADS", raising=False)
    from leafpeek.cli import main

    with pytest.raises(SystemExit):
        main(["--version"])
    assert os.environ.get("OPENBLAS_NUM_THREADS") == "1"
    SET_BY_MAIN.append(True)


SET_BY_MAIN: list[bool] = []


def test_after_main_the_setting_is_put_back():
    """Runs after the test above (pytest keeps a file's order): tests/conftest.py put the variable back as it found it, so later
    tests, and the programs they start, do not inherit a 1 left by an earlier test's `main`."""
    if not SET_BY_MAIN:
        pytest.skip("the test above did not run first")
    assert os.environ.get("OPENBLAS_NUM_THREADS") == FOUND_AT_START


FOUND_AT_START = os.environ.get("OPENBLAS_NUM_THREADS")


THROUGH_MAIN = """
import json, os, sys
seen = []


class Watch:  # notes the setting at the moment NumPy is first imported, which is when OpenBLAS reads it
    def find_spec(self, name, path=None, target=None):
        if name == "numpy" and not seen:
            seen.append(os.environ.get("OPENBLAS_NUM_THREADS"))
        return None


sys.meta_path.insert(0, Watch())
import leafpeek.cli
try:
    leafpeek.cli.main(json.loads(sys.argv[1]))
except SystemExit:
    pass
print(json.dumps(seen))
"""


@pytest.mark.parametrize("arguments, expected", [(["run", "--help"], "1"), (["record", "--help"], "1"), (["browser-app", "--help"], "1"),
                                                 (["browser-share", "--help"], "1"), (["overlay", "--help"], "1"), (["--version"], "1"),
                                                 (["info", "--help"], "1"), (["host-process", "--help"], None)])
def test_through_main_numpy_is_first_imported_after_the_setting(arguments, expected):
    environment = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
    done = subprocess.run([sys.executable, "-c", THROUGH_MAIN, json.dumps(arguments)], capture_output=True, timeout=120,
                          env=environment, check=True)
    seen = json.loads(done.stdout.decode().strip().splitlines()[-1])
    assert seen == [expected], "NumPy must be imported (so the case means something), and only after main() set the limit"


def test_a_plugin_starts_with_the_core_s_setting_and_without_numpy(tmp_path, monkeypatch):
    """Plugins inherit the core's limit (the OpenBLAS item's decision): the host starts each with a copy of its environment.
    The plugin also has not loaded NumPy before its own first line, so a plugin can still raise the setting for itself
    (docs/plugins.md, "NumPy's threads")."""
    import shutil
    import time
    from pathlib import Path

    from leafpeek.engine.inputs import PushInput
    from leafpeek.host.host import Host

    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    more = tmp_path / "more"
    shutil.copytree(Path(__file__).parent / "plugins" / "threads", more / "threads")
    seen = more / "threads" / "seen.json"
    host = Host(PushInput(), tmp_path / "player", [more])
    host.start()
    try:
        end = time.monotonic() + 20
        while not seen.exists():
            assert time.monotonic() < end, "the plugin did not start"
            time.sleep(0.05)
        assert json.loads(seen.read_text(encoding="utf-8")) == ["1", False]
    finally:
        host.stop()
