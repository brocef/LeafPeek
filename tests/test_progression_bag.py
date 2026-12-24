"""The Progression Tracker's counting rule for one tab of the inventory (`bag.py`): single cases, and the made-up grinds of tests/made_up_grinds.py."""

from __future__ import annotations

import random
import sys
from dataclasses import replace

import pytest

from leafpeek.plugins.progression_tracker.bag import A_FEW, A_SECOND, ASK, BACK, EMPTY, END, FRESH, JOIN, LATE, MESSAGE, SLOTS, UNNAMED, WHOLE, Bag, Thing, Told
from made_up_grinds import ARROWS, EQUIPMENT, PLAY, SCENES, grind

CAP, POTION, BOOTS, DAGGER = "Horny Mushroom Cap", "Blue Potion", "Bronze Aroa Boots", "Forked Dagger"
TOP, MIDDLE = 15, 90
OTHERS = {20: Thing("Leaf", 7), 21: Thing("Tree Branch", 3)}  # what else lies in the tab


class Player:
    """Shows a tab, two pictures a second."""

    def __init__(self, tab="etc", start=0.0):
        self.bag, self.time = Bag(tab, start), start

    def show(self, things, seconds=3.0, part=WHOLE, covered=()):
        places = [None if i in covered else (OTHERS | things).get(i, EMPTY) for i in range(SLOTS)]
        for _ in range(round(seconds * 2)):
            self.time += 0.5
            self.bag.look(self.time, part, places)
        return self

    def close(self, seconds=60.0):
        self.bag.closed()
        self.time += seconds
        return self

    def told(self, name=CAP, count=1, times=1, after=0.0):
        for _ in range(times):
            self.bag.told(self.time + after, name, count)
        return self

    def gained(self, name=CAP):
        return self.bag.count(name)[0]


def caps(count, place=0):
    return {place: Thing(CAP, count)}


# The bag sets the messages right


@pytest.mark.parametrize("messages", [0, 12])
def test_what_the_bag_has_more_was_gained_whatever_the_messages_missed(messages):
    player = Player().show(caps(5)).close().told(times=messages).show(caps(25))
    assert player.gained() == 20 and player.bag.checked(CAP)
    player.time += MESSAGE
    player.told()
    assert player.gained() == 21 and not player.bag.checked(CAP)


def test_messages_read_twice_are_set_down():
    player = Player().show(caps(5)).close().told(times=23)
    assert player.gained() == 23
    assert player.show(caps(25)).gained() == 20


def test_without_a_look_the_messages_count():
    player = Player().told(times=3)
    assert player.gained() == 3 and not player.bag.checked(CAP) and player.bag.names() == {CAP}


def test_an_item_new_to_the_bag():
    player = Player().show({}).close().told().show(caps(4))
    assert player.gained() == 4 and player.bag.checked(CAP)


def test_messages_from_before_the_first_look_are_added():
    player = Player().told(times=3)
    player.time += 10
    player.show(caps(5)).close().show(caps(9))
    assert player.gained() == 7 and not player.bag.checked(CAP)


def test_what_the_hand_covers_when_the_tab_opens_is_not_remembered_from_before():
    player = Player().show(caps(5)).close().show(caps(9), covered={20})
    assert player.gained() == 0
    assert player.show(caps(9)).gained() == 4


def test_a_first_look_ends_when_the_tab_closes():
    """Else what came until the next one, soon after, would be taken for something that was there before."""
    player = Player().show(caps(5), 1.0).close(0.5).show(caps(8), 1.0)
    assert player.gained() == 3


# One gain counts once


def test_a_gain_told_before_the_look_that_shows_it():
    player = Player().show(caps(5)).told(after=0.2)
    assert player.gained() == 1
    assert player.show(caps(6)).gained() == 1
    assert player.close().show(caps(6)).gained() == 1


@pytest.mark.parametrize("message_first", [True, False])
def test_a_gain_told_in_the_picture_that_shows_it(message_first):
    player = Player().show(caps(5)).show(caps(6), 0.5)
    if message_first:
        player.told(after=0.5).show(caps(6), 0.5)
    else:
        player.show(caps(6), 0.5).told()
    assert player.gained() == 1
    assert player.show(caps(6)).gained() == 1


def test_a_gain_told_after_the_look_that_shows_it():
    player = Player().show(caps(5)).show(caps(6), 1.0)
    assert player.gained() == 1
    player.told(after=1.0)
    assert player.gained() == 1
    assert player.show(caps(6)).gained() == 1


def test_a_gain_told_later_than_a_message_can_be_is_another():
    player = Player().show(caps(5)).show(caps(6), 1.0)
    assert player.told(after=MESSAGE + 0.1).gained() == 2


def test_a_gain_told_after_a_shop_that_the_look_before_it_showed():
    player = Player().show(caps(5)).show(caps(6), 1.0)
    player.bag.forget()
    assert player.gained() == 1
    assert player.told(after=1.0).gained() == 1


@pytest.mark.parametrize("tab, found", [("etc", (3, 0)), ("use", (3, 2))])
def test_what_was_found_between_many_shops_adds_up(tab, found):
    player = Player(tab)
    for shops in range(1, 7):
        player.show(caps(5)).close()
        if tab == "use":
            player.told(times=3).show(caps(6)).close()
        else:
            player.show(caps(8)).close()
        assert player.bag.count(CAP) == (found[0] * shops, found[1] * shops)
        player.bag.forget()
        assert player.bag.count(CAP) == (found[0] * shops, found[1] * shops)


def test_a_gain_told_after_two_pauses_that_the_look_before_them_showed():
    """Both within the two seconds in which its message can still come."""
    player = Player().show(caps(5)).show(caps(6), 1.0)
    player.bag.forget()
    player.show(caps(6), 1.0).bag.forget()
    assert player.gained() == 1
    assert player.told(after=0.5).gained() == 1


@pytest.mark.parametrize("shop_first", [True, False])
def test_a_gain_between_the_last_look_and_a_shop(shop_first):
    player = Player().show(caps(5))
    if shop_first:
        player.bag.forget()
        player.told(after=1.0)
    else:
        player.told(after=1.0).bag.forget()
    assert player.gained() == 1
    player.time += 20
    assert player.show(caps(2)).gained() == 1  # the rest was sold


def test_a_gain_told_while_another_stack_of_the_item_is_covered():
    """The item's look has the time of its oldest place, which is before the message, though it shows the gain."""
    two = caps(90) | caps(5, 1)
    player = Player().show(two).show(two, 2.0, covered={0}).told(after=0.2).show(caps(90) | caps(6, 1), 1.0, covered={0})
    # the covered stack may be the one that grew, so nothing is known until it is read again
    player.show(caps(90) | caps(6, 1), 1.0)
    assert player.gained() == 1


def test_a_gain_told_between_the_readings_of_the_first_look():
    """The first look may have it or not: it counts once all the same."""
    for has_it in (0, 1):
        two = caps(90) | caps(5, 1)
        player = Player().show(two, 1.0).told(after=0.2).show(two, 1.5, covered={0})
        player.close().show(caps(90) | caps(5 + 1 - has_it, 1))
        assert player.gained() == 1 and not player.bag.checked(CAP)


def test_a_gain_told_between_the_readings_of_two_halves():
    """As when the top and the end of a larger tab are laid together: the look has the time of the item's older half."""
    def halves(first, second, count):
        return [(Thing(CAP, 90), first), (Thing(CAP, count), second)] + [(EMPTY, second)] * (SLOTS - 2)
    bag = Bag("etc")
    bag._compare(5.0, WHOLE, halves(5.0, 5.0, 5))
    bag._compare(10.0, WHOLE, halves(10.0, 10.0, 5))
    bag.told(12.0, CAP, 1)
    bag._compare(13.0, WHOLE, halves(11.0, 13.0, 6))
    assert bag.count(CAP) == (1, 0)
    bag._compare(20.0, WHOLE, halves(20.0, 20.0, 6))
    assert bag.count(CAP) == (1, 0)


def test_a_gain_told_while_the_place_where_it_lies_is_covered():
    """It came while the first look settled, and that look does not have it."""
    player = Player().show({}, 1.0).told(after=0.2).show(caps(1, 9), 2.5, covered={9}).show(caps(1, 9))
    assert player.gained() == 1


# What is gained and used at the same time


def test_potions_are_gained_and_used():
    player = Player("use").show({0: Thing(POTION, 100)}).close().told(POTION, times=12).show({0: Thing(POTION, 62)})
    assert player.bag.count(POTION) == (12, 50) and not player.bag.checked(POTION)


def test_more_potions_in_the_bag_than_were_told():
    player = Player("use").show({0: Thing(POTION, 10)}).close().told(POTION, times=2).show({0: Thing(POTION, 15)})
    assert player.bag.count(POTION) == (5, 0)


ARROW = "Arrow for Bow"


def arrows(count, place=0):
    return {place: Thing(ARROW, count)}


@pytest.mark.parametrize("bundle", [2, 3, 15])
@pytest.mark.parametrize("shot", [2, 3])
@pytest.mark.parametrize("every", [1, 2])
def test_an_archer_gains_every_bundle_that_was_told(bundle, shot, every):
    """Arrows go two or three at a time while the tab is open, in each picture or each second one, down to the last ones."""
    player, held, used = Player("use").show(arrows(40)), 40, 0
    for n in range(1, 60):
        gone = min(shot, held) if n % every == 0 else 0
        held, used = held - gone, used + gone
        player.show(arrows(held) if held else {}, 0.5)
        if n % 6 == 0:
            held += bundle
            player.told(ARROW, bundle, after=0.2)
        assert player.gained(ARROW) >= n // 6 * bundle
    player.show(arrows(held) if held else {})
    assert player.bag.count(ARROW) == (9 * bundle, used)


