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

    def frame(self, *new, visible=True, unread=(), seconds=0.25, new_at=0.98):
        """Adds messages, the last one being the newest, at strength `new_at`, and shows a frame. Lines in `unread` (by slot)
        cannot be read."""
        self.time += seconds
        self.lines = [[line, s - self.fade] for line, s in self.lines if s - self.fade > 0]
        self.lines = ([[line, new_at] for line in reversed(new)] + self.lines)[:6]
        seen = [replace(line, strength=s) if s >= 0.45 and i not in unread else None
                for i, (line, s) in enumerate(self.lines)]
        seen = tuple(seen + [None] * (6 - len(seen)))
        self.seen = seen if visible else None
        return self._show(seen if visible else None)

    def again(self, seconds=1.0):
        """The same picture once more, later, as the browser share sends it while the game's window does not change: nothing fades."""
        self.time += seconds
        return self._show(self.seen)

    def lines_at(self, *strengths_and_lines, seconds=0.25):
        """A picture of exactly these lines, newest first, each (line, strength); the stack is set to them."""
        self.time += seconds
        self.lines = [[line, s] for line, s in strengths_and_lines]
        seen = tuple([replace(line, strength=s) if s >= 0.45 else None for line, s in self.lines] + [None] * (6 - len(self.lines)))
        self.seen = seen
        return self._show(seen)

    def _show(self, seen):
        values = {n: Reading.of(v) for n, v in START.items()}
        values["gain_lines"] = Reading.of(seen) if seen is not None else Reading.none("covered")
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
    # New lines are read a little stronger or weaker each time, as from real pictures. With exactly the same strengths, a full
    # stack of the same messages would read as exactly the lines before it, which is taken as a picture that stands still (the
    # resend item, D3): in the 240 kept browser pictures and 905 recorded frames no two different pictures in a row read so.
    total = [g for i in range(8) for g in s.frame(EXP, PARTY, new_at=0.98 - 0.004 * (i % 3))]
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


@pytest.mark.parametrize("strength", [0.98, 0.94, 0.7, 0.5])
def test_an_item_the_table_has_is_told_at_its_first_reading(strength):
    s = Screen(fade=0.02)
    s.frame()
    assert s.frame(POTION, new_at=strength) == [("Orange Potion", 1, "Use", 2000001, [2000001])]
    assert s.frame() == s.frame() == []


def test_an_item_read_once_before_and_after_pictures_in_which_it_is_not_read_is_told_once():
    s = Screen()
    s.frame()
    assert s.frame(POTION, unread=[0]) == []
    assert s.frame() == [("Orange Potion", 1, "Use", 2000001, [2000001])]
    assert s.frame(unread=[0]) == s.frame() == s.frame() == []


@pytest.mark.parametrize("strength", [1.0, 0.95, 0.6])
def test_an_item_the_table_lacks_needs_two_equal_readings_at_every_strength(strength):
    s = Screen(fade=0.02)

    def unknown():
        return [e.data["item"] for e in s.events if e.kind == "item_not_in_table"]

    s.frame()
    s.frame(GainLine("item", 1, "Strange Potion", "Use"), new_at=strength)
    assert unknown() == []
    s.lines[0][0] = GainLine("item", 1, "Strange Potlon", "Use")
    s.frame()
    assert unknown() == []  # two readings, but not equal
    s.frame()
    assert unknown() == ["Strange Potlon"]
    s.frame()
    assert unknown() == ["Strange Potlon"]


DRAWN = GainLine("item", 1, "Orange Potion", "Use", drawn=True)  # found by drawing a whole known name, from a browser's pictures


def browser_screen():
    """About one picture a second, as a browser's share sent them before 2026-12-18 (it now sends about two): a line loses about
    0.4 of its strength between two."""
    s = Screen(fade=0.4)
    s.frame(seconds=1.1)
    return s


def test_a_drawn_item_seen_once_is_told():
    s = browser_screen()
    s.lines = [[DRAWN, 1.1]]  # first seen at 0.7, after the fade below
    assert s.frame(seconds=1.1) == [("Orange Potion", 1, "Use", 2000001, [2000001])]
    assert s.frame(seconds=1.1) == []


