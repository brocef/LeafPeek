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


PAGE_ONE, PAGE_TWO = "AABBAA", "ABBAAA"  # the second as if the first row had been taken out of the first, which is one change; back again takes more


def test_a_picture_that_more_than_two_changes_would_have_to_explain_shows_another_page():
    game = Open().see(PAGE_ONE, TOP, hover=0).see("BABABB", HIDDEN)
    assert game.checked == [] and [c.ended for c in game.checks] == [None] and game.see(PAGE_ONE, TOP).checked == [0]


def test_a_page_turned_and_turned_back_while_the_bar_was_hidden_ends_no_check():
    assert Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see(PAGE_ONE, TOP).checked == [0]


@pytest.mark.parametrize("hidden", [PAGE_TWO, "BBAACC"])  # one row taken out, or two
def test_where_few_changes_explain_the_picture_the_check_waits_for_the_bar(hidden):
    game = Open().see(PAGE_ONE, TOP, hover=0).see(hidden, HIDDEN)
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]  # as it is stored, should the shop close now
    assert game.see("AABB.A", TOP).checked == [] and game.see("AA.BAA", TOP).checked == [] and game.see(PAGE_ONE, TOP).checked == [0]
    assert [c.ended for c in game.checks] == [None]


def test_nor_does_it_wait_in_vain_where_another_page_comes_first():
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see(PAGE_TWO, END)
    assert game.see(PAGE_ONE, TOP).checked == [0]


def test_a_check_waits_over_a_look_at_another_page():
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see("AABB.A", TOP).see("CC", END)
    assert [c.ended for c in game.checks] == [2.0] and game.see(PAGE_ONE, TOP).checked == [0]


@pytest.mark.parametrize("then", [PAGE_TWO, "AABBAa", "AABBAC", "AABBA"])
def test_a_page_that_is_not_as_it_was_ends_what_waited(then):
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see(then, TOP)
    assert game.checked == [] and game.see(then, TOP).checked == [] and [c.ended for c in game.checks] == [2.0]


def test_two_changes_that_give_the_same_page_end_it_too():
    """The sold A was cleared, and the next one sold. The hovered piece stands one row further up now."""
    game = Open().see("aAAAAA", TOP, hover=4).see("AAAAAA", HIDDEN).see("aAAAAA", TOP)
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]


def test_such_a_picture_says_nothing_of_a_later_hover():
    game = Open().see("aAAAAA", TOP, hover=4).see("AAAAAA", HIDDEN).see("aAAAAA", TOP, hover=4)
    assert game.see("AAAAAB", HIDDEN).checked == [] and game.see("aAAAAA", TOP).checked == [4]  # three changes there and back


def test_in_a_shop_of_one_page_no_page_was_turned():
    game = Open().see("AABBA", hover=0).see("ABBAA", HIDDEN).see("AABBA")
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]


def test_a_check_made_on_a_page_that_was_turned_unseen_is_kept_when_the_next_picture_is_of_another_page():
    """The second hover was on page 2 while the bar was hidden; then page 1 came in sight."""
    game = Open().see("CEcDEB", END).see("CEc.EB", HIDDEN, hover=4).see("CcDEBC", HIDDEN).see("ABDCAC", TOP)
    assert [(c.spot, c.ended) for c in game.checks] == [(None, None)]


def test_a_row_hovered_again_while_its_check_waits_has_one_check():
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see("AABBA.", TOP, hover=0).see(PAGE_ONE, TOP)
    assert game.checked == [0] and [(c.stats[0][1], c.ended) for c in game.checks] == [(1, 2.0), (2, None)]


def test_and_the_checks_of_the_other_rows_wait_on():
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_ONE, TOP, hover=4).see(PAGE_TWO, HIDDEN).see("AABBA.", TOP, hover=0)
    assert game.checked == [0] and game.see(PAGE_ONE, TOP).checked == [0, 4]


def test_a_piece_hovered_again_while_the_bar_was_hidden_has_one_check():
    game = Open().see(PAGE_ONE, TOP, hover=0, number=7).see(PAGE_TWO, HIDDEN).see(PAGE_ONE, HIDDEN, hover=0, number=7)
    assert game.see(PAGE_ONE, TOP).checked == [0] and [(c.spot, c.ended) for c in game.checks] == [(("top", 0), None)]