def test_potions_drunk_quickly_and_told_two_at_a_time():
    player = Player("use").show({0: Thing(POTION, 50)})
    for count in (46, 42, 38):
        player.show({0: Thing(POTION, count)}, 1.0).told(POTION, count=2, after=0.2)
    assert player.show({0: Thing(POTION, 40)}).bag.count(POTION) == (6, 16)


def test_a_bundle_of_as_many_as_were_used_while_the_tab_was_closed():
    player = Player("use").show(arrows(100)).close(20).show(arrows(85), 1.0).told(ARROW, 15, after=0.5).show(arrows(100))
    assert player.bag.count(ARROW) == (15, 15)
    player = Player("use").show(arrows(15)).close(20).show({}, 1.0).told(ARROW, 15, after=0.5).show(arrows(15))
    assert player.bag.count(ARROW) == (15, 15)


def test_a_bundle_of_as_many_as_were_used_under_the_hand():
    player = Player("use").show(arrows(100)).show(arrows(100), 5.0, covered={0}).show(arrows(85), 1.0).told(ARROW, 15, after=0.5).show(arrows(100))
    assert player.bag.count(ARROW) == (15, 15)


def test_a_bundle_of_as_many_as_a_stack_that_was_moved():
    """The hand rests over the place to which it went, so that the stack seems to be gone; the bundle is told before the hand goes."""
    player = Player("use").show(arrows(15)).show(arrows(15, 7), 2.0, covered={7}).told(ARROW, 15, after=0.2).show(arrows(30, 7))
    assert player.bag.count(ARROW) == (15, 0)
    assert player.close().show(arrows(5, 7)).bag.count(ARROW) == (15, 25)


def test_a_bundle_of_as_many_as_a_stack_that_was_moved_while_some_of_it_were_used():
    player = Player("use").show(arrows(15)).show(arrows(12, 7), 2.0, covered={7}).told(ARROW, 15, after=0.2).show(arrows(27, 7)).close().show(arrows(5, 7))
    assert player.bag.count(ARROW) == (15, 25)


def test_one_stack_moved_and_one_like_it_thrown_down():
    two = arrows(30) | arrows(30, 1)
    player = Player("use").show(two).show(arrows(30, 7), 2.0, covered={7}).told(ARROW, 30, after=0.2).show(arrows(30, 7) | arrows(30, 1))
    assert player.bag.count(ARROW) == (0, 0)
    assert player.told(ARROW, 30).show(arrows(1, 1)).bag.count(ARROW) == (30, 89)  # a bundle, of which all but one were used


def test_a_bundle_after_a_count_that_was_read_wrong():
    player = Player("use").show(arrows(100)).show(arrows(85), 0.5).show(arrows(100), 2.0).told(ARROW, 15, after=0.2).close().show(arrows(70))
    assert player.bag.count(ARROW) == (15, 45)


@pytest.mark.parametrize("left", [{}, arrows(40)], ids=["the whole stack", "a part of it"])
def test_arrows_thrown_down_and_picked_up_are_no_gain(left):
    had = left.get(0, Thing(ARROW, 0)).count + 60
    player = Player("use").show(arrows(had)).show(left, 2.0).told(ARROW, 60, after=0.5)
    assert player.gained(ARROW) == 0  # at once
    assert player.show(arrows(had)).bag.count(ARROW) == (0, 0)
    assert player.told(ARROW, 15).show(arrows(had + 15)).bag.count(ARROW) == (15, 0)


def test_arrows_thrown_down_while_some_are_used():
    player = Player("use").show(arrows(62)).show({}, 2.0).told(ARROW, 60, after=0.5).show(arrows(60))
    assert player.bag.count(ARROW) == (0, 2)


def test_potions_thrown_down_in_the_moment_in_which_another_came():
    """So one fewer is missing than left the stack."""
    player = Player("use").show(arrows(60) | arrows(5, 1)).show(arrows(6, 1), 2.0).told(ARROW, 60, after=0.5).show(arrows(60) | arrows(6, 1))
    assert player.bag.count(ARROW) == (1, 0)


def test_of_two_stacks_thrown_down_each_takes_a_message_of_its_own():
    """Both were gone in one picture, and one was told before the next look."""
    two = arrows(60) | arrows(60, 1)
    player = Player("use").show(two).show({}, 0.5).close(3).told(ARROW, 60).close(3).show(arrows(60)).told(ARROW, 60)
    assert player.gained(ARROW) == 0
    assert player.told(ARROW, 60, after=1).gained(ARROW) == 60  # a third one was not thrown down


def test_a_message_long_after_a_stack_left_is_a_gain_also_when_the_look_comes_later_still():
    player = Player("use").show(arrows(60)).show({}, 0.5).close(BACK + 5).told(ARROW, 60).close(20).show(arrows(60))
    assert player.bag.count(ARROW) == (60, 60)


@pytest.mark.parametrize("tab", ["etc", "use"])
def test_a_stack_thrown_down_just_before_the_tab_closed(tab):
    """One picture showed that it was gone, and its message comes before the next look."""
    player = Player(tab).show(caps(80)).show({}, 0.5).close(3.0).told(count=80).close(30).show(caps(80))
    assert player.bag.count(CAP) == (0, 0)


@pytest.mark.parametrize("tab", ["etc", "use"])
def test_a_stack_thrown_down_and_picked_up_between_two_pictures_that_agree(tab):
    player = Player(tab).show(caps(80)).show({}, 0.5).told(count=80, after=0.4).show(caps(80))
    assert player.bag.count(CAP) == (0, 0)


@pytest.mark.parametrize("shown", [0.5, 2.0])
@pytest.mark.parametrize("seconds, count", [(30, 0), (BACK, 60)])
def test_a_stack_thrown_down_before_a_shop_is_known_for_a_while(seconds, count, shown):
    """It is no gain, and no longer gone once it is back. With one picture of its empty place nobody can say that it went."""
    player = Player("use").show(arrows(60)).show({}, shown)
    player.bag.forget()
    player.time += seconds
    gone = 60 if shown > 1 else 0
    assert player.show({}).bag.count(ARROW) == (0, gone)
    assert player.told(ARROW, 60, after=0.5).bag.count(ARROW) == (count, min(count, gone))
    assert player.show(arrows(60)).bag.count(ARROW) == (count, min(count, gone))


def test_one_stack_thrown_down_takes_one_message():
    """Its fall is seen in its place and in the tab's sum."""
    player = Player().show(caps(80)).show({}, 2.0).told(count=80, after=0.5).show(caps(80)).told(count=7, after=2.5)
    assert player.gained() == 7


def test_several_told_just_after_one_went_are_a_gain():
    assert Player().show(caps(5)).show(caps(4), 1.0).told(count=3, after=0.5).gained() == 3


def test_a_drop_told_with_the_look_that_shows_another_go():
    """It came before that one went, so it is not the same one."""
    player = Player().show(caps(5)).show(caps(4), 1.0).told()
    assert player.gained() == 1


def test_a_stack_thrown_down_in_one_half_of_a_larger_tab_and_the_other_half_shown_next():
    player = Larger("use").half(caps(80, 2), TOP).half({}, TOP, 0.5).half({}, END).told(count=80, after=0.5).half(caps(80, 2), TOP)
    assert player.bag.count(CAP) == (0, 0)


# What a second reviewer found: ways to count one thing twice


@pytest.mark.parametrize("then", ["at once", "closed", "a shop"])
def test_one_drop_in_a_larger_tab_told_just_after_its_end_was_read(then):
    """The joined look is older than the end's, as the top was read before it."""
    two = caps(100, 2) | caps(5, 36)
    player = Larger().tour(two).close().half(two, TOP).half(caps(100, 2) | caps(6, 36), END, 1.0).told(after=0.5)
    if then != "at once":
        player.close()
    if then == "a shop":
        player.bag.forget()
    assert player.gained() == 1


def test_a_drop_told_after_the_halves_were_first_joined():
    """The parts had found it by then, and its message must not count beside that."""
    before, after = caps(5, 12), caps(6, 12)
    player = Larger().half(before, TOP).close(30).half(after, TOP).half(after, END, 1.0)
    assert player.bag.looked().keys() >= {WHOLE} and player.gained() == 1
    assert player.told(after=0.5).gained() == 1
    assert player.close().tour(after).gained() == 1


@pytest.mark.parametrize("covered", [(), (12,)])
@pytest.mark.parametrize("joined", [True, False])
def test_a_stack_put_onto_another_in_the_end_before_the_top_is_read(joined, covered):
    """The end was read before that, so it still has the stack that the top shows with the other."""
    two, one = caps(5, 12) | caps(40, 36), caps(45, 12)
    player = Larger()
    player.STUFF = player.STUFF if joined else {}
    player.half(two, END).half(two, TOP).close(5).half(two, END).half(one, END, 0.5 if not covered else 4.0, covered=[place - 10 for place in covered])
    assert player.half(one, TOP).gained() == 0
    assert player.close().tour(one).gained() == 0


def test_a_few_put_onto_others_in_the_end_before_the_top_is_read():
    """They are no more than could have dropped meanwhile."""
    two = caps(5, 12) | caps(3, 36)
    player = Larger().half(two, END).half(two, TOP).close(5).half(two, END).half(caps(8, 12), END, 0.5).half(caps(8, 12), TOP)
    assert player.gained() == 0


