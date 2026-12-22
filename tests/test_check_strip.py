"""The check strip: true full-size pixels of the picture's lowest rows, now and then, which show whether the sender halves as LeafPeek does
(work item 2026-12-20-server-part-6a-sending-less-the-python, criterion 7)."""

from __future__ import annotations

import logging

import cv2
import numpy as np
import pytest

from chrome_like import SENDERS, STARTS, moved
from leafpeek.builtin.status_bar import EXTENSION, StatusBar
from leafpeek.engine import analysis
from leafpeek.engine.analysis import analyse, decided_start
from leafpeek.engine.asking import AGREES, NORMAL_SIZE, UNDECIDED, check_strip
from leafpeek.extend import PanelPlace
from parts_pictures import WITH_A_PLAYER_SHOP, scene
from parts_sender import halve, png_of, strip_of
from test_host_process_less import Through, problem, through  # noqa: F401 - `through` is a fixture
from test_parts_reading import doubled
from test_status_bar import doubled_over_a_map, frame_with

BLACK = (100, 160)  # rows of a black bar under which the status bar is above the strip
MAP = doubled_over_a_map("level-42")


def drawn(start=(0, 0), black=0, odd=False, sender="windows"):
    """A doubled interface over a map whose blocks begin there, above a black bar of so many rows, as a browser sends it (or exactly)."""
    down, across = start
    full = np.pad(MAP, ((down, black), (across, 1 if odd else 0), (0, 0)))
    full[full.shape[0] - black:] = 0
    if sender is not None:  # only the lowest rows matter here, and the whole would take long
        top = (full.shape[0] - 400) // 2 * 2
        full[top:] = SENDERS[sender](full[top:])
    return full


def start_in(full):
    """What the engine decides on the whole picture."""
    areas = {}
    analyse(full, [EXTENSION], areas)
    area = areas["level_badge"]
    return (area.down, area.across) if area.scale == 2 else None, area.exact


def checked(full, start, exact, change=None):
    held = halve(full, start, exact)
    if change is not None:
        held = held.copy()
        held[change] ^= 1
    return check_strip(strip_of(full), held, start, exact, (full.shape[1], full.shape[0]))


# --- The one decision, that the engine makes on whole pictures too

@pytest.mark.parametrize("full", [lambda: MAP, lambda: drawn((1, 0)), lambda: drawn((1, 1), 64, True), lambda: frame_with("level-41", 2560, 1440).pixels,
                                  lambda: scene(WITH_A_PLAYER_SHOP), lambda: np.zeros((1440, 2560, 3), np.uint8), lambda: np.zeros((3, 3, 3), np.uint8)],
                         ids=["exact", "a row off", "over a black bar", "normal size, tall", "normal size", "black", "tiny"])
def test_the_decision_is_the_engine_s(full):
    full = full()
    found = decided_start(full, StatusBar())
    areas = {}
    analyse(full, [EXTENSION], areas)
    if areas:
        assert (found.start, found.exact) == start_in(full)
    else:
        assert found.start is None and not found.exact
    assert np.array_equal(found.pixels, halve(full, found.start, found.exact))


def test_no_double_is_looked_for_in_a_low_picture_or_one_at_normal_size(monkeypatch):
    low = drawn()[60:]
    assert low.shape[0] < 1440 and decided_start(low, StatusBar()).start is None
    monkeypatch.setattr(analysis, "_doubled", None)
    found = decided_start(frame_with("level-41", 2560, 1440).pixels, StatusBar())
    assert isinstance(found.bar, PanelPlace)  # and so it is not looked for a second time


# --- A right strip changes nothing

@pytest.mark.parametrize("odd", [False, True], ids=["even", "odd"])
@pytest.mark.parametrize("black", [0, 64])
@pytest.mark.parametrize("start", STARTS)
def test_a_right_strip_agrees(start, black, odd):
    full = drawn(start, black, odd)
    assert start_in(full) == (start, False)
    assert checked(full, start, False) == AGREES


