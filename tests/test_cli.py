"""The `leafpeek` command's top level."""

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
    result = subprocess.run([sys.executable, "-m", "leafpeek", "--version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert leafpeek.__version__ in result.stdout
