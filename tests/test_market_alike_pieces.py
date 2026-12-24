"""A shop of alike pieces that changes while it is open: a check never ends up on another piece where a picture showed something that speaks against it (work item
2026-12-23-market-analyzer-in-a-shop-of-alike-pieces-that-changes-while-it-is-open-a-hover-s-stats-can-end-up-on). Each test is one cause found in made-up shops."""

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

    def see(self, text, bar=WHOLE, hover=None):
        """`hover`: the row whose stats are read in this picture."""
        rows = [None if c == "." else row("Blue Avenger", ord(c.upper()), count=int(c.isupper()), sold=c.islower(), category="Equip") for c in text]
        value = {**shop(rows), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
        self.now += 1.0
        self.slots.take(value)
        self.rows = [row_of(raw) for raw in rows]
        self.checks.see(self.rows, self.slots.pages == 1, [self.slots.spot(k) for k in range(len(rows))], self.now, self.slots.page if self.slots.read else None,
                        self.slots.pages, self.slots.number)
        if hover is not None:
            read = self.rows[hover]
            self.checks.add(Check(read.name, None, read.price, 1, (("DEX", len(list(self.checks)) + 1, 0),), 0, None, None, None, self.now, read.sold, spot=self.slots.spot(hover)))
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


def test_the_only_piece_of_its_kind_is_found_again_after_such_a_moment():
    """Before, its check was lost."""
    assert Open().see("ABCD", hover=3).see("ACDE").checked == [2]
    assert Open().see("ABCD", hover=1).see("ACDB").checked == []  # the B at the end is another one


def test_another_price_in_one_slot_leaves_the_checks_of_the_others():
    assert Open().see("ABCD", hover=3).see("AECD").checked == [3]
    assert Open().see("BACA", hover=2).see("BCCA").checked == [2]  # that more pieces went and others came explains it too, with more changes


def test_a_check_without_a_slot_ends_with_the_row_that_it_can_be_of():
    """A was taken out, and another A put up."""
    game = Open().see("ADB", HIDDEN, hover=0).see("ADB")
    assert game.checked == [0]
    assert game.see("DBA").checked == [] and [c.ended for c in game.checks] == [3.0]


def test_the_check_of_a_sold_piece_without_a_slot_goes_to_no_other_piece_that_sells():
    game = Open().see("Ba").see("BaA", HIDDEN).see("Ba.", HIDDEN, hover=1)
    assert game.see("BA").checked == [] and game.see("Ba").checked == [] and [(c.sold, c.ended) for c in game.checks] == [(True, None)]


def test_a_page_of_other_rows_ends_a_check_without_a_slot_too():
    game = Open().see("ABCDEF", HIDDEN, hover=0).see("ABCDEF")
    assert game.checked == [0] and game.see("GHIJKA").checked == []


def test_a_change_seen_while_the_bar_was_hidden_speaks_against_a_check():
    """B was taken out and a C put up; the next picture does not read the second row."""
    game = Open().see("DBC", hover=2).see("DCC", HIDDEN)
    assert game.checked == [] and game.see("D.C").checked == [] and game.see("DCC").checked == []


def test_a_sold_row_that_is_for_sale_while_the_bar_is_hidden_says_that_rows_moved():
    game = Open().see("aAAAAA", TOP).see("aAAAAA", TOP, hover=4).see("AAAAA.", HIDDEN)
    assert game.checked == [] and game.see("AAAAAA", TOP).checked == []


def test_the_only_piece_of_its_kind_keeps_its_check_while_the_bar_is_hidden():
    assert Open().see("DBC", hover=2).see("DCE", HIDDEN).see("DCE").checked == [1]


def test_rows_only_move_up_so_one_further_down_is_another_piece():
    """B was taken out and another B put up, in a picture that hides the scroll bar."""
    game = Open().see("CBD", hover=1).see("C.B", HIDDEN)
    assert game.checked == [] and game.see("CDB").checked == []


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
