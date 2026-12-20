"""Samples of description names kept in development mode (`Engine(keep_samples=...)`): the name line of a description that could
not be read, over a shop row whose text names it, for `leafpeek description-font`."""

from __future__ import annotations

import json
import os
import sys
import threading
import types
from pathlib import Path

import pytest

import leafpeek
from leafpeek.builtin import descriptions as d
from leafpeek.engine import samples
from leafpeek.engine.inputs import Observation
from leafpeek.frames import pictures
from leafpeek.platform.base import CaptureReason
from test_descriptions import shop_frame
from test_status_bar import frame_with

WINDOW = frame_with("level-41").window


def engine(tmp_path, font_set="windows", keep=True):
    return leafpeek.Engine(frames=leafpeek.Replay("unused"), font_set=font_set, keep_samples=tmp_path / "samples" if keep else None)


def kept(tmp_path):
    return sorted((tmp_path / "samples" / "bold14").glob("*.json")) if (tmp_path / "samples").exists() else []


def step(running, observation):
    """One frame, and the sample it starts writing, if any, written."""
    running.process(observation)
    if running._samples is not None:
        running._samples.wait()


def twice(running, time, pixels):
    """Two frames of one picture: a line is kept only when the frame before showed it too."""
    step(running, Observation(time, WINDOW, pixels, None))
    step(running, Observation(time + 0.125, WINDOW, pixels, None))


def frame(name="Blue Cap"):
    """A description drawn with the Mac's letters (which Windows does not read) over the row of its item."""
    return shop_frame(["Opal", name], name=name)


def test_an_unread_name_over_a_known_row_is_kept_once(tmp_path):
    running = engine(tmp_path)
    twice(running, 0.0, frame())
    first, = kept(tmp_path)
    about = json.loads(first.read_text(encoding="utf-8"))
    assert about["text"] == "Blue Cap" and about["candidates"] == ["Blue Cap"] and about["time"]
    picture = pictures.read(str(first.with_suffix(".png")))
    expected = d._bold(14).draw("Blue Cap", 220, start=0)
    assert picture.shape[0] == d.NAME_HEIGHT and (picture[..., 0] == 255).any()
    assert {tuple(p) for p in picture.reshape(-1, 3).tolist()} == {(0, 0, 0), (255, 255, 255)}  # only the line's white ink
    assert ((picture == 255).all(axis=-1) == expected[:, :picture.shape[1]]).all()
    twice(running, 0.25, frame())
    assert len(kept(tmp_path)) == 1  # the same name again keeps no second one
    twice(engine(tmp_path), 0.0, frame())
    assert len(kept(tmp_path)) == 1  # nor after a restart


def test_an_improved_item_s_orange_name_is_never_kept(tmp_path):
    """Its row shows no "(+N)", so as a sample the name line would teach wrong letters."""
    running = engine(tmp_path)
    twice(running, 0.0, shop_frame(["Opal", "Blue Cap"], name="Blue Cap (+1)", colour=d.ORANGE))
    twice(running, 0.25, shop_frame(["Opal", "Blue Cap"], name="Blue Cap", colour=d.ORANGE))
    assert kept(tmp_path) == []


def test_nothing_is_kept_outside_development_mode_or_on_the_shared_set(tmp_path):
    twice(engine(tmp_path, keep=False), 0.0, frame())
    twice(engine(tmp_path, font_set="crossover"), 0.0, frame())
    assert kept(tmp_path) == []


def test_no_more_than_the_most_are_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(samples, "MOST", 2)
    running = engine(tmp_path)
    for i, name in enumerate(("Blue Cap", "Pink Bow", "Frog Hat")):
        twice(running, i * 1.0, frame(name))
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in kept(tmp_path)] == ["Blue Cap", "Pink Bow"]


def test_a_failure_to_keep_never_stops_the_reading(tmp_path, monkeypatch, caplog):
    (tmp_path / "samples").write_text("not a folder", encoding="utf-8")
    running = engine(tmp_path)
    twice(running, 0.0, frame())
    twice(running, 0.25, frame("Pink Bow"))
    assert "samples" in caplog.text and caplog.text.count("could not be kept") == 1


