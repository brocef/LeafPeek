"""The label window itself, built hidden and driven through its buttons' actions (spec acceptance criterion 7).
Skipped where this Python has no Tk or there is no display; the live check is the project owner's."""

from __future__ import annotations

import os

import pytest

from conftest import make_frame, make_window
from leafpeek import cli
from leafpeek.frames import labels, recording
from leafpeek.frames.labelling import Labelling

tk = pytest.importorskip("tkinter")


@pytest.fixture
def window(tmp_path):
    with recording.RecordingWriter(tmp_path / "rec", notes="window test") as writer:
        names = [writer.frame(make_frame(seed=i, width=64, height=48, window=make_window(64, 48))) for i in range(3)]
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"no display: {error}")
    root.withdraw()
    from leafpeek.tools.label import LabelWindow

    w = LabelWindow(Labelling(tmp_path / "rec", who="owner"), root=root)
    yield w, names, tmp_path / "rec"
    root.destroy()


def test_save_check_move_and_pick_up_a_draft(window):
    w, names, rec = window
    w.ui_size.set("ideal")
    w.filter.set("on")
    w.texts["level"].set("40")
    assert w.states["level"].get() == "value" and w.dirty  # typing a value sets its state

    # Moving with unsaved changes needs a second press.
    w._move(1)
    assert w.session.index == 0
    w._checked()  # saves first, then checks
    found = labels.read(rec)[names[0]]
    assert found["values"] == {"level": 40} and found["display"] == {"ui_size": "ideal", "filter": True}
    assert found["checked_by"] == "owner"

    # A draft another process writes for the frame on screen appears once the window looks at the file.
    w._move(1)
    labels.save(rec, labels.new(names[1], {"ui_size": "default", "filter": False}, "claude") | {"values": {"hp": 7}})
    os.utime(rec / labels.FILE, ns=(1, 1))  # make sure the change is seen even within one clock tick
    w._poll()
    assert w.texts["hp"].get() == "7" and w.ui_size.get() == "default" and not w.dirty

    w._move(0)
    w._next_unchecked()  # frame 0 is checked and frame 2 has no label, so the draft on frame 1 is next
    assert w.session.index == 1
    w._next_unchecked()
    assert w.session.index == 1 and "no unchecked label" in w.message.cget("text")
    w._set_zoom(3)
    assert w._images[0].width() == 64 * 3


def test_the_command_is_listed():
    assert "label" in cli.build_parser().format_help()
