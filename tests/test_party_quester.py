"""Party Quester: which numbers it counts, when it is no longer sure of them, and what its card, its page and other programs get."""

from __future__ import annotations

import json

import pytest

from leafpeek.builtin.descriptions import Description
from leafpeek.builtin.inventory import Inventory, Slot, called
from leafpeek.host.plugins import plain
from leafpeek.plugin import Button, Event, Input, Section, State, Value
from leafpeek.plugins.party_quester import main
from leafpeek.plugins.party_quester.main import COUPON, DUST, PASS, PartyQuester
from leafpeek.tables import icons, items, maps

DIMLIT, FIRST, LAST_STAGE, TOWN = 80004400, 80000000, 80000400, maps.titled("Victoria Road", "Henesys")[0].id
POLLEN, D = "Glowing Pollen", "Glowing Dust"
ASK = "Open the Etc tab, point at your Glowing Dust and hold the mouse still"
AGAIN = "Not sure any more which is your Glowing Dust. Point at it again and hold the mouse still"
SAME = "Another item looks the same. Point at it too"
EDGE = "Move the inventory away from the edge, then point again"
MOVE_OFF = "Glowing Dust: open the Etc tab with the mouse off the inventory, so that its number can be read"
COVERED, UNKNOWN = Slot(covered=True), Slot(covered=False)


def looks_like(name, count):
    """A slot as its picture alone says it."""
    return called(Slot(), name, "etc", count)


def dust(count):
    return looks_like(D, count)


class Game:
    """The game's Etc tab, a picture every half second. `lies`: the slots in sight, by their number; the others are empty."""

    def __init__(self, where=DIMLIT, character="Ann"):
        self.quester, self.time, self.values = PartyQuester(), 1000.0, {}
        self.go(where)
        self.values["character_name_folded"] = Value(character, self.time, True)
        self.lies, self.part, self.tab = {}, "whole", "etc"

    def go(self, where):
        self.values["map"] = Value(plain(maps.by_id(where)), self.time, True)
        return self

    def look(self, part=None, times=1, on=None, bar=True, again=False, tab="etc", at_edge=False, named=None, **lies):
        """The open tab, with `s4=dust(12)` in slot 4. `on`: the slot with the mouse on it, and the name that it gets."""
        if lies:
            self.lies = {int(slot[1:]): what for slot, what in lies.items()}
        self.part = part or self.part
        slots = [self.lies.get(n, Slot(empty=True)) for n in range(30)]
        if on is not None:
            n, name = on
            slots[n] = Slot(name, slots[n].count, items.named(name).id)
        for _ in range(times):
            self.time += 0.5
            if not again:
                self.new = self.time
            self.values["inventory"] = Value(plain(Inventory(tab, tuple(slots), 1000)), self.time, True)
            old = self.values.get("inventory_part")
            self.values["inventory_part"] = Value(self.part, self.time, True) if bar else Value(old.value if old else "whole", old.read_at if old else 0.0, False)
            shown = named or (on and on[1])
            if shown:
                self.values["descriptions"] = Value(plain((Description(shown, place=(0, 0, 90, 14), at_edge=at_edge),)), self.time, True)
            elif "descriptions" in self.values:
                self.hide("descriptions")
            self.draw()
        return self

    def hide(self, *names):
        for name in names:
            if name in self.values:
                self.values[name] = Value(self.values[name].value, self.values[name].read_at, False)

    def close(self, seconds=0.5):
        self.hide("inventory", "inventory_part", "descriptions")
        for _ in range(round(seconds / 0.5)):
            self.time += 0.5
            self.new = self.time
            self.draw()
        return self

    def state(self):
        return State(self.time + 0.05, dict(self.values), {}, 2, picture_time=self.time, new_picture_time=self.new)

    def draw(self):
        self.quester.see(self.state())
        return self.rows()

    def rows(self):
        return self.quester.card()

    def lines(self):
        return ["".join(p.text if isinstance(p, Button) else p for p in row.parts) for row in self.rows()]

    def told(self, item=DUST):
        given = self.quester.data()
        self.quester.give()
        json.dumps(given)
        return next(one for one in given["party_quest"]["counts"] if one["item"] == item)

    def pointed(self, count=12, **others):
        """The dust in slot 4 was pointed at, and the mouse is away again."""
        return self.look(s4=dust(count), **others).look(on=(4, D)).look()


# ------------------------------------------------------------------------------------------------- asking, counting, growing old


def test_before_the_mouse_was_on_it_the_card_asks_and_has_no_number():
    game = Game().look(s4=dust(12), s9=looks_like(POLLEN, 3))
    assert game.lines() == [ASK, "I have none"] and game.told()["count"] is None
    assert not any(c.isdigit() for c in "".join(game.lines()))


def test_after_it_the_number_is_read_on():
    game = Game().pointed()
    assert game.lines() == ["Glowing Dust: 12"] and game.rows()[0].tone in (None, "neutral")
    assert game.look(s4=dust(13)).lines() == ["Glowing Dust: 13"]
    assert game.told() == {"item": DUST, "name": D, "count": 13, "age": 0, "how": "read", "at_least": False}


