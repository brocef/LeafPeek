"""A shop of alike pieces that changes while it is open: a check never ends up on another piece where a picture showed something that speaks against it (work item
2026-12-23-market-analyzer-in-a-shop-of-alike-pieces-that-changes-while-it-is-open-a-hover-s-stats-can-end-up-on). In doubt the check is left out: it counts for no row
and is told as ended. That this touches no sale is held by `test_market_doubt_keeps_sales.py`."""

from __future__ import annotations

import pytest

from leafpeek.helpers.shop_slots import ShopSlots
from leafpeek.plugins.market_analyzer.checks import Check, Checks
from leafpeek.plugins.market_analyzer.visits import row_of
from test_market_analyzer import row, shop

WHOLE, TOP, MIDDLE, END, HIDDEN = (True, True, 0), (True, False, 0), (False, False, 93), (False, True, 186), (None, None, None)  # what the scroll bar says


class Open:
    """An open shop, picture by picture. A letter is a piece's price, so equal letters are alike; a small one is sold, and a dot was not read."""

    def __init__(self):
        self.slots, self.checks, self.now, self.rows = ShopSlots(), Checks(), 0.0, []

    def see(self, text, bar=WHOLE, hover=None, number=None):
        """`hover`: the row whose stats are read in this picture. They are other ones each time, or this `number`."""
        rows = [None if c == "." else row("Blue Avenger", ord(c.upper()), count=int(c.isupper()), sold=c.islower(), category="Equip") for c in text]
        value = {**shop(rows), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
        self.now += 1.0
        self.slots.take(value)
        self.rows = [row_of(raw) for raw in rows]
        self.checks.see(self.rows, self.slots.pages == 1, [self.slots.spot(k) for k in range(len(rows))], self.now, self.slots.page if self.slots.read else None,
                        self.slots.pages, self.slots.number)
        if hover is not None:
            read = self.rows[hover]
            self.checks.add(Check(read.name, None, read.price, 1, (("DEX", number or len(list(self.checks)) + 1, 0),), 0, None, None, None, self.now, read.sold, spot=self.slots.spot(hover)))
        return self

    def part(self):
        """The next part of the own shop's visit begins."""
        self.checks = self.checks.copy()
        return self

    @property
    def checked(self):
        """The rows of the last picture that have a check."""
        return [k for k, one in enumerate(self.rows) if one is not None and self.checks.held(one, self.slots.spot(k)) is not None]


def test_a_check_whose_slot_is_not_known_goes_to_no_alike_row_when_one_of_the_two_sells():
    """The one that sold can be the one that was hovered."""
    game = Open().see("B.", HIDDEN, hover=0).see("bB")
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]


def test_nor_when_one_of_the_two_is_taken_out():
    game = Open().see("BBA", HIDDEN, hover=1).see("BBA")
    assert game.checked == []
    assert game.see("BA").checked == [] and game.see("BA").checked == []


def test_it_still_counts_for_a_row_that_was_always_the_only_one_of_its_kind():
    game = Open().see("BAC", HIDDEN, hover=0).see("BAC")
    assert game.checked == [0] and game.see("BACC").checked == [0]


def test_alike_rows_in_a_picture_whose_page_is_not_known_share_no_check():
    """A second A was put up, and the picture that shows it hides the scroll bar."""
    game = Open().see("BBA").see("BBAA", HIDDEN, hover=2)
    assert game.checked == []
    assert Open().see("BBA", hover=2).see("BBAA", HIDDEN).checked == []


def test_a_piece_put_up_in_the_moment_in_which_another_was_taken_out_hides_nothing():
    """The list stays as long, and just one row differs."""
    game = Open().see("ABBAA", hover=4).see("ABAAA")
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]


def test_another_price_in_one_slot_leaves_the_checks_of_the_others():
    assert Open().see("ABCD", hover=3).see("AECD").checked == [3]
    assert Open().see("BACA", hover=2).see("BCCA").checked == [2]


def test_a_page_turned_while_the_bar_was_hidden_takes_no_check():
    game = Open().see("AABBAA", TOP, hover=0).see("ABBAAA", HIDDEN)
    assert game.see("ABBAAA", END).checked == []
    assert game.see("AABBAA", TOP).checked == [0]


@pytest.mark.parametrize("first, second, after, then, kept", [
    ("AAAAAA", "AB", "B", "AAAAAA", False),  # the A of the second page moved up, or was taken out itself
    ("AAAAAA", "CB", "B", "AAAAAA", True),  # a C would stand at the end of the first page
    ("AAAAAA", "CB", "B", "AAAAA.", False),  # and it can stand there
    ("ABCDEF", "FG", "G", "ABCDEF", True),  # nothing else is alike to the piece
])
def test_a_row_that_went_from_the_next_page_can_have_moved_up(first, second, after, then, kept):
    game = Open().see(first, TOP, hover=0).see(second, END).see(after, END).see(then, TOP)
    assert game.checked == ([0] if kept else [])


