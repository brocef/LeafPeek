"""Tests of tests/waiting.py, the tests' last resort for waiting."""

from __future__ import annotations

import threading
import time

import pytest

import conftest
from waiting import held, until


def test_until_returns_as_soon_as_the_condition_holds():
    ready, go = threading.Event(), threading.Event()
    setter = threading.Thread(target=lambda: (go.wait(10), ready.set()))
    setter.start()
    go.set()
    until(ready.is_set, 10, "the other thread sets the event")
    held(setter, 10, "the other thread ended")


def test_until_fails_with_its_message_at_its_limit():
    never = threading.Event()
    with pytest.raises(pytest.fail.Exception, match="the event that is never set"):
        until(never.is_set, 0.1, "the event that is never set")


def test_held_returns_when_the_event_is_set_or_the_thread_ends():
    before = len(conftest.MISSED)
    done = threading.Event()
    done.set()
    held(done, 10, "an event already set")
    ended = threading.Thread(target=lambda: None)
    ended.start()
    held(ended, 10, "a thread that ends at once")
    assert len(conftest.MISSED) == before


def test_a_missed_held_on_another_thread_passes_through_except_exception_and_is_recorded():
    """Product code's `except Exception` does not catch WaitMissed; the wait is in MISSED. The case takes its own entry out
    again, so that the check after it does not fail it."""
    before, caught, through = len(conftest.MISSED), [], []

    def product_code():
        try:
            held(threading.Event(), 0.05, "a stand-in waited for a call that never came")
        except Exception as error:  # what host.py and the like do with a plugin's mistake
            caught.append(error)
        except BaseException as error:  # noqa: B036 - recorded to show it went past `except Exception`
            through.append(error)

    worker = threading.Thread(target=product_code)
    worker.start()
    held(worker, 10, "the thread with the missed wait ended")
    assert caught == [] and len(through) == 1 and isinstance(through[0], conftest.WaitMissed)
    assert len(conftest.MISSED) == before + 1 and "a stand-in waited for a call that never came" in conftest.MISSED[-1]
    del conftest.MISSED[before:]


def test_until_looks_again_soon():
    """The condition is looked at every EVERY seconds, so it is seen soon after it holds."""
    import waiting

    looks = []

    def condition():
        looks.append(time.monotonic())
        return len(looks) >= 3

    until(condition, 10, "three looks")
    assert len(looks) == 3 and looks[-1] - looks[0] < 10 * waiting.EVERY + 1
