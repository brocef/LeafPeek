"""The pages of another player's shop: rows on different parts of its list are added up when the visit proves that they are different
parts (work item 2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the).

A page is written as letters, one for each kind of row; a small letter is a sold row and "?" a row that is not read. Every shop here is made up."""

from __future__ import annotations

import sqlite3
from collections import Counter

import pytest
from test_market_analyzer import NOW, folder_state

from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.pages import MOST_STEPS, Pages, against, even
from leafpeek.plugins.market_analyzer.store import SCHEMA, Store
from leafpeek.plugins.market_analyzer.visits import Row, Visit

RECORDED = {0: "aabcbc", 62: "BCBCBc", 124: "BCBCBC", 186: "BCBCBC"}  # the shop recorded on 2026-12-21
WAY = (0, 62, 124, 186, 124, 62, 0, 62)  # how its visitor went through it


def kind(letter):
    return None if letter == "?" else Row(f"Item {letter.upper()}", None, "Etc", 100, 1, int(letter.isupper()), letter.islower())


def look(letters):
    return [kind(letter) for letter in letters]


def taken(*pictures, pages=None, start=0.0):
    """The pages after these pictures, half a second apart, each (thumb's place, letters)."""
    pages = pages or Pages()
    for n, (place, letters) in enumerate(pictures):
        pages.take(start + n / 2, place, look(letters))
    return pages


def held(pages):
    return {place: "".join(r.name[-1].lower() if r.sold else r.name[-1] for r in page.rows) for place, page in sorted(pages.held.items())}


# Taking pages


def test_two_pictures_in_a_row_that_show_the_same_take_a_page():
    assert held(taken((0, "ABCDEF"), (0, "ABCDEF"))) == {0: "ABCDEF"}
    assert held(taken((0, "ABCDEF"))) == {}
    for between in ((93, "ABCDEF"), (0, "ABCDEG"), (0, "ABCDE?"), (None, "ABCDEF"), (0, "ABCDEf")):
        assert held(taken((0, "ABCDEF"), between, (0, "ABCDEF"))) == {}, between
    assert held(taken((0, "ABCD?F"), (0, "ABCD?F"))) == {} and held(taken((None, "ABCDEF"), (None, "ABCDEF"))) == {}
    assert held(taken((0, ""), (0, ""))) == {}


def test_a_page_knows_when_its_rows_were_first_and_last_seen_so():
    pages = taken((0, "ABC"), (0, "ABC"), (0, "ABC"))
    assert (pages.held[0].since, pages.held[0].until) == (0.0, 1.0)
    taken((0, "ABC"), (0, "ABC"), pages=pages, start=10.0)
    assert (pages.held[0].since, pages.held[0].until) == (0.0, 10.5)
    taken((0, "aBC"), (0, "aBC"), pages=pages, start=20.0)  # one sold: other rows, so both times are new
    assert held(pages) == {0: "aBC"} and (pages.held[0].since, pages.held[0].until) == (20.0, 20.5)


def test_another_item_at_a_place_drops_the_other_pages():
    pages = taken((0, "ABCDEF"), (0, "ABCDEF"), (62, "GHIJKL"), (62, "GHIJKL"))
    assert held(pages) == {0: "ABCDEF", 62: "GHIJKL"}
    taken((0, "ABCDEZ"), (0, "ABCDEZ"), pages=pages, start=5.0)
    assert held(pages) == {0: "ABCDEZ"} and pages.read == {0, 62}


def test_a_sold_row_in_stock_again_shows_that_the_seller_restocks():
    pages = taken((0, "ABc"), (0, "ABc"), (0, "aBc"), (0, "aBc"))
    assert not pages.restocked
    taken((0, "aBC"), (0, "aBC"), (0, "abc"), (0, "abc"), pages=pages, start=5.0)
    assert pages.restocked


def test_every_place_read_is_remembered_also_where_no_page_was_taken():
    pages = taken((0, "ABC"), (93, "A?C"), (None, "ABC"), (186, "A"))
    assert pages.read == {0, 93, 186} and held(pages) == {}


