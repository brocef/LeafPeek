"""Evenings of a player's shop, played through the Market Analyzer with what truly sold beside them (work item
2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not; "criterion" is its spec's). Every seller here is invented."""

from __future__ import annotations

import random
import time
from collections import Counter
from dataclasses import asdict
from itertools import product

import cv2
import pytest

from leafpeek.builtin import player_shop
from leafpeek.builtin.player_shop import SCROLL_END
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, sold_since
from test_market_analyzer import Game, row, shop

ME, OTHER = "Hero A", "Seller D"
STARS = 2_070_005


class Evening:
    """One shop, which `see` shows page by page as the game does. `rows` holds [name, price, left, whether the stack sells whole]."""

    def __init__(self, path, rows, seller=OTHER, now=1_000_000.0):
        self.path, self.rows, self.seller, self.true = path, [list(one) for one in rows], seller, Counter()
        self.start(now)

    def start(self, now):
        self.game = Game(Store(self.path), now=now)
        self.game.store._db.execute("pragma synchronous = off")  # nothing here is about a power cut, and waiting for the disk takes most of the time on Windows

    def sell(self, k, items):
        name, _, left, whole = self.rows[k]
        self.true[name] += 1 if whole else items
        self.rows[k][2] = 0 if whole else left - items

    def page(self, page):
        shown = []
        for name, price, left, whole in self.rows[6 * page:6 * page + 6]:
            one = row(name, price, left, sold=not left)
            shown.append({**one, "id": STARS} if whole else one)
        return shown

    def see(self, page=0, times=2, button=None, change=None):
        """`change` gets the rows of each picture, to cover or misread some."""
        pages = max(1, -(-len(self.rows) // 6))
        page = self.at = min(page, pages - 1)
        for _ in range(times):
            shown = self.page(page)
            value = {**shop(change(shown) if change else shown, self.seller), "first_row_visible": page == 0, "last_row_visible": page == pages - 1,
                     "scroll_position": None if pages == 1 else round(page * SCROLL_END / (pages - 1))}
            if self.seller == ME:
                value["own_open"] = True if button is None else button
            self.game.show(value, 0.25, player=ME)

    def away(self, seconds):
        self.game.show(None, max(seconds, GONE + 1), player=ME)
        self.game.show(None, player=ME)

    def again(self, killed=False):
        (self.game.store if killed else self.game.analyzer).close()
        self.start(self.game.now + 1)

    def counted(self):
        return Counter({name: items for name, items in self.game.store._db.execute("select name, sum(items) from sales group by name")})


def items(*given):
    return [(name, price, left, False) for name, price, left in given]


def test_a_stack_sold_from_counts_though_another_page_was_not_seen():
    """Criterion 2, the owner's example."""
    evening = Evening(":memory:", [*items(*((f"Item {k}", 100 + k, 5) for k in range(6))), *items(("Opal", 800, 100), ("Ruby", 900, 2))])
    for page in (0, 1):
        evening.see(page)
    evening.away(JOIN + 1)
    evening.sell(6, 25)
    evening.see(1)
    evening.away(JOIN + 1)
    assert evening.counted() == {"Opal": 25}


def test_two_visits_that_each_missed_another_stack_count_nothing():
    """Criterion 1: 100 on the last page in the one, 60 on the first in the other."""
    evening = Evening(":memory:", [*items(("Opal", 800, 60), *((f"Item {k}", 100 + k, 5) for k in range(5))), *items(("Opal", 800, 100))])
    evening.see(1)
    evening.away(JOIN + 1)
    evening.see(0)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


def test_a_visit_that_saw_no_place_surely_hides_no_sale():
    """One picture, then a crash: the next visit is compared with the one before."""
    evening = Evening(":memory:", items(("Opal", 800, 100), ("Ruby", 900, 2)))
    evening.see()
    evening.away(JOIN + 1)
    evening.sell(0, 25)
    evening.see(times=1)
    evening.away(JOIN + 1)
    assert evening.counted() == {}
    evening.see()
    evening.away(JOIN + 1)
    assert evening.counted() == {"Opal": 25}


@pytest.mark.parametrize("wrong", [row("Opal", 800, 10), row("Opal", 800, 0, sold=True), row("Topaz", 5, 1), None])
@pytest.mark.parametrize("at", [0, 1, 2])
def test_one_misread_picture_counts_nothing_and_loses_nothing(wrong, at):
    """Criterion 5."""
    evening = Evening(":memory:", items(("Opal", 800, 100), ("Ruby", 900, 2)))
    evening.see()
    evening.away(JOIN + 1)
    evening.sell(0, 25)
    evening.see(times=2 if at else 0)
    evening.see(times=1, change=lambda rows: [wrong, *rows[1:]])
    evening.see(times=2 if at < 2 else 0)
    evening.away(JOIN + 1)
    assert evening.counted() == {"Opal": 25}


def test_a_record_of_an_older_leafpeek_is_compared_and_its_sales_stay(tmp_path):
    """Criterion 8: by its slots where it has some, else by its rows."""
    for table in ("places", "places, slots", None):
        evening = Evening(tmp_path / f"{table}.sqlite3", items(("Opal", 800, 100), ("Ruby", 900, 2)))
        evening.see()
        evening.away(JOIN + 1)
        for one in (table or "").split(", ") if table else ():
            evening.game.store._db.execute(f"delete from {one}")
        evening.game.store._db.commit()
        evening.sell(0, 25)
        evening.see()
        evening.away(JOIN + 1)
        assert evening.counted() == {"Opal": 25}, table
        evening.see()
        evening.away(JOIN + 1)
        assert evening.counted() == {"Opal": 25}, table  # and not once more


def test_a_shop_whose_scroll_bar_never_reads_counts_nothing_by_its_rows():
    """Criterion 8: neither record has places. The listings keep a row's first count, so they would find again what the places had found."""
    game = Game()
    for left in (100, 75, 60):
        for _ in range(3):
            game.show(shop([row("Opal", 800, left), row("Ruby", 900, 2)], OTHER, top=None), player=ME)
        game.show(None, JOIN + 5, player=ME)
        game.show(None, player=ME)
    assert game.store._db.execute("select count(*), sum(shown = '[]') from visits join places on visit = id").fetchone() == (3, 3)
    assert game.store._db.execute("select count(*) from sales").fetchone() == (0,)


def test_a_first_record_without_places_is_not_compared_by_its_rows():
    """Criterion 8: it saw the one stack of 100, and the next visit the other one, of 60."""
    game = Game()
    rows = [*items(*((f"Item {k}", 100 + k, 5) for k in range(5)))]
    for left, bar in ((100, None), (60, True)):
        for _ in range(3):
            game.show(shop([row("Opal", 800, left), *(row(*one[:3]) for one in rows)], OTHER, top=bar), player=ME)
        game.show(None, JOIN + 5, player=ME)
        game.show(None, player=ME)
    assert [one[0] == "[]" for one in game.store._db.execute("select shown from places order by visit")] == [True, False]
    assert game.store._db.execute("select count(*) from sales").fetchone() == (0,)


@pytest.mark.parametrize("known", [True, False], ids=["stocking seen", "opening alone seen"])
def test_a_sold_stack_of_throwing_stars_counts_once_from_the_opening_on(known):
    """Criterion 12: sold in the first part since the opening, which leaves it to the next; and another number of stars is another stack."""
    evening = Evening(":memory:", [("Star", 500, 700, True), ("Opal", 800, 100, False)], ME)
    if known:
        evening.see(times=3, button=False)
    evening.see(times=3)
    evening.sell(0, 700)
    for _ in range(3):
        evening.see(times=45)
        evening.away(JOIN + 1)
    assert evening.counted() == {"Star": 1}
    evening.rows[0][2] = 300  # taken out, and another put up in its place
    evening.see()
    evening.away(JOIN + 1)
    assert evening.counted() == {"Star": 1}


# Faults that a reviewer found on 2026-12-27

FULL = items(*((f"Item {k}", 100 + k, 5) for k in range(6)))


def without_bar(evening, page, times=6):
    """A page turned to while something lies over the scroll bar."""
    for _ in range(times):
        value = {**shop(evening.page(page), evening.seller), "first_row_visible": None, "last_row_visible": None, "scroll_position": None}
        evening.game.show(value, 0.25, player=ME)


def test_a_page_turned_while_the_bar_is_covered_makes_no_sale_where_the_pages_look_alike():
    evening = Evening(":memory:", items(*[("Opal", 800, 100)] * 6, *[("Opal", 800, 20)] * 6))
    evening.see(0, 6)
    evening.away(JOIN + 1)
    for _ in range(2):
        evening.see(0, 6)
        without_bar(evening, 1)
        evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
def test_a_middle_page_that_is_looked_at_later_makes_no_sale(seller):
    """Criterion 11: the opening too knows of no page between the first and the last one."""
    rows = [*FULL, *items(("Opal", 800, 50), *((f"Item {k}", 100 + k, 5) for k in range(6, 11)), ("Opal", 800, 100))]
    evening = Evening(":memory:", rows, seller)
    if seller == ME:
        evening.see(0, 3, button=False)
    for page in (0, 2):
        evening.see(page, 5)
    evening.away(JOIN + 1)
    evening.see(1, 5)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


def test_a_count_from_the_stocking_is_not_known_after_the_opening():
    """The window was away while the stack was put up anew with fewer, and the first page is seen only at the next visit."""
    evening = Evening(":memory:", [*items(("Opal", 800, 100)), *FULL, *items(("Ruby", 900, 2))], ME)
    evening.see(1, 3, button=False)
    evening.see(0, 3, button=False)
    evening.away(20)
    evening.rows[0][2] = 60
    evening.see(1, 5)
    evening.away(JOIN + 1)
    evening.see(0, 5)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("cleared", ["a row before it", "its own row"])
def test_a_row_taken_out_after_a_sale_in_the_same_visit_doubles_none(seller, cleared):
    """The sale can be lost, once nobody can tell any more where the stack stands. It is an item of its own to keep it."""
    at = 7 if cleared == "a row before it" else 1
    rows = [*FULL, *items(("Topaz", 90, 9), ("Opal", 800, 100), ("Ruby", 900, 2))] if at == 7 else items(("Topaz", 90, 9), ("Opal", 800, 100), ("Ruby", 900, 2))
    evening = Evening(":memory:", rows, seller)
    for page in range(-(-len(rows) // 6)):
        evening.see(page, 45)
    evening.away(JOIN + 1)
    evening.sell(at, 25 if at == 7 else 100)
    evening.see(at // 6, 45)
    del evening.rows[0 if at == 7 else at]
    for _ in range(2):
        evening.see(0, 45)
        evening.away(JOIN + 1)
    assert evening.counted() <= evening.true


def test_a_visit_that_stored_a_sale_and_knows_no_place_at_its_end_is_not_passed_over():
    """A row goes in its last picture. Else the next visit would find the sale against the record before it once more."""
    evening = Evening(":memory:", items(("Topaz", 90, 9), ("Opal", 800, 100), ("Ruby", 900, 2)))
    evening.see()
    evening.away(JOIN + 1)
    evening.sell(1, 25)
    evening.see(times=45)
    del evening.rows[0]
    evening.see(times=1)
    evening.away(JOIN + 1)
    evening.see()
    evening.away(JOIN + 1)
    assert evening.counted() == {"Opal": 25}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("again", [False, True])
@pytest.mark.parametrize("sold", [0, 3])
def test_a_stack_that_moved_up_from_the_page_below_is_no_sale(seller, again, sold):
    """The last row of the first page is taken out while the shop is looked at, and one like it with fewer moves into its place. What sold above it counts,
    but is lost once the second page is seen to be shorter: the first is then taken for not known (an item of its own)."""
    evening = Evening(":memory:", [*FULL[:5], *items(("Opal", 800, 100), ("Opal", 800, 60), ("Ruby", 900, 2))], seller)
    for _ in range(2):
        for page in (0, 1):
            evening.see(page, 6)
        evening.away(JOIN + 1)
    evening.see(1, 6)
    evening.see(0, 6)
    if sold:
        evening.sell(1, sold)
    del evening.rows[5]
    evening.see(0, 45)
    if again:
        evening.see(1, 6)
    evening.away(JOIN + 1)
    assert evening.counted() == ({} if again else evening.true)


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("looks", [(0, 1, 2), (2, 1, 0), (0, 2), (2, 0)])
@pytest.mark.parametrize("length", [13, 14, 16, 18])
def test_a_stack_that_moved_up_in_a_shop_of_three_pages_is_no_sale(length, looks, seller):
    """Also when 13 rows become 12, so that the last page is gone, and when the middle page, from which it came, was not looked at this time."""
    rest = [(f"Ware {k}", 300 + k, 5) for k in range(length - 7)]
    evening = Evening(":memory:", [*FULL[:5], *items(("Opal", 800, 100), ("Opal", 800, 60), *rest)], seller)
    for page in (0, 1, 2):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    for page in looks:
        evening.see(page, 6)
    del evening.rows[5]
    evening.see(0, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("out", [12, 9, 2])
@pytest.mark.parametrize("looks", [(1,), (0, 1), (1, 0)])
@pytest.mark.parametrize("before", [(0, 1), (0, 2, 1)])
@pytest.mark.parametrize("middle", ["Opal", "Opal and Ruby"])
def test_a_middle_page_that_became_the_last_is_not_two_pages(middle, before, looks, out, seller):
    """13 rows become 12: what stood in the middle is the last page now, and shows places 7 to 12 still. No row there is the only one of its kind, by which `ShopSlots` would know the page again."""
    alike = [("Opal", 800, count) for count in (5, 9, 9, 9, 9, 9)] if middle == "Opal" else [("Opal", 800, 9)] * 3 + [("Ruby", 900, 9)] * 3
    evening = Evening(":memory:", [*FULL, *items(*alike, ("Opal", 800, 100))], seller)
    for page in (0, 1, 2):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    for page in before:
        evening.see(page, 6)
    del evening.rows[out]
    for page in looks:
        evening.see(page, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}
    for page in (0, 1):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("apart", [0, JOIN + 1])
@pytest.mark.parametrize("length", [8, 12, 13, 14, 18])
def test_a_row_gone_from_a_page_before_the_one_in_sight_makes_up_no_sale(length, apart, seller):
    """The later page is seen first, and shows each stack one place higher. The first page still counts as it was until then, with the row that is gone."""
    counts = [100, 60, 50, 40, 30, 20, 10, 9, 8, 7, 6, 5, 4]
    evening = Evening(":memory:", [*FULL[:5], *items(*(("Opal", 800, count) for count in counts[:length - 5]))], seller)
    for page in range(-(-length // 6)):
        evening.see(page, 6)
    if apart:
        evening.away(apart)
    else:
        evening.see(1, 6)
    del evening.rows[5]
    evening.see(1, 45)
    evening.away(JOIN + 1)
    evening.see(0, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("length", [8, 12, 13, 18])
def test_a_row_gone_from_a_page_out_of_sight_in_one_visit_makes_up_no_sale(length):
    counts = [100, 60, 50, 40, 30, 20, 10, 9, 8, 7, 6, 5, 4]
    evening = Evening(":memory:", [*FULL[:5], *items(*(("Opal", 800, count) for count in counts[:length - 5]))], ME)
    for page in (*range(-(-length // 6)), 1):
        evening.see(page, 6)
    del evening.rows[5]
    for page in (1, 0, 1):
        evening.see(page, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("apart", [0, 30])
@pytest.mark.parametrize("glimpse", [0, 1])
@pytest.mark.parametrize("length", [8, 10, 14])
def test_a_first_page_read_only_after_the_second_makes_up_no_sale(length, glimpse, apart, seller):
    """A row goes between the two, and only the visit before knows what the first page showed."""
    counts = [100, 60, 50, 40, 30, 20, 10, 9, 8]
    evening = Evening(":memory:", [*FULL[:5], *items(*(("Opal", 800, count) for count in counts[:length - 5]))], seller)
    for page in range(-(-length // 6)):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    evening.see(0, glimpse)
    evening.see(1, 6)
    if apart:
        evening.away(apart)
    del evening.rows[5]
    evening.see(0, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}
    for page in (0, 1):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("first", ["a", "b"])
def test_two_leafpeeks_that_did_not_see_the_opening_count_a_sale_once(tmp_path, first, seller):
    """"b" stops, 28 sell, and it starts again while the visit of "a" goes on. Both are compared with the record that "b" left."""
    rows = [*FULL[:4], *items(("Opal", 800, 100))]
    a, b = (Evening(tmp_path / "shops.sqlite3", rows, seller) for _ in range(2))
    b.rows = a.rows

    def both(times, order="ab"):
        for _ in range(times):
            for one in ((a, b) if order == "ab" else (b, a)):
                one.game.now = max(a.game.now, b.game.now)
                one.see(0, 1)

    both(12)
    b.away(1)
    b.game.analyzer.close()
    a.sell(4, 28)
    a.game.now = b.game.now
    a.see(0, 45)
    b.start(a.game.now)
    both(45, "ab" if first == "a" else "ba")
    for one in (a, b):
        one.away(JOIN + 1)
        one.game.analyzer.close()
    a.start(max(a.game.now, b.game.now) + 1)
    assert a.counted() == {"Opal": 28}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("sold", ["between the visits", "in sight"])
@pytest.mark.parametrize("looks", ["ab", "ba"])
@pytest.mark.parametrize("ends", [("ab", "ab"), ("ab", "ba"), ("ba", "ab"), ("ba", "ba")])
@pytest.mark.parametrize("after", [False, True])
def test_a_sale_that_two_leafpeeks_see_at_the_same_time_stays(tmp_path, seller, sold, looks, ends, after):
    """Neither saw the shop's opening. The one that closes last must not be compared with what the other has just finished, and give up the sale that the other left to it."""
    rows = [list(one) for one in (*FULL[:4], *items(("Opal", 800, 100)))]
    pair = {name: Evening(tmp_path / "shops.sqlite3", rows, seller) for name in "ab"}
    for one in pair.values():
        one.rows = rows
    now = 1_000_000.0

    def see(times):
        nonlocal now
        for _ in range(times):
            for name in looks:
                pair[name].game.now = now
                pair[name].see(0, 1)
                now += 0.1

    def shut(order):
        nonlocal now
        for name in order:
            pair[name].game.now = now
            pair[name].away(1)
            now = pair[name].game.now

    see(12)
    shut(ends[0])
    now += JOIN + 1
    if sold == "in sight":
        see(12)
    rows[4][2] -= 4
    see(60)
    shut(ends[1])
    if after:
        now += JOIN + 1
        see(12)
        shut(ends[0])
    found = pair["a"].counted()
    for one in pair.values():
        one.game.analyzer.close()
    assert found == {"Opal": 4}


@pytest.mark.parametrize("seller", [ME, OTHER])
@pytest.mark.parametrize("covered", [0, 1, 20, 45])
def test_sales_on_both_pages_count_though_the_second_was_seen_first(covered, seller):
    """All rows are different and stand where they stood, so that none has moved up. In so many pictures the sixth row is covered first."""
    evening = Evening(":memory:", items(*((f"Ware {k}", 100 + k, 5) for k in range(12))), seller)
    for page in (0, 1):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    evening.sell(5, 2)
    evening.sell(8, 3)
    evening.see(1, 6)
    evening.see(0, covered, change=lambda rows: [*rows[:5], None])
    evening.see(0, 6)
    evening.away(JOIN + 1)
    assert evening.counted() == evening.true


def test_a_misread_row_below_does_not_hide_that_a_row_was_taken_out():
    evening = Evening(":memory:", [*FULL[:4], *items(("Opal", 800, 100), ("Opal", 800, 1), ("Opal", 800, 1), ("Ruby", 900, 2))])
    for pages in ((0, 1), (1, 0)):
        for page in pages:
            evening.see(page, 6)
        if pages == (0, 1):
            evening.away(JOIN + 1)
    del evening.rows[4]
    evening.see(0, 1)
    evening.see(0, 1, change=lambda rows: [*rows[:5], row("Opal", 800, 3)])
    evening.see(0, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("seller", [ME, OTHER])
def test_a_list_that_became_one_full_page_had_more_rows_before(seller):
    evening = Evening(":memory:", [*FULL[:5], *items(("Opal", 800, 20), ("Opal", 800, 1))], seller)
    for page in (0, 1):
        evening.see(page, 6)
    evening.away(JOIN + 1)
    for page in (1, 0):
        evening.see(page, 6)
    del evening.rows[5]
    evening.see(0, 45)
    evening.away(JOIN + 1)
    assert evening.counted() == {}


@pytest.mark.parametrize("damage", ["update places set shown = '[[1, 2'", "update places set shown = 'null'", "update places set shown = '[[1, 5]]'", "update places set pages = 'x'",
                                    "delete from places; update slots set count = 'x'", "delete from places; update visits set pages = 'x'"])
def test_a_damaged_record_stops_nothing(damage):
    evening = Evening(":memory:", items(("Opal", 800, 100), ("Ruby", 900, 2)))
    evening.see()
    evening.away(JOIN + 1)
    evening.game.store._db.executescript(damage)
    for _ in range(2):
        evening.sell(0, 10)
        evening.see()
        evening.away(JOIN + 1)
    assert evening.game.store._db.execute("select count(*) from visits").fetchone() == (3,) and 10 <= evening.counted()["Opal"] <= 20


@pytest.mark.timing
def test_a_visit_is_written_as_fast_as_before(tmp_path):
    """Criterion 9: what the places add to the time, with 18 rows alike of which the two visits saw other pages. The best of five, so that a busy machine does not fail it by chance."""
    evening = Evening(tmp_path / "shops.sqlite3", [("Opal", 800, 100 - k // 9, False) for k in range(18)])
    evening.see(0)
    evening.away(JOIN + 1)
    for k in range(6):
        evening.sell(k, 5)
    evening.see(0)
    visit, times = evening.game.analyzer.visits.open, []
    before = evening.game.store.previous(visit)
    before = before._replace(sight=before.sight._replace(pages=None))
    for _ in range(5):
        start = time.perf_counter()
        sold_since(before, visit)
        visit.sight()
        times.append(time.perf_counter() - start)
    assert min(times) < 0.02


@pytest.mark.owner_data
def test_the_opening_that_was_recorded_counts_no_sale():
    """Criterion 10: the owner stocked a shop and opened it, and nothing sold."""
    frames = sorted(data.recording_path("own-shop-1-opened-empty").parent.glob("own-shop-[1-8]-*/frames/*.png"), key=lambda path: path.stem)
    if not frames:
        pytest.skip("needs the owner's recording of a shop's opening, on the Windows computer")
    game, shown = Game(), 0
    for path in frames:
        found = analyse(cv2.imread(str(path)), [player_shop.EXTENSION], font_set="windows")["player_shop"].value
        value = None if found is None else asdict(found)
        if value is not None and value["seller"]:
            value, shown = {**value, "seller": ME}, shown + 1  # the seller is the player
        game.show(value, 0.1, player=ME)
    game.show(None, JOIN + 5, player=ME)
    game.show(None, player=ME)
    assert shown > 100 and game.store._db.execute("select count(*) from visits").fetchone()[0] >= 1
    assert game.store._db.execute("select count(*) from sales").fetchone() == (0,)


def played(path, seed, own, out=False):
    """An evening in which the shop is looked at in every way: what was counted, and what truly sold. `out`: the seller also takes out a row now and then."""
    pick = random.Random(seed)
    many, kinds = pick.choice([1, 3, 5, 6, 7, 9, 12, 13, 16, 18]), pick.choice([2, 8, 30])
    rows = [("Star", 500 + pick.randrange(2), pick.choice([400, 700]), True) if pick.random() < 0.15 else
            (f"Item {(kind := pick.randrange(kinds))}", 100 + kind, pick.choice([1, 5, 20, 100]), False) for _ in range(many)]
    evening = Evening(path, rows, ME if own else OTHER)
    pages = -(-many // 6)
    if own and pick.random() < 0.7:  # seen while it is stocked, whole or not
        for page in range(pages) if pick.random() < 0.6 else [0]:
            evening.see(page, 3, button=False)

    wrong = set()  # the rows misread when they were last read. Two pictures in a row that agree are believed, so the next one that reads such a row is right

    def spoiled(shown):
        k, what = pick.randrange(len(shown)), pick.random()
        one = shown[k]
        rows = evening.rows[6 * evening.at:]
        if what < 0.15:
            shown[k] = None
        elif what < 0.2 and not one["sold"] and id(rows[k]) not in wrong:
            shown[k] = {**one, "count": pick.choice([0, 1, 60]), "sold": pick.random() < 0.3}
        wrong.difference_update(id(rows[n]) for n, now in enumerate(shown) if now is not None)
        if shown[k] is not None and shown[k] != one:
            wrong.add(id(rows[k]))
        return shown

    for _ in range(pick.randint(4, 14)):
        for k, (_, _, left, _) in enumerate(evening.rows):
            if left and pick.random() < 0.12:
                evening.sell(k, pick.randint(1, left))
        if out and len(evening.rows) > 1 and pick.random() < 0.08:
            del evening.rows[pick.randrange(len(evening.rows))]
        count = -(-len(evening.rows) // 6)
        glance = pick.random() < 0.3  # one picture of a page, then the others in any order, and back
        around = [pick.randrange(count), *pick.sample(range(count), count), pick.choice([0, pick.randrange(count)])] if glance else []
        for k, page in enumerate(around or pick.choice([[0], [pick.randrange(count)], range(count), range(count), [count - 1, 0]])):
            evening.see(page, 1 if glance and k == 0 else pick.choice([1, 2, 3, 5, 45]), change=spoiled)
        what = pick.random()
        if what < 0.45:
            evening.away(pick.choice([4, 30, JOIN + 5, 900]))
        elif what < 0.55:
            evening.again(killed=pick.random() < 0.5)
    evening.away(JOIN + 5)
    found = evening.counted()
    evening.game.analyzer.close()
    return found, evening.true


def unread(place):
    """A look in which this row does not read in the first picture."""
    pictures = iter([place])
    return lambda shown: [None if k == at else row for k, row in enumerate(shown)] if (at := next(pictures, None)) is not None else shown


@pytest.mark.parametrize("last", ["like the first", "like no other"])
@pytest.mark.parametrize("count", range(13, 20))
def test_pages_from_before_and_after_a_row_was_taken_out_never_stand_as_one_list(tmp_path, count, last):
    """2026-12-27: the first page, looked at for one picture, was held as news, and the pages after it were taken in as they were by then. The finished part of the visit had the old first page beside
    them, and of two alike rows one that moved up looked sold from: 15, where nothing sold."""
    rows = [(f"Item {k}", 100 + k, 20, False) for k in range(count)]
    rows[6], rows[7] = ("Pair", 500, 5, False), ("Pair", 500, 20, False)
    if last == "like the first":
        rows[-1] = (*rows[0][:2], 7, False)
    looks = product([0, 4], [1, 2], [None, 0, 3], [[1, 2, 3], [3, 2, 1], [1]], [0, 30], [True, False])
    for n, (gone, first, hidden, then, pause, top_only) in enumerate(looks):
        if (n + count) % 3:  # a third of them for each number of rows, and each of them for some
            continue
        evening = Evening(tmp_path / f"{n}.sqlite3", rows, ME)
        for page in range(-(-count // 6)):
            evening.see(page, 3)
        if pause:
            evening.away(pause)
        del evening.rows[gone]
        pages = -(-len(evening.rows) // 6)
        evening.see(0, first, change=unread(hidden))
        for page in then:
            if page < pages:
                evening.see(page, 3)
        for page in range(1 if top_only else pages):
            evening.see(page, 5)
        evening.away(JOIN + 5)
        counted = evening.counted()
        evening.game.analyzer.close()
        assert not counted, (gone, first, hidden, then, pause, top_only)


@pytest.mark.parametrize("first", [1, 3])
def test_a_row_taken_out_before_the_opening_is_no_sale_where_the_one_that_moved_up_does_not_read_at_first(tmp_path, first):
    """2026-12-27: the list was shorter then, and the row that did not read kept what had stood in its place."""
    evening = Evening(tmp_path / "shop.sqlite3", [("Opal", 800, 100, False), ("Pair", 500, 100, False), ("Pair", 500, 20, False)], ME)
    evening.see(0, 3, button=False)
    del evening.rows[1]
    evening.see(0, first, change=unread(1))
    evening.see(0, 5)
    evening.away(JOIN + 5)
    assert not evening.counted()


@pytest.mark.parametrize("own", [False, True], ids=["another player's", "the player's own"])
def test_no_evening_counts_more_of_an_item_than_was_sold(tmp_path, own):
    """Criteria 6 and 7."""
    true, found = 0, 0
    for seed in range(60):
        counted, sold = played(tmp_path / f"{seed}.sqlite3", seed, own, out=seed % 2 == 1)
        assert counted <= sold, seed
        true, found = true + sold.total(), found + counted.total()
    assert found >= 0.35 * true
