"""The rows of a player's shop that are covered now (`leafpeek.helpers.RememberedShop`), in made-up shops. A letter is a row, each at a price of its own; `.`
does not read. A picture is written as its rows. Work item:
2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop."""

from __future__ import annotations

import pytest

from leafpeek.helpers import RememberedShop
from leafpeek.plugin import Area, State, Value

FIRST, SECOND, MIDDLE, WHOLE, HIDDEN = (True, False, 0), (False, True, 186), (False, False, 93), (True, True, 0), (None, None, None)


def raw(letter, count=1, sold=False):
    return {"name": f"Item {letter}", "price": ord(letter), "per_bundle": 1, "count": count, "sold": sold}


class Looks:
    """Shows pictures of a shop to a helper, half a second apart."""

    def __init__(self):
        self.shop, self.now = RememberedShop(), 100.0

    def state(self, value, mouse=None, picture=True):
        values = {} if value is None else {"player_shop": Value(value, self.now, True)}
        areas = {} if value is None else {"player_shop": Area(0, 0, 512, 400, "", 1)}
        if mouse is not None:  # an item's name, the row that the hand is on, and what else is told of it
            letter, k, *more = mouse
            more = dict(*more)
            one = {"name": f"Item {letter}", "place": [120, 156 + 40 * k + 10 + 36, 224, 200], "at_edge": False, "mouse": [50, 156 + 40 * k + 10], **more}
            values["equipment_numbers"] = Value((one,), self.now - one.pop("seconds_old", 0), True)
            areas["descriptions"] = Area(0, 0, 900, 700, "", 1)
        return State(self.now, values, areas, 1, 1.0, self.now if picture else None)

    def look(self, rows, bar=FIRST, seller="Ann", title="Shop", mouse=None, seconds=0.5, covered=(), **more):  # `seconds`: until the next picture
        """What can be shown of this picture's rows: a capital is read now, a small letter remembered. `covered`: as the reader says it."""
        given = [None if one == "." else more.get(one) or raw(one) for one in rows]
        value = {"seller": seller, "title": title, "rows": given, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2], "covered": covered}
        self.shop.follow(self.state(value, mouse))
        self.now += seconds
        return self.said()

    def away(self, seconds=0.5, picture=True):
        self.shop.follow(self.state(None, picture=picture))
        self.now += seconds

    def said(self):
        return "".join("." if one.entry is None else one.entry["name"][-1].lower() if one.remembered else one.entry["name"][-1] for one in self.shop.rows)


def play(*looks):
    game = Looks()
    return [game.look(rows, *more) for rows, *more in looks]


# The page is not left

def test_covered_rows_stay_while_seller_and_bar_read_also_all_of_them():
    assert play(("ABCDEF",), ("AB..EF",), ("......",), ("......",)) == ["ABCDEF", "ABcdEF", "abcdef", "abcdef"]


def test_rows_read_one_by_one_are_gathered():
    assert play(("AB....",), ("..CD..",), ("....E.",), ("......",))[1:] == ["abCD..", "abcdE.", "abcde."]


def test_a_count_that_falls_and_a_sale_are_the_same_row_and_the_newest_is_kept():
    game = Looks()
    game.look("ABCDEF", A=raw("A", 9))
    game.look("ABCDEF", A=raw("A", 4), B=raw("B", 0, True))
    assert game.look("..CDEF") == "abCDEF"
    assert game.shop.rows[0].entry["count"] == 4 and game.shop.rows[1].entry["sold"]


def test_a_row_says_whether_the_bar_named_its_page_when_it_was_read():
    """`by_bar`. A row that reads the same later without the bar keeps it, and one that sold meanwhile does not."""
    game = Looks()

    def by_bar(*look, **more):
        game.look(*look, **more)
        return [one.by_bar for one in game.shop.rows]

    assert by_bar("AB..EF") == [True, True, False, False, True, True]
    assert by_bar("ABC.EF", HIDDEN, B=raw("B", 0, True)) == [False] * 6  # read now, or known, without the bar
    assert by_bar("......") == [True, False, False, False, True, True]
    assert by_bar(".BC...") == [True, True, True, False, True, True]


def test_covered_empty_places_are_no_rows():
    assert play(("AB", WHOLE), ("AB..", WHOLE), ("......", WHOLE)) == ["AB", "AB", "ab"]
    assert play(("AB..", WHOLE), ("AB", WHOLE), ("......", WHOLE)) == ["AB..", "AB", "ab"]  # they were covered first


# Another page

def test_a_page_comes_back_once_one_of_its_rows_reads():
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("......",), (".....F",), ("......",)) == ["ABCDEF", "GHIJKL", "......", "abcdeF", "abcdef"]


def back(rows, seconds, bar=FIRST, first="ABCDEF"):
    """Page 1, then page 2, and `rows` of page 1 that many seconds after it was last read."""
    game = Looks()
    game.look(first)
    game.look("GHIJKL", SECOND, seconds=seconds - 0.5)
    return game, game.look(rows, bar)


