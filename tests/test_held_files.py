"""A settings file, or the list of learned items, that another program has open for a moment (leafpeek/held.py)."""

from __future__ import annotations

import errno
import json
import logging
import os
from pathlib import Path

import pytest
import yaml

import leafpeek
from held_file import Held, held_by_windows
from system_help import unreadable
from leafpeek import cli, held, platform
from leafpeek.frames import data
from leafpeek.host import settings
from leafpeek.host.driven import DrivenHost
from leafpeek.tables.seen import SeenItems

only_windows = pytest.mark.skipif(os.name != "nt", reason="only Windows refuses a file that another program has open for itself alone")
DECLARED = {"days": {"type": "integer", "default": 7, "minimum": 1, "maximum": 30, "description": "Days."},
            "deals": {"type": "boolean", "default": True, "description": "Deals."}}
GOOD = "started: false\ndays: 3\ndeals: true\n"
EDITED = GOOD.replace("days: 3", "days: 5")


class One:
    """A plugin's settings file, with the pauses it asked for."""

    def __init__(self, folder, text=GOOD, on=True, **given):
        self.path, self.pauses, self.now = folder / "tester.yaml", [], 1000.0
        if text is not None:
            self.path.write_text(text, encoding="utf-8")
        found, problems = settings.declarations(DECLARED, "tester")
        assert problems == []
        self.file = settings.File(self.path, "settings/plugins/tester.yaml", "Tester", settings.for_plugin(on, found), sleep=self.pauses.append, **given)

    def look(self):
        self.now += settings.CHECKED
        return self.file.check(self.now)

    def taken(self):
        """What the second of two looks gives, which is when the content of a file is believed."""
        assert self.look() == ({}, [])
        return self.look()

    def on_disk(self):
        return yaml.safe_load(self.path.read_text(encoding="utf-8"))

    def alone(self):
        return [p.name for p in self.path.parent.iterdir()] == ["tester.yaml"]


@pytest.fixture
def one(tmp_path):
    made = One(tmp_path)
    assert made.file.open() == []
    return made


# The reading


def test_a_file_refused_for_a_moment_is_read(tmp_path, monkeypatch):
    file, pauses = tmp_path / "a.yaml", []
    file.write_bytes(b"good")
    refused = Held(monkeypatch, file, times=2)
    assert held.read(file, sleep=pauses.append) == b"good" and refused.asked == len(pauses) == 2


def test_a_file_that_stays_refused_is_told_from_every_other_error(tmp_path, monkeypatch):
    file, pauses = tmp_path / "a.yaml", []
    file.write_bytes(b"good")
    refused = Held(monkeypatch, file)
    with pytest.raises(held.StillHeld, match=r"a\.yaml is open in another program") as error:
        held.read(file, sleep=pauses.append)
    assert isinstance(error.value, PermissionError) and refused.asked == held.TRIES == len(pauses) + 1
    assert sum(pauses) == pytest.approx(1.0)
    with pytest.raises(held.StillHeld):
        held.read(file, tries=1, sleep=pauses.append)
    assert len(pauses) == held.TRIES - 1  # one try has no pause


@pytest.mark.parametrize("what", ["missing", "a folder", "not allowed", "another error"])
def test_any_other_error_comes_at_once(tmp_path, monkeypatch, what):
    file, pauses = tmp_path / "a.yaml", []
    if what == "a folder":
        file.mkdir()
    elif what != "missing":
        file.write_bytes(b"good")
    if what == "not allowed":  # as on a Mac, where a refusal means that the player may not read the file
        Held(monkeypatch, file)
        monkeypatch.setattr(platform, "may_not_read", lambda path, last: True)
    if what == "another error":
        monkeypatch.setattr(Path, "read_bytes", lambda path: (_ for _ in ()).throw(OSError(errno.EIO, "Input/output error")))
    with pytest.raises(OSError) as error:
        held.read(file, sleep=pauses.append)
    assert not isinstance(error.value, held.StillHeld) and pauses == []


@pytest.mark.parametrize("last", [True, False])
@pytest.mark.parametrize("answers, stat, forbidden", [
    ([True], None, False), ([False, False], None, True), ([False, True], None, False),
    ([False], FileNotFoundError, False), ([False], PermissionError, True)],
    ids=["may be read", "may not", "back again", "gone just now", "its folder may not be entered"])
def test_what_a_refusal_means_where_the_system_tells(tmp_path, monkeypatch, answers, stat, forbidden, last):
    file, left = tmp_path / "a.yaml", list(answers)
    file.write_bytes(b"good")
    monkeypatch.setattr(os, "access", lambda path, mode: left.pop(0))
    if stat is not None:
        monkeypatch.setattr(os, "stat", lambda path: (_ for _ in ()).throw(stat()))
    said = platform.may_not_read(file, last, system="Darwin")
    monkeypatch.undo()
    assert said is forbidden and left == []