def test_a_number_that_is_not_in_sight_grows_old():
    game = Game().pointed().close(40)
    assert game.lines() == ["Glowing Dust: 12, seen 40 s ago"] and game.rows()[0].tone == "remembered"
    assert game.told()["age"] == 40
    assert game.close(21).lines() == ["Glowing Dust: 12, seen 1 min ago", "Open the Etc tab to renew"]
    assert game.look().lines() == ["Glowing Dust: 12"]


def test_what_covers_the_slot_leaves_the_number_with_its_age():
    game = Game().pointed().look(s4=COVERED, times=10)
    assert game.lines() == ["Glowing Dust: 12, seen 5 s ago"]
    half = Slot(covered=True, could_be=icons.could_be(D, "etc"))  # its item reads, and its number does not
    assert game.look(s4=half, times=4).lines() == ["Glowing Dust: 12, seen 7 s ago"]


def test_a_picture_sent_again_keeps_the_number_current():
    game = Game().pointed().look(again=True, times=20)
    assert game.lines() == ["Glowing Dust: 12"]
    assert game.close(3).lines() == ["Glowing Dust: 12, seen 3 s ago"]


def test_a_number_that_reads_has_no_age_when_the_pictures_are_far_apart():
    """At 1 picture a second they come a little more than a second apart, and the card is drawn again just before the next one."""
    game = Game().pointed()
    for later in (0.9, 1.05, 1.3, 2.0):
        game.quester.see(State(game.time + later, dict(game.values), {}, 2, picture_time=game.time, new_picture_time=game.new))
        assert game.lines() == ["Glowing Dust: 12"] and game.told()["age"] == 0, later
    game.quester.see(State(game.time + 4, dict(game.values), {}, 2, picture_time=game.time, new_picture_time=game.new))
    assert game.lines() == ["Glowing Dust: 12, seen 4 s ago"]  # no more pictures come


def test_a_number_that_does_not_read_in_the_newest_picture_has_an_age_after_a_second():
    game = Game().pointed().look(s4=COVERED)
    assert game.lines() == ["Glowing Dust: 12"]
    assert game.look(s4=COVERED).lines() == ["Glowing Dust: 12, seen 1 s ago"]


def test_when_no_more_pictures_come_the_number_grows_old():
    game = Game().pointed()
    game.quester.see(State(game.time + 30, dict(game.values), {}, 2, picture_time=game.time, new_picture_time=game.new))
    assert game.lines() == ["Glowing Dust: 12, seen 30 s ago"]


def test_a_number_seen_before_the_mouse_named_the_item_does_not_count():
    """It can be of an item that lay there before, such as a Pollen which the dust took the place of under the hand."""
    game = Game().look(s4=looks_like(POLLEN, 3)).look(s4=COVERED).look(on=(4, D), s4=COVERED, times=3)
    assert game.lines() == [MOVE_OFF] and game.told()["count"] is None
    assert game.look(s4=dust(12)).lines() == ["Glowing Dust: 12"]


def test_two_changed_places_under_the_hand_and_the_mouse_then_named_the_dust():
    """The 3 that now lies where the dust was is never counted, alone or with the dust."""
    game = Game().pointed(s9=looks_like(POLLEN, 3)).look(s4=dust(3), s9=COVERED).look(on=(9, D), s4=dust(3), s9=COVERED)
    assert game.told()["count"] is None
    assert game.look(s4=dust(3), s9=dust(12)).told()["count"] is None
    assert game.look(on=(9, D)).look().lines() == ["Glowing Dust: 12", SAME]


def test_an_item_whose_number_was_never_read_asks_for_the_mouse_to_go():
    game = Game().look(s4=Slot(covered=True)).look(on=(4, D))
    assert game.lines() == [MOVE_OFF]
    assert game.look(s4=dust(12)).lines() == ["Glowing Dust: 12"]


def test_the_window_closed_with_the_mouse_still_on_the_item():
    """The sentence says what helps then too: the tab has to be opened again."""
    game = Game().look(s4=COVERED).look(on=(4, D), s4=COVERED, times=3).close(30)
    assert game.lines() == [MOVE_OFF] and "open the Etc tab" in MOVE_OFF
    assert game.look(s4=dust(12)).lines() == ["Glowing Dust: 12"]


# ------------------------------------------------------------------------------------------------------------- items that look alike


def test_an_item_that_looks_the_same_is_asked_for_and_not_counted():
    game = Game().pointed(s9=looks_like(D, 3))
    assert game.lines() == ["Glowing Dust: 12", SAME] and game.told()["at_least"] is True
    assert game.look(on=(9, POLLEN)).look().lines() == ["Glowing Dust: 12"] and game.told()["at_least"] is False
    game = Game().pointed(s9=looks_like(D, 3)).look(on=(9, D))
    game.look(s4=COVERED, s9=dust(3), times=4)
    assert game.lines() == ["Glowing Dust: 15, seen 2 s ago"]  # the age of the older of both


@pytest.mark.parametrize("instead", [Slot(empty=True), Slot("Iron Ore", 5), UNKNOWN])
def test_when_its_place_shows_something_else_the_card_asks_again(instead):
    game = Game().pointed(s8=UNKNOWN).look(s4=instead, s8=UNKNOWN)
    assert game.lines()[0] == AGAIN and game.told()["count"] is None


