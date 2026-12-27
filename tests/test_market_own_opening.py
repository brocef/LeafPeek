"""The player's own shop while it is stocked, and its opening, by the button "Open Store" (work item
2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open; "criterion" is its spec's). Every seller and title here is invented."""

from __future__ import annotations

import random
import sqlite3
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.names import APART
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, UNREAD, WRITE_EVERY, Sale, Visit, row_of
from test_market_analyzer import DAY, Game, row, shop
from test_market_below_unread import ROWS, List, at
from test_market_checks import LOOK, ME, OTHERS, Play, avenger, mouse, under
from test_market_under_mouse import AT_ITS_END, KEPT, says

STOCKING, OPEN, NOT_KNOWN = False, True, None  # what the button says
WHOLE, TOP, END = (True, True, 0), (True, False, 0), (False, True, 186)  # the scroll bar: a list in sight whole, a longer one at its top and at its end
GARNET = row("Garnet", 900, 2)
A_MINUTE = int(UNREAD / 0.5) + 1  # so many pictures, after which a shop whose button does not read is recorded


def opal(count, price=800):
    return row("Opal", price, count)


def look(game, rows, button, times=3, bar=WHOLE, seconds=0.5, seller=ME, player=ME):
    """The shop, in so many pictures. `button` "missing": from a LeafPeek that does not read it."""
    drawn = []
    for _ in range(times):
        value = {**shop(rows, seller), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
        if button != "missing":
            value["own_open"] = button
        drawn = game.show(value, seconds, player=player)
    return drawn


def close(game, wait=GONE + 1):
    game.show(None, wait)
    game.show(None)


def last_shop(rows=(opal(100),), wait=DAY, store=None):
    """A game in which the own shop was open with these rows, and closed again."""
    game = Game(store)
    look(game, list(rows), OPEN)
    close(game, wait)
    return game


def sold(game):
    return game.store._db.execute("select name, items from sales order by rowid").fetchall()


def visits(game):
    return game.store._db.execute("select count(*) from visits").fetchone()[0]


def listed(game, visit=None):
    """The rows of a record, by default the newest: name, count, and how many such rows one picture showed."""
    return sorted(game.store._db.execute("select name, count, rows from listings where visit = coalesce(?, (select max(id) from visits))", (visit,)).fetchall())


@pytest.mark.parametrize("wait", [DAY, 20])
def test_a_smaller_stack_in_a_new_shop_is_no_sale(wait):
    """Criteria 5 and 6."""
    game = last_shop(wait=wait)
    look(game, [opal(60)], STOCKING, 10)
    assert visits(game) == 1
    opening = game.now
    look(game, [opal(60)], OPEN)
    assert visits(game) == 2 and sold(game) == []
    assert game.store._db.execute("select started, finished from visits order by id desc").fetchone() == (opening, 1)  # finished from the start
    look(game, [opal(50)], OPEN)
    close(game)
    assert sold(game) == [("Opal", 10)]


@pytest.mark.parametrize("how", ["window closed", "LeafPeek closed"])
def test_nothing_is_stored_while_the_shop_is_stocked(how, tmp_path):
    """Criterion 7."""
    game = Game(Store(tmp_path / "shops.sqlite"))
    for rows in ([], [opal(100)], [opal(100), GARNET], [opal(40), GARNET], [GARNET], [GARNET, opal(30)]):
        look(game, rows, STOCKING, 25)
    if how == "window closed":
        close(game)
    game.analyzer.close()
    db = sqlite3.connect(tmp_path / "shops.sqlite")
    found = [db.execute(f"select count(*) from {table}").fetchone()[0] for table in ("visits", "listings", "sales", "slots")]
    db.close()
    assert found == [0, 0, 0, 0]


def test_a_new_price_is_still_noted():
    """Criterion 8."""
    game = last_shop()
    look(game, [opal(60, 900)], STOCKING)
    look(game, [opal(60, 900)], OPEN)
    close(game)
    assert [(one["price"], one["was"]) for one in game.store.listings("Opal")] == [(900, 800), (800, None)] and sold(game) == []


def test_orange_read_once_in_an_open_shop_changes_nothing():
    """Criterion 9."""
    game = Game()
    look(game, [opal(60)], OPEN)
    look(game, [opal(60)], STOCKING, 1)
    look(game, [opal(60)], OPEN)
    assert visits(game) == 1
    look(game, [opal(50)], OPEN)
    close(game)
    assert sold(game) == [("Opal", 10)]


@pytest.mark.parametrize("between", [0, 10])
def test_orange_read_twice_in_an_open_shop_is_a_new_shop(between):
    """Criterion 9. What the pictures between show, whose button does not read, is not compared with the shop before either."""
    game = Game()
    look(game, [opal(100)], OPEN)
    look(game, [opal(60)], STOCKING, 1)
    look(game, [opal(60)], NOT_KNOWN, between)
    look(game, [opal(60)], STOCKING, 30)
    assert visits(game) == 1 and listed(game) == [("Opal", 100, 1)]
    look(game, [opal(60)], OPEN)
    close(game)
    assert visits(game) == 2 and listed(game) == [("Opal", 60, 1)] and sold(game) == []


@pytest.mark.parametrize("first", [opal(100), None])
@pytest.mark.parametrize("unread", [0, 1, 6])
def test_a_row_put_up_anew_while_it_did_not_read_is_no_sale(first, unread):
    """Criterion 10a: an old count, or none, from before the opening."""
    game = Game()
    look(game, [GARNET, opal(100)], STOCKING)
    look(game, [GARNET, first], STOCKING)
    look(game, [GARNET, None], STOCKING, unread)
    look(game, [GARNET, None], OPEN, unread)
    look(game, [GARNET, opal(60)], OPEN, 4)
    close(game)
    assert sold(game) == [] and visits(game) == 1 and listed(game) == [("Garnet", 2, 1), ("Opal", 60, 1)]


def test_a_row_taken_back_out_of_sight_is_no_sale():
    """Criterion 10b. A player's shop turns whole pages: rows 1 to 6, then row 7 on."""
    five, last = [row(name, 100 + n, 3) for n, name in enumerate("ABCDE")], row("Z", 7)
    before, after = [*five, opal(100), opal(60), last], [*five, opal(60), last]
    game = Game()
    look(game, before[:6], STOCKING, bar=TOP)
    look(game, before[6:], STOCKING, bar=END)
    look(game, after[6:], STOCKING, bar=END)
    look(game, after[6:], OPEN, bar=END)
    look(game, after[:6], OPEN, 4, bar=TOP)
    close(game)
    assert sold(game) == [] and visits(game) == 1
    assert listed(game) == [*((name, 3, 1) for name in "ABCDE"), ("Opal", 60, 1), ("Z", 1, 1)]


def test_a_button_that_never_reads_again_leaves_a_minute_out():
    """Criterion 11: four hours, in which 100 Opal fall to 10."""
    game = Game()
    look(game, [opal(100)], STOCKING)
    began = game.now
    while game.now - began < UNREAD:
        look(game, [opal(100)], NOT_KNOWN, 1)
        assert visits(game) == 0
    look(game, [opal(100)], NOT_KNOWN)
    assert visits(game) == 1
    for count in range(90, 0, -10):
        look(game, [opal(count)], NOT_KNOWN, 20, seconds=80)
    close(game)
    assert sum(items for _, items in sold(game)) == 90


def test_after_that_minute_every_sale_is_seen_at_once():
    """A sale ends a part, and the next one does not wait for the button again."""
    game = Game()
    look(game, [opal(100)], STOCKING)
    look(game, [opal(100)], NOT_KNOWN, A_MINUTE + 5)
    for count in range(90, 0, -10):
        look(game, [opal(count)], NOT_KNOWN)
    assert sum(items for _, items in sold(game)) == 90


def test_a_shop_seen_open_again_after_that_minute_goes_on():
    """The button that reads grey at last says nothing new."""
    game = Game()
    look(game, [opal(100)], STOCKING)
    look(game, [opal(100)], NOT_KNOWN, A_MINUTE + 20)
    look(game, [opal(90)], NOT_KNOWN, 20)
    look(game, [opal(90)], OPEN)
    look(game, [opal(80)], OPEN)
    close(game)
    assert sold(game) == [("Opal", 10), ("Opal", 10)]


@pytest.mark.parametrize("pictures", [1, 2, int(2 * WRITE_EVERY) + 4, 120])
def test_a_program_killed_after_the_opening_makes_up_no_sale(tmp_path, pictures):
    """Criterion 12. Killed: nothing more is written, and the file is opened anew. With the first picture nothing but the opening is stored."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN, pictures)
    game.store._db.close()
    again = Game(Store(path), now=game.now + 120)
    look(again, [opal(60)], OPEN)
    assert sold(again) == []
    look(again, [opal(50)], OPEN)
    close(again)
    assert sold(again) == [("Opal", 10)]
    again.analyzer.close()


def test_a_sale_while_the_program_was_down_is_found_against_the_opening_s_record(tmp_path):
    """Criterion 12, its end."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN, 60)
    game.store._db.close()
    again = Game(Store(path), now=game.now + 120)
    look(again, [opal(50)], OPEN, 30)
    assert sold(again) == [("Opal", 10)]
    again.analyzer.close()


def test_a_clock_set_back_and_a_new_start_before_a_row_was_read_make_up_no_sale(tmp_path):
    """The new shop's first record has no rows then, and by the clock the shop before was open at the same time. That one is not what a sale is counted against."""
    path = tmp_path / "shops.sqlite"
    game = Game(Store(path), now=1e6)
    look(game, [GARNET, opal(100)], STOCKING)
    look(game, [GARNET, opal(100)], OPEN, 1200)
    close(game)
    game.now -= 240
    look(game, [None, None], STOCKING, 20)
    look(game, [None, None], OPEN, 1)
    game.store._db.close()
    again = Game(Store(path), now=game.now + 5)
    look(again, [GARNET, opal(40)], OPEN, 30)
    close(again)
    assert sold(again) == []
    again.analyzer.close()


EIGHT = [row(name, 100 + n, 5) for n, name in enumerate("ABCDEFGH")]


def kept(game, name):
    """What the page and the prices are told of an item: its listings, and how many records and rows there are in all."""
    return [(one["price"], one["count"]) for one in game.store.listings(name)], game.store.listing_count(), game.store.counts()[1]


@pytest.mark.parametrize("later", ["never seen", "seen with fewer", "seen with fewer in the next part"])
def test_rows_out_of_sight_at_the_opening_have_a_last_price_and_make_no_sale(later):
    """Criterion 13, where the window was away before the opening, so that they can have been changed: they are stored 0 times, and are for sale nowhere."""
    game = Game()
    look(game, EIGHT[:6], STOCKING, bar=TOP)
    look(game, EIGHT[6:], STOCKING, bar=END)
    close(game, 10)
    look(game, EIGHT[:6], STOCKING, bar=TOP)
    look(game, EIGHT[:6], OPEN, 30, bar=TOP)
    assert listed(game) == sorted([*((name, 5, 1) for name in "ABCDEF"), *((name, 0, 0) for name in "ABCDEFGH")])
    assert kept(game, "H") == ([], 6, 6) and [one["name"] for one in game.store.items(0)] == list("ABCDEF")
    last = prices.own_last(game.store, "G")
    assert (last.low, last.high) == (106, 106)
    expected = []
    if later.endswith("part"):  # a sale in sight ends the first part
        look(game, [row("A", 100, 4), *EIGHT[1:6]], OPEN, bar=TOP)
        expected = [("A", 1)]
    if later != "never seen":
        look(game, [EIGHT[6], row("H", 107, 2)], OPEN, 30, bar=END)
        assert ("H", 0, 0) not in listed(game) and ("H", 2, 1) in listed(game) and kept(game, "H")[0] == [(107, 2)]
    close(game)
    assert sold(game) == expected


@pytest.mark.parametrize("away", [0, 120])
@pytest.mark.parametrize("counts", [(60, 100), (100, 60), (60, 60)])
def test_a_second_stack_out_of_sight_at_the_opening_is_no_sale(away, counts):
    """Criterion 20: the same item and price on both pages, opened with the list's end in sight. The first page's stack passed for what was left of the other."""
    def first(a):
        return [row("A", 100, a), opal(counts[0]), *EIGHT[2:6]]

    end = [EIGHT[6], opal(counts[1])]
    game = Game()
    look(game, first(5), STOCKING, bar=TOP)
    look(game, end, STOCKING, bar=END)
    look(game, end, OPEN, 6, bar=END)
    if away:
        close(game, away)
    look(game, first(5), OPEN, 30, bar=TOP)
    look(game, first(4), OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == [("A", 1)]


def test_a_row_whose_place_shows_another_item_since_is_dropped():
    """Criterion 13: it was taken back while something covered it."""
    game = Game()
    look(game, [GARNET, opal(100)], STOCKING)
    look(game, [GARNET, None], STOCKING)
    look(game, [GARNET, None], OPEN, 30)
    assert ("Opal", 0, 0) in listed(game)
    look(game, [GARNET, row("Ruby", 700)], OPEN, 30)
    assert listed(game) == [("Garnet", 2, 1), ("Ruby", 1, 1)] and prices.own_last(game.store, "Opal") is None


def test_before_the_character_s_name_is_known_a_row_read_since_is_listed_once():
    """Such a visit is not cut into parts, and gathers its rows in another way."""
    game = Game()
    look(game, EIGHT[:6], STOCKING, bar=TOP, player=None)
    look(game, EIGHT[6:], STOCKING, bar=END, player=None)
    close(game, 10)
    look(game, EIGHT[:6], OPEN, 30, bar=TOP, player=None)
    assert ("H", 0, 0) in listed(game)
    look(game, [EIGHT[6], row("H", 107, 2)], OPEN, 30, bar=END, player=None)
    assert listed(game) == [*((name, 5, 1) for name in "ABCDEFG"), ("H", 2, 1)] and visits(game) == 1


@pytest.mark.parametrize("then", [OPEN, STOCKING])
def test_a_button_covered_at_first_is_waited_for(then):
    """Criterion 14: nothing is stored until it reads. Grey is a shop open since before, compared with the last one as today."""
    game = last_shop()
    look(game, [opal(60)], NOT_KNOWN, A_MINUTE - 2)
    look(game, [opal(60)], then)
    assert visits(game) == (2 if then is OPEN else 1)
    look(game, [opal(60)], OPEN, 30)
    close(game)
    assert visits(game) == 2 and sold(game) == ([("Opal", 40)] if then is OPEN else [])


@pytest.mark.parametrize("away", [0, 5, 20])
def test_a_record_is_never_written_over(away):
    """Criterion 14: a real sale in a shop whose button did not read. Then orange, whatever came before, is another shop."""
    game = Game()
    look(game, [opal(100)], NOT_KNOWN, A_MINUTE + 30)
    look(game, [opal(80)], NOT_KNOWN, 30)
    assert sold(game) == [("Opal", 20)]
    if away:
        close(game, away)
    look(game, [opal(60)], NOT_KNOWN, 3 if away else 0)
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN, 30)
    close(game)
    assert sold(game) == [("Opal", 20)] and [listed(game, n) for n in (1, 2, 3)] == [[("Opal", count, 1)] for count in (100, 80, 60)]


def test_a_new_shop_after_a_short_absence_with_its_button_covered_at_first():
    """Criterion 6: the first pictures of the new shop are not compared with the one before."""
    game = last_shop(wait=20)
    look(game, [opal(60)], NOT_KNOWN)
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN)
    close(game)
    assert visits(game) == 2 and sold(game) == [] and listed(game, 1) == [("Opal", 100, 1)]