@only_windows
def test_windows_is_asked_after_the_last_try_only(tmp_path):
    file, pauses = tmp_path / "a.yaml", []
    file.write_bytes(b"good")
    with held_by_windows(file):
        assert not platform.may_not_read(file, True)
    assert not platform.may_not_read(file, True) and not platform.may_not_read(tmp_path / "none", True)
    with unreadable(file):
        assert platform.may_not_read(file, True) and not platform.may_not_read(file, False)
        with pytest.raises(PermissionError) as error:
            held.read(file, sleep=pauses.append)
    assert not isinstance(error.value, held.StillHeld) and len(pauses) == held.TRIES - 1


def test_a_file_that_the_player_may_not_read_is_treated_the_same_everywhere(tmp_path):
    one = One(tmp_path)
    with unreadable(one.path):
        (problem,) = one.file.open()
        assert "cannot be read" in problem and "using the defaults" in problem and not one.file.held_back
        assert one.file.values["started"] is True
        assert one.file.set("days", 9) == ({"days": 9}, [])
    assert one.on_disk()["days"] == 9 and len(list(one.path.parent.glob("tester.broken-*.yaml"))) == 1


@only_windows
def test_a_file_that_windows_really_holds(tmp_path):
    file, pauses = tmp_path / "a.yaml", []
    file.write_bytes(b"good")
    with held_by_windows(file), pytest.raises(held.StillHeld):
        held.read(file, sleep=pauses.append)
    assert len(pauses) == held.TRIES - 1 and held.read(file) == b"good"


# A change from a display


def test_a_change_while_the_file_is_held_for_a_moment_is_written(one, monkeypatch):
    one.path.write_text(EDITED, encoding="utf-8")
    Held(monkeypatch, one.path, times=2)
    assert one.file.set("deals", False) == ({"days": 5, "deals": False}, [])
    assert one.on_disk() == {"started": False, "days": 5, "deals": False} and one.alone() and not one.file.unsaved


@pytest.mark.parametrize("text", [GOOD, EDITED])
def test_a_change_while_the_file_stays_held_is_written_once_it_is_free(one, monkeypatch, text):
    one.path.write_text(text, encoding="utf-8")
    refused = Held(monkeypatch, one.path)
    changed, problems = one.file.set("deals", False)
    assert changed == {"deals": False} and one.file.values["deals"] is False and one.file.unsaved == {"deals"}
    assert len(problems) == 1 and "open in another program" in problems[0] and "not saved yet" in problems[0]
    paused = len(one.pauses)
    assert one.look() == ({}, []) and len(one.pauses) == paused  # still held: one try, no pause, no second message
    refused.on = False
    assert one.alone() and one.path.read_text(encoding="utf-8") == text
    days = 3 if text == GOOD else 5
    assert (one.look() if days == 3 else one.taken()) == ({} if days == 3 else {"days": 5}, [])
    assert one.on_disk() == {"started": False, "days": days, "deals": False} and one.alone() and not one.file.unsaved
    assert one.look() == ({}, [])