def test_the_mouse_can_take_the_name_back():
    game = Game().pointed(s8=UNKNOWN).look(on=(4, POLLEN)).look()
    assert game.lines()[0] == AGAIN


# ---------------------------------------------------------------------------------------------- scrolling, and a covered scroll bar


def test_a_stack_that_scrolled_by_a_row_is_not_counted_twice():
    game = Game().look(part=15, s9=dust(12)).look(on=(9, D)).look()
    assert game.lines() == ["Glowing Dust: 12"]
    game.look(part=22, s4=dust(12), times=6)
    assert game.lines() == ["Glowing Dust: 12, seen 3 s ago"]
    assert game.look(on=(4, D)).look().lines() == ["Glowing Dust: 12"]
    assert game.look(part=15, s9=dust(12), times=4).lines() == ["Glowing Dust: 12, seen 2 s ago"]  # its place there is forgotten


def test_a_place_of_the_part_before_is_forgotten_for_good():
    game = Game().look(part=15, s9=dust(12)).look(on=(9, D)).look(part=22, s4=dust(12)).look(on=(4, D))
    game.look(part=15, s9=dust(12)).look(s9=dust(12), s14=dust(3)).look(on=(14, D)).look()
    assert game.lines() == ["Glowing Dust: 3", SAME]


def test_while_the_bar_is_covered_the_mouse_counts_once_the_bar_reads():
    game = Game().look(s4=dust(12), s8=Slot("Iron Ore", 5)).look(bar=False, on=(4, D), times=3)
    assert game.lines()[0] == ASK
    assert game.look().lines() == ["Glowing Dust: 12"]


@pytest.mark.parametrize("later", [{"s4": dust(12), "s8": Slot("Gold Ore", 5)}, {"s4": dust(3), "s8": Slot("Iron Ore", 5)},
                                   {"s8": dust(12), "s4": Slot("Iron Ore", 5)}])
def test_what_changed_meanwhile_does_not_count(later):
    game = Game().look(s4=dust(12), s8=Slot("Iron Ore", 5)).look(bar=False, on=(4, D))
    assert game.look(**later).lines()[0] == ASK


@pytest.mark.parametrize("between", ["closed", "changed"])
def test_a_covered_bar_is_not_waited_for_over_a_closed_window_or_a_change(between):
    game = Game().look(s4=dust(12), s8=Slot("Iron Ore", 5)).look(bar=False, on=(4, D))
    if between == "closed":
        game.close()
    else:
        game.look(bar=False, s4=dust(12), s8=Slot("Gold Ore", 5))
    assert game.look(s4=dust(12), s8=Slot("Iron Ore", 5)).lines()[0] == ASK


def test_other_looks_without_the_bar_change_nothing():
    game = Game().pointed().look(bar=False, s4=dust(3), times=4)
    assert game.lines() == ["Glowing Dust: 12, seen 2 s ago"]


def test_a_part_that_was_read_in_an_earlier_picture_does_not_say_where_the_slots_are():
    """The tab scrolled by a row, and a description covers the bar."""
    game = Game().look(part=15, s9=dust(12), s14=looks_like(POLLEN, 3)).look(on=(9, D)).look()
    old = game.values["inventory_part"]
    game.time += 0.5
    slots = [Slot(empty=True)] * 9 + [looks_like(POLLEN, 3)] + [Slot(empty=True)] * 20
    game.values["inventory"] = Value(plain(Inventory("etc", tuple(slots), 1000)), game.time, True)
    game.new, game.values["inventory_part"] = game.time, Value(old.value, old.read_at, True)
    game.draw()
    assert game.lines() == ["Glowing Dust: 12", SAME] and game.look(part=22, times=3, s4=dust(12), s9=looks_like(POLLEN, 3)).lines()[0] == "Glowing Dust: 12, seen 2 s ago"


# --------------------------------------------------------------------------------------------------- what cannot be told from a swap


def test_two_that_look_the_same_and_changed_places():
    for between in ({}, {"s4": COVERED, "s9": looks_like(D, 3)}, {"s4": dust(12), "s9": COVERED}):
        game = Game().pointed(s9=looks_like(D, 3))
        if between:
            game.look(**between)
        assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN, between


def test_the_two_changes_of_a_swap_can_come_into_sight_one_after_the_other():
    game = Game().pointed(s9=looks_like(D, 3)).look(s4=COVERED, s9=COVERED).look(s4=dust(3), s9=COVERED)
    assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN


def test_while_the_hand_hides_the_other_half_of_a_swap_the_number_from_before_stays():
    game = Game().pointed(s9=looks_like(D, 3)).look(s4=dust(3), s9=COVERED, times=4)
    assert game.lines() == ["Glowing Dust: 12, seen 2 s ago", SAME]
    assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN
    game = Game().pointed(s9=looks_like(D, 3)).look(s4=dust(13), s9=COVERED).look(s4=dust(14), s9=COVERED, times=3)  # dust picked up, no swap
    assert game.lines() == ["Glowing Dust: 12, seen 2 s ago", SAME]
    assert game.look(s4=dust(14), s9=looks_like(D, 3)).lines() == ["Glowing Dust: 14", SAME]