def test_a_part_of_an_open_shop_keeps_its_record_when_a_new_shop_is_stocked():
    game = Game()
    look(game, [opal(100)], OPEN)
    look(game, [opal(90)], OPEN)
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN)
    close(game)
    assert visits(game) == 3 and listed(game, 2) == [("Opal", 90, 1)] and sold(game) == [("Opal", 10)]


def test_a_shop_being_stocked_goes_on_when_its_window_comes_back():
    """However long ago it began."""
    game = last_shop()
    look(game, [opal(60)], STOCKING, 100, seconds=5)
    before = game.analyzer.visits.open
    close(game, 30)
    look(game, [opal(60)], STOCKING)
    assert game.analyzer.visits.open is before
    look(game, [opal(60)], OPEN)
    close(game)
    assert visits(game) == 2 and sold(game) == []


@pytest.mark.parametrize("button", ["missing", NOT_KNOWN])
@pytest.mark.parametrize("pictures, wait, expected", [
    ([[GARNET, opal(60)]], DAY, 40),
    ([[], [GARNET], [GARNET, opal(60)]], DAY, 40),
    ([[row("Ruby", 5)], [row("Ruby", 5), opal(60)]], DAY, None),
    ([[GARNET, opal(60)]], 20, 40),
    ([[GARNET, opal(90)]], 3600, 10),
], ids=["the next day", "empty first", "another item first", "within a minute", "stayed open"])
def test_without_the_button_all_is_as_before(button, pictures, wait, expected):
    """Criterion 15: the table under "Problem", once a button that does not read was waited for. Since the places are compared, a shop that begins with another item was
    set up anew, and nothing is counted."""
    game, waits = Game(), A_MINUTE if button is NOT_KNOWN else 0
    look(game, [GARNET, opal(100)], button, waits + 3)
    close(game, wait)
    look(game, pictures[0], button, waits)
    for rows in pictures:
        look(game, rows, button)
    close(game)
    assert sold(game) == ([("Opal", expected)] if expected else [])