@pytest.mark.parametrize("bar", [FIRST, HIDDEN])
def test_one_row_that_agrees_brings_back_the_whole_page_for_a_minute(bar):
    assert [back(rows, seconds, bar)[1] for rows in ("A.....", "..C...") for seconds in (1, 60)] == ["Abcdef"] * 2 + ["abCdef"] * 2
    assert back("..X...", 1, bar)[1] == back("A.X...", 1, FIRST)[1].replace("A", ".") == "..X..."


@pytest.mark.parametrize("bar", [FIRST, HIDDEN])
def test_after_a_minute_a_row_speaks_only_for_itself_and_those_above_it(bar):
    """B went while page 2 was open, and no picture of page 2 showed it: the first row is still A."""
    game, shown = back("A.....", 60.5, bar)
    assert shown == "A....." and game.look("A.C...", bar) == "AbC..." and back("..C...", 60.5, bar)[1] == "abC..."


def test_a_row_read_again_does_not_make_the_rows_that_wait_new():
    """A was read a second ago, and those that wait more than a minute ago."""
    game, _ = back("A.....", 61)
    assert game.look("A.....") == "A....." and game.look("..C...") == "abC..."
    game, _ = back("A.....", 61)
    game.look("GHIJKL", SECOND)
    assert game.look("A.....") == "A....."  # also once the page was left again


def test_rows_that_wait_are_kept_while_nothing_speaks_against_them():
    """Page 2 is looked at twice, and in between only a row of page 1 reads that was not known: it says nothing for A and B, and nothing against them."""
    looks = ("AB....",), ("GHIJKL", SECOND), (".....F",), ("GHIJKL", SECOND)
    assert play(*looks, ("A.....",), ("A....F",))[2:] == [".....F", "GHIJKL", "Ab....", "Ab...F"]
    assert play(*looks, (".....F",), (".B....",))[4:] == [".....F", "aB...f"]
    assert play(*looks, ("..C...",), ("GHIJKL", SECOND), ("..C...",), (".B...F",))[4:] == ["..C...", "GHIJKL", "..C...", "aBc..F"]  # three times


def test_rows_from_before_the_page_was_last_left_come_back_only_with_the_bar():
    """They are too old a sign of which page it is: another one can have a row like theirs."""
    looks = ("AB....",), ("GHIJKL", SECOND), (".....F",), ("GHIJKL", SECOND)
    assert play(*looks, ("A.....", HIDDEN), (".B....", FIRST))[4:] == ["A.....", "aB...."]
    assert play(*looks, (".....F", HIDDEN), ("A.....", HIDDEN), ("......", FIRST), ("A.....", FIRST))[4:] == [".....F", "A.....", "......", "Ab...."]
    assert play(*looks, ("A.....",), (".B....", HIDDEN))[4:] == ["Ab....", "aB...."]
    assert play(*looks, ("A.....",), ("GHIJKL", SECOND), ("A.....", HIDDEN))[4:] == ["Ab....", "GHIJKL", "Ab...."]  # read again, they are as good a sign as any


def test_rows_that_wait_are_given_up_once_one_reads_otherwise():
    looks = ("AB....",), ("GHIJKL", SECOND), (".....F",), ("GHIJKL", SECOND)
    assert play(*looks, ("X.....",), (".B....",), (".....F",))[4:] == ["X.....", "xB....", "xb...F"]


def test_a_newer_row_does_not_vouch_for_older_ones_it_was_never_read_with():
    """A and B were read more than a minute ago, and F just now. Each goes by its own readings."""
    game = Looks()
    for rows, bar, seconds in (("AB....", FIRST, 0.5), ("GHIJKL", SECOND, 61), (".....F", FIRST, 0.5), ("GHIJKL", SECOND, 0.5)):
        game.look(rows, bar, seconds=seconds)
    assert game.look(".....F") == ".....F" and game.look("A.....") == "A....f" and game.look(".B....") == "aB...f"
    game = Looks()
    for rows, bar, seconds in (("AB....", FIRST, 0.5), ("GHIJKL", SECOND, 61), (".....F", FIRST, 0.5), ("GHIJKL", SECOND, 0.5)):
        game.look(rows, bar, seconds=seconds)
    assert game.look("A....F") == "A....F"  # B is above F, but was read before it


def test_a_row_that_waits_never_takes_the_place_of_a_newer_reading():
    """B was seen sold while the bar was covered. The bar then brings back the rows of long ago, B unsold among them."""
    game, sold = Looks(), raw("B", sold=True)
    for rows, bar in (("AB....", FIRST), ("GHIJKL", SECOND), (".....F", FIRST), ("GHIJKL", SECOND)):
        game.look(rows, bar)
    game.look("AB...F", HIDDEN, B=sold)
    assert game.look("A.....", FIRST) == "Ab...f"
    assert game.shop.rows[1].entry == sold


