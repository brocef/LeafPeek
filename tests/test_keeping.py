"""The screenshot and debug-picture limits on their own (leafpeek/frames/keeping.py), in temporary folders only.

Capture names are built from parts (see tests/test_capture_names.py): `name(n)` is a capture of 1 December 2026 at second `n`."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import pytest

from conftest import make_frame
from leafpeek.frames import cutting, keeping, recording

DAY = 20261201


def name(n, number=None, day=DAY):
    return f"capture-{day:08}-{n:06}" + (f"-{number}" if number else "")


def make_capture(recordings, called, notes=keeping.CAPTURE_NOTE, frame=True, category=""):
    with recording.RecordingWriter(recordings / called, notes=notes, start=0) as writer:
        if frame:
            writer.frame(make_frame(width=4, height=3, at=0.0))
    if category:
        (writer.path / "about.json").write_text(json.dumps({"category": category}), encoding="utf-8")
    return writer.path


def picture_stem(n, what="item", micro=True, day=DAY):
    return f"{day:08}-{n:06}-{n:06}-{what}" if micro else f"{day:08}-{n:06}-{what}"


def make_picture(debug, stem, png=True, js=True):
    debug.mkdir(parents=True, exist_ok=True)
    if png:
        (debug / f"{stem}.png").write_bytes(b"png")
    if js:
        (debug / f"{stem}.json").write_text("{}", encoding="utf-8")


def names_in(folder):
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


@pytest.fixture
def recordings(tmp_path):
    folder = tmp_path / "recordings"
    folder.mkdir()
    return folder


@pytest.fixture
def debug(tmp_path):
    folder = tmp_path / "debug"
    folder.mkdir()
    return folder


@pytest.fixture
def lines(caplog):
    caplog.set_level(logging.INFO, logger="leafpeek")
    return lambda: [r.getMessage() for r in caplog.records if r.name == "leafpeek"]


# What is counted, and in which order

def test_the_oldest_unsorted_captures_beyond_the_limit_are_deleted(recordings, lines):
    for n in range(1, 6):
        make_capture(recordings, name(n))
    assert keeping.captures(recordings, 3) == [name(1), name(2)]
    assert names_in(recordings) == [name(3), name(4), name(5)]
    assert lines() == [f"kept 3 captures; deleted the oldest: {name(1)}, {name(2)}"]


def test_captures_of_the_same_second_go_by_their_number(recordings):
    for number in (None, 2, 3):
        make_capture(recordings, name(1, number))
    assert keeping.captures(recordings, 2) == [name(1)]
    assert names_in(recordings) == [name(1, 2), name(1, 3)]


def test_number_10_is_newer_than_number_9(recordings):
    for number in (9, 10):
        make_capture(recordings, name(1, number))
    assert keeping.counted_captures(recordings) == [name(1, 9), name(1, 10)]
    assert keeping.captures(recordings, 1) == [name(1, 9)]


def test_nothing_but_an_unsorted_capture_holding_only_its_picture_is_ever_deleted(recordings, tmp_path, lines):
    keep = []
    keep.append(make_capture(recordings, name(1), category="map-change"))
    extra = make_capture(recordings, name(2))
    (extra / "labels.json").write_text("{}", encoding="utf-8")
    keep.append(extra)
    source = make_capture(tmp_path, "long", notes="a recording")
    cutting.cut(source, recordings / name(3), 0, 1, "shop", keeping.CAPTURE_NOTE)
    keep.append(recordings / name(3))
    keep.append(make_capture(recordings, name(4) + "-old"))  # renamed by the owner
    keep.append(make_capture(recordings, "my-capture"))
    keep.append(make_capture(recordings, f"auto-level-up-{DAY:08}-{0:06}"))
    keep.append(make_capture(recordings, ".capture-x.unfinished"))
    missing = make_capture(recordings, name(5))
    (missing / "recording.jsonl").unlink()
    keep.append(missing)
    broken = make_capture(recordings, name(6))
    (broken / "recording.jsonl").write_text("not json\n", encoding="utf-8")
    keep.append(broken)
    keep.append(make_capture(recordings, name(7), notes="saved by itself: level-up"))
    keep.append(make_capture(recordings, name(8), frame=False))  # being written: a header and no frame yet
    written = make_capture(recordings, name(10))  # its picture written, its frame entry not yet
    header = (written / "recording.jsonl").read_text(encoding="utf-8").splitlines()[0]
    (written / "recording.jsonl").write_text(header + "\n", encoding="utf-8")
    keep.append(written)
    (recordings / "kept").mkdir()
    keep.append(make_capture(recordings / "kept", name(9)))
    before = {p: sorted(str(f.relative_to(p)) for f in p.rglob("*")) for p in keep}

    assert keeping.counted_captures(recordings) == []
    assert keeping.captures(recordings, 1) == []
    assert {p: sorted(str(f.relative_to(p)) for f in p.rglob("*")) for p in keep} == before
    assert lines() == []


def test_sorted_captures_are_not_counted(recordings):
    for n in (1, 2):
        make_capture(recordings, name(n))
    for n in (3, 4, 5):
        make_capture(recordings, name(n), category="shop")
    assert keeping.captures(recordings, 2) == []
    assert len(names_in(recordings)) == 5


def test_a_capture_with_an_empty_category_is_counted(recordings):
    make_capture(recordings, name(1), category="")
    (recordings / name(1) / "about.json").write_text('{"category": ""}', encoding="utf-8")  # an about.json is one more file: kept anyway
    make_capture(recordings, name(2))
    make_capture(recordings, name(3))
    assert keeping.counted_captures(recordings) == [name(2), name(3)]


def test_no_recording_is_read_in_a_folder_whose_name_is_not_a_capture(recordings, monkeypatch):
    for called in (name(1) + "-old", "my-capture", f"auto-level-up-{DAY:08}-{0:06}", f"capture-{DAY:08}-{246000:06}",
                   f"capture-{20261332:08}-{0:06}", name(1, "1"), name(1, "02")):  # 24:60:00 and month 13 are no times; -1 and -02 are no numbers
        make_capture(recordings, called)
    make_capture(recordings, name(2))
    read = []
    real = keeping.recording.read_entries
    monkeypatch.setattr(keeping.recording, "read_entries", lambda path: read.append(Path(path).name) or real(path))
    assert keeping.counted_captures(recordings) == [name(2)]
    assert read == [name(2)]


def test_a_name_with_digits_of_another_script_is_not_a_capture(recordings):
    make_capture(recordings, "capture-٢٠٢٦١٢٠١-000001")
    assert keeping.counted_captures(recordings) == []


def test_symbolic_links_named_like_captures_are_neither_counted_nor_followed(recordings, tmp_path):
    target = make_capture(tmp_path, name(1))
    (recordings / name(2)).symlink_to(target, target_is_directory=True)
    (recordings / f".{name(3)}.deleting").symlink_to(target, target_is_directory=True)
    make_capture(recordings, name(4))
    assert keeping.counted_captures(recordings) == [name(4)]
    keeping.leftovers(recordings)
    assert keeping.captures(recordings, 1) == []
    assert (recordings / name(2)).is_symlink() and (recordings / f".{name(3)}.deleting").is_symlink()
    assert names_in(target) == ["frames", "recording.jsonl"]


def test_a_capture_holding_a_link_is_kept(recordings, tmp_path):
    made = make_capture(recordings, name(1))
    (tmp_path / "elsewhere.png").write_bytes(b"x")
    (made / "frames" / "000001.png").unlink()
    (made / "frames" / "000001.png").symlink_to(tmp_path / "elsewhere.png")
    make_capture(recordings, name(2))
    assert keeping.counted_captures(recordings) == [name(2)]


def test_a_missing_folder_counts_nothing(tmp_path):
    assert keeping.counted_captures(tmp_path / "recordings") == [] and keeping.captures(tmp_path / "recordings", 1) == []
    assert keeping.counted_pictures(tmp_path / "debug") == [] and keeping.debug_pictures(tmp_path / "debug", 1) == []


# The one just written

def test_the_capture_just_written_is_never_deleted(recordings, lines):
    for n in (1, 2):
        make_capture(recordings, name(n, day=20990101))  # named in the future, as after the clock went back
    make_capture(recordings, name(5))
    assert keeping.captures(recordings, 1, just=name(5)) == [name(1, day=20990101)]
    assert names_in(recordings) == [name(5), name(2, day=20990101)]
    assert lines()[0] == f"kept 1 captures; deleted the oldest: {name(1, day=20990101)}; 1 deleted, 1 more over the limit are left for later"


def test_the_picture_just_written_is_never_deleted(debug):
    for n in (1, 2):
        make_picture(debug, picture_stem(n, day=20990101))
    make_picture(debug, picture_stem(5))
    assert keeping.debug_pictures(debug, 1, just=picture_stem(5)) == [picture_stem(1, day=20990101)]
    assert names_in(debug) == sorted(f"{s}.{e}" for s in (picture_stem(5), picture_stem(2, day=20990101)) for e in ("png", "json"))


# At most 10 at a time

def test_at_most_10_captures_go_in_one_application(recordings, lines):
    for n in range(1, 26):
        make_capture(recordings, name(n))
    assert keeping.captures(recordings, 5) == [name(n) for n in range(1, 11)]
    assert lines()[-1].endswith("; 10 deleted, 10 more over the limit are left for later")
    assert keeping.captures(recordings, 5) == [name(n) for n in range(11, 21)]
    assert "left for later" not in lines()[-1]
    assert names_in(recordings) == [name(n) for n in range(21, 26)]
    assert keeping.captures(recordings, 5) == []


def test_at_most_10_debug_pictures_go_in_one_application(debug, lines):
    for n in range(1, 26):
        make_picture(debug, picture_stem(n))
    assert keeping.debug_pictures(debug, 5) == [picture_stem(n) for n in range(1, 11)]
    assert lines()[-1].startswith("kept 5 debug pictures; deleted the oldest: ")
    assert lines()[-1].endswith("; 10 deleted, 10 more over the limit are left for later")
    assert keeping.debug_pictures(debug, 5) == [picture_stem(n) for n in range(11, 21)]
    assert len(names_in(debug)) == 10


# Debug pictures

def test_debug_pictures_of_both_name_shapes_are_counted_by_the_time_in_their_name(debug):
    make_picture(debug, picture_stem(3))
    make_picture(debug, picture_stem(1, micro=False))  # the older shape, without microseconds
    make_picture(debug, picture_stem(2, what="gain_unread"))
    assert keeping.counted_pictures(debug) == [picture_stem(1, micro=False), picture_stem(2, what="gain_unread"), picture_stem(3)]
    assert keeping.debug_pictures(debug, 2) == [picture_stem(1, micro=False)]
    assert names_in(debug) == sorted(f"{s}.{e}" for s in (picture_stem(2, what="gain_unread"), picture_stem(3)) for e in ("png", "json"))


def test_lone_files_and_other_files_are_never_counted_or_deleted(debug):
    make_picture(debug, picture_stem(1), js=False)
    make_picture(debug, picture_stem(2), png=False)
    make_picture(debug, picture_stem(3, micro=False), js=False)
    make_picture(debug, picture_stem(4, micro=False), png=False)
    (debug / "keep").mkdir()
    make_picture(debug / "keep", picture_stem(5))
    (debug / "keep" / "x.png").write_bytes(b"x")
    (debug / "notes.txt").write_text("x", encoding="utf-8")
    (debug / "renamed.png").write_bytes(b"x")
    (debug / f"{picture_stem(6)}.txt").write_text("x", encoding="utf-8")
    (debug / f"{picture_stem(7)}.png").symlink_to(debug / "renamed.png")
    (debug / f"{picture_stem(7)}.json").write_text("{}", encoding="utf-8")
    before = sorted(str(p.relative_to(debug)) for p in debug.rglob("*"))
    assert keeping.counted_pictures(debug) == []
    assert keeping.debug_pictures(debug, 1) == []
    assert sorted(str(p.relative_to(debug)) for p in debug.rglob("*")) == before


def test_an_older_shape_pair_is_counted(debug):
    make_picture(debug, picture_stem(1, micro=False))
    make_picture(debug, picture_stem(2))
    assert keeping.debug_pictures(debug, 1) == [picture_stem(1, micro=False)]


def test_a_picture_is_deleted_png_first(debug, monkeypatch):
    make_picture(debug, picture_stem(1))
    make_picture(debug, picture_stem(2))
    done = []
    replaced = keeping._change
    monkeypatch.setattr(keeping, "_change", lambda action, folder, called, new_name=None: done.append(called) or replaced(action, folder, called, new_name))
    keeping.debug_pictures(debug, 1)
    assert done == [f"{picture_stem(1)}.png", f"{picture_stem(1)}.json"]


# Deleting through a dot name

def test_a_capture_is_under_its_dot_name_while_it_is_deleted(recordings, monkeypatch):
    make_capture(recordings, name(1))
    make_capture(recordings, name(2))
    seen = []
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        seen.append((action, names_in(folder)))
        return replaced(action, folder, called, new_name)

    monkeypatch.setattr(keeping, "_change", change)
    assert keeping.captures(recordings, 1) == [name(1)]
    assert seen == [("rename", [name(1), name(2)]), ("delete folder", [f".{name(1)}.deleting", name(2)])]


def test_a_capture_sorted_while_it_is_deleted_is_renamed_back(recordings, monkeypatch, lines):
    make_capture(recordings, name(1))
    make_capture(recordings, name(2))
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        replaced(action, folder, called, new_name)
        if action == "rename" and new_name.startswith("."):
            (folder / new_name / "about.json").write_text('{"category": "shop"}', encoding="utf-8")  # `describe`, at that moment

    monkeypatch.setattr(keeping, "_change", change)
    assert keeping.captures(recordings, 1) == []
    assert names_in(recordings) == [name(1), name(2)]
    assert (recordings / name(1) / "about.json").exists()
    assert not any("deleted the oldest" in line for line in lines())


def test_a_sorted_capture_whose_rename_back_fails_is_left_whole(recordings, monkeypatch, lines):
    make_capture(recordings, name(1))
    make_capture(recordings, name(2))
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        if action == "rename" and called.startswith("."):
            raise FileExistsError("the name was taken meanwhile")
        replaced(action, folder, called, new_name)
        if action == "rename":
            (folder / new_name / "about.json").write_text('{"category": "shop"}', encoding="utf-8")

    monkeypatch.setattr(keeping, "_change", change)
    assert keeping.captures(recordings, 1) == []
    dot = recordings / f".{name(1)}.deleting"
    assert names_in(dot) == ["about.json", "frames", "recording.jsonl"] and names_in(dot / "frames") == ["000001.png"]
    assert any(f".{name(1)}.deleting" in line and "left as it is" in line for line in lines())


# Leftovers at start

def _leftover(recordings, n, extra=None, without=None, category=""):
    made = make_capture(recordings, name(n))
    if extra:
        (made / extra).write_text(json.dumps({"category": category}) if extra == "about.json" else "x", encoding="utf-8")
    if without:
        (made / without).unlink()
    dot = recordings / f".{name(n)}.deleting"
    made.rename(dot)
    return dot


def test_leftovers_are_deleted_or_renamed_back(recordings, lines):
    _leftover(recordings, 1)  # passes rules 3 to 5: deleted
    _leftover(recordings, 2, extra="about.json", category="shop")  # renamed back
    _leftover(recordings, 3, extra="labels.json")  # one more file and no category: renamed back
    _leftover(recordings, 4, without="recording.jsonl")  # partly emptied: deleted
    _leftover(recordings, 5, without="frames/000001.png")  # partly emptied: deleted
    _leftover(recordings, 6)
    make_capture(recordings, name(6))  # its name is taken: left
    _leftover(recordings, 7, extra="about.json", category="shop")
    make_capture(recordings, name(7))  # its name is taken: left
    keeping.leftovers(recordings)
    assert names_in(recordings) == [f".{name(7)}.deleting", name(2), name(3), name(6), name(7)]
    assert not any(name(6) in line and "left as it is" in line for line in lines())  # 6 passes the rules: deleted though its name is taken
    said = "\n".join(lines())
    for n in (1, 4, 5, 6):
        assert f"deleted the leftover .{name(n)}.deleting" in said
    for n in (2, 3):
        assert f"renamed .{name(n)}.deleting back" in said
    assert f".{name(7)}.deleting is left as it is" in said


def test_leftovers_do_not_count_toward_the_10(tmp_path):
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    for n in range(1, 4):
        _leftover(recordings, n)
    for n in range(10, 26):
        make_capture(recordings, name(n))
    keeping.at_start(tmp_path, 5, 100)
    assert names_in(recordings) == [name(n) for n in range(20, 26)]


# A file that cannot be deleted

def test_a_capture_that_cannot_be_deleted_does_not_stop_the_next(recordings, monkeypatch, lines):
    for n in (1, 2, 3):
        make_capture(recordings, name(n))
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        if action == "rename" and called == name(1):
            raise PermissionError("not allowed")
        return replaced(action, folder, called, new_name)

    monkeypatch.setattr(keeping, "_change", change)
    assert keeping.captures(recordings, 1) == [name(2)]
    assert names_in(recordings) == [name(1), name(3)]
    warnings = [line for line in lines() if line.startswith("could not delete")]
    assert warnings == [f"could not delete the oldest captures: {name(1)} (not allowed)"]


def test_a_debug_picture_that_cannot_be_deleted_does_not_stop_the_next(debug, monkeypatch, lines):
    for n in (1, 2, 3):
        make_picture(debug, picture_stem(n))
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        if called.startswith(picture_stem(1)):
            raise PermissionError("not allowed")
        return replaced(action, folder, called, new_name)

    monkeypatch.setattr(keeping, "_change", change)
    assert keeping.debug_pictures(debug, 1) == [picture_stem(2)]
    assert any(line.startswith(f"could not delete the oldest debug pictures: {picture_stem(1)}") for line in lines())


# The log

def test_one_line_names_every_capture_deleted_and_nothing_is_said_when_nothing_is(recordings, lines):
    for n in (1, 2, 3):
        make_capture(recordings, name(n))
    keeping.captures(recordings, 5)
    assert lines() == []
    keeping.captures(recordings, 1)
    assert lines() == [f"kept 1 captures; deleted the oldest: {name(1)}, {name(2)}"]


# At start

def test_at_start_applies_both_limits_and_survives_any_error(tmp_path, monkeypatch, lines):
    recordings, debug = tmp_path / "recordings", tmp_path / "debug"
    recordings.mkdir()
    for n in range(1, 26):
        make_capture(recordings, name(n))
        make_picture(debug, picture_stem(n))
    keeping.at_start(tmp_path, 5, 5)
    assert len(keeping.counted_captures(recordings)) == 15 and len(keeping.counted_pictures(debug)) == 15
    monkeypatch.setattr(keeping, "captures", lambda *a, **k: 1 / 0)
    keeping.at_start(tmp_path, 5, 5)  # does not raise; the pictures' limit is still applied
    assert len(keeping.counted_pictures(debug)) == 5
    assert any("could not be applied" in line for line in lines())


def test_at_start_with_no_folders_does_nothing(tmp_path, lines):
    keeping.at_start(tmp_path, 1, 1)
    assert names_in(tmp_path) == [] and lines() == []


# The value

@pytest.mark.parametrize("given, expected", [(3, 3), (1, 1), (0, 1000), (-2, 1000), (True, 1000), (False, 1000), (2.5, 1000), ("7", 1000), (None, 1000)])
def test_a_value_that_is_not_a_whole_number_of_at_least_1_gives_the_default(given, expected):
    assert keeping.current(lambda: given, "screenshots_kept") == expected


def test_a_function_that_raises_gives_the_default():
    assert keeping.current(lambda: 1 / 0, "debug_pictures_kept") == 100
    assert keeping.current(None, "debug_pictures_kept") == 100


# The one function that changes the disk checks its own input

def test_change_refuses_anything_but_its_three_changes(tmp_path):
    recordings, debug = tmp_path / "recordings", tmp_path / "debug"
    made = make_capture(recordings, name(1))
    dot = recordings / f".{name(2)}.deleting"
    make_capture(recordings, dot.name)
    make_picture(debug, picture_stem(1))
    other = tmp_path / "other"
    make_capture(other, f".{name(3)}.deleting")
    make_picture(other, picture_stem(2))
    refused = [
        ("delete folder", recordings, f"x/{dot.name}", None),
        ("delete folder", recordings, name(1), None),  # not a dot name
        ("delete folder", other, f".{name(3)}.deleting", None),  # not in a folder named recordings
        ("rename", recordings, name(1), f".{name(2)}.deleting"),  # not its own dot name
        ("rename", recordings, name(1), name(1) + "-x"),
        ("rename", recordings, "my-capture", ".my-capture.deleting"),
        ("delete file", debug, "notes.txt", None),
        ("delete file", debug, f"{picture_stem(1)}.txt", None),
        ("delete file", other, f"{picture_stem(2)}.png", None),  # not in a folder named debug
        ("delete file", recordings, f"{picture_stem(1)}.png", None),
        ("delete file", debug, "٢٠٢٦١٢٠١-000001-000001-item.png", None),
        ("delete folder", recordings, ".capture-٢٠٢٦١٢٠١-000001.deleting", None),
        ("rename", recordings, "..", None),
        ("throw away", debug, f"{picture_stem(1)}.png", None),
    ]
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    for action, folder, called, new_name in refused:
        with pytest.raises(ValueError):
            keeping._change(action, folder, called, new_name)
    assert sorted(str(p) for p in tmp_path.rglob("*")) == before
    assert made.is_dir()


def test_change_refuses_symbolic_links_and_leaves_their_targets(tmp_path):
    recordings, debug = tmp_path / "recordings", tmp_path / "debug"
    target_folder = make_capture(tmp_path / "elsewhere", name(1))
    recordings.mkdir()
    (recordings / f".{name(1)}.deleting").symlink_to(target_folder, target_is_directory=True)
    (recordings / name(2)).symlink_to(target_folder, target_is_directory=True)
    make_picture(tmp_path / "elsewhere", picture_stem(1))
    debug.mkdir()
    (debug / f"{picture_stem(1)}.png").symlink_to(tmp_path / "elsewhere" / f"{picture_stem(1)}.png")
    with pytest.raises(ValueError):
        keeping._change("delete folder", recordings, f".{name(1)}.deleting")
    with pytest.raises(ValueError):
        keeping._change("rename", recordings, name(2), f".{name(2)}.deleting")
    with pytest.raises(ValueError):
        keeping._change("delete file", debug, f"{picture_stem(1)}.png")
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / "recordings").symlink_to(recordings, target_is_directory=True)
    make_capture(recordings, f".{name(3)}.deleting")
    with pytest.raises(ValueError):
        keeping._change("delete folder", linked / "recordings", f".{name(3)}.deleting")  # the folder itself is a link
    assert names_in(target_folder) == ["frames", "recording.jsonl"]
    assert (tmp_path / "elsewhere" / f"{picture_stem(1)}.png").exists()
    assert (recordings / f".{name(3)}.deleting").is_dir()


def test_change_does_not_rename_onto_an_existing_folder(recordings):
    make_capture(recordings, name(1))
    (recordings / f".{name(1)}.deleting").mkdir()  # empty: a rename would silently replace it
    with pytest.raises(FileExistsError):
        keeping._change("rename", recordings, name(1), f".{name(1)}.deleting")
    assert (recordings / name(1) / "recording.jsonl").exists()


def test_change_makes_its_three_changes(tmp_path):
    recordings, debug = tmp_path / "recordings", tmp_path / "debug"
    make_capture(recordings, name(1))
    keeping._change("rename", recordings, name(1), f".{name(1)}.deleting")
    keeping._change("rename", recordings, f".{name(1)}.deleting", name(1))
    keeping._change("rename", recordings, name(1), f".{name(1)}.deleting")
    keeping._change("delete folder", recordings, f".{name(1)}.deleting")
    make_picture(debug, picture_stem(1, micro=False))
    keeping._change("delete file", debug, f"{picture_stem(1, micro=False)}.png")
    keeping._change("delete file", debug, f"{picture_stem(1, micro=False)}.json")
    assert names_in(recordings) == [] and names_in(debug) == []


def test_the_defaults_come_from_the_settings_declaration():
    assert keeping.default("screenshots_kept") == 1000 and keeping.default("debug_pictures_kept") == 100


def test_captures_from_the_page_and_the_overlay_are_counted_together(recordings):
    """The web controls item, review finding 9: each says where it came from, and the oldest of both go first."""
    make_capture(recordings, name(1), notes=keeping.PAGE_CAPTURE_NOTE)
    make_capture(recordings, name(2))
    make_capture(recordings, name(3), notes=keeping.PAGE_CAPTURE_NOTE)
    make_capture(recordings, name(4), notes="saved by hand")
    assert keeping.counted_captures(recordings) == [name(1), name(2), name(3)]
    assert keeping.captures(recordings, 2) == [name(1)]


def test_the_capture_notes_never_change():
    """A capture saved with an older text would no longer be counted, and so be kept for ever."""
    assert keeping.CAPTURE_NOTE == "saved with the overlay's Capture button"
    assert keeping.PAGE_CAPTURE_NOTE == "saved with Capture on LeafPeek's web page"
    assert keeping.CAPTURE_NOTES == {keeping.CAPTURE_NOTE, keeping.PAGE_CAPTURE_NOTE}
    assert os.path.basename(keeping.__file__) == "keeping.py"