def test_an_item_that_was_not_drawn_is_told_at_once_too():
    s = browser_screen()
    s.lines = [[POTION, 1.1]]
    assert s.frame(seconds=1.1) == [("Orange Potion", 1, "Use", 2000001, [2000001])]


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
    assert s.frame(line) == s.frame() == []
    told = [e for e in s.events if e.kind == "item_not_in_table"]
    assert [(e.data["item"], e.data["count"], e.data["category"]) for e in told] == [(line.item, 1, line.category)]
    assert s.frame() == [] and len([e for e in s.events if e.kind == "item_not_in_table"]) == 1  # told once


def test_whole_and_shortened_names_from_the_table_are_counted():
    s = Screen()
    s.frame()
    assert s.frame(GainLine("item", 2, "Lupin's Ban...", "Etc")) == [("Lupin's Banana", 2, "Etc", 4000031, [4000031])]
    assert s.frame(GainLine("item", 1, "Blue Potion", "Use")) == [("Blue Potion", 1, "Use", None, [2000003, 2000008])]
    assert not [e for e in s.events if e.kind == "item_not_in_table"]


# The same picture sent again (the resend item): the browser share sends its last picture again about once a second while the
# game's window does not change. In the stack, the newest line comes first.

def _gains(s):
    return next(h for h in s.running._helpers if isinstance(h, Gains))


@pytest.mark.parametrize("seconds", [1.0, 0.5])
def test_two_equal_lines_sent_again_are_told_once_each(seconds):
    s = Screen()
    s.frame()
    told = s.lines_at((EXP, 0.9), (EXP, 0.7), seconds=seconds)
    told += [g for _ in range(8) for g in s.again(seconds)]
    assert told == [(11, False)] * 2


@pytest.mark.parametrize("seconds", [1.0, 0.5])
def test_after_a_stand_still_only_what_is_new_is_told(seconds):
    for after in (0.15, 0.5):  # the game stood still too, or ran on while the picture did not change
        s = Screen()
        s.frame()
        s.lines_at((EXP, 0.9), (EXP, 0.7), seconds=seconds)
        for _ in range(8):
            s.again(seconds)
        assert s.lines_at((MESOS, 0.95), (EXP, 0.9 - after), (EXP, 0.7 - after), seconds=seconds) == [(53,)]


def test_a_single_line_sent_again_is_told_once_and_the_same_text_new_on_top_once_more():
    s = Screen()
    s.frame()
    told = s.lines_at((EXP, 0.9), seconds=1.0) + [g for _ in range(8) for g in s.again(1.0)]
    assert told == [(11, False)]
    assert s.lines_at((EXP, 0.95), (EXP, 0.6), seconds=1.0) == [(11, False)]


def test_an_item_sent_again_is_no_second_reading():
    """An item the table lacks needs two readings, and the same picture once more is none."""
    unknown, s = GainLine("item", 1, "Strange Potion", "Use"), Screen()

    def told():
        return len([e for e in s.events if e.kind == "item_not_in_table"])

    s.frame()
    s.lines_at((unknown, 0.8), seconds=0.5)
    for _ in range(8):
        s.again(0.5)
    assert told() == 0
    s.lines_at((unknown, 0.7), seconds=0.5)
    assert told() == 1
    s.lines_at((unknown, 0.6), seconds=0.5)
    assert told() == 1


def test_a_long_stand_still_tells_nothing_and_keeps_nothing_more():
    s = Screen()
    s.frame()
    assert s.lines_at((MESOS, 0.9), (EXP, 0.8), (EXP, 0.6), seconds=0.5) == [(11, False), (11, False), (53,)]
    helper = _gains(s)
    assert [g for _ in range(60) for g in s.again(1.0)] == []
    assert (len(helper._lines), len(helper._told), len(helper._item)) == (6, 6, 6)
    assert s.lines_at((EXP, 0.95), (MESOS, 0.75), (EXP, 0.65), seconds=0.5) == [(11, False)]
    assert [s.frame(seconds=0.5) for _ in range(6)] == [[]] * 6