def test_rows_that_wait_without_a_seller_are_given_up_once_others_read():
    """They can be of another shop with the same title, so they are kept no longer than before."""
    assert play(("AB....", FIRST, None), ("..X...", FIRST, None), ("..X...", FIRST, None), ("A.....", FIRST, None))[1:] == ["..X...", "..X...", "A....."]


def test_what_went_unseen_is_shown_until_a_row_differs():
    """The price of the rule: B went while page 2 was open. It was decided on 2026-12-24, since these rows are marked."""
    game, shown = back("A.....", 1)
    assert shown == "Abcdef" and all(one.left for one in game.shop.rows[1:]) and game.look("AC....") == "AC...."


def test_page_two_shows_nothing_of_page_one():
    assert play(("ABCDEF",), ("......", SECOND), ("G.....", SECOND), ("......", SECOND))[1:] == ["......", "G.....", "g....."]


def test_a_page_whose_name_was_not_read_gets_none_from_the_bar_alone():
    """The page was turned while the bar was covered, and page 1's rows are not page 2's."""
    assert play(("ABCDEF", HIDDEN), ("......", SECOND), ("G.....", SECOND), ("ABC...", FIRST))[1:] == ["......", "G.....", "ABC..."]
    assert play(("ABCDEF", HIDDEN), ("...D..", FIRST), ("GHIJKL", SECOND), ("...D..", FIRST))[1:] == ["abcDef", "GHIJKL", "abcDef"]


def test_a_row_taken_out_while_the_other_page_is_open_forgets_every_page():
    """Page 1 `ABCDEF` became `ACDEFG`: page 2 begins with H now."""
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("HIJKLM", SECOND), ("A.....",), ("A....G",))[2:] == ["HIJKLM", "A.....", "A....G"]


@pytest.mark.parametrize("now", ["ACDEFG", "ABCDE", "AXBCDE"])
def test_a_row_taken_out_or_put_in_on_a_page_forgets_the_other_one(now):
    assert play(("ABCDEF",), ("GHIJKL", SECOND), (now,), (".....L", SECOND), ("......", FIRST))[2:] == [now, ".....L", "." * len(now)]


def test_a_row_put_in_below_the_last_one_forgets_the_other_page():
    assert play(("ABCDEF",), ("GH", SECOND), ("GHI", SECOND), (".....F",))[2:] == ["GHI", ".....F"]


def test_a_bar_that_shows_another_length_forgets_every_page():
    """Three pages, then four: the page between stands elsewhere."""
    assert play(("ABCDEF",), ("GHIJKL", MIDDLE), ("GHIJKL", (False, False, 62)), (".....F",))[3] == ".....F"


# The bar does not read

def test_without_the_bar_the_rows_say_which_page_it_is():
    assert play(("ABCDEF",), ("..C...", HIDDEN), ("GHIJKL", HIDDEN), ("......", HIDDEN)) == ["ABCDEF", "abCdef", "GHIJKL", "......"]
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("..C..F", HIDDEN), ("......", FIRST))[2:] == ["abCdeF", "abcdef"]


def test_two_pages_that_both_fit_show_nothing_old():
    """The last one does not go first."""
    looks = ("SSABCD",), ("SSEFGH", SECOND), ("SS....", HIDDEN)
    assert play(*looks) == ["SSABCD", "SSEFGH", "SS...."]
    assert play(("XSABCD",), ("XSEFGH", SECOND), ("XS....", HIDDEN), ("XSE...", HIDDEN), (".....H", HIDDEN))[2:] == ["XS....", "XSEfgh", "xsefgH"]
    assert play(*looks, ("......", SECOND), (".....H", SECOND))[3:] == ["......", "ssefgH"]  # nothing was forgotten


def test_alike_rows_do_not_name_a_page():
    """Page 2, `SSSSUV`, was never seen."""
    assert play(("SSSSST",), ("SSS...", HIDDEN), ("......", FIRST), ("SSS...", FIRST), (".....T", FIRST))[1:] == ["SSS...", "......", "SSSsst", "sssssT"]


def test_rows_that_were_never_read_with_the_others_bring_none_back():
    assert play(("ABC...",), ("...DEF", HIDDEN), ("...DEF", FIRST), ("..C...", FIRST))[1:] == ["...DEF", "...DEF", "abCdef"]


def test_the_list_as_it_is_now_and_as_it_was_are_not_mixed():
    """Read whole while the bar was covered, B is gone. Then only A reads, and both lists have it."""
    assert play(("ABCDEF",), ("ACDEFG", HIDDEN), ("A.....", FIRST), ("......", FIRST))[2:] == ["A.....", "a....."]


def test_the_list_ends_where_the_rows_read_without_the_bar_showed_it():
    """Page 1 had two rows then, and what is covered below them is no place of the list."""
    game = Looks()
    game.look(".B....")
    game.look("C.", HIDDEN)
    assert game.look("C.....", FIRST) == "C." and game.look(".B....", FIRST) == "cB"


