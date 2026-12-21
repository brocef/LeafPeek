"""Makes a test run test the tree it is run in, and stops the run if it would not.

The shared `.venv` holds an editable install of LeafPeek that points at the main working tree, so without this a run in a Git
worktree would import the main tree's `leafpeek` and test unchanged code. pytest loads this file before `tests/conftest.py`
(it loads the conftest files of parent folders first). It puts this tree first on `sys.path`, which Python searches before
the editable install, and first in `PYTHONPATH`, so that the programs the tests start (`python -m leafpeek`, the `leafpeek`
command, host processes, plugins) import this tree's code wherever their current folder is. It then checks where `leafpeek`
came from when pytest is configured, and stops the run before any test if that is not this tree.

It is here, not in `tests/conftest.py`, because `tests/test_conftest.py` copies that file into temporary folders for runs of
its own, where "the folder this file is in" would not be a tree holding `leafpeek`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

TREE = Path(__file__).resolve().parent

# pytest's default import mode puts this folder first by itself when it imports this file; under --import-mode=importlib
# it does not, so it is done here too.
if str(TREE) not in sys.path[:1]:
    sys.path.insert(0, str(TREE))
os.environ["PYTHONPATH"] = os.pathsep.join([str(TREE), *filter(None, [os.environ.get("PYTHONPATH")])])

# In a worker of a parallel run (pytest-xdist sets PYTEST_XDIST_WORKER before the worker loads this file, and nothing has
# imported NumPy yet): one OpenBLAS thread, unless the variable is already set. Each worker would otherwise start one thread
# per logical processor and reserve memory for each (leafpeek/cli.py, `limit_threads`), for arithmetic the tests do not use.
# Programs the tests start, and inner runs, get it too, which changes nothing they check (spec D12 of the test speed-up item).
if os.environ.get("PYTEST_XDIST_WORKER") and "OPENBLAS_NUM_THREADS" not in os.environ:
    os.environ["OPENBLAS_NUM_THREADS"] = "1"


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """Before any other setup, and before any test is collected: stops the run if leafpeek is not this tree's."""
    import leafpeek

    found = Path(leafpeek.__file__).resolve().parent
    if found != TREE / "leafpeek":
        pytest.exit(f"These tests are in {TREE}, but leafpeek was imported from {found}, so the run would test the wrong code. "
                    "Nothing has been run. Something imported leafpeek before the tests started (a pytest plugin, "
                    "for example); see CONTRIBUTING.md, \"Running the tests\".", returncode=pytest.ExitCode.USAGE_ERROR)
