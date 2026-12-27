"""Which of two slots, one above the other, the mouse is on, told by the pointer's hand in the game's own pictures (docs/items.md, "Pictures that
several items share"). A description's line with the item's maker is not read, so the description alone leaves two places for the mouse."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest
from conftest import make_window
from party_quest import AT, OWNER, bare, described_at, put, slot_at, with_hand
from test_equipment_numbers import CROPS_BY_NAME, corner, frame
from test_inventory import BAR, with_bar
from test_learning import made

from leafpeek.builtin import descriptions, inventory, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.inputs import Observation
from leafpeek.engine.learning import Learner
from leafpeek.engine.loop import Engine
from leafpeek.extend import Reading
from leafpeek.tables.seen import SeenItems

NAME = "Bone Helm"
HELM, OTHER = made(3), made(4)
UPPER, LOWER = 7, 12
TINT = (90, 45, 45)


def bag(tab="equip", bar=None, **things):
    """`bag(s7=HELM)`: the Equip tab with these pictures in its slots. `bar`: the name of another scroll bar (`with_bar`)."""
    pixels = np.pad(bare(tab), ((0, 360), (0, 860), (0, 0)))
    if bar is not None:
        x, y = AT[0] + BAR.x, AT[1] + BAR.y
        pixels[y:y + BAR.height, x:x + BAR.width] = with_bar(bar, AT)[y:y + BAR.height, x:x + BAR.width]
    for place, picture in things.items():
        pixels = put(pixels, int(place[1:]), picture)
    return pixels


def at(number, across=16, down=12):
    x, y = slot_at(number)
    return x + across, y + down


def described(pixels, mouse, maker=False, art=HELM):
    """With the recorded description of a Bone Helm, which shows `art` as the item, where the game puts it for a mouse that points here."""
    crop, (x, y) = CROPS_BY_NAME[NAME], corner(CROPS_BY_NAME[NAME])
    box = frame(crop)[y:y + 260, x:x + descriptions.WIDTH].copy()
    box[20:84, 4:68] = np.where((art == slots.EMPTY).all(-1, keepdims=True), np.uint8(TINT), art).repeat(2, 0).repeat(2, 1)
    (left, top), pixels = described_at(mouse), pixels.copy()
    top += OWNER if maker else 0
    pixels[top - 13 - (OWNER if maker else 0):top, left:left + box.shape[1]] = TINT
    pixels[top:top + len(box), left:left + box.shape[1]] = box
    return pixels


class Play:
    def __init__(self, folder):
        self.learner, self.number = Learner(SeenItems(folder)), 0
        for name in (NAME, "Odd Helm"):  # two items have this picture, so it gives no name by itself: only the mouse does
            self.learner.seen.picture(slots.fingerprint(HELM), HELM, name)

    def look(self, pixels, times=1, **given):
        """The names in the upper and the lower slot after so many pictures of this, which differ in one pixel of the game's world: it never
        stands still. `given`: for `Learner.complete`."""
        areas = {}
        readings = analyse(pixels, [inventory.EXTENSION, descriptions.EXTENSION], areas, font_set="windows")
        for _ in range(times):
            self.shown = pixels.copy()
            self.shown[-1, -1] = self.number = (self.number + 1) % 256
            done, _ = self.learner.complete(self.shown, readings, areas, **given)
        found = done["inventory"].value.slots
        self.readings, self.areas = readings, areas
        return found[UPPER].name, found[LOWER].name

    def repeat(self, again):
        """The names after the last picture once more: only the same, or said to be `again` by its sender, whose word counts for itself."""
        shown = self.shown.copy()
        if again:
            shown[-1, -1] = self.number = self.number + 1
        done, _ = self.learner.complete(shown, self.readings, self.areas, again=again)
        found = done["inventory"].value.slots
        return found[UPPER].name, found[LOWER].name

    def point(self, pixels, mouse, times=3, form="open", **more):
        return self.look(with_hand(described(pixels, mouse, **more), mouse, form), times)


@pytest.fixture
def play(tmp_path):
    return Play(tmp_path)


@pytest.mark.parametrize("form", sorted(descriptions.TIPS))
@pytest.mark.parametrize("down", [6, 16, 26])
@pytest.mark.parametrize("hand_first", [False, True])
def test_with_a_maker_s_line_the_upper_slot_is_named_above_another_item(play, form, down, hand_first):
    pixels, mouse = bag(s7=HELM, s12=OTHER), at(UPPER, 8, down)
    play.look(pixels)
    if hand_first:
        play.look(with_hand(pixels, mouse, form))
    assert play.point(pixels, mouse, form=form, maker=True) == (NAME, None)


@pytest.mark.parametrize("on, maker", [(UPPER, True), (LOWER, False)])
def test_of_two_that_look_the_same_the_one_under_the_mouse_is_named(play, on, maker):
    pixels = bag(s7=HELM, s12=HELM)
    play.look(pixels)
    found = play.point(pixels, at(on, 8), maker=maker)
    assert found == ((NAME, None) if on == UPPER else (None, NAME))


@pytest.mark.parametrize("before", [{}, {"s12": OTHER}], ids=["empty", "another item"])
@pytest.mark.parametrize("form", sorted(descriptions.TIPS))
def test_one_that_came_to_the_lower_slot_under_the_hand_does_not_name_the_upper(play, before, form):
    """The lower slot shows the item only from under the hand, and the upper one looks the same."""
    play.look(bag(s7=HELM, **before))
    pixels, mouse = bag(s7=HELM, s12=HELM), at(LOWER)
    play.look(with_hand(pixels, mouse, form))
    assert play.point(pixels, mouse, form=form, times=5) == (None, None)


def test_a_description_of_the_moment_before_the_hand_moved_up_names_nothing(play):
    """The hand has gone as far up as a maker's line is high, and the description still stands where it was. Once is chance, or the game's delay."""
    pixels = bag(s7=HELM, s12=HELM)
    play.look(pixels)
    for down in (12, 14, 16):  # the mouse is never at rest
        old = at(LOWER, 8, down)
        late = with_hand(described(pixels, old), (old[0], old[1] - OWNER))
        assert play.look(late) == (None, None)
        assert play.readings["equipment_numbers"].value[0].mouse is not None


def test_what_something_else_than_the_hand_covers_is_not_named(play):
    """Another window can lie over the slot, and the description belong to an item in that one."""
    pixels, mouse = bag(s7=HELM, s12=HELM), at(UPPER, 8)
    play.look(pixels)
    x, y = slot_at(UPPER)
    pixels[y:y + slots.SIZE, x + 24:x + 40] = 90
    assert play.point(pixels, mouse, maker=True, times=5) == (None, None)


@pytest.mark.parametrize("across, down, enough", [(12, 10, False), (5, 12, False), (4, 12, True)], ids=["nothing", "11 pixels", "13 pixels"])
def test_a_slot_of_which_the_hand_leaves_too_little_in_sight_is_not_named(play, across, down, enough):
    """Then nothing says that the item in it is the one described, and not one in a window over it, which has a pixel like the item's by chance."""
    small = np.full_like(HELM, slots.EMPTY)
    small[10:18, 14:22] = HELM[10:18, 14:22]
    for name in (NAME, "Odd Helm"):
        play.learner.seen.picture(slots.fingerprint(small), small, name)
    pixels, mouse = bag(s7=small, s12=small), at(UPPER, across, down)
    play.look(pixels)
    assert play.point(pixels, mouse, maker=True, art=small, times=5) == ((NAME, None) if enough else (None, None))