BLOCKED = ["a file in its place", "a read-only folder"]


def blocked_samples_folder(tmp_path, how, request):
    """The samples folder made impossible to write into: a file where the folder should be (on every system), or a folder
    whose permissions forbid writing. Windows ignores the read-only attribute of a folder, and an administrator (root) may
    write anyway, so that form is skipped there; the permissions are restored when the test ends, so the folder can be
    deleted."""
    folder = tmp_path / "samples"
    if how == "a file in its place":
        folder.write_text("not a folder", encoding="utf-8")
        return
    if sys.platform == "win32" or os.geteuid() == 0:
        pytest.skip("a read-only folder can still be written into here (Windows ignores a folder's read-only attribute; root ignores permissions)")
    folder.mkdir()
    folder.chmod(0o555)
    request.addfinalizer(lambda: folder.chmod(0o755))


def counted_threads(monkeypatch):
    """The keepers whose writing thread was started, one entry per thread: the samples module's threads, counted."""
    started = []

    class Counted(threading.Thread):
        def start(self):
            started.append(self._target.__self__)
            super().start()

    monkeypatch.setattr(samples, "threading", types.SimpleNamespace(Thread=Counted))
    return started


@pytest.mark.parametrize("how", BLOCKED)
def test_a_folder_that_cannot_be_written_is_tried_once_and_said_once(tmp_path, monkeypatch, caplog, request, how):
    """After the first sample that cannot be written, no more are tried: no thread is started for each later frame, and the
    failure is said once, with that no more are tried. The reading goes on."""
    blocked_samples_folder(tmp_path, how, request)
    started = counted_threads(monkeypatch)
    running = engine(tmp_path)
    for i in range(4):
        twice(running, i * 0.25, frame())
    assert started.count(running._samples) == 1
    assert caplog.text.count("the bold letters could not be kept") == 1 and "no more are tried" in caplog.text
    assert running._samples.keep(frame(), {}, {}, "windows") is False
    assert kept(tmp_path) == []


def test_an_unexpected_error_is_logged_as_a_defect_and_samples_go_on_being_kept(tmp_path, monkeypatch, caplog):
    """Only an error writing the files (OSError) stops the keeper; any other is a defect in LeafPeek, said once in full, and
    the next sample is still kept."""
    one, odd = samples._Kept._one, []

    def once_odd(self, *args):
        if not odd:
            odd.append(1)
            raise ValueError("an odd line")
        return one(self, *args)

    monkeypatch.setattr(samples._Kept, "_one", once_odd)
    running = engine(tmp_path)
    twice(running, 0.0, frame())
    twice(running, 0.25, frame("Pink Bow"))
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in kept(tmp_path)] == ["Pink Bow"]
    assert caplog.text.count("because of a defect in LeafPeek") == 1 and "no more are tried" not in caplog.text


def test_the_host_keeps_samples_only_with_a_collector(tmp_path):
    """Only development mode gives the host a collector, as it decides `keep_last_picture`."""
    assert leafpeek.Host(leafpeek.PushInput(), tmp_path / "data").engine._samples is None
    collected = leafpeek.Host(leafpeek.PushInput(), tmp_path / "data", collector=object()).engine._samples
    assert collected is not None and collected.folder == (tmp_path / "data").absolute() / "samples" / "bold14"


def test_an_unread_name_on_the_shared_set_is_not_kept(tmp_path, monkeypatch):
    """Even when the Mac's letters leave a name unread, nothing is kept: the samples are of the windows set's letters."""
    monkeypatch.setattr(d, "_name", lambda area: None)  # the name unread on crossover, as it would be with a letter not yet known
    twice(engine(tmp_path, font_set="crossover"), 0.0, frame())
    assert kept(tmp_path) == []


