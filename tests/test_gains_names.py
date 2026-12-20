"""Following gain messages by the names of their items: two different items are two messages, and one message is one even when a letter
was misread or its name is shown shortened."""

from __future__ import annotations

import numpy as np
import pytest

import leafpeek
from leafpeek import extend
from leafpeek.builtin import gain_messages
from leafpeek.builtin.gain_messages import GainLine, alike
from leafpeek.engine.inputs import Observation
from leafpeek.helpers import Helper
from leafpeek.tables import items
from test_gains import POTION, Screen
from test_status_bar import frame_with

PIE = GainLine("item", 1, "Pie Flour", "Etc")
TOLD_POTION, TOLD_PIE = ("Orange Potion", 1, "Use", 2000001, [2000001]), "Pie Flour"


def item(name, category):
    return GainLine("item", 1, name, category)


@pytest.mark.parametrize("font_set", ["crossover", "windows"])
@pytest.mark.parametrize("one, other, category, same", [
    ("Orange Potion", "Orange Potion", "Use", True),
    ("Orange Potlon", "Orange Potion", "Use", True),  # a misread letter
    ("Brohze Aroa Bo...", "Bronze Aroa Bo...", "Equip", True),
    ("Orange Potxon", "Orange Potion", "Use", False),  # no light makes an i an x
    ("Orange Potlonn", "Orange Potion", "Use", False),  # another length
    ("Pie Flour", "Orange Potion", "Use", False),
    ("Pie Flour", "Pumpkin Piece", "Etc", False),
    ("Horny Mushroo...", "Horny Mushroom Cap", "Etc", True),  # shortened and whole
    ("Horny Mushr...", "Horny Mushroo...", "Etc", True),
    ("Brohze Aroa Bo...", "Bronze Aroa Boots", "Equip", True),  # shortened and misread
    ("Horny Mushroo...", "Pumpkin Piece", "Etc", False),
    ("Blue lnky Shirt", "Blue Inky Shirt", "Equip", True),  # a capital I and an l look the same
    ("Hat HP Scroll: Lesser", "Hat MP Scroll: Lesser", "Use", False),  # two items one letter apart
    ("Mint Snow O...", "Mint Snow C...", "Equip", False),  # two items, though light could make the C an O
])
def test_which_names_are_alike(font_set, one, other, category, same):
    with extend._reading_as(False, font_set):
        assert alike(item(one, category), item(other, category)) is same
        assert alike(item(other, category), item(one, category)) is same


@pytest.mark.parametrize("font_set, same", [("crossover", True), ("windows", False)])
def test_a_letter_misread_twice_is_alike_when_one_letter_can_give_both(font_set, same):
    """An i lit up can read as an l, and on the Mac as a j too; on Windows a j is one column wider, so it cannot."""
    with extend._reading_as(False, font_set):
        assert alike(item("Orange Potlon", "Use"), item("Orange Potjon", "Use")) is same


def test_two_names_the_table_has_are_never_alike_though_light_could_change_one_into_the_other(monkeypatch):
    monkeypatch.setattr(gain_messages.items, "known", lambda shown, category=None: shown in ("Orange Potion", "Orange Potlon"))
    assert not alike(item("Orange Potlon", "Use"), item("Orange Potion", "Use"))


def test_items_of_two_categories_are_not_alike():
    assert not alike(item("Orange Potion", "Use"), item("Orange Potion", "Etc"))
    assert alike(item("Fire Boar's Tooth", "Equlp"), item("Fire Boar's Tooth", "Equip"))  # its category misread


def names(told):
    return [each[0] for each in told]


def test_another_item_picked_up_while_the_first_is_out_of_sight_is_a_message_of_its_own():
    """As in pictures 526 to 528 of `gameplay-2026-12-03`: the second item's line was taken for the first's, and both were lost."""
    s = Screen()
    s.frame()
    assert names(s.frame(POTION, new_at=0.94)) == ["Orange Potion"]
    assert names(s.frame(PIE, new_at=0.85, unread=[1])) == ["Pie Flour"]
    assert s.frame() == []
    assert s.frame() == []


def test_another_item_is_told_though_the_one_before_it_was_told_and_is_out_of_sight():
    s = Screen()
    s.frame()
    assert s.frame(POTION) == [TOLD_POTION]
    assert names(s.frame(PIE, unread=[1])) == ["Pie Flour"]
    assert s.frame() == []


@pytest.mark.parametrize("readings", [("Orange Potlon", "Orange Potion", "Orange Potion", "Orange Potion"),
                                      ("Orange Potion", "Orange Potion", "Orange Potlon", "Orange Potion"),
                                      ("Orange Potion", "Orange Potlon", "Orange Potion", "Orange Potion")])
def test_one_message_with_a_misread_letter_is_told_once(readings):
    s = Screen()
    s.frame()
    told = s.frame(item(readings[0], "Use"), new_at=0.94)
    for reading in readings[1:]:
        s.lines[0][0] = item(reading, "Use")
        told += s.frame()
    assert told == [TOLD_POTION]
    assert not [e for e in s.events if e.kind == "item_not_in_table"]


@pytest.mark.parametrize("first, second", [("Horny Mushroo...", "Horny Mushroom Cap"), ("Horny Mushroom Cap", "Horny Mushroo...")])
def test_one_message_read_shortened_and_whole_is_told_once(first, second):
    s = Screen()
    s.frame()
    assert names(s.frame(item(first, "Etc"))) == ["Horny Mushroom Cap"]
    s.lines[0][0] = item(second, "Etc")
    assert s.frame() == s.frame() == []


def test_two_items_one_letter_apart_are_two_messages():
    hp, mp = item("Hat HP Scroll: Lesser", "Use"), item("Hat MP Scroll: Lesser", "Use")
    assert items.known(hp.item, "Use") and items.known(mp.item, "Use")
    s = Screen()
    s.frame()
    assert names(s.frame(hp)) == [hp.item]
    assert names(s.frame(mp, unread=[1])) == [mp.item]
    assert s.frame() == []


@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_the_helpers_run_with_the_letters_of_the_picture(font_set):
    seen = []

    class Asks(Helper):
        name, produces = "asks", {}

        def on_observation(self, events, state, emit):
            seen.append(extend.font_set())

    engine = leafpeek.Engine(frames=leafpeek.PushInput(clock=lambda: 0.0), helpers=[Asks], font_set=font_set)
    frame = frame_with("level-41")
    engine.process(Observation(0.0, frame.window, np.array(frame.pixels), None))
    assert seen == [font_set] and extend.font_set() == "crossover"