def test_two_changes_while_the_file_is_held_are_both_written_and_the_second_does_not_wait_again(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    paused = len(one.pauses)
    one.file.set("days", 9)
    assert len(one.pauses) == paused and one.file.unsaved == {"deals", "days"}
    refused.on = False
    assert one.look() == ({}, [])
    assert one.on_disk() == {"started": False, "days": 9, "deals": False} and not one.file.unsaved


def test_a_file_that_was_deleted_after_it_was_held_is_written_with_the_change(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    refused.on = False
    one.path.unlink()
    assert one.taken() == ({}, []) and one.on_disk() == {"started": False, "days": 3, "deals": False}


@pytest.mark.parametrize("text", ["", "days: [\n", None])
@pytest.mark.parametrize("since_the_start", [True, False])
def test_half_a_save_seen_as_the_hold_ends_is_not_believed(tmp_path, monkeypatch, text, since_the_start):
    one = One(tmp_path)
    if not since_the_start:
        one.file.open()
    refused = Held(monkeypatch, one.path)
    if since_the_start:
        one.file.open()
    one.file.set("deals", False)
    refused.on = False
    one.path.unlink()
    if text is not None:
        one.path.write_text(text, encoding="utf-8")
    assert one.look() == ({}, []) and one.file.values["started"] is False and one.file.unsaved == {"deals"}
    one.path.write_text(EDITED, encoding="utf-8")  # the editor is done
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False} and one.alone()


@pytest.mark.parametrize("since_the_start", [True, False])
def test_a_file_that_is_damaged_when_the_hold_ends_is_set_aside_and_the_change_written(tmp_path, monkeypatch, since_the_start):
    one = One(tmp_path)
    if not since_the_start:
        one.file.open()
    refused = Held(monkeypatch, one.path)
    if since_the_start:
        one.file.open()
    one.file.set("days", 9)
    refused.on = False
    one.path.write_text("days: [\n", encoding="utf-8")
    one.taken()
    (kept,) = one.path.parent.glob("tester.broken-*.yaml")
    assert kept.read_text(encoding="utf-8") == "days: [\n" and one.on_disk()["days"] == 9 and not one.file.unsaved


@pytest.mark.parametrize("since_the_start", [True, False])
def test_another_error_after_the_hold_changes_nothing(tmp_path, monkeypatch, since_the_start):
    one = One(tmp_path, GOOD + "extra: 1\n")
    if not since_the_start:
        one.file.open()
    refused = Held(monkeypatch, one.path)
    if since_the_start:
        one.file.open()
    one.file.set("days", 9)
    refused.on = False
    with monkeypatch.context() as wrong:
        wrong.setattr(Path, "read_bytes", lambda path: (_ for _ in ()).throw(OSError(errno.EIO, "Input/output error")))
        assert one.taken() == ({}, [])
    assert one.path.read_text(encoding="utf-8") == GOOD + "extra: 1\n" and one.alone() and one.file.unsaved == {"days"}
    one.taken()
    assert one.on_disk() == {"started": False, "days": 9, "deals": True, "extra": 1}


def test_a_file_that_can_be_read_but_not_yet_replaced_is_written_later_and_the_change_is_never_shown_as_saved(tmp_path, monkeypatch):
    seen, refusing = [], [True]

    def replace(source, target):
        seen.append(one.file.unsaved)
        if refusing[0]:
            raise PermissionError(errno.EACCES, "Permission denied")
        os.replace(source, target)

    one = One(tmp_path, replace=replace)
    one.file.open()
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    one.path.write_text(EDITED, encoding="utf-8")
    refused.on, paused = False, len(one.pauses)
    assert one.taken() == ({"days": 5}, []) and one.look() == ({}, []) and len(one.pauses) == paused
    assert one.file.values["deals"] is False and one.file.unsaved == {"deals"} and one.path.read_text(encoding="utf-8") == EDITED
    refusing[0] = False
    assert one.look() == ({}, []) and one.on_disk()["deals"] is False and not one.file.unsaved
    assert seen and all(names == {"deals"} for names in seen)


def test_a_value_that_does_not_fit_in_an_edit_made_during_the_hold_is_told(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    one.path.write_text(GOOD.replace("days: 3", "days: 99"), encoding="utf-8")
    refused.on = False
    changed, problems = one.taken()
    assert changed == {"days": 7} and len(problems) == 1 and "days" in problems[0]


def test_a_waiting_change_is_written_at_the_end(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("started", True)
    one.path.write_text(EDITED, encoding="utf-8")
    refused.on = False
    assert one.file.finish() == [] and one.on_disk() == {"started": True, "days": 5, "deals": True}
    assert one.file.finish() == []


def test_the_last_write_is_tried_as_often_as_any_other(tmp_path, monkeypatch):
    refusing = [False, False]  # how the first two tries end

    def replace(source, target):
        if refusing:
            refusing.pop()
            raise PermissionError(errno.EACCES, "Permission denied")
        os.replace(source, target)

    one = One(tmp_path, replace=replace)
    one.file.open()
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    refused.on = False
    assert one.file.finish() == [] and one.on_disk()["days"] == 9


def test_a_change_is_written_when_the_damaged_file_it_waited_for_is_deleted(one, monkeypatch):
    one.path.write_text("days: [\n", encoding="utf-8")
    assert "cannot be read" in one.taken()[1][0]
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    one.path.unlink()
    refused.on = False
    one.taken()
    assert one.on_disk() == {"started": False, "days": 9, "deals": True} and not one.file.unsaved


def test_a_change_after_a_damaged_file_was_deleted_is_written_at_once(one):
    one.path.write_text("days: [\n", encoding="utf-8")
    one.taken()
    one.path.unlink()
    assert one.file.set("days", 9) == ({"days": 9}, []) and one.on_disk()["days"] == 9


def refused_writes(tmp_path, text=GOOD):
    """A file that another program has open for reading, as most do: it can be read, and not replaced."""
    refusing = [True]

    def replace(source, target):
        if refusing[0]:
            raise PermissionError(errno.EACCES, "Permission denied")
        os.replace(source, target)

    one = One(tmp_path, text, replace=replace)
    one.file.open()
    return one, refusing


def test_a_change_that_cannot_be_written_is_tried_again_each_second(tmp_path):
    one, refusing = refused_writes(tmp_path)
    changed, (problem,) = one.file.set("days", 9)
    assert changed == {"days": 9} and "could not be saved" in problem and "tries again" in problem and one.file.unsaved == {"days"}
    changed, (problem,) = one.file.set("deals", False)
    assert "could not be saved" in problem and one.file.unsaved == {"days", "deals"}
    assert one.look() == ({}, []) and one.file.unsaved == {"days", "deals"}
    refusing[0] = False
    assert one.look() == ({}, []) and one.on_disk() == {"started": False, "days": 9, "deals": False} and not one.file.unsaved


def test_an_edit_does_not_undo_a_change_that_could_not_be_written(tmp_path):
    one, refusing = refused_writes(tmp_path)
    one.file.set("deals", False)
    one.path.write_text(EDITED, encoding="utf-8")
    refusing[0] = False
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False}


def test_a_change_that_could_not_be_written_is_written_at_the_end(tmp_path):
    one, refusing = refused_writes(tmp_path)
    one.file.set("days", 9)
    refusing[0] = False
    assert one.file.finish() == [] and one.on_disk()["days"] == 9


@pytest.mark.parametrize("held_first", [True, False])
def test_the_player_is_told_when_the_file_and_a_display_changed_the_same_setting(one, monkeypatch, held_first):
    refused = Held(monkeypatch, one.path)
    refused.on = held_first
    if held_first:
        one.file.set("days", 9)
    one.path.write_text(EDITED, encoding="utf-8")
    refused.on = False
    changed, (problem,) = one.taken() if held_first else one.file.set("days", 9)
    assert "days" in problem and "to 5" in problem and "9" in problem and "is used" in problem
    assert changed == ({} if held_first else {"days": 9}) and one.on_disk()["days"] == 9
    assert one.look() == ({}, [])


@pytest.mark.parametrize("deleted", [True, False])
def test_nothing_looks_saved_while_a_file_held_since_the_start_is_taken_in(tmp_path, monkeypatch, deleted):
    """One write for all, also where the file lacks a setting."""
    seen = []

    def replace(source, target):
        seen.append(one.file.unsaved)
        os.replace(source, target)

    one = One(tmp_path, "started: false\ndays: 3\n", replace=replace)
    refused = Held(monkeypatch, one.path)
    one.file.open()
    one.file.set("days", 9)
    refused.on = False
    if deleted:
        one.path.unlink()
    one.taken()
    assert seen == [{"days"}] and one.on_disk() == {"started": deleted, "days": 9, "deals": True}


def test_what_is_not_saved_while_the_file_is_held_is_all_that_cannot_be_compared(one, monkeypatch):
    """The file is held just after its reading: whether it has the values is not known."""
    refused = Held(monkeypatch, one.path)
    refused.on = False

    def replace(source, target):
        refused.on = True
        raise PermissionError(errno.EACCES, "Permission denied")

    one.file._replace = replace
    one.file.set("days", 9)
    assert one.file.unsaved == {"started", "days", "deals"}


def test_a_damaged_file_that_cannot_be_moved_is_tried_again(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    refused.on = False
    one.path.write_text("days: [\n", encoding="utf-8")
    with monkeypatch.context() as stuck:
        stuck.setattr(settings, "_move", lambda path, copy: (_ for _ in ()).throw(PermissionError("not allowed")))
        assert one.taken() == ({}, []) and one.look() == ({}, [])
        (problem,) = one.file.finish()
        assert "could not be kept as" in problem and "not saved: days" in problem
    assert one.path.read_text(encoding="utf-8") == "days: [\n" and one.alone()
    one.look()
    assert one.on_disk()["days"] == 9 and len(list(one.path.parent.glob("tester.broken-*.yaml"))) == 1


def test_at_the_end_a_file_that_is_just_being_written_is_left_alone(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    refused.on = False
    one.path.write_text("", encoding="utf-8")
    (problem,) = one.file.finish(settle=lambda: one.path.write_text(EDITED, encoding="utf-8"))
    assert "just being changed" in problem and "open in another program" not in problem
    assert one.path.read_text(encoding="utf-8") == EDITED and one.alone()


def test_at_the_end_the_two_looks_are_a_moment_apart(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    refused.on, one.pauses[:] = False, []
    one.file.finish()
    assert one.pauses == [settings.SETTLED]


def test_at_the_end_another_error_is_named(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("days", 9)
    refused.on = False
    with monkeypatch.context() as wrong:
        wrong.setattr(Path, "read_bytes", lambda path: (_ for _ in ()).throw(OSError(errno.EIO, "Input/output error")))
        (problem,) = one.file.finish()
    assert "Input/output error" in problem and "open in another program" not in problem


def test_a_waiting_change_that_cannot_be_written_at_the_end_is_told_and_the_file_left(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("started", True)
    (problem,) = one.file.finish()
    assert "started" in problem and "not saved" in problem
    refused.on = False
    assert one.alone() and one.path.read_text(encoding="utf-8") == GOOD


@only_windows
def test_a_change_while_windows_holds_the_file(one):
    one.path.write_text(EDITED, encoding="utf-8")
    with held_by_windows(one.path):
        assert one.file.set("deals", False)[0] == {"deals": False}
        assert one.look() == ({}, [])
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False} and one.alone()


def test_a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    with monkeypatch.context() as at_first:
        at_first.setattr(platform, "may_not_read", lambda path, last: True)  # not allowed, which is no moment to wait out
        at_first.setattr(settings, "_move", lambda path, copy: (_ for _ in ()).throw(PermissionError("not allowed")))
        _, problems = one.file.set("deals", False)
        assert "it was not written" in problems[0] and one.pauses == []
    refused.on = False
    assert one.file.set("days", 9) == ({"days": 9}, [])
    assert one.alone() and one.on_disk() == {"started": False, "days": 9, "deals": False}


def test_a_damaged_file_is_still_set_aside_at_once(one):
    one.path.write_text("days: [\n", encoding="utf-8")
    assert one.file.set("deals", False) == ({"deals": False}, []) and one.pauses == []
    (kept,) = one.path.parent.glob("tester.broken-*.yaml")
    assert kept.read_text(encoding="utf-8") == "days: [\n" and one.on_disk()["deals"] is False


# At the start


def test_a_file_held_for_a_moment_at_the_start_is_read(tmp_path, monkeypatch):
    one = One(tmp_path)
    Held(monkeypatch, one.path, times=2)
    assert one.file.open() == [] and one.file.values == {"started": False, "days": 3, "deals": True}


@pytest.mark.parametrize("text", ["missing", "damaged", "good"])
def test_a_start_without_a_held_file_never_waits(tmp_path, text):
    one = One(tmp_path, {"missing": None, "damaged": "days: [\n", "good": GOOD}[text])
    one.file.open()
    assert one.pauses == []


@pytest.mark.parametrize("started", [True, False])
def test_a_plugin_stays_off_until_its_held_file_can_be_read(tmp_path, monkeypatch, started):
    one = One(tmp_path, GOOD.replace("false", str(started).lower()))
    refused = Held(monkeypatch, one.path)
    (problem,) = one.file.open()
    assert "open in another program" in problem and "off" in problem
    assert one.file.values == {"started": False, "days": 7, "deals": True}
    assert one.look() == ({}, [])
    refused.on = False
    assert one.taken() == ({"days": 3} | ({"started": True} if started else {}), [])
    assert one.file.values["started"] is started and one.alone()


@pytest.mark.parametrize("found", ["missing", "damaged"])
def test_a_file_that_is_missing_or_damaged_after_it_was_held_at_the_start_counts_as_at_a_start(tmp_path, monkeypatch, found):
    one = One(tmp_path)
    refused = Held(monkeypatch, one.path)
    one.file.open()
    refused.on = False
    one.path.unlink()
    if found == "damaged":
        one.path.write_text("days: [\n", encoding="utf-8")
    changed, problems = one.taken()
    assert changed == {"started": True} and (problems == [] if found == "missing" else "using the defaults" in problems[0])
    if found == "missing":
        assert one.on_disk() == {"started": True, "days": 7, "deals": True}


def test_a_change_made_while_the_file_was_held_since_the_start_is_put_on_top(tmp_path, monkeypatch):
    one = One(tmp_path)
    refused = Held(monkeypatch, one.path)
    one.file.open()
    paused = len(one.pauses)
    assert one.file.set("started", True)[0] == {"started": True} and len(one.pauses) == paused
    refused.on = False
    assert one.taken() == ({"days": 3}, []) and one.on_disk() == {"started": True, "days": 3, "deals": True}


def test_an_old_file_that_was_held_at_the_start_is_turned_off_once(tmp_path, monkeypatch):
    old = "# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: true\ndays: 3\ndeals: true\n"
    one = One(tmp_path, old, on=False, turned_off_once=True)
    refused = Held(monkeypatch, one.path)
    one.file.open()
    refused.on = False
    assert one.taken() == ({"days": 3}, [])
    assert one.path.read_text(encoding="utf-8") == old.replace("default: true", "default: false").replace("started: true", "started: false")


# The data folder


@pytest.fixture
def core(tmp_path, monkeypatch):
    """The core's file in a LeafPeek folder of its own; it names another data folder."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.setattr(held.time, "sleep", lambda seconds: None)
    file = tmp_path / "leafpeek/settings/core.yaml"
    file.parent.mkdir(parents=True)
    file.write_text(f"data_folder: '{tmp_path / 'elsewhere'}'\n", encoding="utf-8")
    return file


@pytest.mark.parametrize("make", [True, False])
def test_the_data_folder_is_found_in_a_file_held_for_a_moment(tmp_path, monkeypatch, core, make):
    Held(monkeypatch, core, times=2)
    assert data.data_folder(make) == tmp_path / "elsewhere"


@pytest.mark.parametrize("make", [True, False])
def test_the_usual_data_folder_is_never_taken_since_the_file_is_held(tmp_path, monkeypatch, core, make):
    refused = Held(monkeypatch, core)
    with pytest.raises(held.StillHeld, match="your settings"):
        data.data_folder(make)
    refused.on = False
    assert data.data_folder(make) == tmp_path / "elsewhere"  # nothing was kept of the first try


def test_a_command_ends_with_one_line_when_the_settings_stay_held(tmp_path, monkeypatch, core, capsys):
    Held(monkeypatch, core)
    assert cli.main(["items"]) == 1
    said = capsys.readouterr().err
    assert said.count("\n") == 1 and "core.yaml is open in another program" in said and "Traceback" not in said
    assert not (tmp_path / "leafpeek/items").exists()


def test_run_does_not_start_when_the_settings_stay_held(tmp_path, monkeypatch, core, capsys, request):
    from leafpeek.host import early
    from leafpeek.tools import run

    request.addfinalizer(lambda: early.release(None))  # `run` keeps the first log lines for a host, which never comes here: the next test's host would get them
    Held(monkeypatch, core)
    monkeypatch.setattr(run, "build", lambda *given: pytest.fail("LeafPeek started without knowing the data folder"))
    assert cli.main(["run", "--port", "0"]) == 1
    assert "core.yaml is open in another program" in capsys.readouterr().err


# The learned items


KNOWN = {"names": {"Odd Thing": {"category": "Etc", "seen_in": "shop", "first_seen": "x"}}, "pictures": {}}


@pytest.fixture
def learned(tmp_path, monkeypatch):
    monkeypatch.setattr(held.time, "sleep", lambda seconds: None)
    (tmp_path / "items").mkdir()
    file = tmp_path / "items/seen.json"
    file.write_text(json.dumps(KNOWN), encoding="utf-8")
    return file


def test_a_list_of_learned_items_held_for_a_moment_is_read(learned, monkeypatch):
    Held(monkeypatch, learned, times=2)
    assert [name for name, *_ in SeenItems(learned.parent).waiting()] == ["Odd Thing"]


def test_the_engine_starts_and_leaves_a_held_list_alone(learned, monkeypatch, caplog):
    refused = Held(monkeypatch, learned)
    with caplog.at_level(logging.ERROR):
        engine = leafpeek.Engine(frames=leafpeek.PushInput(), learn=learned.parent)
    assert engine._learner is None and "new items cannot be learned" in caplog.text
    refused.on = False
    assert json.loads(learned.read_text(encoding="utf-8")) == KNOWN and [p.name for p in learned.parent.iterdir()] == ["seen.json"]


def test_items_says_in_one_line_that_the_list_is_held(learned, monkeypatch, capsys):
    monkeypatch.setenv("LEAFPEEK_DATA", str(learned.parent.parent))
    Held(monkeypatch, learned)
    assert cli.main(["items"]) == 1
    said = capsys.readouterr().err
    assert said.count("\n") == 1 and "seen.json is open in another program" in said


# The whole host


def test_a_plugin_that_the_player_turned_off_does_not_start_while_its_file_is_held(tmp_path, monkeypatch):
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(lambda seconds: None), raising=False)
    file = tmp_path / "player/settings/plugins/progression_tracker.yaml"
    leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")  # makes the files
    file.write_text(file.read_text(encoding="utf-8").replace("started: true", "started: false"), encoding="utf-8")
    refused = Held(monkeypatch, file)
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")

    def shown():
        return next(p for p in host.view()["plugins"] if p["name"] == "progression_tracker")

    assert not shown()["on"] and "progression_tracker.yaml is open in another program" in host.view()["notice"]
    refused.on = False
    try:
        host._step(1000.0)  # which also starts the plugins that are on
        host._step(1001.0)
    finally:
        host.stop()
    assert not shown()["on"] and yaml.safe_load(file.read_text(encoding="utf-8"))["started"] is False


def test_a_change_that_waits_for_a_held_file_is_saved_when_leafpeek_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(leafpeek.Host, "_pause", staticmethod(lambda seconds: None))
    file = tmp_path / "player/settings/plugins/progression_tracker.yaml"
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    refused = Held(monkeypatch, file)
    host._change("progression_tracker", "started", False)
    refused.on = False
    host.stop()
    assert yaml.safe_load(file.read_text(encoding="utf-8"))["started"] is False


def test_no_host_is_made_while_the_core_s_file_is_held(tmp_path, monkeypatch):
    """The defaults would delete pictures the player keeps, fetch icons and record, against what the file says."""
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(lambda seconds: None), raising=False)
    leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    Held(monkeypatch, tmp_path / "player/settings/core.yaml")
    with pytest.raises(held.StillHeld, match="your settings"):
        leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")


def test_several_held_files_wait_for_one_second_together(tmp_path, monkeypatch):
    pauses = []
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(pauses.append), raising=False)
    leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    files = sorted((tmp_path / "player/settings/plugins").glob("*.yaml"))
    for file in files:
        Held(monkeypatch, file)
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    assert len(files) > 1 and sum(pauses) == pytest.approx(1.0) and not any(plugin["on"] for plugin in host.view()["plugins"])


def test_a_driven_host_is_made_though_the_core_s_file_is_held_for_a_moment(tmp_path, monkeypatch):
    """Its steps never wait, but making it may: tries with no time between them would all fall into the same moment."""
    pauses = []
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(pauses.append), raising=False)
    DrivenHost(leafpeek.PushInput(), tmp_path / "player")
    Held(monkeypatch, tmp_path / "player/settings/core.yaml", times=2)
    DrivenHost(leafpeek.PushInput(), tmp_path / "player")
    assert len(pauses) == 2


def test_at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together(tmp_path, monkeypatch):
    done = []
    monkeypatch.setattr(leafpeek.Host, "_pause", staticmethod(lambda seconds: None))
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(lambda seconds: done.append(seconds)), raising=False)
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    names = [plugin["name"] for plugin in host.view()["plugins"]]
    for name in names:
        Held(monkeypatch, tmp_path / f"player/settings/plugins/{name}.yaml")
        host._change(name, "started", False)
    close = host._plugins.close
    monkeypatch.setattr(host._plugins, "close", lambda: (done.append("plugins closed"), close()))
    host.stop()
    assert len(names) > 1 and done[0] == "plugins closed" and 0.5 < sum(done[1:]) <= 1.0 + 1e-9


def test_at_the_stop_writes_that_fail_share_the_same_second(tmp_path, monkeypatch):
    pauses = []
    monkeypatch.setattr(leafpeek.Host, "_pause", staticmethod(lambda seconds: None))
    monkeypatch.setattr(leafpeek.Host, "_opening_pause", staticmethod(pauses.append))
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    names = [plugin["name"] for plugin in host.view()["plugins"]]
    for name in names:
        host._files[name]._replace = lambda source, target: (_ for _ in ()).throw(PermissionError("not allowed"))
        host._change(name, "started", False)
    host.stop()
    assert len(names) > 1 and 0.9 < sum(pauses) <= 1.0 + 1e-9


def test_the_files_of_a_host_whose_thread_is_stuck_are_left_to_it(tmp_path, monkeypatch):
    """Two threads would otherwise write one file."""
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path / "player")
    monkeypatch.setattr(host, "_finish_settings", lambda: pytest.fail("the stuck thread may be using the files"))

    class Stuck:
        def is_alive(self):
            return True

        def join(self, seconds):
            pass

    monkeypatch.setattr(host, "_thread", Stuck())
    host.stop()


@pytest.mark.parametrize("given", ["font_set: windows\npictures_per_second: 2\n", None])
def test_following_the_game_goes_on_when_only_the_letters_and_the_rate_are_not_known(monkeypatch, core, given):
    from leafpeek.tools import following

    core.write_text("font_set: windows\npictures_per_second: 2\n", encoding="utf-8")
    if given is None:
        Held(monkeypatch, core)
    assert (following.font_set_setting(None), following.rate_setting()) == (("windows", 2) if given else ("auto", None))


# An edit of the player's between LeafPeek's look at the file and its writing

def edited_after(tmp_path, refused, text=EDITED):
    """A file that cannot be replaced so many times, and that the player saves with other values in the last pause between two tries."""
    left = [refused]

    def replace(source, target):
        if left[0]:
            left[0] -= 1
            raise PermissionError(errno.EACCES, "Permission denied")
        os.replace(source, target)

    def pause(seconds):
        if not left[0]:
            one.path.write_text(text, encoding="utf-8")

    one = One(tmp_path, replace=replace)
    one.file.open()
    one.file._sleep = pause
    return one


@pytest.mark.parametrize("refused", [1, 2])
def test_an_edit_saved_between_two_tries_is_taken_in(tmp_path, refused):
    one = edited_after(tmp_path, refused)
    changed, (problem,) = one.file.set("deals", False)
    assert changed == {"deals": False} and one.path.read_text(encoding="utf-8") == EDITED and one.file.unsaved == {"days", "deals"}
    assert "was changed by another program" in problem and "tries again" in problem and one.alone()
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False} and not one.file.unsaved


@pytest.mark.parametrize("text", ["", "days: ["])
def test_what_another_program_has_half_written_between_two_tries_is_left_alone(tmp_path, text):
    one = edited_after(tmp_path, 1, text)
    one.file.set("deals", False)
    assert one.path.read_text(encoding="utf-8") == text and one.alone()
    assert one.look() == ({}, [])  # one look is not enough
    one.path.write_text(EDITED, encoding="utf-8")
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False}


def test_a_file_held_at_the_look_before_a_try_is_not_replaced(one, monkeypatch):
    """What it holds is not known then."""
    refused = Held(monkeypatch, one.path)
    refused.on = False

    def replace(source, target):
        refused.on = True
        raise PermissionError(errno.EACCES, "Permission denied")

    one.file._replace = replace
    tries = []
    one.file._sleep = lambda seconds: setattr(one.file, "_replace", lambda source, target: tries.append(target))
    one.file.set("deals", False)
    assert not tries and one.file.unsaved


def test_a_file_deleted_between_two_tries_is_made_again(tmp_path):
    one = edited_after(tmp_path, 1)
    one.file._sleep = lambda seconds: one.path.unlink()
    assert one.file.set("deals", False) == ({"deals": False}, []) and one.on_disk()["deals"] is False


def test_an_empty_file_is_not_believed_at_one_look(one):
    """A program that saves empties the file first."""
    one.path.write_text("", encoding="utf-8")
    changed, (problem,) = one.file.set("deals", False)
    assert changed == {"deals": False} and "is empty just now" in problem and one.file.unsaved == {"deals"} and one.path.read_bytes() == b""
    one.path.write_text(EDITED, encoding="utf-8")
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False}


def test_a_file_that_stays_empty_is_filled_again(one):
    one.path.write_text("", encoding="utf-8")
    one.file.set("deals", False)
    one.taken()
    assert one.on_disk() == {"started": True, "days": 7, "deals": False} and not one.file.unsaved


@pytest.mark.parametrize("stays", [True, False])
def test_an_empty_file_at_the_start_is_looked_at_twice(tmp_path, stays):
    one = One(tmp_path, "")
    one.file.open(sleep=lambda seconds: stays or one.path.write_text(EDITED, encoding="utf-8"))
    assert one.on_disk()["days"] == one.file.values["days"] == (7 if stays else 5)


def test_an_empty_core_file_is_looked_at_twice_before_the_data_folder_is_chosen(core, monkeypatch):
    core.write_text("", encoding="utf-8")
    monkeypatch.setattr(settings.time, "sleep", lambda seconds: core.write_text("data_folder: elsewhere\n", encoding="utf-8"))
    assert settings.read_values(core) == {"data_folder": "elsewhere"}


def test_the_file_is_looked_at_before_the_first_try_too(one, monkeypatch):
    """The try each second has no other."""
    one.file._replace = lambda source, target: (_ for _ in ()).throw(PermissionError("not allowed"))
    one.file.set("deals", False)
    one.file._replace, save = os.replace, one.file._save

    def edited(*given):
        one.path.write_text(EDITED, encoding="utf-8")
        monkeypatch.undo()
        return save(*given)

    monkeypatch.setattr(one.file, "_save", edited)
    one.look()
    assert one.path.read_text(encoding="utf-8") == EDITED and one.file.unsaved
    assert one.taken() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False}


def test_what_is_said_of_a_file_held_at_the_look_before_a_try(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    refused.on = False

    def replace(source, target):
        refused.on = True
        raise PermissionError("not allowed")

    one.file._replace = replace
    _, (problem,) = one.file.set("deals", False)
    assert problem == "settings/plugins/tester.yaml could not be saved (it is open in another program); its values hold, and LeafPeek tries again"


def test_what_is_said_of_an_edit_during_a_write_without_a_change_of_the_player_s(tmp_path):
    """The file lacks a setting, so LeafPeek writes it at the start."""
    one = One(tmp_path, "started: false\n", replace=lambda source, target: (_ for _ in ()).throw(PermissionError("not allowed")))
    one.file._sleep = lambda seconds: one.path.write_text(EDITED, encoding="utf-8")
    (problem,) = one.file.open()
    assert "changed by another program just now" in problem and "until it is read again" in problem
    assert one.taken() == ({"days": 5}, [])