@pytest.mark.parametrize("tab, before, told, after", [("use", 5, 15, 20), ("use", 9, 0, 6), ("etc", 5, 15, 20)])
def test_halves_fit_when_a_stack_changed_by_what_came_or_was_used_between_them(tab, before, told, after):
    player = Larger(tab).half(caps(before, 12), TOP)
    if told:
        player.told(count=told, after=0.5)
    assert WHOLE in player.half(caps(after, 12), END).bag.looked()


def test_halves_of_a_collected_tab_do_not_fit_when_a_stack_has_fewer():
    assert WHOLE not in Larger().half(caps(9, 12), TOP).half(caps(6, 12), END).bag.looked()


def test_a_part_that_has_far_more_than_was_told_got_it_from_another_part():
    """The tab was closed right after, so that no picture showed the stack go."""
    player = Player().show(caps(5), part=TOP).close().told(times=4).show(caps(49), part=TOP)
    assert player.gained() == 4 and player.close().told(times=2).show(caps(52), part=TOP).gained() == 7
    assert Player().show(caps(5), part=TOP).close().told(times=20).show(caps(50), part=TOP).gained() == 45  # as in a party


def test_a_drop_after_a_stack_came_out_from_under_the_hand_in_the_first_look():
    player = Player().show(caps(3), 1.0).show(caps(3) | caps(13, 7), 1.0).told(after=2).close().show(caps(5) | caps(13, 7))
    assert player.gained() == 2


@pytest.mark.parametrize("seconds", [0.5, 1.0])
def test_a_larger_tab_is_whole_also_when_a_name_comes_back(seconds):
    player = Larger().half(caps(5, 12), TOP).half({17: UNNAMED} | caps(5, 12), END, seconds).half(caps(5, 12), END, 1.0)
    assert WHOLE in player.bag.looked()


def test_the_halves_are_not_laid_together_when_something_landed_between_them():
    """Two rows are alike, so that the new thing would make a wrong fit the only one."""
    player = Larger()
    fits = Bag("etc")
    before = {20: Thing("Leaf", 7), 21: Thing("Tree Branch", 3), 22: Thing("Snail Shell", 40)}
    top = [(before.get(i, EMPTY), 1.0) for i in range(SLOTS)]
    end = [((before | {29: Thing(CAP, 1)}).get(i, EMPTY), 2.0) for i in range(10, 10 + SLOTS)]
    assert fits._overlap(top, end, 2) == 1
    player.STUFF = before
    player.half({}, TOP).half(caps(1, 29), END)
    assert WHOLE not in player.bag.looked()
    assert WHOLE in player.half(caps(1, 29), TOP).bag.looked()


@pytest.mark.parametrize("fewer", [0, 1])
def test_the_newer_reading_of_a_place_in_both_halves_counts(fewer):
    parts = [TOP, END][::-1 if fewer else 1]
    player = Larger().tour(caps(5, 12), parts).half(caps(5, 12), parts[0]).half(caps(8, 12), parts[1])
    assert player.gained() == 3 and player.bag._stretches[-1].sights[WHOLE].newest[CAP].count == 8


NAMELESS = {3: UNNAMED}


@pytest.mark.parametrize("before, after", [
    (NAMELESS, caps(5) | caps(87, 4)),
    (NAMELESS, caps(92)),
    (NAMELESS | {8: UNNAMED}, caps(92) | {8: UNNAMED}),
    (NAMELESS | {9: Thing("Firewood", 9)}, caps(5) | caps(87, 9) | NAMELESS),
    (NAMELESS, caps(45) | caps(47, 3)),
], ids=["to an empty place", "onto another", "beside one that stays", "swapped with another", "a part of it onto another"])
def test_a_stack_without_a_name_that_was_moved_and_has_one_there(before, after):
    player = Player().show(caps(5) | before).close().show(caps(5) | after)
    assert player.gained() == 0 and not player.bag.checked(CAP)


def test_what_came_while_a_name_was_lost_is_a_gain():
    """The thing is back in the place where it was, so nothing was moved."""
    player = Player().show(caps(5)).close().show({0: UNNAMED}).close().show(caps(9))
    assert player.gained() == 4


@pytest.mark.parametrize("then", ["closed", "a shop", "closed for long", "shown"])
@pytest.mark.parametrize("tab", ["etc", "use"])
def test_a_stack_thrown_down_and_picked_up_whatever_comes_between(tab, then):
    player = Player(tab).show(caps(80)).show({}, 1.5).close(BACK - 10 if then == "closed for long" else 35 if then == "shown" else 3)
    if then == "shown":
        player.show({})
    player.told(count=80)
    assert player.gained() == 0
    if then == "a shop":
        player.bag.forget()
    player.time += 30
    assert player.show(caps(80)).bag.count(CAP) == (0, 0)


def test_two_alike_pieces_thrown_down_together():
    two = pieces(BOOTS, BOOTS)
    player = Player("equip").show(two).show({}).told(BOOTS, after=0.5).told(BOOTS, after=1.0)
    assert player.gained(BOOTS) == 0
    assert player.show(two).gained(BOOTS) == 0
    assert player.told(BOOTS).close().show(pieces(BOOTS, BOOTS, BOOTS)).gained(BOOTS) == 1


@pytest.mark.parametrize("tab", ["etc", "use"])
def test_a_stack_thrown_down_before_the_first_look(tab):
    """Only pictures had it, no look."""
    player = Player(tab).show(caps(80), 0.5).show({}).close(10)
    assert player.told(count=80).gained() == 0
    assert player.show(caps(80)).bag.count(CAP) == (0, 0) and not player.bag.checked(CAP)


def test_a_stack_moved_before_the_first_look_does_not_lie_on_the_ground():
    assert Player().show(caps(57), 0.5).show(caps(57, 9)).close().show(caps(60, 9)).gained() == 3


def test_a_stack_moved_before_the_first_look_was_not_used():
    player = Player("use").show(caps(57), 0.5).show(caps(57, 9)).close().show(caps(50, 9))
    assert player.bag.count(CAP) == (0, 7)


def test_what_came_back_after_a_shop_comes_back_once():
    player = Player().show(caps(80)).show({})
    player.bag.forget()
    assert player.show({}).show(caps(80)).gained() == 0  # its message was missed
    assert player.close().show(caps(83)).gained() == 3


def test_what_came_back_after_a_shop_and_was_told_waits_for_no_other_message():
    player = Player().show(caps(80)).show({})
    player.bag.forget()
    player.show({}).told(count=80, after=0.2).show(caps(80), 1.0).told(after=0.5)
    assert player.gained() == 1 and player.show(caps(81)).gained() == 1


def test_potions_that_came_back_after_a_shop_and_are_told_then_leave_what_was_used():
    player = Player("use").show(caps(80) | caps(20, 1)).show(caps(20, 1))
    player.bag.forget()
    player.show(caps(20, 1)).close(10).show(caps(10, 1)).show(caps(80) | caps(10, 1), 1.0).told(count=80, after=0.5)
    assert player.bag.count(CAP) == (0, 10)


def test_a_stack_that_is_back_in_its_part_changes_nothing_there():
    player = Player().show(caps(80), part=TOP).show({}, part=TOP).told(count=80, after=0.5).show(caps(80), part=TOP)
    assert player.close().show(caps(83), part=TOP).gained() == 3


def test_potions_thrown_down_in_a_part_and_picked_up_since():
    player = Player("use").show(caps(80), part=TOP).show({}, part=TOP).close(10).told(count=80)
    assert player.bag.count(CAP) == (0, 0)


def test_a_stack_picked_up_in_two_goes():
    player = Player().show(caps(80)).show({}).told(count=30, after=1).told(count=50, after=2)
    assert player.gained() == 0
    assert player.told(count=40, after=3).gained() == 40


def test_a_few_more_come_back_than_went():
    """One stack was added to in the moment in which it was picked up."""
    player = Player("use").show(caps(80)).show({})
    player.bag.forget()
    assert player.show({}).told(count=84).bag.count(CAP) == (0, 0)


def test_a_stack_seen_to_come_in_an_earlier_visit_is_not_the_one_that_goes_now():
    player = Player().show({}, 0.5).show(caps(57), 0.5).close().show(caps(57), 0.5).show({}).close(10)
    assert player.told(count=57).gained() == 0


def test_a_stack_that_left_one_half_in_a_picture_and_is_missing_in_the_other():
    player = Larger("use").tour(caps(52, 12)).half(caps(52, 12), END).half({}, END, 0.5).half({}, TOP).close(30)
    assert player.told(count=52).bag.count(CAP) == (0, 0)


def test_the_last_word_of_the_bag_also_for_an_item_that_fell_before():
    player = Player().show(caps(80)).show(caps(60)).close(BACK).told(count=40).show(caps(60))
    assert player.gained() == 0


def test_two_alike_pieces_thrown_down_while_the_tab_was_closed():
    player = Player("equip").show(pieces(BOOTS, BOOTS)).close().show({}).told(BOOTS, after=1.0).told(BOOTS, after=2.0)
    assert player.gained(BOOTS) == 0


def test_what_one_character_threw_down_is_a_gain_for_another():
    player = Player("use").show(arrows(60)).show({})
    player.bag.forget(another=True)
    assert player.show({}).told(ARROW, 60, after=0.5).gained(ARROW) == 60