def test_the_first_number_after_the_mouse_was_on_it_waits_too_while_the_hand_hides_one_like_it():
    for before in (dust(12), COVERED):
        game = Game().look(s4=before, s9=looks_like(D, 3)).look(on=(4, D), s4=COVERED, s9=looks_like(D, 3)).look(s4=dust(3), s9=COVERED)
        assert game.lines()[0] == MOVE_OFF
        assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN


def test_a_swap_that_was_undone_before_both_places_read():
    game = Game().pointed(s9=looks_like(D, 3)).look(s4=dust(3), s9=COVERED).look(s4=COVERED, s9=looks_like(D, 3))
    assert game.told()["count"] == 12
    assert game.look(s4=dust(12), s9=looks_like(D, 3)).lines() == ["Glowing Dust: 12", SAME]


def test_a_swap_with_a_place_that_was_never_seen_before():
    """The tab was opened with the mouse on the dust, whose description lay over the Pollen."""
    game = Game().look(s4=dust(12), s9=COVERED).look(on=(4, D)).look().look(s4=dust(3), s9=COVERED)
    assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN


def never_wrong(game):
    assert game.told()["count"] in (None, 12), game.lines()
    return game


@pytest.mark.parametrize("before", [dust(12), COVERED])
@pytest.mark.parametrize("bar", [True, False])
@pytest.mark.parametrize("part", ["whole", 15])
def test_a_swap_after_the_mouse_named_the_dust_with_or_without_the_bar(before, bar, part):
    """The hand drags the dust onto the Pollen and stays there. The name can come from a look before, in which the description covered the bar."""
    pollen = looks_like(D, 3)
    game = Game().look(part=part, s4=before, s9=pollen).look(on=(4, D), bar=bar, s4=COVERED, s9=pollen, times=3)
    never_wrong(game.look(bar=bar, s4=COVERED, s9=COVERED))
    never_wrong(game.look(s4=dust(3), s9=COVERED, times=4))
    assert never_wrong(game.look(s4=dust(3), s9=looks_like(D, 12), times=4)).lines()[0] in (ASK, AGAIN)


@pytest.mark.parametrize("hidden", [COVERED, Slot()])  # by the hand, and by the description
@pytest.mark.parametrize("bar", [True, False])
@pytest.mark.parametrize("before", [dust(12), COVERED])
def test_a_swap_with_one_that_was_hidden_since_the_tab_was_opened(hidden, bar, before):
    game = Game().look(on=(4, D), bar=bar, s4=before, s9=hidden, times=3)
    never_wrong(game.look(s4=COVERED, s9=COVERED))
    never_wrong(game.look(s4=dust(3), s9=COVERED, times=4))
    assert never_wrong(game.look(s4=dust(3), s9=looks_like(D, 12), times=4)).lines()[0] in (ASK, AGAIN)


def test_the_tab_opened_with_the_mouse_on_the_dust_and_one_like_it_hidden_the_mouse_is_asked_for_once_more():
    """Nothing says that the two did not change places. The second time both have been seen."""
    game = Game().look(s4=COVERED, s9=COVERED).look(on=(4, D)).look(s4=dust(12), s9=looks_like(D, 3))
    assert game.lines()[0] == AGAIN
    assert game.look(on=(4, D), s4=COVERED, s9=COVERED, times=2).look(s4=dust(12), s9=looks_like(D, 3)).lines() == ["Glowing Dust: 12", SAME]


def test_a_swap_before_the_bar_reads_again():
    game = Game().look(on=(4, D), bar=False, s4=COVERED, s9=COVERED).look(bar=False, s4=COVERED, s9=COVERED)
    assert never_wrong(game.look(s4=dust(3), s9=looks_like(D, 12), times=4)).lines()[0] == AGAIN


def test_a_description_that_hides_a_slot_makes_a_new_number_wait():
    game = Game().look(s4=dust(12), s9=Slot()).look(on=(4, D)).look(s4=COVERED, s9=COVERED)
    assert game.look(s4=dust(3), s9=Slot(), named="Iron Ore").lines() == [MOVE_OFF]


@pytest.mark.parametrize("other", [{"s9": Slot()}, {"s9": looks_like(D, None)}, {"s9": Slot("Iron Ore", 5), "s14": Slot()}])
def test_a_new_number_waits_for_each_place_that_can_be_the_dust_also_without_the_mouse(other):
    """One like it does not read, or its number does not; or its place now shows the ore whose own place does not read."""
    never_wrong(Game().pointed(s9=looks_like(D, 3), s14=Slot("Iron Ore", 5)).look(s4=dust(3), **other, times=4))


def test_one_like_it_that_the_hand_brought_to_the_dust_by_way_of_another_slot():
    """The slot in between was last seen with ore, and the hand hides it whenever the Pollen or the dust lies there."""
    ore, pollen = Slot("Iron Ore", 5), looks_like(D, 3)
    game = Game().pointed(s9=pollen, s14=ore).look(s4=dust(12), s9=ore, s14=COVERED)
    never_wrong(game.look(s4=dust(3), s9=ore, s14=COVERED, times=4))
    assert game.look(s4=dust(3), s9=ore, s14=looks_like(D, 12)).lines()[0] == AGAIN


