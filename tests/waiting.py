"""The tests' last resort for waiting (spec D4 of the test speed-up item).

Wait on what the code under test signals: an Event, a queue, a line from a program, `Thread.join`. Only where nothing can
signal (a file written by a program not ours, a process's end on Windows) does a test poll, and then through `until`. This is
the only file in `tests/` allowed to pause; `tests/test_no_fixed_sleeps.py` refuses a pause anywhere else.

`held` is for a wait on a thread other than the test's own, where a failed `assert` would be caught by product code's
`except Exception` and lost: it records what did not happen in `conftest.MISSED` and raises `conftest.WaitMissed`, which
`except Exception` does not catch. The check after each test fails the test during which that happened.
"""

from __future__ import annotations

import time
from typing import Callable

import pytest

import conftest

EVERY = 0.02  # seconds between two looks of `until`


def until(condition: Callable[[], object], seconds: float, why: str) -> None:
    """Returns as soon as `condition()` is true; fails the test with `why` once `seconds` have passed without it. `why` says
    what is waited for, and why there is no event to wait on instead.

    A look that ends in PermissionError counts as "not yet": Windows can refuse to open a file for the moment in which LeafPeek, or
    another program, replaces it. When the last look was still refused, the failure says so. Any other error comes through at once."""
    end = time.monotonic() + seconds
    while True:
        refused = ""
        try:
            if condition():
                return
        except PermissionError as error:
            refused = f"; the last look was refused: {error}"
        if time.monotonic() >= end:
            pytest.fail(f"{why} (not within {seconds:g} seconds){refused}", pytrace=False)
        time.sleep(EVERY)


def held(waitable, seconds: float, why: str) -> None:
    """Waits for an Event to be set, or a Thread to end, for at most `seconds`, on any thread. When it does not happen, adds
    `why` to `conftest.MISSED` and raises `conftest.WaitMissed`, so that the test fails even when the wait ran on a thread whose
    errors nobody sees."""
    if hasattr(waitable, "is_set"):
        happened = waitable.wait(seconds)
    else:
        waitable.join(seconds)
        happened = not waitable.is_alive()
    if not happened:
        conftest.MISSED.append(f"{why} (not within {seconds:g} seconds)")
        raise conftest.WaitMissed(why)