def test_a_shop_opened_again_begins_its_pages_anew():
    pages = taken((0, "ABC"), (0, "ABC"), (186, "D"))
    pages.reopened()
    assert held(pages) == {} and pages.read == {0, 186}
    assert held(taken((186, "D"), pages=pages, start=5.0)) == {}  # not the second of two in a row
    assert held(taken((186, "D"), pages=pages, start=5.5)) == {186: "D"}


# Whether the places fit one list


@pytest.mark.parametrize("places", [(0, 186), (0, 93, 186), (0, 62, 124, 186), (0, 92, 186), (0, 63, 123, 186)])
def test_places_that_are_the_ends_and_even_steps_fit_one_list(places):
    assert even(places)


@pytest.mark.parametrize("places", [(), (0,), (186,), (0, 93), (93, 186), (0, 62, 186), (0, 91, 186), (0, 62, 93, 124, 186)])
def test_other_places_do_not(places):
    assert not even(places)


def test_places_too_close_to_tell_even_steps_do_not():
    steps = [[round(186 * k / n) for k in range(n + 1)] for n in (MOST_STEPS, MOST_STEPS + 1)]
    assert MOST_STEPS == 18 and even(steps[0]) and not even(steps[1])


def test_a_new_place_after_the_held_ones_fitted_drops_them():
    """The list's length may have changed: these are not places of one list any more."""
    pages = taken(*[(place, "ABCDEF") for place in (0, 0, 93, 93, 186, 186)])
    assert list(pages.held) == [0, 93, 186]
    taken((124, "ABCDEF"), (124, "ABCDEF"), pages=pages, start=9.0)
    assert list(pages.held) == [124] and pages.read == {0, 93, 124, 186}


# Whether the pages share rows


def visit(way, at, times=2):
    """The pages after a visit that stays at each place of the way for some pictures."""
    return taken(*[(place, at[place]) for place in way for _ in range(times)])


def spoken_against(upper, lower, lower_first=False, sold=True):
    """The scrolls of 1 to 5 rows that two pages speak against, the lower one seen after the upper one or before it."""
    order = [(186, lower), (0, upper)] if lower_first else [(0, upper), (186, lower)]
    pages = taken(*[picture for picture in order for _ in range(2)])
    return [rows for rows in range(1, 6) if against(pages.held[0], pages.held[186], rows, sold)]


def test_rows_that_differ_or_are_missing_speak_against_a_scroll():
    assert spoken_against("ABCDEF", "CDEFGH") == [1, 3, 4, 5]
    assert spoken_against("ABCDEF", "GHIJKL") == [1, 2, 3, 4, 5]
    assert spoken_against("AAAAAA", "AAAAAA") == []
    assert spoken_against("AAAAAA", "AAA") == [1, 2]  # a scroll of 1 or 2 rows would show more than three of them again


def test_a_row_seen_sold_and_later_in_stock_is_not_one_row_but_one_seen_in_stock_and_later_sold_may_be():
    assert spoken_against("AAAAAa", "AAAAAA") == [1, 2, 3, 4, 5]
    assert spoken_against("AAAAAa", "AAAAAA", lower_first=True) == []
    assert spoken_against("AAAAAA", "aAAAAA") == []
    assert spoken_against("AAAAAA", "aAAAAA", lower_first=True) == [1, 2, 3, 4, 5]
    assert spoken_against("AAAAAa", "AAAAAA", sold=False) == []


def test_what_the_recorded_pages_speak_against():
    pages = visit(WAY, RECORDED).held
    said = [[rows for rows in range(1, 6) if against(pages[a], pages[b], rows, True)] for a, b in ((0, 62), (62, 124), (124, 186))]
    assert said == [[1, 2, 3, 4, 5], [1, 2, 3, 4, 5], [1, 3, 5]]
    assert visit(WAY, RECORDED).apart()