def test_a_stack_of_one_half_that_no_look_missed_yet():
    """The tab was closed before the end was read again."""
    player = Larger().tour(caps(40, 36)).half({}, END, 0.5).close(30).told(count=40)
    assert player.gained() == 0


@pytest.mark.parametrize("tab", ["etc", "equip"])
def test_a_whole_tab_has_the_last_word_when_nobody_saw_the_throwing(tab):
    count = 1 if tab == "equip" else 80
    player = Player(tab).show(caps(count)).show(caps(count, 4)).close().told(count=count).show(caps(count, 4))
    assert player.gained() == 0
    assert player.told(after=5).close().show(caps(count, 4) | caps(1, 5)).gained() == 1


def test_a_worn_piece_taken_off_in_sight_is_no_gain():
    player = Player("equip").show({}).show(pieces(BOOTS))
    assert player.gained(BOOTS) == 0
    for _ in range(3):
        player.show({}).show(pieces(BOOTS))
    assert player.gained(BOOTS) == 0


def test_a_piece_that_drops_in_sight_counts_when_it_is_told():
    player = Player("equip").show({}).show(pieces(BOOTS), 1.0).told(BOOTS, after=1.0)
    assert player.gained(BOOTS) == 1
    assert player.close().show(pieces(BOOTS)).gained(BOOTS) == 1
    assert player.close().show(pieces(BOOTS, BOOTS)).gained(BOOTS) == 2


def test_a_piece_thrown_down_and_back_in_sight_before_it_is_told():
    player = Player("equip").show(pieces(BOOTS)).show({}).show(pieces(BOOTS), 1.0).told(BOOTS, after=1.0)
    assert player.gained(BOOTS) == 0
    assert player.close().show(pieces(BOOTS, BOOTS)).gained(BOOTS) == 1


@pytest.mark.parametrize("tab", ["equip", "etc"])
def test_a_drop_in_sight_that_is_told_with_the_first_picture_of_it(tab):
    """The look of that picture does not have it yet, as a place must be read twice."""
    player = Player(tab).show(pieces(BOOTS)).show(pieces(BOOTS, BOOTS), 0.5).told(BOOTS)
    assert player.gained(BOOTS) == 1
    assert player.show(pieces(BOOTS, BOOTS)).gained(BOOTS) == 1


@pytest.mark.parametrize("every", [0.1, 0.5, 1.0])
def test_a_potion_used_and_one_gained_right_after_at_any_number_of_pictures(every):
    bag, count, time = Bag("use"), 50, 0.0
    for i in range(200):
        time += every
        if i > 50 and i % 40 == 0:
            count -= 1
        if i > 50 and i % 40 == 5:
            count += 1
            bag.told(time, POTION, 1)
        bag.look(time, WHOLE, [Thing(POTION, count), *[EMPTY] * (SLOTS - 1)])
    assert bag.count(POTION) == (3, 3)


def test_a_piece_that_came_while_the_tab_was_closed_counts():
    """Nobody can tell it from a worn one that was taken off meanwhile, so it stands with `at least`."""
    player = Player("equip").show({}).close().show(pieces(BOOTS))
    assert player.gained(BOOTS) == 1 and not player.bag.checked(BOOTS)


@pytest.mark.parametrize("after", [2.1, 3.9])
def test_a_message_that_is_read_late(after):
    player = Player().show(caps(5)).show(caps(6), 1.0).told(after=after)
    assert player.gained() == 1 and player.close().show(caps(6)).gained() == 1


def test_a_part_that_fell_since_the_whole_tab_was_seen_says_what_was_used():
    player = Larger("use").tour(caps(100, 2)).close().half(caps(60, 2), TOP)
    assert player.bag.count(CAP) == (0, 40)


def test_no_mark_beside_a_thing_without_a_name():
    """It can be more of the same."""
    player = Player().show(caps(5) | NAMELESS).close().show(caps(9) | NAMELESS)
    assert player.gained() == 4 and not player.bag.checked(CAP)
    player = Player().show(caps(5)).close().show(caps(9) | NAMELESS)
    assert player.gained() == 4 and not player.bag.checked(CAP)


def test_no_mark_when_a_thing_had_no_name_at_first():
    player = Player().show(caps(5) | NAMELESS).close().show(caps(9) | {3: Thing("Firewood", 9)})
    assert player.gained() == 4 and not player.bag.checked(CAP)


def test_no_mark_after_a_late_message_until_the_next_look():
    """It can be of another drop, which the bag did not show yet."""
    player = Player().show(caps(5)).show(caps(6), 1.0).told(after=3)
    assert player.gained() == 1 and not player.bag.checked(CAP)
    player.time += 3
    assert player.show(caps(6)).gained() == 1 and player.bag.checked(CAP)


def test_no_mark_after_a_message_of_several():
    """What is collected drops one at a time, so these had been thrown down or were given."""
    player = Player().show({}).close().told(count=15).show(caps(20))
    assert player.gained() == 20 and not player.bag.checked(CAP)


# What is no gain


def test_a_thing_that_gets_its_name_adds_nothing():
    player = Player().show(caps(5) | {3: UNNAMED}).close().show(caps(5) | caps(87, 3))
    assert player.gained() == 0
    assert player.close().told(times=2).show(caps(8) | caps(87, 3)).gained() == 3


def test_an_item_of_which_a_stack_got_its_name_goes_on_from_there():
    player = Player().show(caps(5) | {3: UNNAMED}).close().show(caps(5) | caps(87, 3)).close().told(times=4).show(caps(9) | caps(87, 3))
    assert player.gained() == 4 and not player.bag.checked(CAP)


def test_an_item_that_gets_its_only_name_adds_nothing():
    player = Player().show({3: UNNAMED}).close().show(caps(87, 3))
    assert player.gained() == 0 and not player.bag.checked(CAP)
    assert player.close().show(caps(90, 3)).gained() == 3


def test_a_stack_in_a_place_that_was_empty_while_other_things_have_no_name():
    """Its thing may have had no name in another place before."""
    player = Player().show({3: UNNAMED}).close().show({3: UNNAMED, 4: Thing(CAP, 87)})
    assert player.gained() == 0


@pytest.mark.parametrize("flicker", [0.5, 1.0])
def test_a_name_lost_for_a_moment_changes_nothing(flicker):
    player = Player().show(caps(5)).show({0: UNNAMED}, flicker).show(caps(8))
    assert player.gained() == 3 and player.bag.checked(CAP)


def test_a_name_that_stays_lost_is_no_loss():
    player = Player().show(caps(5)).close().show(caps(25)).show({0: UNNAMED}, 5.0)
    assert player.gained() == 20 and player.bag.unnamed() == 1


def test_a_count_read_wrong_in_one_picture_changes_nothing():
    player = Player().show(caps(5)).show(caps(95), 0.5)
    assert player.gained() == 0
    assert player.show(caps(5)).gained() == 0 and player.bag.checked(CAP)


@pytest.mark.parametrize("after", [caps(40, 7), caps(15) | caps(25, 7), caps(25) | caps(15, 7)], ids=["moved", "split", "the larger part moved"])
def test_a_stack_moved_under_the_hand(after):
    """The hand rests over the place where the stack goes, which was seen empty."""
    player = Player().show(caps(40)).show(after, 2.0, covered={7})
    assert player.gained() == 0
    assert player.show(after).gained() == 0
    assert player.close().show(after | caps(10, 9)).gained() == 10


def test_a_stack_moved_from_under_the_hand():
    """The hand rests over the place that the stack left, and the stack is in sight where it was put."""
    player = Player().show(caps(40)).show(caps(40, 7), 2.0, covered={0})
    assert player.gained() == 0
    assert player.show(caps(40, 7)).gained() == 0


def test_a_stack_put_onto_another():
    player = Player().show(caps(40) | caps(30, 7)).show(caps(70, 7), 2.0, covered={0})
    assert player.gained() == 0
    assert player.show(caps(70, 7)).gained() == 0


def test_a_stack_moved_after_it_was_read_only_once():
    """The place to which it goes was seen empty twice, with the hand over the stack at first."""
    player = Player().show(caps(40), 0.5, covered={0}).show(caps(40), 0.5).show(caps(40, 7), 4.0, covered={7}).show(caps(40, 7))
    assert player.gained() == 0


def test_a_stack_under_the_hand_was_not_used():
    player = Player("use").show(caps(40)).show(caps(40, 7), 2.0, covered={7})
    assert player.bag.count(CAP) == (0, 0)


def test_a_stack_that_runs_over_into_a_second_one():
    player = Player().show(caps(98)).close().show(caps(100) | caps(6, 1))
    assert player.gained() == 8 and player.bag.checked(CAP)


# A part of a larger tab


def test_a_part_is_compared_only_with_itself():
    player = Player().show(caps(40), part=TOP).show(caps(60), part=MIDDLE)
    assert player.gained() == 0
    assert player.show(caps(45), part=TOP).gained() == 5
    assert player.show(caps(62), part=MIDDLE).gained() == 5


def test_a_stack_new_to_a_part_is_not_counted():
    player = Player().show({}, part=TOP).close().show(caps(40), part=TOP)
    assert player.gained() == 0
    assert player.close().show(caps(43), part=TOP).gained() == 3


def test_a_part_never_lowers_what_was_told():
    player = Player().show(caps(40), part=TOP).close().told(times=6).show(caps(10), part=TOP)
    assert player.gained() == 6 and not player.bag.checked(CAP)