def test_a_slow_disk_never_holds_up_the_reading(tmp_path, monkeypatch):
    """The sample is written on a thread of its own; one arriving while another is being written is dropped, not waited for."""
    import threading

    import waiting
    from leafpeek.frames import pictures as written

    release, finished = threading.Event(), []
    write = written.write

    def slow(path, picture):
        waiting.held(release, 10, "release was set")
        write(path, picture)
        finished.append(path)

    monkeypatch.setattr(samples.pictures, "write", slow)
    running = engine(tmp_path)
    running.process(Observation(0.0, WINDOW, frame(), None))
    running.process(Observation(0.125, WINDOW, frame(), None))
    running.process(Observation(0.25, WINDOW, frame("Pink Bow"), None))  # while the first is still being written
    running.process(Observation(0.375, WINDOW, frame("Pink Bow"), None))
    assert finished == []  # all four were read before the first sample was written; a wait for it would fail after 10 s
    release.set()
    running._samples.wait()
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in kept(tmp_path)] == ["Blue Cap"]


def test_a_line_is_kept_only_when_the_frame_before_showed_it_too(tmp_path):
    """The description follows the pointer one frame late: a frame can show the last row's description with the pointer
    already on the next row, so a line counts only when the frame before showed the same line over the same row's text."""
    running = engine(tmp_path)
    step(running, Observation(0.0, WINDOW, frame("Blue Cap"), None))
    step(running, Observation(0.125, WINDOW, shop_frame(["Opal", "Pink Bow"], name="Blue Cap"), None))  # the pointer moved on
    step(running, Observation(0.25, WINDOW, frame("Pink Bow"), None))
    assert kept(tmp_path) == []
    step(running, Observation(0.375, WINDOW, frame("Pink Bow"), None))
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in kept(tmp_path)] == ["Pink Bow"]
    step(running, Observation(0.5, WINDOW, frame("Blue Cap"), None))
    running.process(Observation(0.625, WINDOW, None, CaptureReason.TIMED_OUT))  # no picture between two frames of one line
    step(running, Observation(0.75, WINDOW, frame("Blue Cap"), None))
    assert len(kept(tmp_path)) == 1


def test_a_broken_sample_is_skipped_and_said_and_sampling_goes_on(tmp_path, caplog):
    folder = tmp_path / "samples" / "bold14"
    folder.mkdir(parents=True)
    (folder / "1.json").write_text('{"text": "Blue', encoding="utf-8")  # cut short, as by a crash while it was written
    running = engine(tmp_path)
    twice(running, 0.0, frame())
    twice(running, 0.5, frame("Pink Bow"))
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in kept(tmp_path) if p.stem != "1"] == ["Blue Cap", "Pink Bow"]
    assert "1.json" in caplog.text and "could not be kept" not in caplog.text


def test_a_sample_s_description_is_written_whole_or_not_at_all(tmp_path, monkeypatch):
    """It is written under another name and then renamed, so a crash never leaves half of one."""
    import os

    renamed = []
    replace = os.replace
    monkeypatch.setattr(samples.os, "replace", lambda a, b: (renamed.append((Path(a).name, Path(b).name)), replace(a, b)))
    twice(engine(tmp_path), 0.0, frame())
    first, = kept(tmp_path)
    assert renamed == [(first.name + ".part", first.name)]


def test_pictures_from_a_browser_are_not_kept(tmp_path):
    """Their colours are near the game's, never exact, as the learning of items leaves them alone."""
    import dataclasses

    from leafpeek.builtin import player_shop
    from leafpeek.engine.analysis import analyse

    pixels = frame()
    areas = {}
    readings = analyse(pixels, [d.EXTENSION, player_shop.EXTENSION], areas=areas, font_set="windows")
    monkeypatched = {name: dataclasses.replace(area, browser=True) for name, area in areas.items()}
    kept_ = samples.Samples(tmp_path / "samples")
    assert not kept_.keep(pixels, readings, monkeypatched, "windows") and not kept_.keep(pixels, readings, monkeypatched, "windows")
    assert kept_.keep(pixels, readings, areas, "windows") is False and kept_.keep(pixels, readings, areas, "windows") is True
    kept_.wait()
