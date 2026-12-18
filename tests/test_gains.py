"""Counting each gain message once, from made lines and on the project owner's recording."""

from __future__ import annotations

from dataclasses import replace

import pytest

import leafpeek
from leafpeek.builtin.gain_messages import GainLine
from leafpeek.engine.analysis import analyse
from leafpeek.engine.helping import Running
from leafpeek.engine.state import Accepted, GameState
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.extend import Reading
from leafpeek.frames import data, recording, replay
from leafpeek.helpers.gains import Gains
from test_state import START, WINDOW

KINDS = ("exp_received", "mesos_gained", "item_gained")


class Screen:
    """A stack of messages that fade by the same share in every frame, unless told otherwise."""

    def __init__(self, fade=0.08):
        self.state, self.time, self.lines, self.fade = GameState(BUILT_IN_EXTENSIONS), 0.0, [], fade
        self.running = Running(self.state, ["gains"])
        self.events = []

    def frame(self, *new, visible=True, unread=(), seconds=0.25):
        """Adds messages, the last one being the newest, and shows a frame. Lines in `unread` (by slot) cannot be read."""
        self.time += seconds
        self.lines = [[line, s - self.fade] for line, s in self.lines if s - self.fade > 0]
        self.lines = ([[line, 0.98] for line in reversed(new)] + self.lines)[:6]
        seen = [replace(line, strength=s) if s >= 0.45 and i not in unread else None
                for i, (line, s) in enumerate(self.lines)]
        seen = tuple(seen + [None] * (6 - len(seen)))
        values = {n: Reading.of(v) for n, v in START.items()}
        values["gain_lines"] = Reading.of(seen) if visible else Reading.none("covered")
        events = self.state.observe(self.time, WINDOW, values)
        events += self.running.run(self.time, events)
        self.events += events
        return [tuple(e.data.values()) for e in events if e.kind in KINDS]


EXP, PARTY, MESOS = GainLine("exp", 11), GainLine("party_exp", 2), GainLine("mesos", 53)
POTION = GainLine("item", 1, "Orange Potion", "Use")


def test_each_message_is_told_once():
    s = Screen()
    s.frame()
    assert s.frame(EXP, PARTY) == [(11, False), (2, True)]
    assert s.frame() == []
    assert s.frame(MESOS) == [(53,)]
    assert [s.frame() for _ in range(12)] == [[]] * 12


def test_the_same_messages_again_are_told_again():
    s = Screen()
    s.frame()
    total = [g for _ in range(8) for g in s.frame(EXP, PARTY)]
    assert total == [(11, False), (2, True)] * 8
    for _ in range(4):
        assert s.frame() == []


def test_lines_already_there_at_the_start_are_not_told():
    s = Screen()
    assert s.frame(EXP, PARTY) == []
    assert s.frame() == [] and s.frame(MESOS) == [(53,)]


def test_a_line_that_is_first_read_later_is_told_then():
    s = Screen()
    s.frame()
    assert s.frame(EXP, PARTY, unread=[0]) == [(11, False)]
    assert s.frame() == [(2, True)]
    assert s.frame() == []


def test_a_new_item_is_told_at_once():
    s = Screen()
    s.frame()
    assert s.frame(POTION) == [("Orange Potion", 1, "Use", 2000001, [2000001])]
    assert s.frame() == []
    s.lines[0][0] = GainLine("item", 1, "Orange Potlon", "Use")
    assert s.frame() == []


def test_a_faded_item_needs_two_equal_readings():
    s = Screen()
    s.frame()
    assert s.frame(POTION, unread=[0]) == []
    s.lines[0][0] = GainLine("item", 1, "Orange Potlon", "Use")
    assert s.frame() == []
    s.lines[0][0] = POTION
    assert s.frame() == []
    assert s.frame() == [("Orange Potion", 1, "Use", 2000001, [2000001])]


DRAWN = GainLine("item", 1, "Orange Potion", "Use", drawn=True)  # found by drawing a whole known name, from a browser's pictures