def test_rows_without_a_page_s_name_are_dropped_once_another_page_is_in_sight():
    """Else page 1 would get the name of page 2, which has one row like it."""
    looks = ("ABCDEF",), ("GHIJKX", HIDDEN), ("ABCDEF", HIDDEN), (".....X", SECOND)
    assert play(*looks)[3] == ".....X" and play(*looks[:2], looks[3])[2] == "ghijkX"


def test_rows_without_a_page_s_name_wait_too_after_the_shop_was_out_of_sight():
    game = Looks()
    game.look("ABC...")
    game.look("...DEF", HIDDEN)
    game.away()
    assert game.look("...D..", FIRST) == "...Def" and [one.left for one in game.shop.rows[4:]] == [True, True]


def test_rows_without_a_page_s_name_that_are_still_in_sight_are_not_marked_when_they_get_it():
    game = Looks()
    game.look("ABC...")
    game.look("...DEF", HIDDEN)
    assert game.look("...D..", FIRST) == "...Def" and [one.left for one in game.shop.rows[4:]] == [False, False]


def test_old_rows_without_a_page_s_name_still_wait_once_they_have_it():
    game = Looks()
    game.look("ABC...")
    game.look("...DEF", HIDDEN, seconds=61)
    assert game.look("...D..", FIRST) == "...D.." and game.look(".....F", FIRST) == "...deF"  # A to C were never read with F
    assert game.look("..C...", FIRST) == "abCdef"


# No row and no bar

@pytest.mark.parametrize("mouse, shown", [(("C", 2), "abcdef"), (("C", 1), "......"), (("X", 2), "......"), (None, "......")])
def test_the_item_under_the_mouse_is_a_sign_only_on_its_own_row(mouse, shown):
    game = Looks()
    game.look("ABCDEF")
    assert game.look("......", HIDDEN, mouse=mouse) == shown
    assert game.look("......", FIRST) == "abcdef"  # a picture that says nothing is no other page


def test_an_item_that_two_pages_have_there_is_no_sign():
    game = Looks()
    game.look("GHCJKL", SECOND)
    game.look("ABCDEF")
    assert game.look("......", HIDDEN, mouse=("C", 2)) == "......"


def test_an_item_of_a_page_that_was_left_is_no_sign():
    game = Looks()
    game.look("ABCDEF")
    game.look("GHIJKL", SECOND)
    assert game.look("......", HIDDEN, mouse=("C", 2)) == "......"


@pytest.mark.parametrize("more, shown", [
    ({"seconds_old": 0.5}, "......"),  # read in an older picture
    ({"mouse": None}, "abcdef"),  # the hand is not found: the box says where it is
    ({"mouse": None, "at_edge": True}, "......"),  # but not at the picture's edge
    ({"at_edge": True}, "......"),  # the hand is found there, but the box can still be of the row before
    ({"name": None}, "......"),
])
def test_what_the_item_under_the_mouse_must_say_to_be_a_sign(more, shown):
    game = Looks()
    game.look("ABCDEF")
    assert game.look("......", HIDDEN, mouse=("C", 2, more)) == shown


def test_at_the_picture_s_edge_the_item_under_the_mouse_is_a_sign_once_it_was_there_twice():
    """The page was turned unseen, and there B is the first row. The hand is on the second row already, where B was on the page before, and the box still on the first."""
    edge = {"at_edge": True}
    game = Looks()
    game.look("ABCDEF")
    for k in (0, 0, 1):
        assert game.look("......", HIDDEN, mouse=("B", k, edge)) == "......"
    assert game.look("......", HIDDEN, mouse=("B", 1, edge)) == "abcdef"


@pytest.mark.parametrize("name, shown", [("Item C of the long name", "abcdef"), ("Item X of the long name", "......")])
def test_a_name_that_the_shop_shortens_is_known_by_its_beginning(name, shown):
    game = Looks()
    game.look("ABCDEF", C={**raw("C"), "name": "Item C of..."})
    game.look("......", HIDDEN, mouse=("C", 2, {"name": name}))
    assert (game.shop.rows[2].entry is not None) is (shown == "abcdef")


def test_an_item_that_stands_twice_on_the_page_is_no_sign():
    """The page was turned unseen, and there the same ring lies under the hand, at another price."""
    rings = {letter: {**raw(letter), "name": f"Item {name}"} for letter, name in zip("PQRST", "BCABB")}
    game = Looks()
    game.look("PQRST.", **rings)
    assert game.look("......", HIDDEN, mouse=("B", 3)) == "......" and game.look("......", FIRST) == "bcabb."
    assert game.look("......", HIDDEN, mouse=("C", 1)) == "bcabb."


def test_the_item_under_the_mouse_is_no_sign_for_rows_that_wait():
    game, _ = back("A.....", 61)
    assert game.look("......", HIDDEN, mouse=("C", 2)) == "......"
    assert game.look("......", HIDDEN, mouse=("A", 0)) == "a....."


def test_the_item_under_the_mouse_is_no_sign_once_the_page_can_have_been_left():
    game = Looks()
    game.look("ABCDEF")
    game.away()
    assert game.look("......", HIDDEN, mouse=("C", 2)) == "......"