def test_an_empty_message_area_is_left_as_today():
    """With no line read, nothing stands still: a line kept while it could not be read goes once it has faded."""
    s = Screen()
    s.frame()
    s.lines_at((EXP, 0.9), seconds=0.5)
    s.lines_at((EXP, 0.4), seconds=0.5)  # unread
    helper = _gains(s)
    assert helper._lines[0] is not None
    for _ in range(12):
        s.again(0.5)
    assert helper._lines[0] is None


def test_a_stint_that_starts_during_a_stand_still_starts_afresh():
    """As today: the lines there when a stint starts are not told, and a new one after is."""
    class Seen:
        def __init__(self, lines, at):
            self.value, self.read_at, self.visible = lines + (None,) * (6 - len(lines)), at, True

    class Started:
        kind = "stint_started"

    helper, told = Gains(), []
    emit = lambda kind, **v: told.append((kind, v.get("amount")))
    lines = (replace(EXP, strength=0.9), replace(EXP, strength=0.7))
    helper.on_observation([], {"gain_lines": Seen((), 0.0)}, emit)
    helper.on_observation([], {"gain_lines": Seen(lines, 1.0)}, emit)
    helper.on_observation([], {"gain_lines": Seen(lines, 2.0)}, emit)
    helper.on_observation([Started()], {"gain_lines": Seen(lines, 3.0)}, emit)
    helper.on_observation([], {"gain_lines": Seen(lines, 4.0)}, emit)
    assert told == [("exp_received", 11)] * 2
    helper.on_observation([], {"gain_lines": Seen((replace(MESOS, strength=0.95), replace(EXP, strength=0.75),
                                                   replace(EXP, strength=0.55)), 4.5)}, emit)
    assert told[2:] == [("mesos_gained", 53)]


def test_an_identity_check_during_a_stand_still_changes_nothing():
    """The same reading with the same time (read again, as for an identity check) is passed over, as today."""
    s = Screen()
    s.frame()
    s.lines_at((EXP, 0.9), seconds=1.0)
    s.again(1.0)
    helper = _gains(s)
    before = (list(helper._lines), helper._time)
    told = s.running.run(s.time, [])
    assert [e for e in told if e.kind in KINDS] == [] and (list(helper._lines), helper._time) == before


# How fast the lines fade (the item on messages told twice). The strengths are from the recordings named, and the stack's newest line comes first.

def _fading(speed, line=EXP, pictures=4, seconds=0.25):
    """A screen on which one line has been told and fades by `speed` a second, so that the helper knows the speed."""
    s = Screen()
    s.frame()
    for i in range(pictures):
        s.lines_at((line, 0.98 - speed * seconds * i), seconds=seconds)
    s.events.clear()
    return s


def test_a_weak_line_that_looks_brighter_is_not_told_again():
    """`auto-new-level-digit-20261206-003202` at 7.42 s: 39 EXP were counted twice."""
    s = Screen()
    s.frame()
    exp = GainLine("exp", 39)
    assert s.lines_at((exp, 0.969), seconds=0.33) == [(39, False)]
    for strength in (0.906, 0.849, 0.796, 0.745, 0.686, 0.643, 0.580, 0.635, 0.596):
        assert s.lines_at((exp, strength), seconds=0.34) == []


def test_four_lines_of_which_one_looks_brighter_are_not_told_again():
    """`auto-level-up-20261206-012118` at 1.05 s: an item, the mesos and two EXP messages were counted again."""
    s, banana, exp, mesos = Screen(), GainLine("item", 1, "Lupin's Banana", "Etc"), GainLine("exp", 75), GainLine("mesos", 72)
    s.lines_at((exp, 0.945), (exp, 0.835), (mesos, 0.702), seconds=0.35)
    assert len(s.lines_at((banana, 0.98), (exp, 0.882), (exp, 0.729), (mesos, 0.569), seconds=0.35)) == 1
    assert s.lines_at((banana, 0.949), (exp, 0.863), (exp, 0.725), (mesos, 0.557), seconds=0.35) == []
    assert s.lines_at((banana, 0.898), (exp, 0.808), (exp, 0.698), (mesos, 0.588), seconds=0.35) == []