def test_a_part_seen_after_the_whole_tab_can_only_raise_a_count():
    """The tab got more places, so that it no longer fits the window."""
    player = Player().show(caps(5)).close().told(times=9).show(caps(12)).close()
    assert player.gained() == 7
    assert player.show(caps(12), part=TOP).gained() == 7
    assert player.show(caps(17), part=TOP).gained() == 12


def test_a_part_seen_before_the_whole_tab_does_not_change_what_that_says():
    player = Player().show(caps(5)).show(caps(5), part=TOP).show(caps(9), part=TOP).close().told(times=9).show(caps(12))
    assert player.gained() == 7


def test_what_falls_in_a_part_was_used():
    player = Player("use").show({0: Thing(POTION, 100)}, part=TOP).close().show({0: Thing(POTION, 60)}, part=TOP)
    assert player.bag.count(POTION) == (0, 40)


def test_a_picture_without_the_scroll_bar_says_nothing():
    player = Player().show(caps(5)).show(caps(50), part=None)
    assert player.gained() == 0


# What goes


def test_what_is_handed_in_does_not_hide_the_drops_that_were_told():
    player = Player().show(caps(60)).close().told(times=20).show(caps(80)).show(caps(30))
    assert player.gained() == 20 and not player.bag.checked(CAP)
    assert player.close().told(times=5).show(caps(35)).gained() == 25


def test_a_drop_told_just_after_a_stack_was_handed_in():
    player = Player().show(caps(80)).show(caps(30)).told(after=0.5).show(caps(31))
    assert player.gained() == 1


def test_what_goes_between_two_looks_lowers_the_count_and_takes_the_mark():
    player = Player().show(caps(60)).close().told(times=20).show(caps(70))
    assert player.gained() == 10 and not player.bag.checked(CAP)


def test_a_fall_seen_in_a_part_holds_for_the_whole_tab():
    player = Player().show(caps(60)).show(caps(60), part=TOP).show(caps(40), part=TOP).close().told(times=15).show(caps(62))
    assert player.gained() == 15 and not player.bag.checked(CAP)


def pieces(*names):
    return dict(enumerate(Thing(name, 1) for name in names))


@pytest.mark.parametrize("told_after", [False, True])
def test_a_piece_thrown_down_and_picked_up_is_no_drop(told_after):
    player = Player("equip").show(pieces(BOOTS)).show({}, 2.0)
    if told_after:
        player.show(pieces(BOOTS), 1.0).told(BOOTS, after=0.5)
    else:
        player.told(BOOTS, after=0.5).show(pieces(BOOTS), 1.0)
    assert player.gained(BOOTS) == 0
    assert player.close().show(pieces(BOOTS)).gained(BOOTS) == 0


def test_a_piece_told_long_after_another_went_is_a_drop():
    player = Player("equip").show(pieces(BOOTS)).show({}, 2.0).close(BACK).told(BOOTS).show(pieces(BOOTS))
    assert player.gained(BOOTS) == 1


@pytest.mark.parametrize("tab", ["etc", "use"])
def test_a_stack_thrown_down_and_picked_up_is_no_gain(tab):
    player = Player(tab).show(caps(80)).show({}, 2.0).told(count=80, after=0.5).show(caps(80))
    assert player.bag.count(CAP) == (0, 0)


def test_a_stack_thrown_down_while_the_tab_was_closed():
    player = Player().show(caps(80)).close().show({}, 2.0).told(count=80, after=0.5).show(caps(80))
    assert player.gained() == 0


def test_a_stack_thrown_down_in_the_look_that_shows_a_gain():
    """The bag has only one less."""
    player = Player().show(caps(2) | caps(50, 1)).told(after=0.2).show(caps(51, 1), 2.0).told(count=2, after=0.5).show(caps(2) | caps(51, 1))
    assert player.gained() == 1


def test_a_stack_thrown_down_and_picked_up_in_a_part():
    player = Player().show(caps(80), part=TOP).show({}, 2.0, part=TOP).told(count=80, after=0.5).show(caps(80), part=TOP)
    assert player.gained() == 0


def test_a_potion_gained_just_after_one_was_used_is_a_gain():
    player = Player("use").show({0: Thing(POTION, 50)}).show({0: Thing(POTION, 49)}, 2.0).told(POTION, after=0.5).show({0: Thing(POTION, 50)})
    assert player.bag.count(POTION) == (1, 1)


# Equipment


@pytest.mark.parametrize("closed", [False, True])
def test_a_piece_that_takes_the_place_of_one_put_on_is_no_gain(closed):
    player = Player("equip").show(pieces(BOOTS))
    if closed:
        player.close()
    player.show(pieces(DAGGER))
    assert player.gained(DAGGER) == 0 and player.gained(BOOTS) == 0


def test_a_piece_put_on_that_had_no_name():
    player = Player("equip").show({0: UNNAMED, 1: Thing(DAGGER, 1)}).show({1: Thing(DAGGER, 1), 2: Thing(DAGGER, 1)})
    assert player.gained(DAGGER) == 0


def test_only_equipment_is_put_on():
    player = Player().show(caps(5) | {8: Thing("Snail Shell", 9)}).close().show(caps(9))
    assert player.gained() == 4


@pytest.mark.parametrize("told_after", [False, True])
def test_a_drop_told_while_another_piece_was_put_on(told_after):
    player = Player("equip").show(pieces(BOOTS)).close()
    if told_after:
        player.show({1: Thing(DAGGER, 1)}, 1.0).told(DAGGER, after=0.5).show({1: Thing(DAGGER, 1)})
    else:
        player.told(DAGGER).show({1: Thing(DAGGER, 1)})
    assert player.gained(DAGGER) == 1


def test_pieces_are_counted_and_never_marked():
    player = Player("equip").show(pieces(BOOTS)).close().show(pieces(BOOTS, DAGGER, DAGGER))
    assert player.gained(DAGGER) == 2 and not player.bag.checked(DAGGER)


# The mark


def test_no_mark_when_the_bag_was_first_shown_late():
    player = Player()
    player.time = ASK
    assert not player.show(caps(5)).close().show(caps(9)).bag.checked(CAP)


def test_the_mark_goes_by_the_time_of_start():
    player = Player(start=1000.0)
    assert player.show(caps(5)).close().show(caps(9)).bag.checked(CAP)


def test_no_mark_when_something_came_while_the_first_look_settled():
    player = Player().show(caps(5), 1.0).show(caps(5) | {8: Thing("Snail Shell", 1)}).close().show(caps(9) | {8: Thing("Snail Shell", 1)})
    assert player.gained() == 4 and not player.bag.checked(CAP)


def test_no_mark_after_a_shop():
    player = Player().show(caps(5)).close()
    player.bag.forget()
    assert player.show(caps(5)).close().show(caps(9)).gained() == 4 and not player.bag.checked(CAP)


def test_no_mark_after_a_shop_soon_after_start():
    player = Player().show(caps(5))
    player.bag.forget()
    assert not player.show(caps(5)).show(caps(9)).bag.checked(CAP)


def test_no_mark_once_some_were_seen_to_go():
    player = Player().show(caps(5)).close().show(caps(25)).show(caps(24)).show(caps(26))
    assert player.gained() == 21 and not player.bag.checked(CAP)


@pytest.mark.parametrize("more, count", [(15, 10), (21, 7)])  # the last are far more than was told
def test_no_mark_when_a_part_showed_more_since(more, count):
    player = Player().show(caps(5)).close().show(caps(12))
    assert player.bag.checked(CAP)
    assert player.show(caps(12), part=TOP).show(caps(more), part=TOP).gained() == count and not player.bag.checked(CAP)


def test_no_mark_for_what_a_hand_has_covered_for_long():
    """More may have come since, whose messages were missed."""
    player = Player().show(caps(5)).close().show(caps(9)).show(caps(9), FRESH, covered={0})
    assert player.gained() == 4 and player.bag.checked(CAP)
    assert not player.show(caps(9), 1.0, covered={0}).bag.checked(CAP)
    assert player.show(caps(9), 1.0).bag.checked(CAP)


def test_no_mark_on_the_first_look_alone():
    assert not Player().show(caps(5), 1.0).bag.checked(CAP)


# What was seen


def test_when_each_part_was_last_seen_whole():
    player = Player().show(caps(5), 1.0, part=TOP)
    assert player.bag.looked() == {TOP: 1.0}
    player.show(caps(5), 1.0, part=TOP, covered={9})  # what is remembered of a covered place counts, as nothing moved
    assert player.bag.looked() == {TOP: 2.0}
    player.show({}, 3.0, part=TOP, covered={9})  # here something did, as the second picture of it says
    assert player.bag.looked() == {TOP: 2.5}
    player.bag.forget()
    assert player.bag.looked() == {}


def test_a_tab_with_a_place_never_read_is_not_seen():
    player = Player().show(caps(5), covered={9}).close().show(caps(50), covered={9})
    assert player.gained() == 0 and player.bag.looked() == {}


# Made-up grinds, whose truth is known. A limit that fails here is a fault to look into, not a limit to loosen (the item's plan, step 2).

SEEDS = range(5000, 5006)
SOUND = ("plain", "stacks run over", "party: 60% missed")
OTHER = ("40 places", "moves", "40, hand, covers, moves", "5 unnamed, 3 learned", "a shop, its coin covered", "handed in or thrown away", "everything, 40")


@pytest.mark.parametrize("name", SOUND)
def test_sound_grinds_are_right_and_marked(name):
    for seed in SEEDS:
        for item in grind(seed, SCENES[name], Bag):
            assert (item.gained, item.checked) == (item.truth, True), (seed, item)


