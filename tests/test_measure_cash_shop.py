"""The command that shows what LeafPeek sees of the Cash Shop in a recording."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import login_screens as screens
import numpy as np
from cash_shop_screen import cash_shop_screen
from conftest import make_window
from test_before_play import large
from test_status_bar import frame_with

from leafpeek.frames import recording
from leafpeek.platform.base import Frame

TOOL = Path(__file__).resolve().parents[1] / "tools/measure_cash_shop.py"


def test_each_picture_with_its_marks_and_the_world(tmp_path):
    bar, black = frame_with("level-42", 1280, 720).pixels.repeat(2, 0).repeat(2, 1), np.zeros((1440, 2560, 3), np.uint8)
    window = make_window(2560, 1440)
    with recording.RecordingWriter(tmp_path / "visit", notes="made up") as writer:
        writer.window_found(window)
        for number, pixels in enumerate([bar, black, *[cash_shop_screen()] * 7, black, bar, large(screens.login())]):
            writer.frame(Frame(pixels=pixels, time=100.0 + number, window=window))
    done = subprocess.run([sys.executable, str(TOOL), "--world", "Windia", str(tmp_path / "visit")], capture_output=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    rows = [line.split() for line in lines[2:14]]
    assert [row[7] for row in rows] == ["no"] * 2 + ["yes"] * 7 + ["no"] * 3
    assert " ".join(rows[0][-3:]) == "Windia (filled in)"
    assert [row[-1] for row in rows[1:]] == ["Windia"] * 10 + ["unknown"] and rows[-1][8] == "login"
    assert lines[14] == "the Cash Shop in 7 of 12 pictures" and "lowest in them: Preview 1.000" in lines[15]
    assert lines[-2].endswith("screens before play at 2560 x 1440: login 1")