def test_a_sold_row_must_speak_in_two_pairs_and_other_items_in_every_pair():
    assert not visit((0, 93, 186), {0: "AAAAAa", 93: "AAAAAA", 186: "AAAAAA"}).apart()  # one pair, by a sold row alone
    assert visit((0, 93, 186), {0: "AAAAAa", 93: "AAAAAa", 186: "AAAAAA"}).apart()
    assert visit((0, 186), {0: "ABCDEF", 186: "ABCDEF"}).apart()  # the only pair there is, by its items
    assert not visit((0, 186), {0: "AAAAAa", 186: "AAAAAA"}).apart()


def test_pages_are_not_apart_while_a_place_that_was_read_is_not_held():
    at = {0: "ABCDEF", 93: "ABCDEF", 186: "ABCDEF"}
    assert visit((0, 93, 186), at).apart()
    assert not taken((0, "ABCDEF"), (0, "ABCDEF"), (93, "ABCDEF"), (186, "ABCDEF"), (186, "ABCDEF")).apart()


def test_sold_rows_say_nothing_once_the_seller_was_seen_to_restock():
    pages = visit(WAY, RECORDED)
    pages.restocked = True
    assert not pages.apart()


# How many more rows there are


def gathered(*letters):
    return Counter({kind(letter): times for letter, times in letters})


def test_the_pages_say_how_many_more_rows_there_are_than_were_gathered():
    today = gathered(("a", 2), ("b", 2), ("c", 2), ("B", 3), ("C", 3))
    pages = visit(WAY, RECORDED)
    assert pages.more(today) == {kind("c"): 1, kind("B"): 6, kind("C"): 5}  # 9 and 2 sold of B, 8 and 3 sold of C
    assert today == gathered(("a", 2), ("b", 2), ("c", 2), ("B", 3), ("C", 3))


def test_an_item_of_which_the_pages_show_no_more_rows_is_left_as_it_was_gathered():
    pages = visit((0, 186), {0: "ABCDEF", 186: "AGHIJK"})
    assert pages.apart() and pages.more(gathered(("A", 1), ("a", 1), *((x, 1) for x in "BCDEFGHIJK"))) == {}


def test_an_older_reading_of_a_row_no_longer_counts():
    pages = visit((0, 93, 186), {0: "aBCDEF", 93: "aBCDEF", 186: "aBCDEF"})
    assert pages.more(gathered(("A", 1), ("a", 1), *((x, 1) for x in "BCDEF"))) == {kind("A"): -1, kind("a"): 2, **{kind(x): 2 for x in "BCDEF"}}


def test_pages_that_prove_nothing_say_nothing():
    assert visit((0, 186), {0: "AAAAAA", 186: "AAAAAA"}).more(gathered(("A", 6))) == {}
    assert Pages().more(gathered(("A", 6))) == {}


# What the store keeps

TODAY = (("a", 2), ("b", 2), ("c", 2), ("B", 3), ("C", 3))  # what `Visit.rows` holds of the recorded shop
TABLES = ("visits", "listings", "sales")


def recorded_visit(seller="Seller A", when=NOW - 100, pages=True):
    found = Visit(seller, "t", None, None, None, when, when, gathered(*TODAY))
    if pages:
        found.pages = visit(WAY, RECORDED)
    return found


def tables(db, names=TABLES):
    return {name: db.execute(f"select * from {name} order by rowid").fetchall() for name in names}


def test_the_store_keeps_how_many_rows_the_pages_show_beside_today_s_number():
    store, plain = Store(":memory:"), Store(":memory:")
    store.write(recorded_visit(), True, [], {})
    plain.write(recorded_visit(pages=False), True, [], {})
    assert tables(store._db) == tables(plain._db)  # nothing that sales and prices use is any different
    found = {(r["name"][-1], r["sold"]): (r["rows"], r["listed"]) for r in store.listings()}
    assert found == {("A", True): (2, 2), ("B", True): (2, 2), ("C", True): (2, 3), ("B", False): (3, 9), ("C", False): (3, 8)}
    assert store.counts() == (1, 24) and plain.counts() == (1, 12)
    later = recorded_visit(when=NOW)
    assert store.previous(later) == plain.previous(later) == gathered(*TODAY)