@pytest.mark.parametrize("bar", [True, False])
@pytest.mark.parametrize("never", [Slot(), UNKNOWN])
def test_ordinary_play_with_a_slot_that_never_reads(bar, never):
    """The number comes with the first look without the mouse. While the hand rests on another slot it stays current, and a new one waits."""
    ore = Slot("Iron Ore", 5)
    game = Game().look(s4=dust(12), s8=ore, s20=never).look(on=(4, D), bar=bar, s4=COVERED, s8=Slot(), s20=never, times=2)
    assert game.look(s4=dust(12), s8=ore, s20=never).lines() == ["Glowing Dust: 12"]
    assert game.look(s4=dust(12), s8=COVERED, s20=never, times=6).lines() == ["Glowing Dust: 12"]
    assert game.look(s4=dust(13), s8=COVERED, s20=never, times=4).lines() == ["Glowing Dust: 12, seen 2 s ago"]
    assert game.look(s4=dust(13), s8=ore, s20=never).lines() == ["Glowing Dust: 13"]
    assert Game().look(on=(4, D), bar=bar, s4=COVERED, s20=never, times=2).look(s4=dust(12), s20=never).lines() == ["Glowing Dust: 12"]


def test_one_that_grows_alone_is_read_on():
    game = Game().pointed(s9=looks_like(D, 3)).look(s4=dust(13), s9=looks_like(D, 3))
    assert game.lines() == ["Glowing Dust: 13", SAME]
    game.look(s4=dust(13), s9=looks_like(D, 4))  # the other one, a look later
    assert game.lines() == ["Glowing Dust: 13", SAME]


# -------------------------------------------------------------------------------------------------------------------------- sorting

BAG = {"s0": Slot("Iron Ore", 5), "s1": Slot("Gold Ore", 7), "s4": dust(12), "s6": UNKNOWN}


def bag(**more):
    return BAG | more


def test_sorting_a_tab_that_scrolls_ends_it_also_where_the_place_can_still_be_it():
    """A Pollen that was out of sight can lie there now."""
    game = Game().look(part=15, **BAG).look(on=(4, D)).look()
    assert game.lines() == ["Glowing Dust: 12"]
    game.look(**bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5)))
    assert game.lines()[0] == AGAIN


def test_sorting_shows_also_when_the_hand_hid_one_of_the_places():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look()
    game.look(**bag(s1=COVERED)).look(**bag(s0=Slot("Gold Ore", 7), s1=COVERED))
    assert game.lines() == ["Glowing Dust: 12"]
    assert game.look(**bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5))).lines()[0] == AGAIN


def test_new_items_one_after_the_other_are_no_sorting():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look()
    game.look(**bag(s10=Slot("Opal Ore", 1))).look(**bag(s10=Slot("Opal Ore", 1), s11=Slot("Topaz Ore", 1)))
    assert game.lines() == ["Glowing Dust: 12"]


def test_numbers_that_change_at_once_are_no_sorting():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look()
    assert game.look(**bag(s0=Slot("Iron Ore", 6), s1=Slot("Gold Ore", 8), s4=dust(13))).lines() == ["Glowing Dust: 13"]


def test_what_was_sorted_while_another_part_was_in_sight():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look().look(part=40, s2=UNKNOWN)
    assert game.look(part=15, **bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5))).lines()[0] == AGAIN


def test_what_was_sorted_after_the_window_opened_at_another_part():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look().close().look(part=40, s2=UNKNOWN)
    assert game.look(part=15, **bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5))).lines()[0] == AGAIN


# --------------------------------------------------------------------------------------------------------------------- coming back


def away(game, how):
    if how == "closed":
        game.close(3)
    elif how == "tab":
        game.look(tab="use", s0=Slot("Red Potion", 3))
    else:
        game.look(part=40, s2=UNKNOWN)
    return game


@pytest.mark.parametrize("how", ["closed", "tab", "scrolled"])
def test_coming_back_without_another_like_it_the_number_is_read_on(how):
    game = away(Game().look(part=15, **BAG).look(on=(4, D)).look(), how)
    assert game.look(part=15, **bag(s4=dust(20))).lines() == ["Glowing Dust: 20"]


@pytest.mark.parametrize("how", ["closed", "tab", "scrolled"])
@pytest.mark.parametrize("before, after", [(True, True), (True, False), (False, True)])
def test_coming_back_to_one_that_looks_the_same_the_card_asks_again(how, before, after):
    other = {"s9": looks_like(D, 3)}
    game = Game().look(part=15, **bag(**(other if before else {}))).look(on=(4, D)).look()
    if before:
        game.look(on=(9, POLLEN)).look()
        assert game.lines() == ["Glowing Dust: 12"]
    assert away(game, how).look(part=15, **bag(**(other if after else {}))).lines()[0] == AGAIN


def test_one_like_it_that_the_hand_hid_when_the_window_opened_again():
    """While it was closed the dust went, a Pollen came to its place, and new dust to another one."""
    game = Game().pointed().close(5).look(s4=dust(3), s9=COVERED, times=3)
    assert game.look(s4=dust(3), s9=looks_like(D, 12)).lines()[0] == AGAIN
    game.look(on=(9, D)).look()
    assert game.lines() == ["Glowing Dust: 12", SAME]