@pytest.mark.parametrize("gap, expected", [(0, [("Opal", 40)]), (1, [("Opal", 40)]), (3, [])])
def test_without_the_button_a_row_put_up_anew_is_as_before(gap, expected):
    """Criterion 15."""
    game = Game()
    look(game, [GARNET, opal(100)], NOT_KNOWN, A_MINUTE + 3)
    look(game, [GARNET], NOT_KNOWN, gap)
    look(game, [GARNET, opal(60)], NOT_KNOWN)
    close(game)
    assert sold(game) == expected


def test_the_button_counts_for_nothing_in_another_player_s_shop():
    """Criterion 16."""
    game = Game()
    look(game, [opal(100)], STOCKING, seller="Seller B")
    assert visits(game) == 1
    close(game, DAY)
    look(game, [opal(90)], STOCKING, seller="Seller B")
    close(game)
    assert visits(game) == 2 and sold(game) == [("Opal", 10)]


def test_a_shop_whose_seller_nobody_can_place_is_recorded_at_once():
    """Criterion 16: while the character's name is not known, a button that does not read is most likely another player's "BUY ITEM"."""
    game = Game()
    look(game, [opal(100)], NOT_KNOWN, seller="Seller B", player=None)
    assert visits(game) == 1


def test_stats_read_while_stocking_are_in_the_record():
    """Criterion 17."""
    game, rows = Play(), [avenger(), *OTHERS[:2]]
    said, picture = [STOCKING], game.picture

    def with_button(*given, **more):
        state = picture(*given, **more)
        state.values["player_shop"].value["own_open"] = said[0]
        return state

    game.picture = with_button
    game.hover(rows, mouse(0), seller=ME)
    game.look(rows, seller=ME)
    assert len(game.holding) == 1 and visits(game) == 0
    said[0] = OPEN
    for _ in range(50):
        game.look(rows, seller=ME)
    close(game)
    assert game.store._db.execute("select name, slot, ended from checks").fetchall() == [("Blue Avenger", 1, None)]