def test_only_how_many_were_listed_changes_on_the_page():
    store, plain = Store(":memory:"), Store(":memory:")
    for seller in ("Seller A", "Seller B", "Seller C"):
        store.write(recorded_visit(seller), True, [], {})
        plain.write(recorded_visit(seller, pages=False), True, [], {})
    for letter, listed, today in (("A", 6, 6), ("B", 33, 15), ("C", 33, 15)):
        with_pages, without = prices.item(store, f"Item {letter}", NOW), prices.item(plain, f"Item {letter}", NOW)
        assert (with_pages["summary"].pop("listings"), without["summary"].pop("listings")) == (listed, today)
        assert with_pages == without
        assert prices.low(store, f"Item {letter}", NOW) == prices.low(plain, f"Item {letter}", NOW)
    assert prices.stream(store) == prices.stream(plain)


def test_a_visit_written_again_replaces_what_its_pages_said():
    store, one = Store(":memory:"), recorded_visit()
    store.write(one, False, [], {})
    store.write(one, False, [], {})
    assert store.counts() == (1, 24)
    one.pages = Pages()  # a change of the list dropped them
    store.write(one, True, [], {})
    assert store.counts() == (1, 12) and store._db.execute("select count(*) from more_rows").fetchone() == (0,)


def test_rows_that_differ_only_in_their_id_or_category_keep_their_own_numbers():
    store = Store(":memory:")
    known, unknown = Row("Leaf", 7, "Etc", 100, 1, 1, False), Row("Leaf", None, "", 100, 1, 1, False)
    one = Visit("Seller A", "t", None, None, None, NOW, NOW, Counter({known: 1, unknown: 1}))
    one.pages = Pages()
    one.pages.more = lambda rows: {known: 2, unknown: 1}
    store.write(one, True, [], {})
    assert {r["id"]: r["listed"] for r in store.listings("Leaf")} == {7: 3, None: 2} and store.counts() == (1, 5)


def older(path):
    """A database as LeafPeek made it before the pages were counted, with the recorded shop as it was written then."""
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    db.executescript("drop table more_rows")
    db.close()
    write_as_before(path, 1)


def write_as_before(path, number):
    """Writes the recorded shop as every LeafPeek until then does: the values of a listing without its columns' names."""
    db = sqlite3.connect(path)
    with db:
        db.execute("insert into visits (id, seller, title, started, seen, finished) values (?, 'Seller A', 't', ?, ?, 1)", (number, NOW - 200, NOW - 200))
        db.executemany("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       [(number, r.name, r.id, r.category, r.price, r.per_bundle, r.count, int(r.sold), n, None) for r, n in gathered(*TODAY).items()])
    db.close()


def test_an_older_database_keeps_its_rows_and_its_numbers(tmp_path):
    path = tmp_path / "scans.sqlite3"
    older(path)
    with sqlite3.connect(path) as db:
        before = tables(db)
    db.close()
    disk = folder_state(tmp_path)
    reader = Store.read_only(path)
    assert [(r["rows"], r["listed"]) for r in reader.listings()] == [(n, n) for _, n in TODAY] and reader.counts() == (1, 12)
    reader.close()
    assert folder_state(tmp_path) == disk
    store = Store(path)
    assert tables(store._db) == before and store.counts() == (1, 12)
    store.write(recorded_visit(), True, [], {})
    assert store.counts() == (2, 36)
    store.close()
    reader = Store.read_only(path)
    assert reader.counts() == (2, 36) and [r["listed"] for r in reader.listings()][:5] == [2, 2, 3, 9, 8]
    reader.close()


def test_an_older_leafpeek_can_still_write_to_a_newer_database(tmp_path):
    """One more column in `listings` would stop it: it gives the values without the columns' names, so there must be as many."""
    path = tmp_path / "scans.sqlite3"
    store = Store(path)
    store.write(recorded_visit(), True, [], {})
    store.close()
    write_as_before(path, 2)
    store = Store(path)
    assert store.counts() == (2, 36)
    store.close()


def test_the_player_s_own_shop_has_no_pages():
    mine = recorded_visit()
    mine.parted = True  # cut into parts while open, once the character's name is known
    assert recorded_visit().more and mine.more == {}