@pytest.mark.parametrize("name, tab", [*((name, "etc") for name in OTHER), *((name, "use") for name in SOUND + OTHER), *((name, "equip") for name in EQUIPMENT)])
def test_no_grind_counts_too_much(name, tab):
    """Nor does it at any moment on the way."""
    for seed in SEEDS:
        for item in grind(seed, replace((SCENES | EQUIPMENT)[name], tab=tab), Bag):
            assert item.gained <= item.truth + 2 and item.highest <= 2 and (tab != "use" or item.used <= item.truly_used), (seed, item)


# Of these the rule is known to be wrong at times, because no picture showed what the player did: `plan/model/model.py` says how often.
UNSEEN = ("stacks put together", "55, put together, moves", "40, puts, moves, hand, covers", "picked up after a while", "40, picked up after a while", "picked up after a shop")


@pytest.mark.parametrize("name, tab", [(name, tab) for name in PLAY for tab in ("etc", "use")])
def test_kinds_of_play_that_a_reviewer_tried(name, tab):
    wrong = 0
    for seed in SEEDS:
        for item in grind(seed, replace(PLAY[name], tab=tab), Bag):
            wrong += item.highest > 2 or item.gained > item.truth
            assert not item.checked or item.gained <= item.truth, (seed, item)
    assert wrong <= (2 if name in UNSEEN else 0)


@pytest.mark.parametrize("name", [name for name in ARROWS if "picked up" not in name])
def test_no_archer_gains_less_than_was_told_or_more_than_came(name):
    for seed in SEEDS:
        for item in grind(seed, ARROWS[name], Bag):
            assert item.by_messages <= item.gained <= item.truth + 2 and item.used <= item.truly_used, (seed, item)


def test_an_archer_who_throws_stacks_down():
    """What was picked up again counts only where no picture showed the stack before or its empty place after."""
    found = [item for seed in SEEDS for item in grind(seed, ARROWS["arrows, thrown and picked up"], Bag)]
    assert sum(item.by_messages > item.truth for item in found) > 5 and sum(item.gained > item.truth for item in found) <= 1


class NeverForgets(Bag):
    def _forget_covered(self, time, changes):
        self._last = [None] * SLOTS


class CountsNewNames(Bag):
    def look(self, time, part, places):
        super().look(time, part, [Thing("without a name", 1) if place == UNNAMED else place for place in places])


@pytest.mark.parametrize("rule, scene", [(NeverForgets, replace(SCENES["open, moves, hand"], moves=0.1)), (CountsNewNames, SCENES["unnamed, learned, moves"])])
def test_the_grinds_notice_a_rule_that_counts_too_much(rule, scene):
    assert any(item.highest > 20 or item.gained > item.truth + 20 for seed in SEEDS for item in grind(seed, scene, rule))


# After End, where the player only shows the tab once more: a hand that rests over it (`Bag.ending`)


def after_end(player):
    player.bag.ending = True
    return player.close(5)


LEAVES = 20  # the place of the leaves in `OTHERS`


def test_after_end_a_covered_place_is_taken_as_it_was():
    player = after_end(Player().show(caps(5)).close().told(times=2)).show(caps(9), LATE, covered={LEAVES})
    assert player.gained() == 2  # not yet: the hand may only pass
    player.show(caps(9), 1.0, covered={LEAVES})
    assert player.gained() == 4 and player.bag.looked() == {WHOLE: player.time}
    assert player.bag.checked(CAP)


def test_before_end_it_is_not():
    player = Player().show(caps(5)).close().show(caps(9), 10.0, covered={LEAVES})
    assert player.gained() == 0


def test_what_lies_under_the_hand_keeps_its_count():
    player = after_end(Player().show(caps(5)).close().told("Leaf", times=2)).show(caps(9), covered={LEAVES})
    assert player.gained("Leaf") == 2 and not player.bag.checked("Leaf") and player.gained() == 4


def test_a_thing_of_which_one_stack_is_under_the_hand():
    """Its messages told of the same ones that the stack in sight shows."""
    player = after_end(Player().show(caps(77) | caps(53, 1)).close().told(times=43)).show(caps(77) | caps(98, 1), covered={0})
    assert player.gained() == 43
    assert player.show(caps(100) | caps(98, 1)).gained() == 68


@pytest.mark.parametrize("after", [caps(5, 9), caps(5) | {21: EMPTY}, caps(5) | {9: Thing("Leaf", 7)}, caps(5) | {21: UNNAMED}, caps(5) | {9: UNNAMED}],
                         ids=["a thing moved", "a thing left", "what was under the hand elsewhere", "a thing lost its name", "a thing without a name came"])
def test_a_tab_in_which_something_may_have_moved_waits_for_the_hand(after):
    player = after_end(Player().show(caps(5)).close())
    seen = player.bag.looked()
    assert player.show(after, 10.0, covered={LEAVES}).bag.looked() == seen


def test_a_new_thing_that_may_be_the_one_without_a_name_under_the_hand():
    player = after_end(Player().show(caps(5) | {8: UNNAMED}).close())
    seen = player.bag.looked()
    assert player.show(caps(5) | {9: Thing("Snail Shell", 40)}, 10.0, covered={8}).bag.looked() == seen


def test_a_covered_place_that_was_empty_may_hold_more():
    """The bag can only raise a count then, and no count is checked."""
    player = after_end(Player().show(caps(98)).close().told(times=8)).show(caps(100), covered={9})
    assert player.gained() == 8 and not player.bag.checked(CAP)
    player = after_end(Player().show(caps(5)).close().told(times=2)).show(caps(9), covered={9})
    assert player.gained() == 4 and not player.bag.checked(CAP)
    assert player.show(caps(9)).gained() == 4 and player.bag.checked(CAP)


def test_potions_beside_an_empty_place_under_the_hand_are_not_said_to_be_used():
    """Some may lie under it."""
    player = after_end(Player("use").show({0: Thing(POTION, 100)}).close()).show({0: Thing(POTION, 62)}, covered={9})
    assert player.bag.count(POTION) == (0, 0)
    assert player.show({0: Thing(POTION, 62)}, covered={LEAVES}).bag.count(POTION) == (0, 38)


def test_a_new_thing_beside_an_empty_place_under_the_hand():
    player = after_end(Player().show({}).close().told(times=3)).show(caps(2), covered={9})
    assert player.gained() == 3


def test_a_tab_that_is_mostly_covered_was_not_seen():
    player = after_end(Player().show(caps(5)).close())
    seen = player.bag.looked()
    assert player.show(caps(9), 10.0, covered=set(range(5, 16))).bag.looked() == seen


def test_a_tab_never_seen_whole_has_nothing_to_go_by():
    player = after_end(Player().show(caps(5), covered={9}).close())
    assert player.show(caps(5), 10.0, covered={9}).bag.looked() == {}


# The top and the end of a larger tab make a whole one


class Larger(Player):
    """A tab of eight rows, of which the window shows six; `rows` are how many more than six it has."""

    rows = 2
    STUFF = {10: Thing("Leaf", 7), 17: Thing("Tree Branch", 3), 22: Thing("Snail Shell", 40), 27: Thing("Firewood", 9)}  # in both halves

    def half(self, things, part, seconds=1.5, covered=()):
        first = 0 if part == TOP else self.rows * 5
        places = [None if i in covered else (self.STUFF | things).get(i, EMPTY) for i in range(first, first + SLOTS)]
        for _ in range(round(seconds * 2)):
            self.time += 0.5
            self.bag.look(self.time, part, places)
        return self

    def tour(self, things, parts=(TOP, END), between=0.0):
        self.half(things, parts[0])
        self.time += between
        return self.half(things, parts[1])


@pytest.mark.parametrize("parts", [(TOP, END), (END, TOP)])
@pytest.mark.parametrize("place", [2, 12, 37])
def test_a_larger_tab_is_whole_when_its_top_and_end_fit(parts, place):
    player = Larger().tour(caps(5, place), parts).close().told(times=2).tour(caps(25, place), parts)
    assert player.gained() == 20 and player.bag.checked(CAP) and WHOLE in player.bag.looked()


def test_messages_read_twice_are_set_down_in_a_larger_tab():
    assert Larger().tour(caps(5)).close().told(times=9).tour(caps(12)).gained() == 7


def test_a_thing_new_to_a_larger_tab():
    assert Larger().tour({}).close().told().tour(caps(4, 36)).gained() == 4


def test_a_stack_carried_from_one_half_to_the_other_is_no_gain():
    player = Larger().tour(caps(40, 1)).close().tour(caps(40, 36))
    assert player.gained() == 0


@pytest.mark.parametrize("between, whole", [(5.0, True), (JOIN, False)])
def test_halves_read_long_after_each_other_do_not_make_a_whole(between, whole):
    assert (WHOLE in Larger().tour(caps(5), between=between).bag.looked()) == whole


def test_a_gain_told_between_the_two_halves_counts_once():
    for has_it in (0, 1):
        player = Larger().tour(caps(5, 12)).close()
        player.half(caps(5 + has_it, 12), TOP).told(after=0.2).half(caps(6, 12), END)
        assert player.gained() == 1
        assert player.close().tour(caps(6, 12)).gained() == 1


def test_halves_that_fit_in_two_ways_are_not_joined():
    """The same three things in each row."""
    same = {row * 5 + i: Thing(name, 1) for row in range(8) for i, name in enumerate(("Leaf", "Firewood", "Snail Shell"))}
    player = Larger()
    player.STUFF = same
    assert WHOLE not in player.tour({}).bag.looked()


