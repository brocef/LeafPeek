"""The parts of the measuring on Windows that need no Windows: what its numbers mean, where the window goes, and that it starts nothing unless the owner said so."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "platform_contract"))

import measure_browser_picture as measuring  # noqa: E402

FRAME, INSIDE = [99, 69, 1002, 732], [100, 100, 1000, 700]


@pytest.mark.parametrize("picture, begins, result", [
    ([1002, 732], [1, 31], "fits"), ([1004, 730], [1, 31], "fits"),
    ([1016, 739], [8, 31], "the picture is +14 wide and +7 high beside the frame; the inside begins at [8, 31], and not at [1, 31]"),  # with Windows' invisible border
    ([1002, 732], [2, 31], "the inside begins at [2, 31], and not at [1, 31]"),  # the size fits and the content is shifted
    ([1002, 732], None, "the inside begins at None, and not at [1, 31]"),
])
def test_what_the_numbers_mean(picture, begins, result):
    assert measuring.verdict(FRAME, INSIDE, picture, begins) == result


@pytest.mark.parametrize("monitors, place", [
    ([(0, 0, 2560, 1440)], (2560 - 668, 80)),
    ([(0, 0, 2560, 1440), (2560, 0, 2560, 1440)], (80, 1440 - 488)),  # another monitor at its right: below
    ([(0, 0, 2560, 1440), (-2560, 0, 2560, 1440)], (2560 - 668, 80)),
])
def test_the_window_lies_partly_outside_every_monitor_and_never_on_a_second_one(monitors, place):
    assert measuring.outside_place(monitors, 1002, 732) == place


def test_it_starts_nothing_without_the_owner_s_word():
    said = subprocess.run([sys.executable, measuring.__file__], capture_output=True, encoding="utf-8", timeout=60)
    assert said.returncode == 1 and said.stdout == "" and ("--the-owner-said-now" in said.stderr or "Windows only" in said.stderr)
