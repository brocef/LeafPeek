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
        if mouse is not None:  # an item's name, and the row that the hand is on
            letter, k = mouse
            values["equipment_numbers"] = Value(({"name": f"Item {letter}", "place": [120, 200, 224, 200], "at_edge": False, "mouse": [50, 156 + 40 * k + 10]},), self.now, True)
            areas["descriptions"] = Area(0, 0, 900, 700, "", 1)
        return State(self.now, values, areas, 1, 1.0, self.now if picture else None)

    def look(self, rows, bar=FIRST, seller="Ann", title="Shop", mouse=None, seconds=0.5, **more):
        """What can be shown of this picture's rows: a capital is read now, a small letter remembered."""
        given = [None if one == "." else more.get(one) or raw(one) for one in rows]
        value = {"seller": seller, "title": title, "rows": given, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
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


def test_covered_empty_places_are_no_rows():
    assert play(("AB", WHOLE), ("AB..", WHOLE), ("......", WHOLE)) == ["AB", "AB", "ab"]
    assert play(("AB..", WHOLE), ("AB", WHOLE), ("......", WHOLE)) == ["AB..", "AB", "ab"]  # they were covered first


# Another page

def test_a_page_comes_back_once_one_of_its_rows_reads():
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("......",), (".....F",), ("......",)) == ["ABCDEF", "GHIJKL", "......", "abcdeF", "abcdef"]


def test_a_row_that_agrees_does_not_speak_for_those_below_it():
    """B went while page 2 was open, and no picture of page 2 showed it: the first row is still A."""
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("A.....",), ("AC....",))[2:] == ["A.....", "AC...."]
    assert play(("ABCDEF",), ("GHIJKL", SECOND), ("..C...",))[2] == "abC..."


def test_page_two_shows_nothing_of_page_one():
    assert play(("ABCDEF",), ("......", SECOND), ("G.....", SECOND), ("......", SECOND))[1:] == ["......", "G.....", "g....."]


def test_a_page_whose_name_was_not_read_gets_none_from_the_bar_alone():
    """The page was turned while the bar was covered, and page 1's rows are not page 2's."""
    assert play(("ABCDEF", HIDDEN), ("......", SECOND), ("G.....", SECOND), ("ABC...", FIRST))[1:] == ["......", "G.....", "ABC..."]
    assert play(("ABCDEF", HIDDEN), ("...D..", FIRST), ("GHIJKL", SECOND), ("...D..", FIRST))[1:] == ["abcDef", "GHIJKL", "abcD.."]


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
    assert play(("XSABCD",), ("XSEFGH", SECOND), ("XS....", HIDDEN), ("XSE...", HIDDEN), (".....H", HIDDEN))[2:] == ["XS....", "XSE...", "xsefgH"]
    assert play(*looks, ("......", SECOND), (".....H", SECOND))[3:] == ["......", "ssefgH"]  # nothing was forgotten


def test_alike_rows_do_not_name_a_page():
    """Page 2, `SSSSUV`, was never seen."""
    assert play(("SSSSST",), ("SSS...", HIDDEN), ("......", FIRST), ("SSS...", FIRST), (".....T", FIRST))[1:] == ["SSS...", "......", "SSS...", "sssssT"]


def test_rows_that_were_never_read_with_the_others_bring_none_back():
    assert play(("ABC...",), ("...DEF", HIDDEN), ("...DEF", FIRST), ("..C...", FIRST))[1:] == ["...DEF", "...DEF", "abCdef"]


def test_the_list_as_it_is_now_and_as_it_was_are_not_mixed():
    """Read whole while the bar was covered, B is gone. Then only A reads, and both lists have it."""
    assert play(("ABCDEF",), ("ACDEFG", HIDDEN), ("A.....", FIRST), ("......", FIRST))[2:] == ["A.....", "a....."]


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
    assert game.look("A.....", FIRST, None) == "Abcdef" and game.look("..C...", HIDDEN, None) == "abCdef"
    assert game.look("......", FIRST, None) == "......" and game.look("A.....", FIRST, None, None) == "A....."
    assert game.look("A.....") == "A....." and game.look(".....F") == "abcdeF"  # Ann's again: in between it can have been another's


def test_what_is_read_while_the_seller_is_covered_is_not_kept():
    game = Looks()
    game.look("ABC...")
    assert game.look("ABCDEF", FIRST, None) == "ABCDEF" and game.look("..C...") == "abC..."


def test_a_shop_whose_seller_never_reads_goes_by_its_title():
    looks = ("ABCDEF", FIRST, None), ("A.....", FIRST, None), ("......", FIRST, None)
    assert play(*looks)[1:] == ["Abcdef", "......"]
    assert play(*looks, ("...D..", FIRST, "Ann"))[3] == "abcDef" and play(*looks, ("X.....", FIRST, "Bob"), ("......", FIRST, "Bob"))[3:] == ["X.....", "x....."]
    assert play(("ABCDEF", FIRST, None, None), ("A.....", FIRST, None, None))[1] == "A....."  # neither reads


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
    assert game.shop.rows[0].covered_since == 100.5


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