def test_what_the_mouse_named_since_the_window_opened_again_stays_named():
    """Also while a place has not read yet, and with one like it in sight. The number waits only for a place that the mouse hides."""
    both = {"s4": dust(12), "s9": looks_like(D, 3)}
    for hidden in (COVERED, Slot()):
        game = Game().pointed().close(5).look(**both, s20=hidden)
        assert game.lines()[0] == AGAIN
        game.look(on=(4, D)).look(times=3)
        assert game.lines() == ([MOVE_OFF] if hidden is COVERED else ["Glowing Dust: 12", SAME])
        assert game.look(**both).lines() == ["Glowing Dust: 12", SAME]


def test_once_every_place_has_read_again_one_like_it_that_is_picked_up_ends_nothing():
    game = Game().pointed().close(5).look(s4=dust(12), s9=COVERED).look(s4=dust(12))
    assert game.look(s4=dust(12), s9=looks_like(D, 3)).lines() == ["Glowing Dust: 12", SAME]


def test_what_was_sorted_before_the_window_closed():
    """The hand lay on two of the places in the last look, so they can have been moved before the closing."""
    game = Game().look(part=15, **BAG).look(on=(4, D)).look().look(**bag(s0=COVERED, s1=COVERED)).close(5)
    assert game.look(**bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5))).lines()[0] == AGAIN


def test_items_found_while_the_window_was_closed_are_no_sorting():
    game = Game().look(part=15, **BAG).look(on=(4, D)).look().close(5)
    found = bag(s4=dust(20), s10=Slot("Opal Ore", 1), s11=Slot("Topaz Ore", 1), s12=Slot("Bronze Ore", 1))
    assert game.look(**found).lines() == ["Glowing Dust: 20"]


@pytest.mark.parametrize("first", [{"part": 15} | BAG | {"s0": COVERED, "s1": COVERED}, {"part": 15, "bar": False} | BAG])
def test_what_was_sorted_unseen_after_the_window_opened_again(first):
    game = Game().look(part=15, **BAG).look(on=(4, D)).look().close(5).look(**first)
    assert game.look(**bag(s0=Slot("Gold Ore", 7), s1=Slot("Iron Ore", 5))).lines()[0] == AGAIN


# --------------------------------------------------------------------------------------------------------------------- none at all


ORE = {"s0": Slot("Iron Ore", 5)}


def test_with_the_whole_tab_in_sight_and_nothing_like_it_there_is_none():
    game = Game().pointed(**ORE).look(**ORE)
    assert game.lines() == ["Glowing Dust: 0"] and game.told()["count"] == 0 and game.told()["how"] == "read"
    assert game.close(5).lines() == ["Glowing Dust: 0, seen 5 s ago"]


@pytest.mark.parametrize("more, part", [({"s3": COVERED}, "whole"), ({"s3": dust(None)}, "whole"), ({"s3": Slot()}, "whole"), ({"s3": UNKNOWN}, "whole"), ({}, 15)])
def test_there_is_no_nought_while_anything_there_can_be_it(more, part):
    game = Game().look(part=part, **ORE, **more, s4=dust(12)).look(on=(4, D)).look().look(**ORE, **more)
    assert game.lines()[0] == AGAIN and game.told()["count"] is None


def test_the_nought_ends_when_something_can_be_it():
    game = Game().look(**ORE)
    assert game.lines() == ["Glowing Dust: 0"]
    assert game.look(**ORE, s3=dust(2)).lines()[0] == ASK
    game = Game().look(**ORE).look(bar=False, **ORE, s3=dust(2))
    assert game.lines()[0] == ASK


def test_without_the_picture_of_an_item_there_is_no_nought_and_typing_works():
    game = Game(FIRST).look(**ORE)
    assert game.told(COUPON)["count"] is game.told(PASS)["count"] is None
    assert game.lines() == ["Open the Etc tab and point at your Coupon, or type how many you hold on Party Quester's page", "I have none",
                            "Open the Etc tab and point at your Pass, or type how many you hold on Party Quester's page", "I have none"]
    game.quester.typed(COUPON, "15")
    assert game.lines()[0] == "Coupon: 15, typed just now" and game.told(COUPON)["count"] == 15


def test_a_learned_coupon_counts_like_the_dust():
    game = Game(LAST_STAGE).look(s4=looks_like("Coupon", 15), s5=looks_like("Pass", 1)).look(on=(4, "Coupon")).look(on=(5, "Pass")).look()
    assert game.lines() == ["Coupon: 15", "Pass: 1"]


# ----------------------------------------------------------------------------------------------------------------------- the edge


@pytest.mark.parametrize("name", [D, POLLEN])
def test_a_description_that_was_moved_from_the_edge_says_what_to_do(name):
    assert Game().look(s4=dust(12), named=name, at_edge=True).lines()[0] == EDGE
    game = Game().pointed(s9=looks_like(D, 3)).look(named=name, at_edge=True)
    assert game.lines() == ["Glowing Dust: 12", EDGE]
    assert Game().look(s4=dust(12), named="Iron Ore", at_edge=True).lines()[0] == ASK


# --------------------------------------------------------------------------------------------------------- what the player types


def test_a_typed_number_has_its_age_at_once():
    game = Game().look()
    game.quester.typed(DUST, "7")
    game.quester.see(State(game.time + 2.1, dict(game.values), {}, 2, picture_time=game.time, new_picture_time=game.new))
    assert game.lines() == ["Glowing Dust: 7, typed 2 s ago"] and game.told()["age"] == 2