@pytest.mark.parametrize("sender", ["mac", "windows"])
def test_a_right_strip_agrees_whatever_system_the_browser_runs_on(sender):
    assert checked(drawn((1, 0), sender=sender), (1, 0), False) == AGREES


def test_a_right_strip_of_an_exact_double_agrees():
    assert start_in(MAP) == ((0, 0), True) and checked(MAP, (0, 0), True) == AGREES


# --- One without a status bar decides nothing about the start

@pytest.mark.parametrize("black", BLACK)
@pytest.mark.parametrize("start", STARTS)
def test_above_a_high_black_bar_only_the_pixels_are_compared(start, black):
    full = drawn(start, black)
    assert start_in(full) == (start, False)
    assert checked(full, start, False) == UNDECIDED
    assert checked(full, start, False, np.s_[-3, 500]) not in (AGREES, UNDECIDED)


def test_a_status_bar_that_lies_in_the_strip_without_all_the_pixels_around_it_does_not_count():
    full = drawn((1, 1), 72)  # its badge begins 8 rows below the strip's first one
    assert start_in(full) == ((1, 1), False) and checked(full, (1, 1), False) == UNDECIDED


@pytest.mark.parametrize("ground", ["black", "white", "a map"])
def test_a_loading_screen_decides_nothing(ground):
    full = np.full((1440, 2560, 3), 255 if ground == "white" else 0, np.uint8)
    if ground == "a map":
        full[:] = np.random.default_rng(3).integers(0, 255, full.shape, np.uint8)
    for start in STARTS:
        assert checked(full, start, False) == UNDECIDED
    assert checked(full, (0, 0), True) == UNDECIDED


# --- What is wrong is noticed

@pytest.mark.parametrize("start", STARTS)
def test_halving_from_another_start_is_noticed(start):
    """The held pixels are what such halving gives, so only the decision tells."""
    full = drawn(start)
    for other in set(STARTS) - {start}:
        assert checked(full, other, False) not in (AGREES, UNDECIDED)