# A row that was taken out or put in while it was covered. "Opal" is an item of the tables that none of these rows is

OPAL = {"name": "Opal"}
OPAL_ROW = {**raw("C"), "name": "Opal"}


def test_an_item_under_the_mouse_that_is_not_the_row_s_takes_that_row_and_those_below_it():
    game = Looks()
    game.look("ABCDEF")
    assert game.look("AB....", mouse=("C", 2)) == "ABcdef" and game.shop.moved_from is None
    assert game.look("AB....", mouse=("D", 2, OPAL)) == "AB...." and game.shop.moved_from == 2
    assert game.look("AB....", mouse=("D", 2, OPAL)) == "AB...." and game.shop.moved_from is None  # nothing is left to speak against
    assert game.look("A...E.") == "Ab..E."  # and none comes back, but for the rows above


def test_it_takes_a_covered_row_just_above_the_mouse_too_and_every_other_page():
    """It can be that one which is gone. On the pages after this one every row moved up."""
    game = Looks()
    game.look("GHIJKL", SECOND)
    game.look("ABCDEF")
    assert game.look("AB.D..", mouse=("D", 3, OPAL)) == "ABcDef"  # the row reads, so an older description is still open
    assert game.look("AB....", mouse=("D", 3, OPAL)) == "AB...." and game.shop.moved_from == 2
    assert game.look("G.....", SECOND) == "G....."


@pytest.mark.parametrize("more", [
    {"seconds_old": 0.5}, {"mouse": None, "at_edge": True}, {"name": None},  # nothing certain of this picture
    {"name": "Item C (F)"}, {"name": "Item"}, {"name": "Item Q"},  # the item's own name, a part of it, and a name that the tables do not have
    {"mouse": [50, 156 + 40 * 2 + 37]}, {"mouse": [300, 156 + 40 * 2 + 10]},  # between two rows, and beside the list
    {"mouse": None}])  # without the hand: with a line naming the maker the mouse is on the row above
def test_a_description_that_is_not_certain_speaks_against_no_row(more):
    game = Looks()
    game.look("ABCDEF")
    assert game.look("AB....", mouse=("C", 2, {**OPAL, **more})) == "ABcdef" and game.shop.moved_from is None


def test_without_the_hand_the_box_says_it_where_both_points_are_on_one_row():
    game = Looks()
    game.look("ABCDEF")
    assert game.look("AB....", mouse=("C", 2, {**OPAL, "mouse": None, "place": [120, 156 + 40 * 2 + 30 + 36, 224, 200]})) == "AB...."


def test_at_the_picture_s_edge_the_box_can_still_be_of_the_row_before():
    """There any hand near the box is taken, so with the hand on the next row already the box names the row that it left. Nothing changed, and nothing goes."""
    edge = {"at_edge": True}
    game = Looks()
    game.look("GHIJKL", SECOND)
    game.look("ABCDEF", C=OPAL_ROW)
    for k in (2, 2, 3):
        assert game.look("AB....", mouse=("C", k, {**OPAL, **edge})) == "ABldef" and game.shop.moved_from is None
    assert game.shop.under_mouse is None  # nor is it known which row the mouse is on
    for _ in range(2):
        assert game.look("AB....", mouse=("D", 3, edge)) == "ABldef"
    assert game.shop.under_mouse == 3
    assert game.look("G.....", SECOND) == "Ghijkl"


def test_at_the_picture_s_edge_the_same_item_and_row_in_two_pictures_running_count():
    edge = {**OPAL, "at_edge": True}
    game = Looks()
    game.look("ABCDEF")
    assert game.look("AB....", mouse=("C", 2, edge)) == "ABcdef"
    assert game.look("AB....", mouse=("C", 2, edge)) == "AB...." and game.shop.moved_from == 2


@pytest.mark.parametrize("between", ["another row", "no description", "no shop", "a pause"])
def test_at_the_picture_s_edge_the_two_pictures_must_follow_each_other(between):
    edge = {**OPAL, "at_edge": True}
    game = Looks()
    game.look("ABCDEF")
    game.look("AB....", mouse=("C", 2, edge), seconds=3 if between == "a pause" else 0.5)
    if between == "no shop":
        game.away()
    elif between != "a pause":
        game.look("AB....", mouse=("C", 3, edge) if between == "another row" else None)
    game.look("AB....", mouse=("C", 2, edge))
    assert game.shop.moved_from is None


def test_at_the_picture_s_edge_one_picture_of_the_description_does_not_count_twice():
    """The first state has it with the shop of the picture before, the second with that of its own."""
    game = Looks()
    game.look("ABCDEF")
    value = {"seller": "Ann", "title": "Shop", "rows": [raw("A"), raw("B"), *[None] * 4], "first_row_visible": True, "last_row_visible": False, "scroll_position": 0}
    for shop_read, moved_from in ((game.now - 0.25, None), (game.now, None), (game.now + 0.5, 2)):
        game.now = max(game.now, shop_read)
        state = game.state(value, mouse=("C", 2, {**OPAL, "at_edge": True}))
        state.values["player_shop"] = Value(value, shop_read, True)
        game.shop.follow(state)
        assert game.shop.moved_from == moved_from