def test_a_typed_number_shows_as_typed_until_one_is_read():
    game = Game().look(s4=dust(12))
    game.quester.typed(DUST, " 7 ")
    assert game.close(40).lines() == ["Glowing Dust: 7, typed 40 s ago"] and game.told()["how"] == "typed"
    assert game.look(on=(4, D)).look().lines() == ["Glowing Dust: 12"]
    game.close(3).quester.typed(DUST, "20")
    assert game.lines() == ["Glowing Dust: 20, typed just now"]  # newer than the one that was read
    assert game.look().lines() == ["Glowing Dust: 12"]
    assert game.look(s4=Slot(empty=True), s5=UNKNOWN).lines()[0] == AGAIN  # the typed one does not come back


@pytest.mark.parametrize("text", ["", "x", "-1", "1.5", "10000", "10,000", "1 2", "٣", "9" * 5000])
def test_what_is_no_number_is_refused_with_a_line(text):
    game = Game().look(s4=dust(12))
    game.quester.typed(DUST, text)
    assert game.lines()[0] == ASK
    assert any("Type a whole number from 0 to 9,999" in str(part.message()) for part in game.quester.page())
    game.quester.typed(DUST, "9,999")
    assert game.told()["count"] == 9999 and not any("Type a whole" in str(part.message()) for part in game.quester.page())


def test_the_button_i_have_none_is_a_typed_nought():
    for buttons in (lambda q: [p for row in q.card() for p in row.parts if isinstance(p, Button)],
                    lambda q: [p for part in q.page() if isinstance(part, Section) for row in part.parts if not isinstance(row, Input) for p in row.parts if isinstance(p, Button)]):
        game = Game().look(s4=dust(12))
        (button,) = buttons(game.quester)
        button.action()
        assert button.text == "I have none" and game.told() == {"item": DUST, "name": D, "count": 0, "age": 0, "how": "typed", "at_least": False}


# ------------------------------------------------------------------------------------------------------------ where, and until when


@pytest.mark.parametrize("where", [TOWN, 80004000, 80004300, 80004500, 80000100, 80000500])
def test_elsewhere_the_panel_is_empty_and_the_page_names_the_stages(where):
    game = Game(where).look(s4=dust(12))
    assert game.rows() == []
    assert "The Dimlit Path" in str([part.message() for part in game.quester.page()]) and "Kerning City" in str([part.message() for part in game.quester.overview()])


def test_in_the_quest_s_other_maps_the_number_is_kept():
    game = Game().pointed()
    assert game.go(80004500).close(5).rows() == [] and game.told()["count"] == 12
    assert game.go(DIMLIT).look().lines() == ["Glowing Dust: 12"]


@pytest.mark.parametrize("typed", [False, True])
@pytest.mark.parametrize("how", ["left", "another", "unread"])
def test_outside_the_quest_and_with_another_character_everything_ends(how, typed):
    game = Game().pointed()
    if typed:
        game.quester.typed(DUST, "7")
    if how == "left":
        game.go(TOWN).close()
    elif how == "another":
        game.values["character_name_folded"] = Value("Ben", game.time, True)
        game.close()
    else:
        game.quester.ended(Event("stint_ended", 1, game.time, 1, {"reason": "character_unknown"}))
    assert game.told()["count"] is None
    assert game.go(DIMLIT).close().lines()[0] == ASK


def test_a_window_that_was_lost_ends_nothing():
    game = Game().pointed()
    game.quester.ended(Event("stint_ended", 1, game.time, 1, {"reason": "window_gone"}))
    assert game.told()["count"] == 12


def test_where_no_map_reads_the_page_offers_all_three():
    game = Game()
    del game.values["map"]
    game.close()
    assert game.rows() == [] and [part.title for part in game.quester.page() if isinstance(part, Section)] == [D, "Coupon", "Pass"]
    game.quester.typed(PASS, "2")
    assert game.told(PASS)["count"] == 2 and game.close(5).told(PASS)["age"] == 5


# ---------------------------------------------------------------------------------------------------------- from pictures to the card


def whole(*things, described=False, box=(200, 100)):
    """A whole picture at double size: the inventory with these items from slot 12 on, and the mouse on the first with its description."""
    import numpy as np
    from party_quest import bare, described_at, put, shown, slot_at, with_hand
    from test_descriptions_browser import long_name
    from test_inventory import write_count
    from test_status_bar import doubled_over_a_map

    pixels = np.pad(bare(), ((0, 100), (0, 300), (0, 0)))
    pixels[(pixels == 90).all(-1)] = 0
    for n, (name, count) in enumerate(things, 12):
        picture = shown(name).copy()
        write_count(picture, count)
        pixels = put(pixels, n, picture)
    if described:
        mouse = slot_at(12)[0] + 28, slot_at(12)[1] + 12
        x, y = described_at(mouse)
        pixels = long_name(D, 282, at=(x, y), pixels=pixels)
        pixels[y + 20:y + 84, x + 4:x + 68] = shown(D).repeat(2, 0).repeat(2, 1)
        pixels = with_hand(pixels, mouse)
    found = doubled_over_a_map("level-42")
    found[box[1]:box[1] + 2 * pixels.shape[0], box[0]:box[0] + 2 * pixels.shape[1]] = pixels.repeat(2, 0).repeat(2, 1)
    return found


