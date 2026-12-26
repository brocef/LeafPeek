"""The player's own shop while it is stocked, and its opening, by the button "Open Store" (work item
2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open; "criterion" is its spec's). Every seller and title here is invented."""

from __future__ import annotations

import sqlite3

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, UNREAD, WRITE_EVERY
from test_market_analyzer import DAY, Game, row, shop
from test_market_checks import ME, OTHERS, Play, avenger, mouse

STOCKING, OPEN, NOT_KNOWN = False, True, None  # what the button says
WHOLE, TOP, END = (True, True, 0), (True, False, 0), (False, True, 186)  # the scroll bar: a list in sight whole, a longer one at its top and at its end
GARNET = row("Garnet", 900, 2)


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
    assert ("Opal", 100, 0) not in listed(game) and ("Opal", 100, 1) not in listed(game)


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


def test_a_shop_seen_open_again_after_that_minute_goes_on():
    """The button that reads grey at last says nothing new."""
    game = Game()
    look(game, [opal(100)], STOCKING)
    look(game, [opal(100)], NOT_KNOWN, 140)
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


EIGHT = [row(name, 100 + n, 5) for n, name in enumerate("ABCDEFGH")]


@pytest.mark.parametrize("later", ["never seen", "seen with fewer", "seen with fewer in the next part"])
def test_rows_out_of_sight_at_the_opening_are_listed_and_make_no_sale(later):
    """Criterion 13."""
    game = Game()
    look(game, EIGHT[:6], STOCKING, bar=TOP)
    look(game, EIGHT[6:], STOCKING, bar=END)
    look(game, EIGHT[:6], STOCKING, bar=TOP)
    look(game, EIGHT[:6], OPEN, 30, bar=TOP)
    assert listed(game) == [*((name, 5, 1) for name in "ABCDEF"), ("G", 5, 0), ("H", 5, 0)]
    expected = []
    if later.endswith("part"):  # a sale in sight ends the first part
        look(game, [row("A", 100, 4), *EIGHT[1:6]], OPEN, bar=TOP)
        expected = [("A", 1)]
    if later != "never seen":
        look(game, [EIGHT[6], row("H", 107, 2)], OPEN, 30, bar=END)
        assert ("H", 5, 0) not in listed(game) and ("H", 2, 1) in listed(game)
    close(game)
    assert sold(game) == expected
    last = prices.own_last(game.store, "G")
    assert (last.low, last.high) == (106, 106)


def test_before_the_character_s_name_is_known_a_row_read_since_is_listed_once():
    """Such a visit is not cut into parts, and gathers its rows in another way."""
    game = Game()
    look(game, EIGHT[:6], STOCKING, bar=TOP, player=None)
    look(game, EIGHT[6:], STOCKING, bar=END, player=None)
    look(game, EIGHT[:6], OPEN, 30, bar=TOP, player=None)
    assert ("H", 5, 0) in listed(game)
    look(game, [EIGHT[6], row("H", 107, 2)], OPEN, 30, bar=END, player=None)
    assert listed(game) == [*((name, 5, 1) for name in "ABCDEFG"), ("H", 2, 1)] and visits(game) == 1


def test_a_button_covered_at_first_is_the_same_shop():
    """Criterion 14: what was stored before the button read is written over at the opening, with the sale that was none."""
    game = last_shop()
    look(game, [opal(60)], NOT_KNOWN, 30)
    assert visits(game) == 2 and sold(game) == [("Opal", 40)]
    look(game, [opal(60)], STOCKING)
    stored = game.store.changes
    look(game, [opal(55), GARNET], STOCKING, 60)
    assert game.store.changes == stored
    look(game, [opal(55), GARNET], OPEN)
    close(game)
    assert visits(game) == 2 and sold(game) == [] and listed(game) == [("Garnet", 2, 1), ("Opal", 55, 1)]


def test_the_shop_before_keeps_its_record_when_its_button_never_read():
    """Seen again within a minute, and orange: a new shop, though the button of the one before was covered all the time."""
    game = Game()
    look(game, [opal(100)], NOT_KNOWN)
    close(game, 20)
    look(game, [opal(60)], STOCKING)
    look(game, [opal(60)], OPEN)
    close(game)
    assert visits(game) == 2 and listed(game, 1) == [("Opal", 100, 1)] and sold(game) == []


def test_a_part_of_an_open_shop_keeps_its_record_when_a_new_shop_is_stocked():
    """The button read before the part began, and not since."""
    game = Game()
    look(game, [opal(100)], OPEN)
    look(game, [opal(90)], NOT_KNOWN, 30)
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


def test_a_visit_that_waits_for_the_database_is_not_stored_once_the_shop_is_stocked(monkeypatch):
    game = Game()
    kept, refused = game.store.write, [True]

    def write(*given):
        if refused[0]:
            raise sqlite3.OperationalError("database is locked")
        kept(*given)

    monkeypatch.setattr(game.store, "write", write)
    look(game, [opal(100)], NOT_KNOWN)
    look(game, [opal(100)], STOCKING)
    refused[0] = False
    look(game, [opal(100)], STOCKING, 60)
    assert visits(game) == 0


@pytest.mark.parametrize("button", ["missing", NOT_KNOWN])
@pytest.mark.parametrize("pictures, wait, expected", [
    ([[GARNET, opal(60)]], DAY, 40),
    ([[], [GARNET], [GARNET, opal(60)]], DAY, 40),
    ([[row("Ruby", 5)], [row("Ruby", 5), opal(60)]], DAY, 40),
    ([[GARNET, opal(60)]], 20, 40),
    ([[GARNET, opal(90)]], 3600, 10),
], ids=["the next day", "empty first", "another item first", "within a minute", "stayed open"])
def test_without_the_button_all_is_as_before(button, pictures, wait, expected):
    """Criterion 15: the table under "Problem"."""
    game = Game()
    look(game, [GARNET, opal(100)], button)
    close(game, wait)
    for rows in pictures:
        look(game, rows, button)
    close(game)
    assert sold(game) == [("Opal", expected)]


@pytest.mark.parametrize("gap, expected", [(0, [("Opal", 40)]), (1, [("Opal", 40)]), (3, [])])
def test_without_the_button_a_row_put_up_anew_is_as_before(gap, expected):
    """Criterion 15."""
    game = Game()
    look(game, [GARNET, opal(100)], NOT_KNOWN)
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


def test_the_panel_says_that_the_shop_is_not_open_yet():
    """Criterion 18."""
    def said(drawn):
        return [part.parts for part in drawn if isinstance(part, PanelRow)][-1]

    game = Game()
    assert said(look(game, [opal(60)], STOCKING)) == ("Your shop, not open yet",)
    assert said(look(game, [opal(60)], NOT_KNOWN)) == ("Your shop, not open yet",)
    assert said(look(game, [opal(60)], OPEN)) == ("Your shop",)
