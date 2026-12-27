"""Which of two slots, one above the other, the mouse is on, told by the pointer's hand in the game's own pictures (docs/items.md, "Pictures that
several items share"). A description's line with the item's maker is not read, so the description alone leaves two places for the mouse."""

from __future__ import annotations

import numpy as np
import pytest
from kept_pictures import cleared
from party_quest import OWNER, bare, described_at, put, slot_at, with_hand
from test_equipment_numbers import CROPS_BY_NAME, corner, frame
from test_learning import made

from leafpeek.builtin import descriptions, inventory, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.learning import Learner
from leafpeek.tables.seen import SeenItems

NAME = "Bone Helm"
HELM, OTHER = made(3), made(4)
UPPER, LOWER = 7, 12
TINT = (90, 45, 45)


def bag(**things):
    """`bag(s7=HELM)`: the Equip tab with these pictures in its slots."""
    pixels = np.pad(bare("equip"), ((0, 360), (0, 860), (0, 0)))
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
        self.learner = Learner(SeenItems(folder))
        for name in (NAME, "Odd Helm"):  # two items have this picture, so it gives no name by itself: only the mouse does
            self.learner.seen.picture(slots.fingerprint(HELM), HELM, name)

    def look(self, pixels, times=1):
        """The names in the upper and the lower slot after this picture came so many times."""
        areas = {}
        readings = analyse(pixels, [inventory.EXTENSION, descriptions.EXTENSION], areas, font_set="windows")
        for _ in range(times):
            done, _ = self.learner.complete(pixels, readings, areas)
        found = done["inventory"].value.slots
        self.readings = readings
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


def test_a_slot_of_which_the_hand_leaves_nothing_in_sight_is_not_named(play):
    """Then nothing says that the item in it is the one described, and not one in a window over it."""
    small = np.full_like(HELM, slots.EMPTY)
    small[10:18, 14:22] = HELM[10:18, 14:22]
    for name in (NAME, "Odd Helm"):
        play.learner.seen.picture(slots.fingerprint(small), small, name)
    pixels, mouse = bag(s7=small, s12=small), at(UPPER, 12, 10)
    play.look(pixels)
    assert play.point(pixels, mouse, maker=True, art=small, times=5) == (None, None)