def test_a_sold_piece_s_check_waits_too_and_does_not_end():
    """What was read of a piece that sold stays true, for no slot."""
    game = Open().see("AbABAB", TOP, hover=1).see("bABABA", HIDDEN)
    assert game.checked == [] and [(c.sold, c.ended) for c in game.checks] == [(True, None)]
    assert game.see("AbABAB", TOP).checked == [1]
    game = Open().see("AbABAB", TOP, hover=1).see("bABABA", HIDDEN).see("bABABA", TOP)
    assert game.checked == [] and [(c.sold, c.ended) for c in game.checks] == [(True, None)]


def test_what_waits_goes_on_into_the_next_part_of_the_own_shop_s_visit():
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN)
    part, game.checks = game.checks, game.checks.copy()
    assert game.see(PAGE_ONE, TOP).checked == [0] and [c.ended for c in part] == [2.0]
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).part().see(PAGE_TWO, TOP)
    assert game.checked == [] and [c.ended for c in game.checks] == [2.0]
    game = Open().see(PAGE_ONE, TOP, hover=0).see(PAGE_TWO, HIDDEN).see("AABB.A", TOP).part().see("CC", END)
    assert [c.ended for c in game.checks] == [2.0]


def test_nor_is_anything_else_of_the_last_picture_forgotten_there():
    assert Open().see("Bb", HIDDEN, hover=0).part().see("Bb").checked == [0]
    assert Open().see("BBA", hover=2).see("BBAA", HIDDEN).part().checked == []
    assert Open().see("BaBA").see("aBAD", HIDDEN, hover=2).see("aB.A", HIDDEN).part().checked == []


# A row that one picture alone had as sold

@pytest.mark.parametrize("next_page, kept", [(None, False), ("FG", False), ("GF", True)])
def test_the_last_row_of_a_full_page_can_have_been_cleared_and_an_alike_one_moved_up(next_page, kept):
    """It sells, is cleared, and the first row of the next page stands in its place."""
    game = Open()
    if next_page:
        game.see("ABCDEF", TOP).see(next_page, END).see("ABCDEF", TOP)
        game.slots.pages = game.checks.pages = 2 if kept else None  # no picture says that no page lies between
    game.see("ABCDEF", TOP, hover=5).see("ABCDEf", TOP).see("ABCDEF", TOP)
    assert game.checked == ([5] if kept else []) and [(c.sold, c.ended) for c in game.checks] == [(not kept, None)]


def test_what_was_first_on_the_next_page_can_have_gone_too():
    """The last page lost its first row, so the second page can begin with its second row now, an F."""
    game = Open().see("ABCDEF", TOP).see("GFIJKL", MIDDLE).see("MN", END).see("ABCDEF", TOP, hover=5).see("ABCDEf", TOP)
    assert game.see("ABCDEF", TOP).checked == [5]  # a G would stand there
    game = Open().see("ABCDEF", TOP).see("GFIJKL", MIDDLE).see("MN", END).see("N", END).see("ABCDEF", TOP, hover=5).see("ABCDEf", TOP)
    game.checks.pages = game.slots.pages = 3
    assert game.see("ABCDEF", TOP).checked == []


def test_nor_is_such_a_sale_taken_back_among_alike_rows():
    assert Open().see("ABAAAA", TOP, hover=3).see("ABAaAA", TOP).see("ABAAAA", TOP).checked == []
    assert Open().see("ABAAAC", TOP, hover=3).see("ABAaAC", TOP).see("ABAAAC", TOP).checked == [3]  # the C would have moved up


@pytest.mark.parametrize("first, bar", [("ABCDEF", WHOLE), ("ABCDEF", END), ("ABAAA", WHOLE)])
def test_where_no_row_follows_a_cleared_one_would_leave_a_gap(first, bar):
    k = len(first) - 1
    assert Open().see(first, bar, hover=k).see(first[:k] + first[k].lower(), bar).see(first, bar).checked == [k]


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
