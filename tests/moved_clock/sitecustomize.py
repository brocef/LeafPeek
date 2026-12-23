"""A wall clock that a test moves, for LeafPeek's plugins as programs and in the test's own Python (tests/both_ways.py).

Python loads a file of this name when it starts, before any other code, when its folder is on PYTHONPATH. Then the wall clock is what is
written in the file that LEAFPEEK_TEST_CLOCK names. Without that variable nothing changes. The monotonic clock stays as it is."""

from __future__ import annotations

import datetime
import os
import time


def moved(path):
    """`time.time` and `datetime.datetime`, reading the time in this file."""
    real = datetime.datetime

    def now():
        with open(path, encoding="utf-8") as file:
            return float(file.read())

    class Moved(real):
        @classmethod
        def now(cls, tz=None):
            return real.fromtimestamp(now(), tz)

    return now, Moved


if path := os.environ.get("LEAFPEEK_TEST_CLOCK"):
    time.time, datetime.datetime = moved(path)