def test_halves_with_two_names_in_common_are_not_joined():
    player = Larger()
    player.STUFF = {10: Thing("Leaf", 7), 14: Thing("Leaf", 3), 22: Thing("Snail Shell", 40)}
    assert WHOLE not in player.tour({}).bag.looked()


def test_halves_between_which_a_stack_was_moved_wait_for_the_next_look():
    opal = Thing("Opal Ore", 30)
    for before, after in ((caps(40, 12), caps(40, 36)), (caps(40, 2), caps(40, 12)), (caps(40, 12) | {2: opal}, caps(40, 2) | {12: opal})):
        player = Larger().tour(before).close()
        player.half(before, TOP).half(after, END)
        assert player.gained() == 0 and player.gained("Opal Ore") == 0
        assert player.half(after, TOP).gained() == 0 and player.close().tour(after | caps(3, 38)).gained() == 3


@pytest.mark.parametrize("parts", [(TOP, END), (END, TOP)])
def test_the_newer_reading_of_a_place_in_both_halves_counts(parts):
    player = Larger().tour(caps(5, 12)).close()
    player.half(caps(5, 12), parts[0]).half(caps(6, 12), parts[1])
    assert player.gained() == 1 and player.bag.checked(CAP)


def test_a_thing_without_a_name_in_one_half_is_the_other_halfs():
    for first, second in (({12: UNNAMED}, caps(9, 12)), (caps(9, 12), {12: UNNAMED})):
        player = Larger().tour(caps(5, 12)).close()
        player.half(first, TOP).half(second, END)
        assert player.gained() == 4 and player.bag.looked()[WHOLE] == player.time
        assert not player.bag.checked(CAP)  # nobody can tell this from a nameless stack that went elsewhere


def test_nothing_fits_in_a_much_larger_tab():
    player = Larger()
    player.rows = 7  # 65 places: the end has nothing in common with the top
    player.STUFF = {i: Thing(f"thing {i}", 1) for i in range(0, 65, 3)}
    player.tour(caps(5, 4)).close().told(times=2).tour(caps(9, 4))
    assert WHOLE not in player.bag.looked() and player.gained() == 4


def test_how_far_down_the_end_lies_is_kept():
    """Later halves must fit that way again, and it settles what would fit in two ways."""
    player = Larger().tour(caps(5)).close()
    player.bag.forget()
    same = {row * 5 + i: Thing(name, 1) for row in range(8) for i, name in enumerate(("Leaf", "Firewood", "Snail Shell"))}
    player.STUFF = same
    assert WHOLE in player.tour({}).bag.looked()
    player.bag.forget()
    player.STUFF, player.rows = Larger.STUFF, 3  # the tab got a row more
    assert WHOLE not in player.tour({}).bag.looked()


def test_another_characters_tab_can_be_of_another_size():
    player = Larger().tour(caps(5)).close()
    player.bag.forget(another=True)
    player.rows = 3
    assert WHOLE in player.tour({}).bag.looked()


def test_what_the_top_had_more_before_the_tab_was_first_whole_is_kept():
    """At Start only the top was shown."""
    player = Larger().half(caps(5), TOP).close().told(times=2).half(caps(15), TOP)
    assert player.gained() == 10
    player.half(caps(15), END)
    assert WHOLE in player.bag.looked() and player.gained() == 10 and not player.bag.checked(CAP)
    assert player.close().told(times=9).tour(caps(21)).gained() == 16


def test_potions_used_before_the_tab_was_first_whole_are_kept():
    player = Larger("use").half({0: Thing(POTION, 100)}, TOP).close().told(POTION, times=2).half({0: Thing(POTION, 60)}, TOP).half({0: Thing(POTION, 60)}, END)
    assert player.bag.count(POTION) == (2, 40)
    assert player.close().tour({0: Thing(POTION, 50)}).bag.count(POTION) == (2, 50)


def test_a_stack_picked_up_before_the_tab_was_first_whole_is_left_out_once():
    player = Larger().half(caps(80), TOP).half({}, TOP).told(count=80, after=0.5).half(caps(80), TOP).half(caps(80), END)
    assert player.gained() == 0
    assert player.close().tour(caps(80)).gained() == 0


def test_after_end_a_half_beside_the_hand_makes_no_whole():
    player = Larger().tour(caps(5)).close().told()
    player.bag.ending, before = True, player.bag.looked()[WHOLE]
    player.half(caps(9), TOP, 4.0, covered={10}).half(caps(9), END)
    looked = player.bag.looked()
    assert looked[WHOLE] == before and min(looked[TOP], looked[END]) > before and player.gained() == 4
    assert player.close().tour(caps(9)).bag.looked()[WHOLE] == player.time


def test_no_mark_when_a_half_had_counted_before_the_tab_was_first_whole():
    player = Larger().half(caps(5), TOP, 3.0).half(caps(8), TOP).half(caps(8), END).close().tour(caps(12))
    assert player.gained() == 7 and not player.bag.checked(CAP)


def test_what_comes_while_the_first_whole_look_settles():
    player = Larger().half(caps(5, 37), END).close(20).half(caps(5, 37), TOP).half(caps(5, 37), END, 1.0).half(caps(6, 37), END, 1.0)
    assert player.gained() == 1
    assert player.close().tour(caps(6, 37)).gained() == 1


def test_potions_thrown_down_and_picked_up_before_the_tab_was_first_whole():
    player = Larger("use").half(caps(80), TOP).half({}, TOP).told(count=80, after=0.5).half(caps(80), TOP).half(caps(80), END)
    assert player.close().told(times=2).tour(caps(82)).bag.count(CAP) == (2, 0)
    assert player.close().tour(caps(30)).bag.count(CAP) == (2, 52)


# Names that a message shortens because its line is too long

CRYSTAL, SHORT = "Dexterity Crystal", "Dexterity Cry..."


def crystals(count):
    return {4: Thing(CRYSTAL, count)}


def test_a_shortened_name_told_after_the_look_that_shows_the_gain():
    player = Player().show(crystals(5)).show(crystals(6), 1.0)
    player.bag.closed()
    assert player.told(SHORT, after=1.0).gained(CRYSTAL) == 1


def test_messages_with_a_shortened_name_that_were_read_twice_are_set_down():
    player = Player().show(crystals(5)).close().told(SHORT, times=3).show(crystals(7))
    assert player.gained(CRYSTAL) == 2 and player.gained(SHORT) == 0 and not player.bag.checked(CRYSTAL)


def test_what_was_told_by_a_shortened_name_and_handed_in_stays():
    player = Player().show(crystals(9)).show(crystals(5)).close().told(SHORT, times=3).show(crystals(5))
    assert player.gained(CRYSTAL) == 3


def test_how_many_were_told_holds_the_shortened_name_too():
    player = Player().show(crystals(5)).told(CRYSTAL).told(SHORT, times=2)
    assert player.bag.told_of(CRYSTAL) == 3


def test_a_shortened_name_has_the_straight_apostrophe_where_the_table_has_a_curly_one():
    name = "Zelya\N{RIGHT SINGLE QUOTATION MARK}s Golden Statue"
    player = Player().show({4: Thing(name, 1)}).close().told("Zelya's Golden St...")
    assert player.gained(name) == 1 and player.gained("Zelya's Golden St...") == 0


def test_a_message_with_a_shortened_name_between_the_readings_of_the_first_look():
    for has_it in (0, 1):
        two = {4: Thing(CRYSTAL, 90), 5: Thing(CRYSTAL, 5)}
        player = Player().show(two, 1.0).told(SHORT, after=0.2).show(two, 1.5, covered={4})
        player.close().show({4: Thing(CRYSTAL, 90), 5: Thing(CRYSTAL, 6 - has_it)})
        assert player.gained(CRYSTAL) == 1


def test_a_second_gain_told_by_a_shortened_name_just_after_the_look_that_shows_the_first():
    player = Player().show(crystals(5)).told(SHORT, after=0.2).show(crystals(6), 1.0)
    player.bag.closed()
    assert player.told(SHORT, after=1.0).gained(CRYSTAL) == 2


def test_a_shortened_name_told_between_the_readings_of_two_halves():
    def halves(first, second, count):
        return [(Thing(CRYSTAL, 90), first), (Thing(CRYSTAL, count), second)] + [(EMPTY, second)] * (SLOTS - 2)
    bag = Bag("etc")
    bag._compare(5.0, WHOLE, halves(5.0, 5.0, 5))
    bag._compare(10.0, WHOLE, halves(10.0, 10.0, 5))
    bag.told(12.0, SHORT, 1)
    bag._compare(13.0, WHOLE, halves(11.0, 13.0, 6))
    assert bag.count(CRYSTAL) == (1, 0)


def test_it_says_when_a_count_may_be_another_one():
    """The tracker works its counts out only then."""
    player = Player().show(caps(5))
    for do in (player.told, player.bag.forget, lambda: player.bag.keep(CAP, 2, 0, 2), lambda: player.show(caps(6))):
        before = player.bag.changes
        do()
        assert player.bag.changes > before
    before = player.bag.changes
    player.close()
    assert player.bag.changes == before


# A long session


def steps(do):
    """How many steps Python's own code takes, which does not depend on how busy the computer is."""
    count, before = 0, sys.gettrace()

    def trace(frame, event, _):
        nonlocal count
        frame.f_trace_opcodes = True
        count += event == "opcode"
        return trace

    sys.settrace(trace)
    try:
        do()
    finally:
        sys.settrace(before)
    return count