def test_what_was_doubted_stays_so_in_the_next_part_of_the_own_shop_s_visit():
    game = Open().see("BBA", HIDDEN, hover=1)
    game.checks = game.checks.copy()
    assert game.see("BA").checked == []
    game = Open().see("AAAAAA", TOP, hover=0).see("CB", END).see("B", END)
    game.checks = game.checks.copy()
    assert game.see("AAAAAA", TOP).checked == [0]


# After the review: a check does not end where nothing in the shop changed

@pytest.mark.parametrize("text, hover", [("Bb", 0), ("Bb", 1), ("BAb", 0), ("bcBCA", 2)])
def test_a_row_that_was_sold_before_the_hover_is_not_taken_for_the_one_that_was_hovered(text, hover):
    """One of two alike rows was sold, and the scroll bar was hidden: a piece for sale and a sold one are never one."""
    game = Open().see(text, HIDDEN, hover=hover)
    assert game.checked == []  # which page it is, and whether other such rows are there, is not known
    assert game.see(text).checked == [hover] and game.see(text, HIDDEN).checked == [hover]


def test_nor_is_one_that_was_read_as_sold_in_an_earlier_picture():
    game = Open().see("bBA").see("b.C", HIDDEN).see(".BA", HIDDEN, hover=1)
    assert game.see("bBA").checked == [1]


@pytest.mark.parametrize("before", [["ABC"], ["cAC", "AC"]])
def test_a_check_that_lost_its_slot_is_in_doubt_once_a_sold_row_is_seen_beside_the_other(before):
    """The last page shows other rows, among them a C and a sold one. Any sold C that was there at the hover was cleared before."""
    game = Open().see("DEFGHI", TOP).see("OPQRST", MIDDLE).see(before[0], END, hover=2)
    for text in before[1:]:
        assert game.see(text, END).checked == [1]
    for text, bar in (("cJCLMN", END), ("OPQRST", MIDDLE), ("DEFGHI", TOP), ("cJCLMN", END)):
        assert game.see(text, bar).checked == []


@pytest.mark.parametrize("first, hover, then", [("Bb", 0, "bb"), ("Bb", 0, "b"), ("Bb", 1, "bb"), ("Bb", 1, "b"), ("BbA", 0, "bA")])
def test_once_one_more_has_sold_nobody_knows_which_it_was(first, hover, then):
    assert Open().see(first, HIDDEN, hover=hover).see(then).checked == []
    game = Open().see(first, HIDDEN, hover=hover).see(first).see(then)
    assert game.checked == [] and game.see(then).checked == []


def test_a_sold_row_that_was_not_read_in_the_hover_s_picture_can_be_the_one_that_was_hovered():
    assert Open().see(".B", HIDDEN, hover=1).see("bB").checked == []


def test_a_check_in_doubt_goes_to_no_row_while_the_bar_is_hidden_either():
    """Another B was put up, and then the first one sold."""
    game = Open().see("DBA", HIDDEN, hover=1).see("DBA")
    assert game.checked == [1]
    assert game.see("DBAB").checked == [] and game.see("DbAB", HIDDEN).checked == []


def test_a_sold_row_and_one_for_sale_in_a_picture_of_no_known_page_can_be_either_of_two():
    """The first B was taken out and a D put up; then the D was taken out and an A put up. That A is not the one that was hovered."""
    game = Open().see("BaBA").see("aBAD", HIDDEN, hover=2)
    assert game.see("aB.A", HIDDEN).checked == []


def test_a_page_turned_and_turned_back_while_the_bar_was_hidden_ends_no_check():
    """The second page looks as if the first row had been taken out of the first. A picture without the bar speaks against no check."""
    assert Open().see("AABBAA", TOP, hover=0).see("ABBAAA", HIDDEN).see("AABBAA", TOP).checked == [0]


def test_a_piece_that_sold_in_the_hover_s_own_picture_is_not_one_more_for_sale():
    """It was seen for sale just before, and the bar was hidden then."""
    assert Open().see("CDEF.").see("CDEfG", HIDDEN, hover=3).see("CDEfG").checked == [3]
    game = Open().see("CFEF.").see("CFEfG", HIDDEN, hover=3)  # with another one for sale beside it, that one must still be so
    assert game.see("CFEfG").checked == [3] and Open().see("CFEF.").see("CFEfG", HIDDEN, hover=3).see("CfEG").checked == []


def test_a_check_left_out_comes_back_on_no_row():
    """Page 1 loses a row while the last page is not in sight, and one of the alike rows there is another piece now."""
    game = Open().see("CDEFGH", TOP).see("aAAAAA", END, hover=4).see("AAAAAB", HIDDEN).see("aAAA.A", END).see("DEFGHa", TOP)
    for text in ("aAAA.A", "aAAAAA", "aAAAAA"):
        assert game.see(text, END).checked == []


# What a check that is left out leaves behind

LEFT_OUT = ("ABBAA", 4, "ABAAA")  # B was taken out and an A put up: the last row can be either A


def left_out(number=None):
    first, hover, then = LEFT_OUT
    return Open().see(first, hover=hover, number=number).see(then)


def told(game):
    return [(c.stats[0][1], c.spot, c.sold, c.ended) for c in game.checks]