# ----------------------------------------------------------------------------------------- a list that changes under a resting mouse

BOTH = {"s7": HELM, "s12": HELM}
ON = pytest.mark.parametrize("on, maker", [(UPPER, True), (LOWER, False)], ids=["upper", "lower"])
WHERE = 31, 20  # in a slot: the description leaves two slots for the mouse, and the hand leaves enough of this one free to know its item without having seen it before


def only(on):
    """The names when this slot alone has one."""
    return (NAME, None) if on == UPPER else (None, NAME)


@ON
@pytest.mark.parametrize("changed", [{"s0": OTHER}, {"tab": "setup"}, {"bar": "middle"}], ids=["scrolled", "another tab", "the scroll bar alone"])
def test_the_description_of_before_the_list_changed_names_nothing_however_long_it_stays(play, on, maker, changed):
    """What lies under the mouse now only looks like the item described, and the game is late with the description."""
    mouse = at(on, *WHERE)
    play.look(bag(**BOTH))
    assert play.point(bag(**BOTH), mouse, maker=maker) == only(on)
    now = bag(**BOTH, **changed)
    for _ in range(6):
        assert play.point(now, mouse, 1, maker=maker) == (None, None)
    assert play.point(now, (mouse[0], mouse[1] + 1), maker=maker) == only(on)  # the mouse moved, and the description with it


@ON
def test_a_list_that_changed_while_the_description_came_names_nothing(play, on, maker):
    """Then the picture before has no description, and the list has changed beside the place where it hangs now."""
    play.look(bag(**BOTH))
    assert play.point(bag(s0=OTHER, **BOTH), at(on, *WHERE), 6, maker=maker) == (None, None)


@ON
def test_a_list_first_seen_with_its_description_names_nothing(play, on, maker):
    """Nobody knows whether it changed just now."""
    mouse = at(on, *WHERE)
    assert play.point(bag(**BOTH), mouse, 6, maker=maker) == (None, None)
    play.look(with_hand(bag(**BOTH), mouse))  # the description has gone for a moment
    assert play.point(bag(**BOTH), mouse, maker=maker) == only(on)


def test_the_name_comes_when_the_description_says_another_item_after_the_list_changed(play):
    """And the old one counts for nothing when it is read once more."""
    mouse, now = at(UPPER, 8, 20), bag(s0=OTHER, **BOTH)
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), mouse, maker=True)
    play.point(now, mouse, maker=True)
    described_now = play.readings["descriptions"].value

    def said(name, times):
        value = (replace(described_now[0], name=name), *described_now[1:])
        for _ in range(times):
            play.shown = play.shown.copy()
            play.shown[-1, -1] = play.number = play.number + 1
            slots_ = play.learner.complete(play.shown, play.readings | {"descriptions": Reading.of(value)}, play.areas)[0]["inventory"].value.slots
        return slots_[UPPER].name

    assert said("Odd Helm", 1) is None
    assert said("Odd Helm", 1) == "Odd Helm"
    assert said(NAME, 6) is None