@pytest.mark.parametrize("name", ["Op...", "Opal Ring"])  # shortened by the shop, or by what hides the description's end
def test_a_shortened_name_is_no_other_one(name):
    game = Looks()
    game.look("ABCDEF", C={**raw("C"), "name": name})
    game.look("AB....", mouse=("C", 2, OPAL))
    assert game.shop.moved_from is None


def test_rows_that_wait_for_their_page_to_be_certain_go_too():
    game = Looks()
    game.look("ABCDEF")
    game.look("GHIJKL", SECOND)
    for _ in range(2):
        game.look("......", mouse=("X", 0, OPAL))
    assert game.look("A.....") == "A....."


def test_a_description_past_the_list_s_end_is_of_no_row():
    game = Looks()
    for _ in range(2):
        game.look("AB", WHOLE, mouse=("X", 2, OPAL))
    assert game.shop.under_mouse is None


def test_no_row_is_spoken_against_where_another_window_may_lie():
    """A row well above the mouse does not read, and no description covers that."""
    game = Looks()
    game.look("ABCDEF")
    assert game.look(".B....", mouse=("C", 2, OPAL)) == "aBcdef"


@pytest.mark.parametrize("covered, shown", [(False, "a.cd.."), (None, "a.cdef"), (True, "a.cdef")])
def test_a_row_in_plain_view_that_never_reads_hides_no_change_below_it(covered, shown):
    """As one whose shortened name several items have. No other window lies there."""
    game = Looks()
    game.look("A.CDEF")
    assert game.look("A.CD..", mouse=("E", 4, OPAL), covered=(None, covered, None, None, True, True)).lower() == shown
    assert game.shop.moved_from == (4 if covered is False else None)


def test_the_description_of_the_page_before_speaks_against_no_row():
    """A page turned under the mouse leaves the old description for a moment."""
    game = Looks()
    game.look("OPQRST")
    game.look("GHIJKL", SECOND)
    for _ in range(3):
        game.look("OP....", mouse=("Q", 2))
    assert game.look("GH....", SECOND, mouse=("Q", 2, {"name": "Leaf"})) == "GHijkl"  # seen first with this page: it can be of the one before
    assert game.look("GH....", SECOND, mouse=("Q", 2, OPAL)) == "GH...."  # another one opened since


def test_a_description_that_stays_over_the_new_page_is_of_that_page():
    """Not there on the page before, and there in two pictures of this one."""
    game = Looks()
    game.look("GHIJKL", SECOND)
    game.look("ABCDEF")
    assert game.look("GH....", SECOND, mouse=("I", 2, OPAL)) == "GHijkl"
    assert game.look("GH....", SECOND, mouse=("I", 2, OPAL)) == "GH...."


def test_a_description_carried_over_from_the_page_before_never_counts():
    game = Looks()
    game.look("GHIJKL", SECOND)
    game.look("ABCDEF", mouse=("X", 2, OPAL))
    for _ in range(3):
        assert game.look("GH....", SECOND, mouse=("X", 2, OPAL)) == "GHijkl"


def test_a_description_opened_while_the_page_was_not_known_counts_once_it_stayed():
    """The page can have been turned unseen, and the description be left over from it. So it must be there in two pictures of the page."""
    game = Looks()
    game.look("ABCDEF")
    game.look("......", HIDDEN, mouse=("C", 0, OPAL))
    assert game.look("......", mouse=("C", 0, OPAL)) == "abcdef"
    assert game.look("......", mouse=("C", 0, OPAL)) == "......"
    game = Looks()
    game.look("GHIJKL", SECOND)
    game.look("ABCDEF", mouse=("X", 0, OPAL))
    game.look("......", HIDDEN, mouse=("X", 0, OPAL))
    for _ in range(3):  # it was open over the other page
        assert game.look("G.....", SECOND, mouse=("X", 1, OPAL)) == "Ghijkl"


def test_the_row_under_the_mouse_is_told_only_while_it_is_certain():
    game = Looks()
    game.look("ABCDEF")
    game.look("AB....", mouse=("C", 2))
    assert game.shop.under_mouse == 2
    game.look("AB....")
    assert game.shop.under_mouse is None
    game.look("AB....", mouse=("C", 2, {"mouse": None, "at_edge": True}))
    assert game.shop.under_mouse is None


# Another shop

BOB = "MNOPQR"


def test_another_seller_or_title_forgets_all():
    assert play(("ABCDEF",), (BOB, FIRST, "Bob"), ("......", FIRST, "Bob"), ("......", FIRST, "Ann"))[1:] == [BOB, BOB.lower(), "......"]
    assert play(("ABCDEF",), ("......", FIRST, None, "Other"), ("A.....", FIRST))[1:] == ["......", "A....."]