def test_a_row_whose_check_was_left_out_is_hovered_again():
    game = left_out(7).see("ABAAA", hover=4, number=8)
    assert game.checked == [4] and told(game) == [(7, ("top", 4), False, 2.0), (8, ("top", 4), False, None)]


def test_what_it_read_can_be_read_again_and_counts_then():
    """The same numbers in the same slot, or in another one. Not where the page is not known: one piece would have two records, and count as two sales."""
    game = left_out(7).see("ABAAA", hover=4, number=7)
    assert game.checked == [4] and told(game) == [(7, ("top", 4), False, None), (7, ("top", 4), False, 2.0)]
    assert [c.read for c in game.checks] == [3.0, 1.0]  # its time names a check, and the one that ended stays so in every record
    assert left_out(7).see("ABAAA", hover=3, number=7).checked == [3]
    game = Open().see("DBAB", HIDDEN, hover=1, number=7).see("DBAB").see("DBA").see("DBA")
    assert game.checked == [] and [c.ended for c in game.checks] == [4.0]
    assert game.see("DBA", hover=1, number=7).checked == [1]
    game = left_out(7).see("ABAAAC", HIDDEN, hover=4, number=7)
    assert told(game) == [(7, ("top", 4), False, 2.0)]


def test_a_sold_piece_s_check_is_told_as_sold_and_counts_for_no_row():
    """The piece did sell, whichever row it is now."""
    game = Open().see("ABBaa", hover=4, number=7).see("ABaaa")
    assert game.checked == [] and told(game) == [(7, ("top", 4), True, None)] and all(held is None for *_, held in game.checks.slots())
    assert game.see("ABaaa", hover=4, number=7).checked == [4] and told(game) == [(7, ("top", 4), True, None)] and [c.read for c in game.checks] == [1.0]
    game = Open().see("ABBaa", hover=4, number=7).see("ABaaa").part()
    assert game.checked == [] and told(game) == [(7, ("top", 4), True, None)]


def test_no_slot_names_a_check_that_was_left_out():
    """So no later visit takes it over: the stored slot has no check, and the check is stored as ended."""
    game = left_out()
    assert [held for *_, held in game.checks.slots()] == [None] * 5 and [c.ended for c in game.checks] == [2.0]
    assert [spot for spot, *_, held in game.checks.spots() if held is not None] == [("top", 4)]  # `follow` gives that row no older check


def test_a_part_of_the_own_shop_s_visit_that_ends_keeps_what_ended_in_it():
    game = left_out()
    part = game.checks
    assert game.part().checked == [] and list(game.checks) == [] and [c.ended for c in part] == [2.0]
    assert game.see("ABAAA").checked == [] and list(game.checks) == []
    assert game.see("ABAAA", hover=4, number=9).checked == [4] and told(game) == [(9, ("top", 4), False, None)]


def test_a_hover_on_a_page_turned_unseen_brings_back_no_check_that_was_left_out():
    """The same numbers were read while the bar was hidden, and then it showed another page: that hover can have been there."""
    game = Open().see("AAAAAA", TOP, hover=0, number=7).see("AB", END).see("B", END).see("AAAAAA", TOP)
    assert game.checked == [] and game.see("AAAAAA", HIDDEN, hover=0, number=7).checked == [0]
    assert game.see("B", END).see("AAAAAA", TOP).checked == [] and told(game)[0] == (7, ("top", 0), False, 4.0)


def test_a_check_made_on_a_page_that_was_turned_unseen_is_kept_when_the_next_picture_is_of_another_page():
    """The second hover was on page 2 while the bar was hidden; then page 1 came in sight."""
    game = Open().see("CEcDEB", END).see("CEc.EB", HIDDEN, hover=4).see("CcDEBC", HIDDEN).see("ABDCAC", TOP)
    assert [(c.spot, c.ended) for c in game.checks] == [(None, None)]


def test_nor_is_anything_else_of_the_last_picture_forgotten_there():
    assert Open().see("Bb", HIDDEN, hover=0).part().see("Bb").checked == [0]
    assert Open().see("BBA", hover=2).see("BBAA", HIDDEN).part().checked == []
    assert Open().see("BaBA").see("aBAD", HIDDEN, hover=2).see("aB.A", HIDDEN).part().checked == []


@pytest.mark.parametrize("second, kept", [("CCCCCC", True), ("ACCCCC", False), ("CCCCCA", True)])
def test_a_row_that_went_from_the_last_page_can_have_moved_every_page_before_it(second, kept):
    """What stands at the end of the first page then is the first row of the second."""
    game = Open().see("AAAAAA", TOP, hover=0).see(second, MIDDLE).see("DB", END).see("B", END).see("AAAAAA", TOP)
    assert game.checked == ([0] if kept else [])


def test_a_page_looked_at_since_has_lost_what_was_said_of_it():
    """A C can have moved up from the last page, but the first page shows none. Then an A goes from there."""
    game = Open().see("AAAAAA", TOP, hover=0).see("CAD", END).see("AD", END).see("AAAAAA", TOP)
    assert game.checked == [0]
    assert game.see("D", END).see("AAAAAA", TOP).checked == []