def browser_screen():
    """About one picture a second, as a browser's share sent them before 2026-12-18 (it now sends about two): a line loses about
    0.4 of its strength between two."""
    s = Screen(fade=0.4)
    s.frame(seconds=1.1)
    return s


def test_a_drawn_item_seen_once_below_sure_is_told():
    s = browser_screen()
    s.lines = [[DRAWN, 1.1]]  # first seen at 0.7, after the fade below
    assert s.frame(seconds=1.1) == [("Orange Potion", 1, "Use", 2000001, [2000001])]
    assert s.frame(seconds=1.1) == []


def test_an_item_that_was_not_drawn_still_needs_two_readings_below_sure():
    s = browser_screen()
    s.lines = [[POTION, 1.1]]
    assert s.frame(seconds=1.1) == []


def test_a_drawn_item_seen_in_two_pictures_as_one_line_is_told_once():
    s = browser_screen()
    s.lines = [[DRAWN, 1.3]]  # 0.9, then 0.5
    told = s.frame(seconds=1.1) + s.frame(seconds=1.1) + s.frame(seconds=1.1)
    assert told == [("Orange Potion", 1, "Use", 2000001, [2000001])]


def test_messages_under_a_window_are_not_told_twice():
    s = Screen()
    s.frame()
    s.frame(EXP)
    s.frame(visible=False)
    assert s.frame() == []
    assert s.frame(EXP) == [(11, False)]


def test_a_line_whose_fading_hardly_shows_is_not_told_again():
    """As on bright rock in `gains-bright-2`, where the background hides most of the fading."""
    s = Screen(fade=0)
    s.frame()
    assert s.frame(EXP) == [(11, False)]
    for strength in (0.94, 0.91, 0.91, 0.87, 0.85, 0.84, 0.84, 0.82):
        s.lines[0][1] = strength
        assert s.frame() == []
    assert s.frame(MESOS) == [(53,)]


@pytest.mark.parametrize("frames", [1, 2, 4, 6])
def test_a_line_that_cannot_be_read_for_a_while_is_not_told_again(frames):
    s = Screen(fade=0.035)
    s.frame()
    assert s.frame(EXP) == [(11, False)]
    for _ in range(frames):
        assert s.frame(unread=[0]) == []
    assert s.frame() == [] and s.frame() == []


def test_a_full_stack_that_cannot_be_read_for_a_moment_is_not_told_again():
    s = Screen(fade=0.035)
    s.frame()
    assert len(s.frame(EXP, PARTY, MESOS, EXP, PARTY, MESOS)) == 6
    assert s.frame(unread=range(6)) == []
    assert s.frame() == []


@pytest.mark.parametrize("late", [0.28, 0.3, 0.35, 0.5])
def test_a_late_or_missing_picture_does_not_tell_a_message_again(late):
    """Strengths from `gains-bright-2`, where the background hides most of the fading."""
    s = Screen(fade=0)
    s.frame()
    assert s.frame(EXP) == [(11, False)]
    for strength, seconds in ((0.96, 0.25), (0.95, late), (0.92, 0.25)):
        s.lines[0][1] = strength
        assert s.frame(seconds=seconds) == []


def test_lines_that_were_not_read_again_are_no_second_reading():
    """During an identity check the last lines are still there, unchanged."""
    helper, told = Gains(), []
    line = GainLine("item", 1, "Orange Potlon", "Use", 0.6)
    for lines, read_at in (((None,) * 6, 1.0), ((line,) + (None,) * 5, 1.25), ((line,) + (None,) * 5, 1.25)):
        helper.on_observation([], {"gain_lines": Accepted(lines, read_at, True)}, lambda kind, **data: told.append(kind))
    assert told == []


def test_the_lines_are_not_announced_as_changes():
    s = Screen()
    for _ in range(4):
        s.frame(EXP)
    assert not [e for e in s.events if e.kind == "value_changed" and "gain_lines" in e.data["new"]]
    assert s.state.snapshot()["gain_lines"].visible


