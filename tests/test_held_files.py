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
from leafpeek import cli, held
from leafpeek.frames import data
from leafpeek.host import settings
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
        monkeypatch.setattr(os, "access", lambda path, mode: False)
    if what == "another error":
        monkeypatch.setattr(Path, "read_bytes", lambda path: (_ for _ in ()).throw(OSError(errno.EIO, "Input/output error")))
    with pytest.raises(OSError) as error:
        held.read(file, sleep=pauses.append)
    assert not isinstance(error.value, held.StillHeld) and pauses == []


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
    assert one.look() == ({} if days == 3 else {"days": 5}, [])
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


def test_the_next_change_after_a_held_one_writes_both_at_once(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    refused.on = False
    one.path.write_text(EDITED, encoding="utf-8")
    assert one.file.set("started", True) == ({"days": 5, "started": True}, [])
    assert one.on_disk() == {"started": True, "days": 5, "deals": False} and one.alone()


def test_a_file_that_was_deleted_after_it_was_held_is_written_with_the_change(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    one.file.set("deals", False)
    refused.on = False
    one.path.unlink()
    assert one.look() == ({}, []) and one.on_disk() == {"started": False, "days": 3, "deals": False}


@only_windows
def test_a_change_while_windows_holds_the_file(one):
    one.path.write_text(EDITED, encoding="utf-8")
    with held_by_windows(one.path):
        assert one.file.set("deals", False)[0] == {"deals": False}
        assert one.look() == ({}, [])
    assert one.look() == ({"days": 5}, []) and one.on_disk() == {"started": False, "days": 5, "deals": False} and one.alone()


def test_a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before(one, monkeypatch):
    refused = Held(monkeypatch, one.path)
    with monkeypatch.context() as at_first:
        at_first.setattr(os, "access", lambda path, mode: False)  # not allowed, which is no moment to wait out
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
    assert one.look() == ({"days": 3} | ({"started": True} if started else {}), [])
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
    changed, problems = one.look()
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
    assert one.look() == ({"days": 3}, []) and one.on_disk() == {"started": True, "days": 3, "deals": True}


def test_an_old_file_that_was_held_at_the_start_is_turned_off_once(tmp_path, monkeypatch):
    old = "# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: true\ndays: 3\ndeals: true\n"
    one = One(tmp_path, old, on=False, turned_off_once=True)
    refused = Held(monkeypatch, one.path)
    one.file.open()
    refused.on = False
    assert one.look() == ({"days": 3}, [])
    assert one.path.read_text(encoding="utf-8") == old.replace("default: true", "default: false").replace("started: true", "started: false")


def test_the_core_s_file_is_said_to_be_held_without_a_word_of_a_plugin(tmp_path, monkeypatch):
    path = tmp_path / "core.yaml"
    path.write_text("days: 3\n", encoding="utf-8")
    found, _ = settings.declarations(DECLARED, "core")
    file = settings.File(path, "settings/core.yaml", "LeafPeek's core", found, sleep=lambda seconds: None)
    Held(monkeypatch, path)
    (problem,) = file.open()
    assert "open in another program" in problem and "off" not in problem and "started" not in file.values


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


def test_run_does_not_start_when_the_settings_stay_held(tmp_path, monkeypatch, core, capsys):
    from leafpeek.tools import run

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
    monkeypatch.setattr(leafpeek.Host, "_pause", staticmethod(lambda seconds: None))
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
    finally:
        host.stop()
    assert not shown()["on"] and yaml.safe_load(file.read_text(encoding="utf-8"))["started"] is False