@pytest.mark.parametrize("title", [None, "Shop"])
@pytest.mark.parametrize("gone", [0, 1])
def test_a_second_shop_whose_seller_does_not_read_shows_nothing_of_the_first(title, gone):
    """Opened within 2 seconds, or so soon that no picture showed none."""
    game = Looks()
    game.look("ABCDEF")
    for _ in range(gone):
        game.away()
    assert game.look("......", FIRST, None, title) == "......"
    assert game.look(BOB, FIRST, None, title) == BOB and game.look("..O...", FIRST, None, title) == "..O..."
    assert game.look("......", FIRST, "Bob") == "......"


def test_a_covered_seller_needs_the_title_and_a_row_that_agree():
    game = Looks()
    game.look("ABCDEF")
    assert game.look("A.....", FIRST, None) == "Abcdef" and [one.left for one in game.shop.rows] == [False] + [True] * 5  # from the first picture on
    assert game.look("..C...", HIDDEN, None) == "abCdef" and [one.left for one in game.shop.rows] == [True, True, False, True, True, True]
    assert game.look("......", FIRST, None) == "......" and game.look("A.....", FIRST, None, None) == "A....."
    assert game.look("......") == "......" and game.look("A.....") == "Abcdef"  # Ann's again: in between it can have been another's


def test_after_a_picture_without_seller_and_title_a_row_must_agree():
    game = Looks()
    game.look("ABCDEF")
    game.look("......", FIRST, None, None)
    assert game.look("......") == "......" and game.look(".....F") == "abcdeF"


def test_what_is_read_while_the_seller_is_covered_is_not_kept():
    game = Looks()
    game.look("ABC...")
    assert game.look("ABCDEF", FIRST, None) == "ABCDEF" and game.look("..C...") == "abC..."


def test_a_shop_whose_seller_never_reads_goes_by_its_title():
    looks = ("ABCDEF", FIRST, None), ("A.....", FIRST, None), ("......", FIRST, None)
    assert play(*looks)[1:] == ["Abcdef", "......"]
    assert play(*looks, ("...D..", FIRST, "Ann"))[3] == "abcDef" and play(*looks, ("X.....", FIRST, "Bob"), ("......", FIRST, "Bob"))[3:] == ["X.....", "x....."]
    assert play(("ABCDEF", FIRST, None, None), ("A.....", FIRST, None, None))[1] == "A....."  # neither reads


def test_a_shop_whose_seller_was_not_read_can_be_another_in_the_next_picture():
    """Two shops can have the same title and one row alike. So a row read without the seller is marked as left at once, whoever sells in the next picture."""
    for seller in (None, "Bob"):
        game = Looks()
        game.look("ABCDEF", FIRST, None)
        assert game.look("A.....", FIRST, seller) == "Abcdef" and [one.left for one in game.shop.rows] == [False] + [True] * 5
        assert game.look("A.....", FIRST, seller) == "Abcdef" and all(one.left for one in game.shop.rows[1:])
        assert game.look("ABCDEF", FIRST, seller) == "ABCDEF" and game.look("A.....", FIRST, seller) == "Abcdef"
        assert any(one.left for one in game.shop.rows) is (seller is None)  # with the seller read in both, nothing was left


@pytest.mark.parametrize("bar", [FIRST, HIDDEN])
def test_without_the_seller_a_row_that_was_never_read_there_brings_back_none(bar):
    """The next shop has the title too, and no row of the first one."""
    assert play(("AB....", FIRST, None), ("..X...", bar, None), ("..X...", bar, None))[1:] == ["..X..."] * 2


def test_a_covered_seller_brings_back_no_other_page_than_one_that_a_row_speaks_for():
    """Page 1 was left for page 2, and the seller is covered as it comes back."""
    for seconds, shown in ((1, "Abcdef"), (61, "A.....")):
        game = Looks()
        game.look("ABCDEF")
        game.look("GHIJKL", SECOND, seconds=seconds - 0.5)
        for _ in range(2):
            assert game.look("A.....", FIRST, None) == shown
        assert all(one.left for one in game.shop.rows if one.remembered)


# Closed

def test_a_shop_out_of_sight_for_two_seconds_and_two_pictures_is_closed():
    game = Looks()
    game.look("ABCDEF")
    for _ in range(3):
        game.away()
    assert game.look("......") == "......" and game.look(".....F") == "abcdeF"  # 2 seconds after it was seen, but only 1.5 out of sight
    for _ in range(5):
        game.away()
    assert game.shop.rows == () and game.look(".....F") == ".....F"


def test_one_picture_without_the_shop_closes_nothing_however_late_the_next_one_comes():
    game = Looks()
    game.look("ABCDEF")
    game.away(5)
    assert game.look(".....F") == "abcdeF"


@pytest.mark.parametrize("seconds, shown", [(2, "abcdef"), (2.1, "......"), (600, "......")])
def test_after_a_gap_between_two_pictures_of_a_shop_a_row_must_agree(seconds, shown):
    """A plugin that asks the helper only while a shop is open tells it of nothing between two shops."""
    game = Looks()
    game.look("ABCDEF", seconds=seconds)
    assert game.look("......") == shown and game.look(".....F") == "abcdeF"