def test_a_shop_is_drawn_as_before_while_its_button_is_waited_for():
    """Also while its seller is covered: it is known by its title and rows."""
    game = Game()
    look(game, [opal(60)], NOT_KNOWN)
    value = {**shop([opal(60)], None), "own_open": NOT_KNOWN}
    assert [part.parts for part in game.show(value, player=ME) if isinstance(part, PanelRow)][-1] == ("Your shop",)


def test_the_panel_says_that_the_shop_is_not_open_yet():
    """Criterion 18."""
    def said(drawn):
        return [part.parts for part in drawn if isinstance(part, PanelRow)][-1]

    game = Game()
    assert said(look(game, [opal(60)], STOCKING)) == ("Your shop, not open yet",)
    assert said(look(game, [opal(60)], NOT_KNOWN)) == ("Your shop, not open yet",)
    assert said(look(game, [opal(60)], OPEN)) == ("Your shop",)


def one_by_one(game, rows, times=3):
    """Rows put up one after the other, each with the page in sight that it is on: the list turns when its first page is full."""
    for n in range(1, len(rows) + 1):
        look(game, rows[:n] if n <= 6 else rows[6:n], STOCKING, times, bar=WHOLE if n <= 6 else END)


@pytest.mark.parametrize("away", [0, 120])
@pytest.mark.parametrize("last", [[opal(100), EIGHT[7]], [EIGHT[6], opal(100)], [opal(100), opal(60), EIGHT[7]]])
def test_stacks_on_two_pages_that_were_put_up_one_by_one_are_no_sale(away, last):
    """Criterion 20, as a shop is really stocked: a row put up on the second page leaves open whether the first one is still as it was."""
    def first(a):
        return [row("A", 100, a), opal(60), *EIGHT[2:6]]

    game = Game()
    one_by_one(game, [*first(5), *last])
    look(game, last, OPEN, 6, bar=END)
    if away:
        close(game, away)
    look(game, first(5), OPEN, 6, bar=TOP)
    look(game, first(4), OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == [("A", 1)]


def test_a_page_that_changed_while_the_window_was_away_makes_no_sale():
    """Criterion 20: on the first page a stack of 60 came in place of another item while nobody saw it, and the second page looks as before."""
    first, end = [row(name, 100 + n, 5) for n, name in enumerate("ABCDEF")], [opal(100)]
    game = Game()
    look(game, first, STOCKING, bar=TOP)
    look(game, end, STOCKING, bar=END)
    close(game, 10)
    look(game, end, STOCKING, bar=END)
    look(game, end, OPEN, 6, bar=END)
    close(game, 120)
    look(game, [*first[:5], opal(60)], OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == []


@pytest.mark.parametrize("first, before, after", [
    ([opal(1, 5), *EIGHT[1:6]], [opal(60), opal(100), EIGHT[7]], [opal(100), EIGHT[7]]),
    (EIGHT[1:6], None, [opal(100)]),
], ids=["a row moved up to the first page", "the first page's last row never seen"])
def test_a_first_page_that_nobody_saw_as_it_is_now_makes_no_sale(first, before, after):
    """Criterion 20: between two pictures a stack of 60 came to the end of the first page, and what the second one shows says so."""
    game = Game()
    look(game, first, STOCKING, bar=TOP if before else WHOLE)
    if before:
        look(game, before, STOCKING, bar=END)
    else:
        game.show(None)  # one picture without the shop
    look(game, after, STOCKING, bar=END)
    look(game, after, OPEN, 6, bar=END)
    close(game, 120)
    look(game, [*first[-5:], opal(60)], OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == []


@pytest.mark.parametrize("bar", [TOP, (None, None, None)], ids=["the first page", "the scroll bar not read"])
def test_a_list_of_which_one_page_was_seen_makes_no_sale(tmp_path, bar):
    """Criterion 20: LeafPeek was started again while the shop was stocked, and the other page was not seen since."""
    path = tmp_path / "shops.sqlite"
    first, end = [EIGHT[0], opal(100), *EIGHT[2:6]], [EIGHT[6], opal(60)]
    game = Game(Store(path))
    look(game, first, STOCKING, bar=TOP)
    game.store._db.close()
    game = Game(Store(path), now=game.now + 5)
    look(game, first, OPEN, 6, bar=bar)
    close(game, 120)
    look(game, end, OPEN, 6, bar=END)
    close(game)
    assert sold(game) == []
    game.analyzer.close()


@pytest.mark.parametrize("then", [[], [row("Ruby", 700)]], ids=["gone", "another item"])
def test_a_row_taken_back_as_the_shop_opens_is_dropped_though_the_first_page_was_not_seen(then):
    """Criterion 13: its place shows that it is gone, also where the list is not known whole."""
    game = Game()
    look(game, [EIGHT[6], opal(100)], STOCKING, bar=END)
    look(game, [EIGHT[6], *then], OPEN, 30, bar=END)
    assert "Opal" not in {name for name, *_ in listed(game)} and prices.own_last(game.store, "G").low == 106


def test_a_sold_row_is_kept_beside_the_one_that_is_stored_0_times():
    """Criterion 13: a sold row has none in stock either."""
    gone = row("Opal", 800, 0, sold=True)
    game = Game()
    look(game, [EIGHT[6], gone], STOCKING, bar=END)
    look(game, [EIGHT[6], gone], OPEN, 30, bar=END)
    assert game.store._db.execute("select sold, rows from listings where name = 'Opal' order by sold").fetchall() == [(0, 0), (1, 1)]


def test_rows_of_a_page_not_seen_again_since_have_a_last_price():
    """Criterion 13: also where the window was away since, so that nobody knows whether that page is still as it was."""
    game, end = Game(), [opal(100), opal(60)]
    one_by_one(game, [*EIGHT[:6], *end])
    close(game, 10)
    look(game, end, OPEN, 30, bar=END)
    assert [prices.own_last(game.store, name).low for name in "ABCDEF"] == [100, 101, 102, 103, 104, 105]
    assert [one["name"] for one in game.store.items(0)] == ["Opal"]


def test_the_last_row_taken_back_just_before_the_opening_is_not_in_the_record():
    """Criterion 13: the whole list was read since, and it is not there."""
    game = Game()
    look(game, [GARNET, opal(100)], STOCKING)
    look(game, [GARNET], OPEN, 30)
    assert listed(game) == [("Garnet", 2, 1)] and prices.own_last(game.store, "Opal") is None


TOPAZ = row("Topaz", 700, 2)


@pytest.mark.parametrize("first_read", [OPEN, NOT_KNOWN])
@pytest.mark.parametrize("how", [70, 4000, "killed", "killed at once"])
@pytest.mark.parametrize("stocked", [[], [TOPAZ], [TOPAZ, opal(60)], [opal(60, 900)]], ids=["empty", "another item", "the same", "another price"])
def test_an_opening_that_was_missed_makes_no_sale(tmp_path, stocked, how, first_read):
    """Criterion 21: the shop was seen being stocked, and the next time it is open, however long after and whether or not LeafPeek ran on."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    look(game, stocked, STOCKING, 1 if how == "killed at once" else 20)
    if isinstance(how, int):
        close(game, how)
    else:
        game.store._db.close()
        game = Game(Store(path), now=game.now + 20)
    assert visits(game) == 1
    look(game, [TOPAZ, opal(60)], first_read, A_MINUTE + 5)
    assert visits(game) == 2 and sold(game) == []
    look(game, [TOPAZ, opal(50)], OPEN)
    assert sold(game) == [("Opal", 10)]
    close(game, 120)
    look(game, [TOPAZ, opal(45)], OPEN)  # the opening was seen, so this is no other one
    close(game)
    assert sold(game) == [("Opal", 10), ("Opal", 5)]
    game.analyzer.close()


def test_a_kill_after_a_missed_opening_brings_no_comparison_back(tmp_path):
    """Criterion 21: that the shop was stocked is forgotten only with the opening's record."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    look(game, [TOPAZ], STOCKING)
    for _ in range(3):  # each time before the button read
        game.store._db.close()
        game = Game(Store(path), now=game.now + 20)
        look(game, [TOPAZ, opal(60)], NOT_KNOWN)
    look(game, [TOPAZ, opal(60)], OPEN, 1)
    game.store._db.close()
    game = Game(Store(path), now=game.now + 20)
    assert game.store.stocked == set()
    look(game, [TOPAZ, opal(50)], OPEN)
    close(game)
    assert sold(game) == [("Opal", 10)]  # the pictures before it had shown the whole list
    game.analyzer.close()


def test_that_a_shop_is_being_stocked_is_stored_and_counts_nowhere(tmp_path):
    """Criterion 21: no visit, no listing, no price, and nothing that is shown is built anew."""
    game = last_shop(store=Store(tmp_path / "shops.sqlite"))
    before = game.store.counts(), game.store.listing_count(), game.store.changes, prices.own_last(game.store, "Opal")
    look(game, [TOPAZ, opal(60, 900)], STOCKING, 60)
    close(game)
    assert (game.store.counts(), game.store.listing_count(), game.store.changes, prices.own_last(game.store, "Opal")) == before
    assert game.store._db.execute("select * from stocked").fetchall() == [(ME, None)]
    game.analyzer.close()


def test_a_database_from_before_the_table_is_used_and_one_with_it_is_read_only(tmp_path):
    """Criterion 21."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    game.store._db.execute("drop table stocked")
    game.analyzer.close()
    reading = Store.read_only(path)
    assert reading.stocked == set() and reading.counts()[0] == 1
    reading.close()
    game = Game(Store(path), now=game.now + DAY)
    look(game, [opal(60)], STOCKING)
    game.analyzer.close()
    again = Store(path)
    assert again.stocked == {(ME, None)}
    again.close()


def seen(game, rows, button, world, times=3):
    """The shop, whole, on a world that is known or None."""
    for _ in range(times):
        state = game.state({**shop(rows, ME), "first_row_visible": True, "last_row_visible": True, "scroll_position": 0, "own_open": button}, player=ME)
        context = {"server": world, "channel": 1, "map": None, "character": ME}
        game.analyzer._write_all(game.analyzer.visits.see(state.values["player_shop"].value, context, game.now, game.now))
        visit = game.analyzer.visits.open
        visit.checks.see([row_of(one) for one in rows], True, [("top", k) for k in range(len(rows))], game.now, "top", 1, 0, taken=visit.taken)
        game.now += 0.5


@pytest.mark.parametrize("killed", [False, True])
@pytest.mark.parametrize("stocked, opened", [(None, "Windia"), ("Windia", None)])
def test_a_world_that_is_not_known_can_be_any(tmp_path, stocked, opened, killed):
    """Criterion 21: stocked before the world was known, and seen open once it is, or the other way round. The opening is known, and forgotten once stored."""
    path = tmp_path / "shops.sqlite"
    game = Game(Store(path))
    seen(game, [opal(100)], OPEN, "Windia")
    close(game, DAY)
    seen(game, [TOPAZ], STOCKING, stocked)
    if killed:
        game.store._db.close()
        game = Game(Store(path), now=game.now + 20)
    else:
        close(game, 3600)
    seen(game, [TOPAZ, opal(60)], OPEN, opened, 6)
    assert sold(game) == [] and visits(game) == 2
    assert game.analyzer.visits.stocked == set() and game.store._db.execute("select * from stocked").fetchall() == []
    game.analyzer.close()


def test_a_shop_stocked_in_one_world_says_nothing_of_the_other(tmp_path):
    """Criterion 21: a seller in each world is two shops."""
    game = Game(Store(tmp_path / "shops.sqlite"))
    seen(game, [opal(100)], OPEN, "Windia")
    close(game, DAY)
    seen(game, [opal(30)], STOCKING, "Zenith")
    close(game, DAY)
    seen(game, [opal(90)], OPEN, "Windia", 30)
    assert sold(game) == [("Opal", 10)] and game.analyzer.visits.stocked == {(ME, "Zenith")}
    assert game.store._db.execute("select * from stocked").fetchall() == [(ME, "Zenith")]
    game.analyzer.close()


def test_a_locked_database_while_stocking_loses_nothing(tmp_path):
    """Criterion 21: no visit waits then, and the opening is known all the same."""
    path = tmp_path / "shops.sqlite"
    game = last_shop(store=Store(path))
    game.store._db.execute("pragma busy_timeout = 0")
    other = sqlite3.connect(path)
    other.execute("begin exclusive")
    look(game, [TOPAZ], STOCKING, 1)
    assert game.analyzer.problems(False)[-1].startswith("0 shop visits")
    look(game, [TOPAZ], STOCKING, 4)
    other.rollback()
    other.close()
    look(game, [TOPAZ], STOCKING, 30)
    assert game.store._db.execute("select * from stocked").fetchall() == [(ME, None)]
    close(game, 70)
    look(game, [TOPAZ, opal(60)], OPEN)
    assert visits(game) == 2 and sold(game) == []
    game.analyzer.close()


def test_two_misreadings_far_apart_cut_no_record():
    """Criterion 9: grey between them makes the second one a first one again."""
    game = Game()
    look(game, [opal(60)], OPEN)
    for _ in range(2):
        look(game, [opal(60)], STOCKING, 1)
        look(game, [opal(60)], OPEN, 30)
    close(game)
    assert visits(game) == 1


def test_a_row_stored_0_times_is_no_item_in_older_records_and_was_not_shown():
    """Criterion 13: in the sums of all records but the newest, and in what an earlier visit without slots is said to have shown."""
    game = Game()
    look(game, EIGHT[:6], STOCKING, bar=TOP)
    close(game, 10)
    look(game, EIGHT[6:], STOCKING, bar=END)
    look(game, EIGHT[6:], OPEN, 30, bar=END)
    close(game)
    game.store._db.execute("delete from slots")
    later = Visit(ME, shop([])["title"], None, None, None, game.now, game.now)
    assert [name for name, *_ in game.store.earlier(later)[0].listings] == ["G", "H"]
    for n in range(APART + 1):
        game.store.write(Visit(f"Seller {n}", "", None, None, None, game.now, game.now, rows=Counter({row_of(opal(1)): 1})), True, [], {})
    game.store._every = None  # read anew, as after a start
    assert sorted(one["name"] for one in game.store.items(0)) == ["G", "H", "Opal"]


def pages(rows):
    """Each page of a list, with its scroll bar."""
    last = (len(rows) - 1) // 6
    return [(rows[6 * n:6 * n + 6], WHOLE if not last else (n == 0, n == last, round(186 * n / last))) for n in range(last + 1)]


def put_up(game, rows, times=3):
    """Rows put up one after the other, the last page always in sight, as the owner does."""
    for n in range(1, len(rows) + 1):
        shown, bar = pages(rows[:n])[-1]
        look(game, shown, STOCKING, times, bar=bar)


def many(n):
    return [row(f"Item {k}", 100 + k, 50) for k in range(n)]


def fewer(rows, at, count):
    """The list with this many left in one row."""
    return [{**one, "count": count, "sold": count == 0} if k == at else one for k, one in enumerate(rows)]


@pytest.mark.parametrize("away", [0, 1, 4])
@pytest.mark.parametrize("n", [8, 12, 17])
def test_every_sale_on_the_page_in_sight_is_counted(n, away):
    """Criterion 22: a list of two or three pages, its last page in sight all evening, and the window away so many times."""
    rows, game = many(n), Game()
    put_up(game, rows)
    for left in range(50, 29, -1):
        shown, bar = pages(fewer(rows, n - 1, left))[-1]
        look(game, shown, OPEN, bar=bar)
        if away and left % 5 == 0 and left // 5 > 9 - away:
            close(game, 120)
            look(game, shown, OPEN, bar=bar)
    close(game, 120)
    look(game, shown, OPEN, bar=bar)  # by which the sales of a later record are known
    close(game)
    assert sum(items for _, items in sold(game)) == 20 and {name for name, _ in sold(game)} == {f"Item {n - 1}"}


@pytest.mark.parametrize("second", [False, True])
def test_rows_known_from_stocking_are_compared_with_what_is_seen_later(second):
    """Criterion 22: the first page is not seen between the opening and the evening's end. With `second`, the last page has a second stack of an item of the first,
    and a row after it: that says nothing against the first page."""
    rows = [*many(7), *([row("Item 0", 100, 20)] if second else []), row("Ruby", 5, 5)]
    game = Game()
    put_up(game, rows)
    look(game, rows[6:], OPEN, 30, bar=END)
    assert len(listed(game)) == len(rows) and all(times == 1 for *_, times in listed(game))  # for sale, and listed so
    look(game, fewer(rows, 6, 38)[6:], OPEN, 30, bar=END)
    close(game, 120)
    later = fewer(fewer(rows, 6, 38), 1, 35)
    for shown, bar in pages(later):
        look(game, shown, OPEN, 6, bar=bar)
    close(game)
    assert sold(game) == [("Item 6", 12), ("Item 1", 15)]


def test_a_row_put_up_while_the_one_before_it_is_covered_leaves_the_first_page_known():
    """Criterion 22: an item that is dragged onto the list covers the rows it is over."""
    rows, game = many(8), Game()
    put_up(game, rows[:7])
    look(game, [None, rows[7]], STOCKING, bar=END)
    look(game, rows[6:], STOCKING, bar=END)
    look(game, rows[6:], OPEN, bar=END)
    assert listed(game) == sorted((one["name"], 50, 1) for one in rows)


def test_a_count_that_was_covered_when_its_page_was_last_seen_is_not_believed():
    """Criterion 10: the first page's last row was covered, and can have been put up anew with fewer."""
    rows, game = many(8), Game()
    look(game, rows[:6], STOCKING, bar=TOP)
    look(game, [*rows[:5], None], STOCKING, bar=TOP)
    look(game, rows[6:], STOCKING, bar=END)
    look(game, rows[6:], OPEN, 30, bar=END)
    close(game, 120)
    look(game, fewer(rows, 5, 20)[:6], OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == []


@pytest.mark.parametrize("away", [0, 20])
def test_a_sale_in_sight_is_counted_though_the_other_page_is_not_known(away):
    """Criterion 23: the window was away while the shop was stocked, so nobody knows what the first page has. The row whose count falls stays where it is."""
    first, end = [*EIGHT[:5], opal(60)], [EIGHT[6], opal(100)]
    game = Game()
    look(game, first, STOCKING, bar=TOP)
    close(game, 10)
    look(game, end, STOCKING, bar=END)
    look(game, end, OPEN, bar=END)
    began = game.now
    look(game, [EIGHT[6], opal(97)], OPEN, bar=END)
    if away:
        close(game, away)
    look(game, [EIGHT[6], opal(90)], OPEN, 30, bar=END)
    close(game, 120)
    look(game, first, OPEN, 6, bar=TOP)  # the other stack: 60 is not what is left of 90
    close(game)
    assert sold(game) == [("Opal", 10)]
    assert began < game.store._db.execute("select time from sales").fetchone()[0] <= began + 30  # and not when the shop opened


def test_a_row_that_moved_up_is_not_taken_for_one_that_was_sold_from():
    """Criterion 23: the first of two stacks is gone, and the second stands in its place."""
    game = Game()
    look(game, [EIGHT[0]], STOCKING, bar=TOP)
    close(game, 10)
    look(game, [EIGHT[6], opal(100), opal(60), opal(30)], STOCKING, bar=END)
    look(game, [EIGHT[6], opal(100), opal(60), opal(30)], OPEN, bar=END)
    look(game, [EIGHT[6], opal(60), None, None], OPEN, bar=END)
    look(game, [EIGHT[6], opal(60), opal(30)], OPEN, 30, bar=END)
    close(game)
    assert sold(game) == []


def test_a_sale_in_sight_is_counted_once_however_the_shop_is_seen_afterwards():
    """Criterion 23: the first record's own sales are no longer in what the next one is compared with, though the list became known in between."""
    first, end = EIGHT[:6], [EIGHT[6], opal(100)]
    game = Game()
    look(game, end, STOCKING, bar=END)
    look(game, end, OPEN, bar=END)
    look(game, [EIGHT[6], opal(80)], OPEN, bar=END)
    look(game, first, OPEN, bar=TOP)  # now all of it is known
    look(game, [EIGHT[6], opal(70)], OPEN, bar=END)
    close(game, 120)
    look(game, [EIGHT[6], opal(65)], OPEN, bar=END)
    close(game)
    assert sold(game) == [("Opal", 30), ("Opal", 5)]


@pytest.mark.parametrize("alike", [1, 2])
@pytest.mark.parametrize("away", [0, 120])
def test_a_piece_of_equipment_sold_in_the_first_record_is_one_piece(alike, away):
    """Criterion 23: the record that saw it sold says so, and the next one, which shows it sold too, adds none. It keeps what was read of it."""
    game, rows = Play(), [avenger() for _ in range(alike)] + [OTHERS[0]]
    said, picture = [STOCKING], game.picture

    def with_button(*given, **more):
        state = picture(*given, **more)
        state.values["player_shop"].value["own_open"] = said[0]
        return state

    game.picture = with_button
    game.hover(rows, mouse(0), seller=ME)
    game.look(rows, seller=ME)
    said[0] = OPEN
    for shown in (rows, fewer(rows, 0, 0)):
        for _ in range(30):
            game.look(shown, seller=ME)
    if away:
        close(game, away)
        for _ in range(6):
            game.look(fewer(rows, 0, 0), seller=ME)
    close(game)
    assert [(one["rows"], one["check"] is not None) for one in game.store.sold("Blue Avenger")] == [(1, True)] and sold(game) == [("Blue Avenger", 1)]


@pytest.mark.parametrize("bar", [WHOLE, END])
def test_a_stack_of_throwing_stars_sold_in_the_first_record_is_one_stack(bar):
    """Criterion 23: it is left to the next record, which shows it sold."""
    stars = {**row("Steely Throwing-Knives", 700, 1, 800), "id": 2070005}
    game = Game()
    look(game, [EIGHT[6], stars], STOCKING, bar=bar)
    look(game, [EIGHT[6], stars], OPEN, bar=bar)
    look(game, fewer([EIGHT[6], stars], 1, 0), OPEN, 30, bar=bar)
    close(game, 120)
    look(game, fewer([EIGHT[6], stars], 1, 0), OPEN, bar=bar)
    close(game)
    assert [one["items"] for one in game.store.sales(stars["name"])] == [1] and len(sold(game)) == 1


@pytest.mark.parametrize("known", [True, False])
def test_no_sale_is_counted_twice_where_rows_are_covered_now_and_then(known):
    """Criterion 23: the first record counts a sale before the top of the list has shown it twice in a row, and the next one begins with that top. Without `known`, the
    window was away while the shop was stocked, so what the last page has is not known."""
    for seed in range(120):
        rnd, rows, game, true = random.Random(seed), many(3 if known else 6), Game(), Counter()
        look(game, rows, STOCKING, bar=WHOLE if known else TOP)
        look(game, rows, OPEN, bar=WHOLE if known else TOP)
        for _ in range(25):
            if rnd.random() < 0.3:
                at = rnd.randrange(3)
                rows = fewer(rows, at, rows[at]["count"] - 1)
                true[rows[at]["name"]] += 1
            look(game, [None if rnd.random() < 0.3 else one for one in rows], OPEN, 1, bar=WHOLE if known else TOP)
        look(game, rows, OPEN, 4, bar=WHOLE if known else TOP)
        close(game)
        found = Counter()
        for name, items in sold(game):
            found[name] += items
        assert found == true, seed


def test_the_list_is_no_longer_believed_once_a_page_shows_otherwise():
    """Criterion 23: what was sold until then counts once, and what is sold afterwards is still seen."""
    first, second, middle = many(12)[:6], many(12)[6:], (False, False, 93)
    game = Game()
    look(game, [GARNET, opal(100)], STOCKING, bar=END)
    look(game, [GARNET, opal(100)], OPEN, bar=END)
    look(game, first, OPEN, bar=TOP)
    look(game, second, OPEN, bar=middle)
    look(game, [GARNET, opal(80)], OPEN, bar=END)
    look(game, [row("Ruby", 5), *second[1:]], OPEN, bar=middle)  # nobody knows how
    look(game, [GARNET, opal(80)], OPEN, bar=END)
    look(game, [GARNET, opal(70)], OPEN, bar=END)
    close(game)
    assert sold(game) == [("Opal", 30)]


def test_a_stack_of_the_next_page_that_moved_up_is_no_sale():
    """Criterion 23: the first page's last row is gone, and the next page's first one stands there, of the same item with fewer."""
    first = [*EIGHT[:5], opal(100)]
    game = Game()
    look(game, first, STOCKING, bar=TOP)
    look(game, [opal(60), EIGHT[6]], STOCKING, bar=END)
    look(game, [opal(60), EIGHT[6]], OPEN, bar=END)
    look(game, [*EIGHT[:5], opal(60)], OPEN, 6, bar=TOP)
    close(game)
    assert sold(game) == []


def test_a_sale_waits_for_the_covered_row_that_decides_it():
    """Criterion 23: 60 can be what is left of 100, or the row below, moved up. The row below, once it is read, says which."""
    game = Game()
    look(game, [EIGHT[6], opal(100), opal(60)], STOCKING, bar=END)
    look(game, [EIGHT[6], opal(100), opal(60)], OPEN, bar=END)
    look(game, [EIGHT[6], opal(60), None], OPEN, bar=END)
    look(game, [EIGHT[6], opal(60), opal(60)], OPEN, bar=END)
    close(game)
    assert sold(game) == [("Opal", 40)]


def test_another_item_in_a_row_s_place_is_no_sale():
    """Criterion 23."""
    game = Game()
    look(game, [EIGHT[6], opal(100)], STOCKING, bar=END)
    look(game, [EIGHT[6], opal(100)], OPEN, bar=END)
    look(game, [EIGHT[6], row("Ruby", 5)], OPEN, 6, bar=END)
    close(game)
    assert sold(game) == []


def test_a_sale_by_which_the_next_record_is_compared_is_not_counted_in_the_first_one_too():
    """Criterion 23: all rows are known, but of one the count was never read twice, so the sale is left to the comparison."""
    game = Game()
    look(game, [opal(100), None], STOCKING)
    look(game, [opal(100), GARNET], STOCKING, 1)
    look(game, [opal(100), None], OPEN)
    look(game, [opal(90), None], OPEN)
    close(game)
    assert sold(game) == [("Opal", 10)]


@pytest.fixture
def two(tmp_path):
    """Two LeafPeeks on one database, which look at the same screen."""
    games = [Game(Store(tmp_path / "shops.sqlite")) for _ in range(2)]
    yield games
    for game in games:
        game.store.close()


def both_look(games, *given, **more):
    """Picture by picture, so that each writes between the other's writes."""
    for _ in range(more.pop("times", 3)):
        for game in games:
            look(game, *given, times=1, **more)


@pytest.mark.parametrize("order", [1, -1])
def test_two_leafpeeks_on_one_database_count_a_sale_once(two, order):
    """Whichever of them writes first. The second sees each opening a little later."""
    games = two[::order]
    games[1].now += 0.3
    both_look(games, [opal(60), GARNET], STOCKING)
    for count in (60, 50, 45):
        both_look(games, [opal(count), GARNET], OPEN, times=25)
    for game in games:
        close(game)
    assert sum(items for _, items in sold(games[0])) == 15


def test_of_two_leafpeeks_the_one_that_goes_on_counts_what_the_other_did_not_see(two):
    first, second = two
    both_look(two, [*EIGHT[:5], opal(60)], STOCKING, bar=TOP)
    both_look(two, [GARNET, opal(100, 900)], STOCKING, bar=END)
    both_look(two, [GARNET, opal(100, 900)], OPEN, bar=END, times=5)
    both_look(two, [GARNET, opal(90, 900)], OPEN, bar=END, times=25)
    assert sold(first) == [("Opal", 10)]
    first.analyzer.close()
    look(second, [GARNET, opal(70, 900)], OPEN, 25, bar=END)
    close(second)
    assert sum(items for _, items in sold(second)) == 30


@pytest.mark.parametrize("by, later, seller, world, counted", [
    ("the other", 1, ME, "Mapleroot", 25), ("the other", -1, ME, None, 25),  # the same opening
    ("the other", 6, ME, "Mapleroot", 40), ("itself", 1, ME, "Mapleroot", 40),  # the next shop
    ("the other", 0, "Hero B", "Mapleroot", 40), ("the other", 0, ME, "Hazelwood", 40)], ids=["later", "no world", "next", "its own next", "seller", "world"])
def test_only_the_same_opening_s_sales_are_left_out(two, by, later, seller, world, counted):
    """Two records with a sale each, of 15 and 25. Written again, each has what it had."""
    def opening(seller, world, started, items):
        visit = Visit(seller, "", world, None, None, started, started + 1, player=seller, opened=True)
        return visit, True, [Sale("Opal", None, "", 800.0, items, started)], {}

    ours, theirs = opening(ME, "Mapleroot", 1000.0, 15), opening(seller, world, 1000.0 + later, 25)
    for _ in range(2):
        two[0].store.write(*ours)
        two[by == "the other"].store.write(*theirs)
    assert sum(items for _, items in sold(two[0])) == counted


@pytest.mark.parametrize("opens", [None, 0, 3])
def test_a_hover_below_a_row_that_never_reads_says_and_keeps_the_same_while_the_shop_is_stocked(opens):
    """As in an open shop, also where it opens with the mouse on the row. `opens`: after so many pictures."""
    def told(opens):
        game, said = List(LOOK), []
        for n, hover in enumerate([None, None, at(3, 20), at(3, 20), at(3, 190), at(3, 190), None, None]):
            state = game.picture(under(ROWS, 0), hover, seller=ME)
            value = {**state.values["player_shop"].value, "own_open": opens is not None and n >= opens}
            state.values["player_shop"] = replace(state.values["player_shop"], value=value)
            said.append(game.tell(replace(state, picture_time=game.now)))
            game.now += LOOK
        assert game.analyzer.visits.open.stocking is (opens is None)
        return said, [check.spot for check in game.checks]

    said, checks = told(opens)
    assert checks == [("top", 3)] and (said, checks) == told(0)
    says(said[3], AT_ITS_END)
    says(said[5], KEPT)
