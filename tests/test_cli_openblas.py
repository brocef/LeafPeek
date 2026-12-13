"""`leafpeek run`, `leafpeek record` and `leafpeek browser-app` limit OpenBLAS to one thread unless it is already set (part 3,
spec decision 10; acceptance criterion 13). Each case runs in a fresh Python process, so that pytest's own environment is not changed and the test can show
that importing `leafpeek.cli` does not import NumPy, which reads the setting once, when first imported."""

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


@pytest.mark.parametrize("arguments", [["run"], ["record", "--seconds", "5"], ["--debug", "run"], ["run", "--page"], ["browser-app"]])
def test_run_record_and_browser_app_start_openblas_with_one_thread(arguments):
    assert limited(arguments) == "1"


@pytest.mark.parametrize("arguments", [["info"], ["overlay"], [], ["--version"], ["read", "run"]])
def test_other_commands_leave_it_alone(arguments):
    assert limited(arguments) is None


def test_a_value_already_set_is_kept():
    assert limited(["run"], already="4") == "4"
    assert limited(["info"], already="2") == "2"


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
                                                 (["info", "--help"], None)])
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