def test_averaging_an_exact_double_and_halving_a_normal_size_are_noticed():
    """An interface at normal size has a verdict of its own: the sender halved right, as it was told to, and the player has changed the size since."""
    assert checked(MAP, (0, 0), False) not in (AGREES, UNDECIDED)
    assert checked(drawn(), (0, 0), True) not in (AGREES, UNDECIDED)
    for exact in (False, True):
        assert checked(frame_with("level-41", 2560, 1440).pixels, (0, 0), exact) == NORMAL_SIZE


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("odd", [False, True], ids=["even", "odd"])
def test_one_other_pixel_anywhere_in_it_is_noticed_and_none_beside_it(start, odd):
    full = drawn(start, odd=odd)
    (down, across), (height, width) = start, full.shape[:2]
    left = (width - 1584) // 2
    top, first = -(-(height - 128 - down) // 2), -(-(left - across) // 2)  # the first blocks wholly in it
    last, end = (height - down) // 2 - 1, (left + 1584 - across) // 2 - 1
    for at in ((top, first), (top, end), (last, first), (last, end)):
        assert checked(full, start, False, at) not in (AGREES, UNDECIDED), at
    for at in ((top - 1, first), (top, first - 1), (top, end + 1)):
        assert checked(full, start, False, at) == AGREES, at


def test_a_strip_of_a_small_picture_is_all_of_its_columns():
    full = np.random.default_rng(5).integers(0, 255, (1441, 1001, 3), np.uint8)
    for start in STARTS:
        assert checked(full, start, False) == UNDECIDED
        assert checked(full, start, False, (-1, 0)) != UNDECIDED and checked(full, start, False, (-1, -1)) != UNDECIDED


# --- Through the process

@pytest.fixture
def reads():
    found = Through()
    found.picture = doubled(scene(WITH_A_PLAYER_SHOP))
    found.show(found.picture, "P")
    return found


def send(reads, strip, held=None):
    """The next whole with this strip, right after a `P`; the answers."""
    reads.sender.start, reads.sender.exact, reads.now = (0, 0), True, reads.now + 0.5
    small = halve(reads.picture, (0, 0), True) if held is None else held
    content = reads.sender.first(small, strip) if reads.sender.held.shape != small.shape else reads.sender.next(small, strip=strip)
    return reads.say(b"H", content)


def test_a_right_strip_is_taken_with_its_whole(reads, caplog):
    for _ in range(2):  # a first whole, and one that builds on it
        assert send(reads, png_of(strip_of(reads.picture))) == []
        seen = reads.read()
        assert seen.parts.places is None and reads.value("exp")[1:] == (reads.now, True)
    assert reads.asked["scale"] == 2 and reads.asked["wish"] is None and not caplog.records


def test_a_strip_that_decides_nothing_is_taken_too(reads, caplog):
    reads.picture = doubled(scene(("minimap",)))
    assert send(reads, png_of(strip_of(reads.picture))) == []
    reads.read()
    assert reads.asked["scale"] == 2 and not caplog.records


def test_a_wrong_strip_ends_the_halving_for_good(reads, caplog):
    strip = strip_of(reads.picture).copy()
    strip[-2, 700] ^= 255  # one of the pixels that halving an exact double takes
    before = reads.value("exp")
    assert "check strip" in problem(send(reads, png_of(strip)))
    assert reads.frames._waiting.empty() and reads.value("exp") == before  # nothing known to be wrong is read
    reads.look()
    assert (reads.asked["scale"], reads.asked["bar"], reads.asked["places"], reads.asked["wish"]["for"]) == (None, None, [], "P")
    reads.show(reads.picture, "P")
    assert reads.value("exp")[1:] == (reads.now, True) and (reads.asked["scale"], reads.asked["wish"]) == (None, None)
    assert "full-size picture" in problem(send(reads, png_of(strip_of(reads.picture))))
    (record,) = [one for one in caplog.records if one.levelno >= logging.WARNING]
    assert "only full-size pictures" in record.getMessage()


@pytest.mark.parametrize("wrong", ["no PNG", "damaged", "another size", "something after it"])
def test_a_strip_that_cannot_be_read_is_refused_before_the_picture_and_says_nothing_of_the_halving(wrong, reads, caplog, monkeypatch):
    good = png_of(strip_of(reads.picture))
    strip = {"no PNG": b"GIF89a", "damaged": good[:200] + b"x" + good[201:], "another size": png_of(strip_of(reads.picture)[1:]), "something after it": good + b"x"}[wrong]
    taken = []
    monkeypatch.setattr(reads.process._held, "take", lambda *given: taken.append(given))
    assert "check strip" in problem(send(reads, strip)) and not taken
    reads.look()
    assert reads.asked["scale"] == 2 and reads.asked["wish"]["for"] == "first" and not caplog.records


@pytest.mark.parametrize("wrong", ["cannot be read", "other pixels", "normal size"])
def test_a_picture_whose_strip_was_refused_is_new_when_it_is_sent_again(wrong, reads):
    """The engine never saw it, so its number says nothing yet."""
    if wrong == "normal size":
        reads.picture = NORMAL
    strip = strip_of(reads.picture).copy()
    if wrong == "other pixels":
        strip[-2, 700] ^= 255
    said = problem(send(reads, b"GIF89a" if wrong == "cannot be read" else png_of(strip)))
    assert wrong.replace("cannot be read", "cannot be used") in said and reads.frames._waiting.empty()
    reads.look()
    assert not reads.show(reads.picture, "P", again=True).again
    assert reads.show(reads.picture, "P", again=True).again  # now it was seen


# --- The player changes the interface's size in a window that keeps its own

NORMAL = scene(WITH_A_PLAYER_SHOP, size=(2560, 1440))


def warnings(caplog):
    return [one for one in caplog.records if one.levelno >= logging.WARNING]


def resized(reads):
    """The interface is now at normal size, and the sender, which still halves, sends a strip. The answer's problem."""
    reads.picture, doubled_one = NORMAL, reads.picture
    said = problem(send(reads, png_of(strip_of(NORMAL))))
    reads.picture = doubled_one
    reads.look()
    return said


def test_an_interface_that_goes_to_normal_size_and_back_goes_on_being_sent_less(reads, caplog):
    before = reads.value("exp")
    assert "normal size" in resized(reads)
    assert reads.frames._waiting.empty() and reads.value("exp") == before
    assert (reads.asked["scale"], reads.asked["bar"], reads.asked["places"], reads.asked["wish"]["for"]) == (None, None, [], "P")
    reads.show(NORMAL, "P")
    assert (reads.asked["scale"], reads.asked["bar"], reads.asked["wish"]) == (1, None, None)
    for way in ("whole", "part"):
        assert reads.show(NORMAL, way).parts.start is None and reads.value("exp")[1:] == (reads.now, True)
    for _ in range(12):  # doubled again: no strip is sent at normal size, so the status bar that stays away tells it
        if reads.asked["wish"] is not None and reads.asked["wish"]["for"] == "P":
            break
        reads.show(reads.picture, "whole")
        assert not reads.value("exp")[2]
    reads.show(reads.picture, "P")
    assert reads.asked["scale"] == 2 and reads.asked["wish"] is None
    assert send(reads, png_of(strip_of(reads.picture))) == []
    reads.read()
    assert reads.value("exp")[1:] == (reads.now, True)
    assert "normal size" in resized(reads)  # and to normal size once more
    reads.show(NORMAL, "P")
    assert reads.asked["scale"] == 1 and not warnings(caplog)


def test_strips_and_full_size_pictures_that_never_go_together_end_the_halving(reads, caplog):
    """A sender whose full-size pictures show a doubled interface and whose strips do not: it is asked for two full-size pictures, and no more."""
    resized(reads)
    reads.show(reads.picture, "P")
    assert reads.asked["scale"] == 2 and not warnings(caplog)
    resized(reads)
    assert (reads.asked["scale"], reads.asked["wish"]["for"]) == (None, "P") and len(warnings(caplog)) == 1
    for _ in range(3):
        reads.show(reads.picture, "P")
        assert (reads.asked["scale"], reads.asked["wish"]) == (None, None)


def test_a_right_strip_in_between_lets_the_interface_change_again(reads, caplog):
    """The player went back before the full-size picture was sent."""
    for _ in range(3):
        assert "normal size" in resized(reads)
        reads.show(reads.picture, "P")
        assert send(reads, png_of(strip_of(reads.picture))) == []
        reads.read()
    assert reads.asked["scale"] == 2 and not warnings(caplog)


def test_a_strip_that_decides_nothing_in_between_does_not(reads):
    resized(reads)
    reads.show(reads.picture, "P")
    doubled_one, reads.picture = reads.picture, doubled(scene(("minimap",)))
    assert send(reads, png_of(strip_of(reads.picture))) == []
    reads.read()
    reads.picture = doubled_one
    resized(reads)
    reads.show(reads.picture, "P")
    assert reads.asked["scale"] is None


def test_other_pixels_end_the_halving_also_when_the_interface_is_at_normal_size(reads):
    reads.picture = NORMAL
    strip = strip_of(NORMAL).copy()
    strip[-2, 700] ^= 255
    assert "other pixels" in problem(send(reads, png_of(strip)))
    reads.show(NORMAL, "P")
    assert reads.asked["scale"] is None


def test_a_picture_that_waited_since_before_the_change_does_not_bring_the_old_size_back(reads, caplog):
    reads.now += 0.5
    reads.hand_over(reads.picture, "P")  # still doubled, and not read yet
    resized(reads)
    reads.read()
    assert reads.look() is None and reads.asked["scale"] is None
    reads.show(NORMAL, "P")
    assert reads.asked["scale"] == 1 and not warnings(caplog)
