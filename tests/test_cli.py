"""The `leafpeek` command's top level."""

from __future__ import annotations

import io
import os
import subprocess
import sys

import leafpeek
from leafpeek import cli


def test_version_flag_prints_the_package_version(capsys):
    try:
        cli.main(["--version"])
    except SystemExit as exit:
        assert exit.code == 0
    assert capsys.readouterr().out.strip() == f"leafpeek {leafpeek.__version__}"


def test_the_command_runs_as_a_module():
    result = subprocess.run([sys.executable, "-m", "leafpeek", "--version"], capture_output=True, text=True, encoding="utf-8",
                            timeout=60)
    assert result.returncode == 0
    assert leafpeek.__version__ in result.stdout


def test_output_that_is_not_ascii_is_written_as_utf_8_whatever_the_system_s_encoding():
    """Spec decision 7: a name outside the system's own encoding (cp1252 on a Windows PC) reaches a program reading LeafPeek's
    output whole. argparse repeats an unknown command's name on standard error. Python's own UTF-8 settings are taken away, so
    the test sees what LeafPeek does by itself."""
    environment = {name: value for name, value in os.environ.items()
                   if not (name.startswith("PYTHON") and ("UTF8" in name or name.endswith("ENCODING")))}
    result = subprocess.run([sys.executable, "-m", "leafpeek", "名前-é"], capture_output=True, env=environment, timeout=60)
    assert result.returncode == 2
    assert "'名前-é'" in result.stderr.decode("utf-8")


def test_each_stream_keeps_its_error_handler_when_it_is_set_to_utf_8(monkeypatch):
    """Review round 1, fix 2: standard error keeps backslashreplace, so text that cannot be encoded is printed, not an error."""
    err = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="backslashreplace")
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdout", out)
    try:
        cli.main(["--version"])
    except SystemExit:
        pass
    assert (err.encoding, err.errors) == ("utf-8", "backslashreplace") and (out.encoding, out.errors) == ("utf-8", "strict")
    print("\udcff", file=err)  # a lone surrogate: an error under "strict"
    err.flush()
    assert err.buffer.getvalue().rstrip().endswith(b"\\udcff")