def test_equal_lines_that_stop_fading_in_fast_play_are_new():
    """`party-exp-missed` at 15.15 s: the pair before could not be read over bright ground, and 14 EXP were lost."""
    party, exp, before = GainLine("party_exp", 3), GainLine("exp", 11), GainLine("exp", 20)
    s = _fading(0.75, before)
    assert s.lines_at((party, 0.847), (exp, 0.820)) == [(11, False), (3, True)]
    assert s.lines_at((party, 0.855), (exp, 0.831)) == [(11, False), (3, True)]


def test_equal_lines_that_hardly_fade_in_slow_play_are_not_new():
    s = _fading(0.15, GainLine("exp", 20))
    assert len(s.lines_at((PARTY, 0.847), (EXP, 0.820))) == 2
    assert s.lines_at((PARTY, 0.845), (EXP, 0.818)) == []


def test_six_different_lines_that_hardly_fade_for_one_picture_are_not_told_again():
    """`gameplay-2026-12-03` at 105.65 s: the game stood nearly still for a moment."""
    six = (GainLine("party_exp", 3), GainLine("exp", 9), GainLine("party_exp", 5), GainLine("exp", 17), GainLine("mesos", 45), POTION)
    s = Screen()
    s.frame()
    assert len(s.lines_at(*((line, 0.949) for line in six))) == 6
    assert s.lines_at(*((line, 0.780) for line in six)) == []
    assert s.lines_at(*((line, 0.765) for line in six), seconds=0.33) == []


def test_a_new_line_may_have_faded_by_more_than_one_in_a_second():
    """`auto-level-up-20261205-121803` at 5.35 s: a new pair at 0.569 and 0.592 was lost."""
    eight, seven = GainLine("exp", 8), GainLine("exp", 7)
    s = Screen()
    s.frame()
    assert len(s.lines_at((PARTY, 0.769), (eight, 0.796), (PARTY, 0.698), (eight, 0.706), (MESOS, 0.702), (GainLine("party_exp", 5), 0.612), seconds=0.35)) == 6
    assert s.lines_at((PARTY, 0.569), (seven, 0.592), seconds=0.34) == [(7, False), (2, True)]


def test_a_strong_line_that_looks_brighter_is_a_new_one():
    """Three equal messages, the third just come: the line below it faded as it should, so only the newest line's strength shows that it is new."""
    s = _fading(0.8, GainLine("exp", 20))
    assert s.lines_at((EXP, 0.800), (EXP, 0.700)) == [(EXP.amount, False)] * 2
    assert s.lines_at((EXP, 0.835), (EXP, 0.600)) == [(EXP.amount, False)]


def test_a_stint_that_starts_forgets_how_fast_the_lines_faded():
    helper = next(h for h in _fading(0.75).running._helpers if isinstance(h, Gains))
    fresh = Gains()
    assert helper._speed != fresh._speed
    helper._start()
    assert helper._speed == fresh._speed


def test_messages_from_while_nobody_needed_them_are_told_to_nobody():
    """The status bar and the messages are given to the state as the engine gives them (`Engine._need`)."""
    def frame(s, *new, needed=True):
        s.time += 0.25
        s.lines = [[line, strength - s.fade] for line, strength in s.lines if strength - s.fade > 0]
        s.lines = ([[line, 0.98] for line in reversed(new)] + s.lines)[:6]
        seen = tuple([replace(line, strength=strength) if strength >= 0.45 else None for line, strength in s.lines] + [None] * (6 - len(s.lines)))
        values = {n: Reading.of(v) for n, v in START.items()} | {"gain_lines": Reading.of(seen) if needed else Reading.none("not_needed")}
        events = s.state.observe(s.time, WINDOW, values, unneeded=frozenset() if needed else frozenset({"gain_lines", "gain_unread"}))
        return [tuple(e.data.values()) for e in events + s.running.run(s.time, events) if e.kind in KINDS]

    s = Screen()
    assert frame(s) == [] and frame(s, EXP) == [(11, False)]
    assert [frame(s, *new, needed=False) for new in ((), (MESOS,), (POTION, PARTY))] == [[]] * 3
    assert frame(s) == []  # three of them are still on the screen
    assert frame(s, EXP) == [(11, False)] and frame(s) == []  # the next one, once