@pytest.mark.parametrize("tab, stacks, took, bundle, told, shops", [("use", 1, 2, 15, True, 0), ("use", 8, 1, 1, True, 0), ("etc", 8, 1, 1, True, 0), ("etc", 8, 2, 2, True, 0),
                                                                    ("etc", 8, 0, 1, False, 0), ("use", 8, 1, 1, True, 300)],
                         ids=["archer", "potions", "etc", "etc, several at a time", "no message read", "a shop every five minutes"])
def test_a_look_and_a_message_take_as_long_after_two_hours_as_after_ten_minutes(tab, stacks, took, bundle, told, shops):
    player, held, needed = Player(tab), [900] * stacks, []

    def play(seconds):
        for n in range(int(seconds * 2)):
            i = n // 6 % stacks
            if n % 6 == 0 and held[i] > took:
                held[i] -= took
            if n % 6 == 3:
                held[i] += bundle
                if told and n % 12 == 3:
                    player.told(f"thing {i}", bundle, after=0.6)
            if shops and n % (2 * shops) == shops:
                player.bag.forget()
            player.show({k: Thing(f"thing {k}", count) for k, count in enumerate(held)}, 0.5)

    def drawing():
        if told:
            player.told("thing 0", bundle, after=0.1)
        held[0] += bundle
        player.show({k: Thing(f"thing {k}", count) for k, count in enumerate(held)}, 1.0)
        for name in player.bag.names():
            player.bag.count(name), player.bag.checked(name)

    for seconds in (600, 6600):
        play(seconds)
        needed.append(max(steps(drawing) for _ in range(3)))
    assert needed[1] <= needed[0] * 1.1


def test_what_went_is_forgotten_when_its_message_can_no_longer_come():
    player = Player().show(caps(100))
    for count in range(99, 20, -1):
        player.show(caps(count), 5.0)
    assert len(player.bag._stretches[-1].gone[CAP]) <= BACK / 5 + 1


def test_the_running_sums_of_messages_are_the_sums():
    draw = random.Random(1)
    for _ in range(200):
        told, plain, now = Told(), [], 0.0
        for _ in range(draw.randint(0, 30)):
            now += draw.choice([0, 0.5, 1, 7])
            time, count = max(0.0, now - draw.choice([0, 0, 0, 1, 2.5])), draw.choice([1, 1, 15])
            again = count if draw.random() < 0.3 else 0
            told.add(time, count, again)
            plain.append([time, count, again])
            if draw.random() < 0.2:
                to, most = now - draw.choice([0.5, 1, 3]), draw.randint(1, 20)
                moved = 0
                for entry in sorted((e for e in plain if to < e[0] <= now), key=lambda e: e[0]):
                    take = min(entry[1], most - moved)
                    moved += take
                    plain.append([to, take, min(take, entry[2])])
                    entry[1:] = entry[1] - take, entry[2] - min(take, entry[2])
                assert told.bring_forward(to, now, most) == moved
        after, until = sorted(draw.uniform(-1, now + 1) for _ in range(2))
        between = [(count, again) for time, count, again in plain if after < time <= until]
        assert told.between(after, until) == (sum(count for count, _ in between), sum(again for _, again in between))
        assert told.between(until, after) == (0, 0) or after == until


# What no other test noticed when it was broken


def test_a_message_of_another_thing_leaves_a_rise_alone():
    player = Player().show(caps(5)).show(caps(6), 1.0).told("Tree Branch", after=0.5)
    assert (player.gained("Tree Branch"), player.told(after=1.0).gained()) == (1, 1)


def test_a_message_right_after_the_look_that_shows_it_leaves_the_mark():
    player = Player().show(caps(5)).show(caps(6), 1.0).told(after=LATE - 0.5)
    assert player.gained() == 1 and player.bag.checked(CAP)


def test_as_many_of_another_thing_are_not_the_stack_that_just_left():
    player = Player().show(caps(40)).show({}, 0.5).told("Tree Branch", 40)
    assert player.gained("Tree Branch") == 40


def test_a_stack_picked_up_in_two_halves_one_of_them_before_the_look():
    player = Player().show(caps(50)).show({}, 0.5).told(count=30, after=0.2).show(caps(30), 1.0)
    assert player.gained() == 0
    assert player.told(count=20, after=0.2).show(caps(50)).gained() == 0


@pytest.mark.parametrize("before_the_look", [True, False])
def test_a_stack_that_lay_on_the_ground_is_back_with_one_message(before_the_look):
    """Two shots were fired in the same moment, so the message told of four fewer. A bundle of four that comes later is a gain."""
    player = Player("use").show(caps(80)).show({}, 0.5 if before_the_look else 1.0).told(count=76, after=0.2).show(caps(76), 1.0)
    assert player.gained() == 0
    assert player.told(count=4, after=0.2).show(caps(80)).gained() == 4


def test_a_stack_split_under_the_hand_was_not_used():
    player = Player("use").show(caps(50)).show(caps(20), covered={9})
    assert player.bag.count(CAP) == (0, 0)
    assert player.show(caps(20) | caps(30, 9)).bag.count(CAP) == (0, 0)


def test_beside_a_resting_hand_a_new_thing_counts_but_not_one_that_may_have_come_from_under_it():
    def ended(things):
        player = Player().show(caps(50)).close()
        player.bag.ending = True
        return player, player.time, player.show(things, covered={0}).bag

    player, _, _ = ended({5: Thing(DAGGER, 3)})
    assert player.gained(DAGGER) == 3
    _, click, bag = ended(caps(20, 5))
    assert bag.looked()[WHOLE] < click


def test_beside_a_resting_hand_one_thing_in_the_place_of_another_makes_no_look():
    player = Player().show(caps(50)).close()
    player.bag.ending, click = True, player.time
    assert player.show({0: Thing(DAGGER, 3)}, covered={9}).bag.looked()[WHOLE] < click


@pytest.mark.parametrize("tab, place", [("etc", 0), ("etc", 1), ("use", 0), ("use", 9)])
def test_a_stack_picked_up_before_a_second_picture_lacks_it(tab, place):
    """It comes back to the first free place, which can be another than it had."""
    player = Player(tab).show(caps(80, 5)).show({}, 0.5).told(count=80, after=0.2).show(caps(80, place))
    assert player.bag.count(CAP) == (0, 0)


def test_one_told_while_two_pictures_lack_a_piece_is_another():
    player = Player().show(caps(1)).show({}, 0.5).told(after=0.2).show({}, 0.5)
    assert player.told(after=0.2).gained() == 1


def test_two_things_that_come_in_one_look_wait_for_a_message_each():
    more = {0: Thing(CAP, 6), 20: Thing("Leaf", 8)}
    player = Player().show(caps(5)).show(more, 1.0).told(after=0.5).told("Leaf", after=0.6)
    assert (player.gained(), player.gained("Leaf")) == (1, 1)


@pytest.mark.parametrize("part", [WHOLE, TOP])
def test_of_what_is_only_collected_nothing_is_said_to_be_used(part):
    assert Player().show(caps(50), part=part).show(caps(20), part=part).bag.count(CAP) == (0, 0)


def test_what_the_hand_covers_is_forgotten_when_another_thing_lies_in_a_place():
    player = Player("use").show(caps(50)).show({0: Thing(POTION, 60)}, covered={9})
    assert player.bag.count(CAP) == (0, 0)  # they can lie under the hand


@pytest.mark.parametrize("parts", [(TOP, END), (END, TOP)])
@pytest.mark.parametrize("tab, own", [("etc", (40, 9)), ("use", (40, 9)), ("equip", (1, 1))])
def test_one_drop_after_scrolling_back_counts_once(tab, own, parts):
    """The other end has an older reading of the item, and it is the time of both the first and the newest look at the whole tab."""
    first, other = parts
    here, there = (15, 37) if first == TOP else (37, 15)
    before = caps(own[0], here) | caps(own[1], there)
    after = before | (caps(1, here - 1) if tab == "equip" else caps(own[0] + 1, here))
    player = Larger(tab).tour(before, parts).half(before, first, 1.0).told(after=0.2).half(after, first)
    assert player.gained() == 1
    assert player.close().tour(after, parts).gained() == 1


@pytest.mark.parametrize("told", [True, False])
def test_one_drop_after_scrolling_back_counts_once_with_the_hand_over_the_tab(told):
    before, after = caps(40, 15) | caps(9, 37), caps(41, 15) | caps(9, 37)
    player = Larger().tour(before).half(before, TOP, 1.0)
    if told:
        player.told(after=0.2)
    player.half(after, TOP, 1.0).half(after, TOP, 1.0, covered={5}).close().half(after, TOP, covered={5}).half(after, END)
    assert player.gained() == 1


def test_no_mark_beside_a_stack_that_got_its_name_while_it_was_moved():
    """It looks like a new thing then, all of it gained. The first look had no such name, only something without one."""
    player = Player().show({15: UNNAMED}).close(16).show({15: UNNAMED})
    player.show({}, 1.0, covered={6}).show(caps(73, 6), 0.5).show({}, 3.0, covered={29}).show(caps(74, 29))
    assert player.bag.looked()[WHOLE] == player.time and not player.bag.checked(CAP)


def test_a_name_that_is_gone_for_a_moment_leaves_the_mark():
    player = Player().show(caps(5)).close().show(caps(9)).show({0: UNNAMED}, 1.0).show(caps(9))
    assert player.gained() == 4 and player.bag.checked(CAP)