def test_the_last_picture_shown_again_after_a_gap_hides_no_gap():
    game = Looks()
    game.look("ABCDEF", seconds=5)
    old = game.state({"seller": "Ann", "title": "Shop", "rows": [raw(one) for one in "ABCDEF"], "first_row_visible": True, "last_row_visible": False, "scroll_position": 0})
    game.shop.follow(State(game.now, {"player_shop": Value(old.values["player_shop"].value, 100.0, True)}, old.areas, 1, 1.0, game.now))
    game.now += 0.5
    assert game.look("......") == "......"


@pytest.mark.parametrize("states", [1, 2])
def test_a_pause_of_two_seconds_closes_the_shop(states):
    game = Looks()
    game.look("ABCDEF")
    for _ in range(states):
        game.away(2.5, picture=False)
    assert game.look(".....F") == ".....F"


def test_a_picture_sent_again_after_a_pause_is_shown():
    game = Looks()
    state = game.state({"seller": "Ann", "title": "Shop", "rows": [raw("A")], "first_row_visible": True, "last_row_visible": True, "scroll_position": 0})
    game.shop.follow(state)
    for k in range(1, 5):
        game.shop.follow(State(100.0 + k, state.values, state.areas, 1, 1.0, None))
    assert game.shop.rows == ()
    game.shop.follow(State(106.0, state.values, state.areas, 1, 1.0, 106.0))
    assert game.said() == "A"


# Times, and one state asked twice

def test_a_row_says_when_it_was_read_and_since_when_it_is_covered():
    game = Looks()
    game.look("ABCDEF")
    game.look("A.CDEF")
    game.look("A.CDEF")
    first, second, *_ = game.shop.rows
    assert (first.read_at, first.covered_since, first.remembered) == (101.0, None, False)
    assert (second.read_at, second.covered_since, second.remembered) == (100.0, 100.5, True)


def test_a_row_of_a_page_that_was_left_is_covered_since_then():
    game = Looks()
    game.look("ABCDEF")
    game.look("GHIJKL", SECOND, seconds=5)
    game.look(".....F")
    assert [(one.covered_since, one.left) for one in game.shop.rows] == [(100.5, True)] * 5 + [(None, False)]
    game.look("A....F")
    game.look("......")
    assert [one.left for one in game.shop.rows] == [False, True, True, True, True, False]  # read again


@pytest.mark.parametrize("between", ["another page", "no shop", "a doubt", "a gap"])
def test_a_row_says_that_its_page_was_left_also_where_it_only_can_have_been(between):
    game = Looks()
    game.look("SSABCD")
    game.look("SSEFGH", SECOND)
    game.look("SSABCD", seconds=5 if between == "a gap" else 0.5)
    if between == "another page":
        game.look("SSEFGH", SECOND)
    elif between == "no shop":
        game.away()
    elif between == "a doubt":
        game.look("SS....", HIDDEN)
    assert game.look("..A...") == "ssAbcd" and [one.left for one in game.shop.rows] == [True, True, False, True, True, True]
    assert not any(one.left for one in (game.look("SSABCD"), game.look("..A..."), game.shop.rows)[2])


def test_the_same_state_twice_is_one_picture():
    game = Looks()
    game.look("ABCDEF")
    state = game.state({"seller": "Ann", "title": "Shop", "rows": [None] * 6, "first_row_visible": True, "last_row_visible": False, "scroll_position": 0})
    game.shop.follow(state)
    once = game.shop.rows
    game.shop.follow(state)
    assert game.shop.rows == once and game.said() == "abcdef"


def test_a_value_without_the_scroll_bar_s_fields():
    game = Looks()
    for rows in ("ABCDEF", "A....."):
        game.shop.follow(game.state({"seller": "Ann", "title": "Shop", "rows": [None if one == "." else raw(one) for one in rows]}))
        game.now += 0.5
    assert game.said() == "Abcdef" and game.shop.page is None


# The page's name

def test_the_page_has_the_name_that_shop_slots_gives_it():
    game = Looks()
    for rows, bar, name in (("ABCDEF", FIRST, "top"), ("GHIJKL", MIDDLE, "93"), ("MN", SECOND, "bottom"), (".N", HIDDEN, "bottom"), ("..", HIDDEN, None), ("VWXYZ", HIDDEN, None)):
        game.look(rows, bar)
        assert game.shop.page == name
    assert game.shop.pages == 3


def test_in_doubt_the_rows_read_keep_the_page_they_were_read_on():
    """A shop full of alike rows, its bar covered by an item's details: as `ShopSlots` numbers them."""
    game = Looks()
    game.look("SSSSSS")
    game.look("SSSSSS", SECOND)
    assert game.look("SSS...", HIDDEN) == "SSS..." and game.shop.page == "bottom"