RECORDINGS = {  # EXP gained in the status bar, EXP in messages, and some of the meso messages, checked against the total in the inventory
    "gameplay-2026-12-03": (4730, 4679, [50, 53]),  # an item's details covered the other 51 EXP
    "gains-bright": (641, 641, [45]),
    "gains-bright-2": (1012, 1012, [55, 74, 75, 63, 51]),
}
ITEMS = {"Charm of the Undead", "Horny Mushroom Cap", "Pumpkin Piece", "Orange Potion", "Pie Flour", "Blue Potion", "Gold Ore", "Bronze Ore", "Fire Boar's Tooth", "Wild Boar Tooth",
         "Firewood", "Squishy Liquid", "Snail Shell", "Bronze Aroa Boots", "Iron Ore", "Red Potion", "Slime Bubble", "Tree Branch", "Forked Dagger",
         "Milk Jug"}  # read since the J's spacing was measured (2026-12-08); before, its lines were left unread


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("name", RECORDINGS)
def test_the_messages_of_a_recording_are_counted_once(name):
    if not data.recording_path(name).exists():
        pytest.skip("needs the project owner's recording")
    in_bar, in_messages, mesos = RECORDINGS[name]
    engine = leafpeek.Engine(frames=leafpeek.Replay(name), helpers=["gains", "exp_progress"])
    messages, bar = engine.subscribe(KINDS), engine.subscribe(["exp_progress"])
    engine.start()
    assert engine.wait(120)
    engine.stop()
    events = messages.poll()
    assert sum(e.data["amount"] for e in bar.poll()) == in_bar
    assert sum(e.data["amount"] for e in events if e.kind == "exp_received") == in_messages
    found = [e.data["amount"] for e in events if e.kind == "mesos_gained"]
    assert any(found[i:i + len(mesos)] == mesos for i in range(len(found)))
    items = {e.data["item"] for e in events if e.kind == "item_gained"}
    assert items <= ITEMS
    assert name != "gains-bright-2" or "Forked Dagger" in items  # read in one frame only


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path("gains-bright-2").exists(), reason="needs the project owner's recording")
def test_no_single_missing_picture_changes_the_total():
    path = data.recording_path("gains-bright-2")
    readings = [(analyse(replay.load_pixels(path, e), BUILT_IN_EXTENSIONS)["gain_lines"].value, e["t"]) for e in recording.read_entries(path) if e["type"] == "frame"]
    seen = [Accepted(lines, time, lines is not None) for lines, time in readings]
    for missing in range(1, len(seen)):
        helper, amounts = Gains(), []
        for i, lines in enumerate(seen):
            if i != missing:
                helper.on_observation([], {"gain_lines": lines}, lambda kind, **d: amounts.append(d["amount"] if kind == "exp_received" else 0))
        assert sum(amounts) == 1012, f"without the picture at {seen[missing].read_at}"


@pytest.mark.parametrize("line", [GainLine("item", 1, "ur", "Etc"), GainLine("item", 1, "a", "Etc"), GainLine("item", 1, "Orange Potion", "Etcc")])
def test_a_name_the_table_does_not_have_is_not_counted(line):
    s = Screen()
    s.frame()
    assert s.frame(line) == []
    told = [e for e in s.events if e.kind == "item_not_in_table"]
    assert [(e.data["item"], e.data["count"], e.data["category"]) for e in told] == [(line.item, 1, line.category)]
    assert s.frame() == [] and len([e for e in s.events if e.kind == "item_not_in_table"]) == 1  # told once


def test_whole_and_shortened_names_from_the_table_are_counted():
    s = Screen()
    s.frame()
    assert s.frame(GainLine("item", 2, "Lupin's Ban...", "Etc")) == [("Lupin's Banana", 2, "Etc", 4000031, [4000031])]
    assert s.frame(GainLine("item", 1, "Blue Potion", "Use")) == [("Blue Potion", 1, "Use", None, [2000003, 2000008])]
    assert not [e for e in s.events if e.kind == "item_not_in_table"]