@pytest.mark.parametrize("way", ["own", "mac", "windows"])
def test_the_whole_way_from_pictures_to_the_card(tmp_path, way):
    """Pointed at, named by its description, counted, and remembered with its age, in LeafPeek's own pictures and as Chrome sends them."""
    from chrome_like import SENDERS
    from conftest import make_window

    from leafpeek.engine.inputs import Observation, PushInput
    from leafpeek.engine.loop import Engine

    engine = Engine(PushInput(), browser=way != "own", learn=tmp_path if way == "own" else None)
    quester, now = PartyQuester(), 1000.0

    def show(pixels, seconds=0.5):
        nonlocal now
        now += seconds
        engine.process(Observation(now, make_window(), pixels if way == "own" else SENDERS[way](pixels, noise=1.0), None))
        values = {name: Value(plain(one.value), one.read_at, one.visible) for name, one in engine.state._values.items()}
        values["map"] = Value(plain(maps.by_id(DIMLIT)), now, True)
        quester.see(State(now, values, {}, 2, picture_time=now, new_picture_time=now))
        return ["".join(p.text if isinstance(p, Button) else p for p in row.parts) for row in quester.card()]

    try:
        plain_view, pointed = whole((D, "12"), ("Iron Ore", "5")), whole((D, "12"), ("Iron Ore", "5"), described=True)
        assert show(plain_view)[0] == ASK
        assert show(pointed)[0] == ASK and show(pointed)[0] == MOVE_OFF  # the description hides other slots
        assert show(plain_view) == ["Glowing Dust: 12"]
        assert show(whole((D, "13"), ("Iron Ore", "5"))) == ["Glowing Dust: 13"]
        assert show(whole((D, "13"), ("Iron Ore", "5"), (D, "3"))) == ["Glowing Dust: 13", SAME]
        assert show(whole((D, "3"), ("Iron Ore", "5"), (D, "13")))[0] == AGAIN
    finally:
        engine.stop()


# --------------------------------------------------------------------------------------------------------- what other programs get


def test_the_data_is_of_the_state_that_is_drawn(monkeypatch):
    """The kit asks for the data before the drawing."""
    monkeypatch.setattr(main, "quester", PartyQuester())
    game, plugin = Game(), main.Plugin()
    plugin.draw(main.draw)
    plugin.data(main.quester.data)
    plugin.web_panel(lambda state: main.quester.page())
    plugin.overview(lambda state: main.quester.overview())

    def drawn():
        found = plugin.drawing(game.state())
        assert not any("Error" in str(found[key]) for key in ("panel", "web_panel", "overview"))
        return found["data"]["party_quest"]

    game.look(s4=dust(12), s9=looks_like(D, 3))
    empty = [{"item": i, "name": n, "count": None, "age": None, "how": None, "at_least": False} for i, n in ((DUST, D), (COUPON, "Coupon"), (PASS, "Pass"))]
    assert drawn() == {"asked": [DUST], "counts": empty}
    game.look(on=(4, D))
    assert drawn()["counts"] == [empty[0] | {"count": 12, "age": 0, "how": "read", "at_least": True}, *empty[1:]]
    game.go(TOWN).close()
    assert drawn() == {"asked": [], "counts": empty}


def test_the_host_takes_every_drawing():
    from leafpeek.host.ui_parts import check_panel

    game = Game(FIRST).look(s4=dust(12))
    for asked in (None, (), (DUST,), (COUPON, PASS)):
        game.quester.asked = asked
        for parts in (game.quester.card(), game.quester.page(), game.quester.overview()):
            check_panel([part.message() for part in parts])


def test_in_a_host_the_player_types_a_number_and_says_that_there_is_none(tmp_path):
    """The plugin as it runs with LeafPeek: off at first, turned on, asked by its page and pressed there. No picture was read, so it offers all three items."""
    from leafpeek.engine.inputs import PushInput
    from leafpeek.host.driven import DrivenHost

    host = DrivenHost(PushInput(most_waiting=1), tmp_path)
    host.start()

    def shown():
        host.step()
        return next(p for p in host.view()["plugins"] if p["name"] == "party_quester")

    def count():
        return {one["name"]: (one["count"], one["how"]) for one in shown()["data"]["party_quest"]["counts"]}

    try:
        assert not shown()["on"]
        host.send({"type": "turn", "plugin": "party_quester", "on": True})
        assert shown()["on"] and shown()["data"]["party_quest"]["asked"] is None and shown()["panel"] == [] and shown()["problem"] == ""
        host.send({"type": "input", "plugin": "party_quester", "id": f"typed {COUPON}", "text": "15"})
        assert count() == {D: (None, None), "Coupon": (15, "typed"), "Pass": (None, None)}
        host.send({"type": "click", "plugin": "party_quester", "id": f"no {COUPON}"})
        assert count()["Coupon"] == (0, "typed")
        host.send({"type": "input", "plugin": "party_quester", "id": f"typed {COUPON}", "text": "many"})
        assert count()["Coupon"] == (0, "typed") and "Type a whole number" in json.dumps(shown()["web_panel"])
    finally:
        host.stop()