@pytest.mark.parametrize("changed", [False, True], ids=["the same list", "another list"])
def test_after_a_description_that_did_not_read_the_name_comes_anew_when_the_list_is_the_same(play, changed):
    mouse, now = at(UPPER, 8, 20), bag(**BOTH, **({"s0": OTHER} if changed else {}))
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), mouse, maker=True)
    unread = {name: Reading.none("unreadable") for name in ("descriptions", "equipment_numbers")}
    play.learner.complete(with_hand(described(now, mouse, maker=True), mouse), play.readings | unread, play.areas)
    assert play.point(now, mouse, 2, maker=True) == (None, None)
    assert play.point(now, mouse, 4, maker=True) == ((None, None) if changed else (NAME, None))


def test_a_change_beside_the_mouse_is_seen_through_a_description_that_stays(play):
    """The slot right of the mouse's, where a description that has just come would lie, or could."""
    mouse = at(LOWER, *WHERE)
    play.look(bag(**BOTH))
    assert play.point(bag(**BOTH), mouse) == (None, NAME)
    assert play.point(bag(**BOTH, s13=OTHER), mouse, 6) == (None, None)


def test_the_mouse_can_come_back_to_where_it_was_when_the_list_changed(play):
    mouse, now = at(UPPER, 8, 20), bag(s0=OTHER, **BOTH)
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), mouse, maker=True)
    assert play.point(now, mouse, 6, maker=True) == (None, None)
    play.point(now, (mouse[0] + 2, mouse[1]), maker=True)
    assert play.point(now, mouse, maker=True) == (NAME, None)


def test_an_inventory_that_was_closed_for_a_moment_is_seen_for_the_first_time(play):
    mouse = at(UPPER, *WHERE)
    play.look(bag(**BOTH))
    assert play.point(bag(**BOTH), mouse, maker=True) == (NAME, None)
    play.learner.complete(play.shown, play.readings | {"inventory": Reading.none("not_open")}, play.areas)
    assert play.point(bag(**BOTH), mouse, 6, maker=True) == (None, None)


def test_a_hand_that_changes_its_form_at_rest_is_no_change_of_the_list(play):
    mouse = at(UPPER, 8, 20)
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), mouse, maker=True)
    assert play.point(bag(**BOTH), mouse, 1, form="pointing", maker=True) == (NAME, None)


# ------------------------------------------------------------------------------------------------------- pictures given once more


@pytest.mark.parametrize("again", [True, False], ids=["said to be the last one", "the same to the last pixel"])
def test_a_picture_given_again_is_no_new_look(play, again):
    """The hand went up as far as a maker's line is high, the description is late, and the game or its sender stalls."""
    pixels, old = bag(**BOTH), at(LOWER, 8, 12)
    play.look(pixels)
    assert play.look(with_hand(described(pixels, old), (old[0], old[1] - OWNER))) == (None, None)
    for _ in range(5):
        assert play.repeat(again) == (None, None)


@pytest.mark.parametrize("again", [True, False], ids=["said to be the last one", "the same to the last pixel"])
def test_a_picture_given_again_keeps_the_name_that_the_hand_gave(play, again):
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), at(UPPER, 8, 20), maker=True)
    for _ in range(3):
        assert play.repeat(again) == (NAME, None)


def test_a_description_that_stays_while_the_hand_moves_up_names_nothing_however_long(play):
    """The hand rests as far above the place it had as a maker's line is high, and the game goes on without moving the description."""
    pixels, old = bag(**BOTH), at(LOWER, 8, 12)
    play.look(pixels)
    assert play.point(pixels, old) == (None, NAME)
    for between in ((old[0], old[1] - 9), *[(old[0], old[1] - OWNER)] * 6):
        assert play.look(with_hand(described(pixels, old), between))[0] is None


def test_a_marker_that_runs_round_a_slot_is_no_change_of_the_list(play):
    mouse = at(UPPER, 8, 20)
    play.look(bag(**BOTH))
    play.point(bag(**BOTH), mouse, maker=True)
    x, y = slot_at(0)
    for step in range(4):
        pixels = bag(**BOTH)
        pixels[y, x + step:x + slots.SIZE:4] = pixels[y + step:y + slots.SIZE:4, x] = (0, 128, 255)
        assert play.point(pixels, mouse, 1, maker=True) == (NAME, None)


def test_the_engine_says_which_picture_was_sent_again(tmp_path, monkeypatch):
    engine, told = Engine(learn=tmp_path), []
    complete = engine._learner.complete
    monkeypatch.setattr(engine._learner, "complete", lambda *args: (told.append(args[3]), complete(*args))[1])
    pixels, window = bag(**BOTH), make_window()
    for time, again in enumerate((False, True)):
        engine.process(Observation(float(time), window, pixels, None, again=again))
    assert told == [False, True]
