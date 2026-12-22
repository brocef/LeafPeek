"""The pages of another player's shop: rows on different parts of its list are added up when the visit proves that they are different
parts (work item 2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the).

A page is written as letters, one for each kind of row; a small letter is a sold row, "Á" is A at another price, and "?" a row that is not read.
Every shop here is made up."""

from __future__ import annotations

import random
import sqlite3
from collections import Counter
from dataclasses import replace

import pytest
from test_market_analyzer import NOW, Game, Messages, folder_state

from leafpeek.plugins.market_analyzer import prices
from leafpeek.plugins.market_analyzer.pages import MOST_STEPS, Pages, against, even
from leafpeek.plugins.market_analyzer.store import SCHEMA, Damaged, Store
from leafpeek.plugins.market_analyzer.visits import GONE, Row, Visit, Visits

RECORDED = {0: "aabcbc", 62: "BCBCBc", 124: "BCBCBC", 186: "BCBCBC"}  # the shop recorded on 2026-12-21
WAY = (0, 62, 124, 186, 124, 62, 0, 62)  # how its visitor went through it


def kind(letter):
    if letter == "?":
        return None
    return Row(f"Item {letter.upper().replace('Á', 'A')}", None, "Etc", 110 if letter in "Áá" else 100, 1, int(letter.isupper()), letter.islower())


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


def spoken_against(upper, lower, lower_first=False, prices=True, sold=True):
    """The scrolls of 1 to 5 rows that two pages speak against, the lower one seen after the upper one or before it."""
    order = [(186, lower), (0, upper)] if lower_first else [(0, upper), (186, lower)]
    pages = taken(*[picture for picture in order for _ in range(2)])
    return [rows for rows in range(1, 6) if against(pages.held[0], pages.held[186], rows, prices, sold)]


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


def test_another_price_speaks_against_a_scroll_only_where_prices_are_evidence():
    assert spoken_against("AAAAAA", "ÁÁÁÁÁÁ") == [1, 2, 3, 4, 5]
    assert spoken_against("AAAAAA", "ÁÁÁÁÁÁ", prices=False) == []
    assert spoken_against("AAAAAA", "ÁÁÁ", prices=False) == [1, 2]  # rows that are missing still do


def test_another_bundle_is_another_item():
    """The bundle is part of what is listed: unlike the price it is full evidence."""
    pages = visit((0, 186), dict.fromkeys((0, 186), "AAAAAA"))
    lower = replace(pages.held[186], rows=tuple(replace(row, per_bundle=10) for row in pages.held[186].rows))
    assert all(against(pages.held[0], lower, rows, False, False) for rows in range(1, 6))


def test_what_the_recorded_pages_speak_against():
    pages = visit(WAY, RECORDED).held
    said = [[rows for rows in range(1, 6) if against(pages[a], pages[b], rows, True, True)] for a, b in ((0, 62), (62, 124), (124, 186))]
    assert said == [[1, 2, 3, 4, 5], [1, 2, 3, 4, 5], [1, 3, 5]]
    assert visit(WAY, RECORDED).apart()


def test_a_sold_row_must_speak_in_two_pairs_and_other_items_in_every_pair():
    assert not visit((0, 93, 186), {0: "AAAAAa", 93: "AAAAAA", 186: "AAAAAA"}).apart()  # one pair, by a sold row alone
    assert visit((0, 93, 186), {0: "AAAAAa", 93: "AAAAAa", 186: "AAAAAA"}).apart()
    assert visit((0, 186), {0: "ABCDEF", 186: "ABCDEF"}).apart()  # the only pair there is, by its items
    assert not visit((0, 186), {0: "AAAAAa", 186: "AAAAAA"}).apart()


def test_another_price_alone_must_speak_in_two_pairs():
    """The seller may have changed the price between two pages, and then rows that both pages show look different."""
    assert not visit((0, 186), {0: "AAAAAA", 186: "ÁÁÁÁÁÁ"}).apart()
    assert not visit((0, 93, 186), {0: "AAAAAA", 93: "ÁÁÁÁÁÁ", 186: "ÁÁÁÁÁÁ"}).apart()
    twice = visit((0, 93, 186), {0: "AAAAAA", 93: "ÁÁÁÁÁÁ", 186: "AAAAAA"})
    assert twice.apart()
    twice.restocked = True  # says nothing of prices
    assert twice.apart()
    assert visit((0, 93, 186), {0: "AAAAAa", 93: "AAAAAA", 186: "ÁÁÁÁÁÁ"}).apart()  # one pair by a sold row, one by a price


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


def test_rows_that_differ_in_one_thing_only_keep_their_own_numbers():
    store = Store(":memory:")
    first = Row("Leaf", 7, "Etc", 100, 1, 5, False)
    others = [replace(first, **{field: value}) for field, value in (("id", None), ("category", ""), ("price", 200), ("per_bundle", 2), ("count", 3), ("sold", True))]
    more = {row: n for n, row in enumerate([first, *others]) if n} | {first: -1}  # below zero: an older reading, no longer listed
    one = Visit("Seller A", "t", None, None, None, NOW, NOW, Counter(dict.fromkeys(more, 1)))
    one.pages.more = lambda rows: more
    store.write(one, True, [], {})
    found = {Row(*(r[key] for key in ("name", "id", "category", "price", "per_bundle", "count", "sold"))): r["listed"] for r in store.listings("Leaf")}
    assert found == {row: 1 + n for row, n in more.items()} and store.counts() == (1, sum(found.values()))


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


@pytest.mark.parametrize("opened", [Store, Store.read_only])
def test_a_table_of_more_rows_without_all_its_columns_is_a_damaged_database(tmp_path, opened):
    """Its absence is an older database; a part of it is not, and every write or read of the listings would fail later."""
    path = tmp_path / "scans.sqlite3"
    older(path)
    db = sqlite3.connect(path)
    db.execute("create table more_rows (visit integer not null, name text not null)")
    db.close()
    with pytest.raises(Damaged, match="its table more_rows has no category, count, item_id, more, per_bundle, price, sold"):
        opened(path)


def test_the_player_s_own_shop_has_no_pages():
    mine = recorded_visit()
    mine.parted = True  # cut into parts while open, once the character's name is known
    assert recorded_visit().more and mine.more == {}


# A visit, picture by picture


def raw(letter, count=None):
    """A row as the player-shop reader gives it."""
    found = kind(letter)
    return found and {"name": found.name, "id": None, "category": "Etc", "count": found.count if count is None else count, "per_bundle": 1,
                      "price": found.price, "sold": found.sold}


def shop(place, rows, seller="Seller A"):
    """A `player_shop` value. `rows` are letters, or rows as `raw` gives them."""
    return {"title": "Made-up wares", "seller": seller, "rows": [raw(r) if isinstance(r, str) else r for r in rows], "scroll_position": place}


def seen(*pictures, visits=None, start=0.0, context={}):
    """The open visit after these pictures, half a second apart, each (thumb's place, letters)."""
    visits = visits or Visits()
    for n, (place, rows) in enumerate(pictures):
        visits.see(shop(place, rows), context, start + n / 2)
    return visits.open


def paged(way, at, times=2):
    return seen(*[(place, at[place]) for place in way for _ in range(times)])


def rows_listed(one):
    """How many rows the shop is said to list, and of those how many of each letter; a small letter is a sold row."""
    found = Counter(one.rows)
    found.update(one.more)
    return sum(found.values()), {r.name[-1].lower() if r.sold else r.name[-1]: n for r, n in found.items() if n}


def as_today(one):
    return one.more == {}


THREE = {0: "ABCDEF", 93: "ABCDEF", 186: "ABCDEF"}


def test_the_recorded_shop_lists_24_rows():
    assert rows_listed(paged(WAY, RECORDED)) == (24, {"a": 2, "B": 9, "b": 2, "C": 8, "c": 3})
    assert rows_listed(paged((0, 62, 124, 186), RECORDED))[0] == 24
    assert paged(WAY, RECORDED).rows == gathered(*TODAY)  # what sales are worked out from is not touched


def test_the_recorded_shop_without_its_proof_is_counted_as_today():
    up = paged((186, 124, 62, 0), RECORDED)  # the sold rows are seen last, which a sale would explain
    assert as_today(up) and sum(up.rows.values()) == 12
    in_stock = paged(WAY, {**RECORDED, 0: "AABCBC"})
    assert as_today(in_stock)
    back = paged(WAY + (0,), RECORDED).pages
    assert back.apart()
    restocked = [(place, RECORDED[place]) for place in WAY + (0,) for _ in range(2)] + [(0, "aaBcbc")] * 2
    assert as_today(seen(*restocked))


def test_the_same_page_shown_three_times_lists_every_row_three_times():
    assert rows_listed(paged((0, 93, 186), THREE)) == (18, dict.fromkeys("ABCDEF", 3))
    assert rows_listed(paged((0, 93, 186, 93, 0), THREE)) == (18, dict.fromkeys("ABCDEF", 3))
    down = [(place, "ABCDEF") for place in (0, 0, 93, 93, 186, 186)]
    assert rows_listed(seen(*down[:2], (None, "ABCDEF"), (None, "ABCDEF"), *down[4:]))[0] == 12  # its thumb unread: two parts are still proved
    assert as_today(seen(*down[:3], *down[4:]))  # its thumb read, but in one picture only


def test_rows_sold_while_the_shop_is_open_are_still_the_same_rows():
    sold_once = [(0, "aBCDEF")] * 2
    after = seen(*[(place, "ABCDEF") for place in (0, 0, 93, 93, 186, 186, 93, 93, 0, 0)], *sold_once)
    assert rows_listed(after) == (18, {"A": 2, "a": 1, **dict.fromkeys("BCDEF", 3)})
    all_three = seen(*[(place, rows) for rows in ("ABCDEF", "aBCDEF") for place in (0, 93, 186) for _ in range(2)])
    assert rows_listed(all_three) == (18, {"a": 3, **dict.fromkeys("BCDEF", 3)})


def test_a_last_page_with_few_rows_adds_only_those():
    assert rows_listed(paged((0, 93, 186), {0: "ABCDEF", 93: "ABCDEF", 186: "AB"})) == (14, {"A": 3, "B": 3, **dict.fromkeys("CDEF", 2)})


def test_a_thumb_ahead_of_its_rows_adds_nothing():
    at = {0: "ABCDEF", 93: "GHIJKA", 186: "BLMNOP"}
    assert rows_listed(paged((0, 93, 186), at))[0] == 18
    assert as_today(seen((0, at[0]), (0, at[0]), (93, at[0]), (186, at[186]), (186, at[186])))


@pytest.mark.parametrize("step", [1, 2, 3, 4, 5])
def test_a_list_moved_by_fewer_rows_than_a_page_is_counted_as_today(step):
    """Its pages share rows. It repeats, so that no page alone shows that; the thumb's steps are as even as for whole pages."""
    for repeat in range(1, 7):
        rows = ("ABCDEF"[:repeat] * 24)[:6 + 3 * step]
        for sold in (None, 0, step, 5):
            kept = "".join(r.lower() if n == sold else r for n, r in enumerate(rows))
            at = {62 * k: kept[k * step:k * step + 6] for k in range(4)}
            assert as_today(paged((0, 62, 124, 186), at)), (repeat, sold)
            if sold is not None:  # restocked between two pages: one pair of pages speaks against every scroll, and one is not enough
                again = {**{62 * k: rows[k * step:k * step + 6] for k in range(4)}, 0: kept[:6]}
                assert as_today(paged((0, 62, 124, 186), again)), (repeat, sold)


def test_a_price_changed_between_two_pages_that_share_rows_adds_nothing():
    """Eleven rows of one item, moved once by 5 rows: the first page's last row got another price before it was seen as the second page's first."""
    assert as_today(paged((0, 186), {0: "AAAAAA", 186: "ÁAAAAA"}))


def test_one_item_on_every_place_is_counted_as_today():
    assert as_today(paged((0, 93, 186), dict.fromkeys((0, 93, 186), "AAAAAA")))


def test_a_list_not_seen_whole_is_counted_as_today():
    assert as_today(paged((0, 93), THREE)) and as_today(paged((0, 62, 186), {0: "ABCDEF", 62: "ABCDEF", 186: "ABCDEF"}))


def test_a_page_added_while_the_shop_is_open_ends_the_counting_by_pages():
    before = [(place, "ABCDEF") for place in (0, 0, 93, 93, 186, 186)]
    after = [(place, "ABCDEF") for place in (124, 124, 62, 62, 0, 0, 62, 62, 124, 124, 186, 186)]
    assert not as_today(seen(*before)) and as_today(seen(*before, *after))


def test_the_player_s_own_shop_is_recorded_as_before():
    def parts(places):
        visits, out = Visits(parted=lambda _: True), []
        for n, (place, rows) in enumerate((place, RECORDED[place]) for place in WAY for _ in range(3)):
            value = {**shop(place if places else None, rows), "first_row_visible": place == 0}
            out += [(v.started, v.seen, ended, dict(v.rows), v.more) for v, ended in visits.see(value, {}, n / 2)]
        return out + [(dict(visits.open.rows), visits.open.more)]
    assert parts(True) == parts(False)


def test_a_shop_whose_character_s_name_is_read_late_loses_its_pages_when_it_proves_the_player_s_own():
    visits = Visits()
    assert not as_today(seen(*[(place, "ABCDEF") for place in (0, 0, 93, 93, 186, 186)], visits=visits))
    assert as_today(seen((186, "ABCDEF"), visits=visits, start=3.0, context={"character": "Seller A"}))


def test_a_shop_closed_and_opened_again_does_not_use_the_pages_from_before():
    visits = Visits()
    first = seen(*[(place, "ABCDEF") for place in (0, 0, 93, 93)], visits=visits)
    visits.see(None, {}, 2.0 + GONE)
    assert visits.open is None
    again = seen((186, "ABCDEF"), (186, "ABCDEF"), visits=visits, start=10.0)
    assert again is first and as_today(again)
    assert rows_listed(seen(*[(place, "ABCDEF") for place in (93, 93, 0, 0)], visits=visits, start=11.0))[0] == 18


def test_a_window_out_of_sight_for_less_than_a_visit_s_end_keeps_its_pages():
    """A covered window and one closed for a moment look the same, so the pages stay for both; the spec names what that risks."""
    visits = Visits()
    seen(*[(place, "ABCDEF") for place in (0, 0, 93, 93)], visits=visits)
    visits.see(None, {}, 1.5 + GONE - 0.1)
    assert rows_listed(seen((186, "ABCDEF"), (186, "ABCDEF"), visits=visits, start=1.5 + GONE))[0] == 18


def test_two_visits_that_took_different_pages_make_up_no_sale():
    """Criterion 17, the first review's example: a sold A on the first and the last page, and one in stock on the middle page. The first visit
    sees the first page in one picture only, so its pages prove nothing; the second visit so sees the middle page."""
    at, game = {0: "aBCDEF", 93: "AGHIJK", 186: "a"}, Game(now=NOW)
    for once in (0, 93):
        for place in (0, 93, 186):
            for _ in range(1 if place == once else 2):
                game.show(shop(place, at[place]))
        game.show(None, GONE + 1)
        game.show(None, 100)
    kept = tables(game.store._db, ("visits", "sales", "more_rows"))
    assert (len(kept["visits"]), kept["sales"], kept["more_rows"]) == (2, [], [])


def test_a_picture_sent_again_takes_no_page(monkeypatch):
    host = Messages(monkeypatch)
    first = host.game.now
    for _ in range(3):
        message = host.message(None, new_picture_time=first)
        message["values"]["player_shop"] = {"value": shop(0, "ABCDEF"), "read_at": host.game.now, "visible": True}
        host.send(message, 1.0)
    assert host.game.analyzer.visits.open.pages.read == {0} and host.game.analyzer.visits.open.pages.held == {}


# Made-up visits


def made_up_list(rng, step):
    """Rows of [letter, stock], 0 for a sold one, that repeat every 1 to 6 rows; moved by fewer rows than a page, it ends with a full one."""
    length, repeat = rng.randint(7, 40), rng.randint(1, 6)
    if step < 6:
        length = 6 + step * max(1, (length - 6) // step)
    stocks = rng.choice([[1], [1, 1, 2, 5, 20]])
    rows = [["ABCDEF"[n % repeat], 0 if rng.random() < 0.15 else rng.choice(stocks)] for n in range(length)]
    for row in rows[:6]:  # a few others on the first page, as in the recorded shop
        if rng.random() < 0.3:
            row[0] = rng.choice("ABCDEFG")
    return rows


def look_through(rng, rows, step, sales):
    """The pictures of one look through a shop, each (thumb's place, rows): down, up or both, some pages alone or jumped over, some rows and
    places not read, and some rows sold meanwhile."""
    last = (len(rows) + 5) // 6 - 1 if step == 6 else (len(rows) - 6) // step
    down = list(range(last + 1))
    way = rng.choice([down, down, down + down[-2::-1], down[::-1], down[:rng.randint(1, last + 1)], [0, last],
                      [page for page in down if page in (0, last) or rng.random() < 0.6]])
    pictures = []
    for page in way:
        for _ in range(rng.choice([1, 2, 3, 5])):
            live = [row for row in rows if row[1]]
            if live and rng.random() < sales:
                row = rng.choice(live)
                row[1] -= rng.randint(1, row[1])
            shown = [None if rng.random() < 0.02 else raw(letter if stock else letter.lower(), stock) for letter, stock in rows[page * step:page * step + 6]]
            pictures.append((None if rng.random() < 0.05 else round(186 * page / last), shown))
    return pictures


def test_made_up_visits_never_list_more_of_an_item_than_there_was():
    rng, counted = random.Random(1), 0
    for n in range(2000):
        step = rng.choice([6, 6, 1, 2, 3, 4, 5])
        rows = made_up_list(rng, step)
        there = Counter(letter for letter, _ in rows)
        one = seen(*look_through(rng, rows, step, rng.choice([0, 0.05])))
        today, listed = Counter(), Counter()
        for row, times in one.rows.items():
            today[row.name[-1]] += times
            listed[row.name[-1]] += times + one.more.get(row, 0)
        assert all(listed[x] <= max(there[x], today[x]) for x in listed), (n, step, rows)
        counted += bool(one.more)
    assert counted > 50  # or nothing was tried


def test_sales_and_all_they_rest_on_are_the_same_with_the_pages_as_without():
    """Criterion 20: two visits to each made-up shop, through the analyzer and its store. Without the thumb's places no page is taken, which
    is how every shop was recorded before the pages were counted."""
    counted = sales = 0
    for n in range(400):
        rng = random.Random(n)
        step = rng.choice([6, 6, 6, 1, 2, 3])
        rows, during, between = made_up_list(rng, step), rng.choice([0, 0.05]), rng.randint(0, 4)
        pictures = look_through(rng, rows, step, during)
        if rng.random() < 0.3:  # closed and opened again within a minute
            pictures += [None] + look_through(rng, rows, step, during)
        for _ in range(between):
            live = [row for row in rows if row[1]]
            if live:
                live[0][1] = 0
        pictures += [None, None] + look_through(rng, rows, step, during) + [None]
        stores = []
        for places in (True, False):
            game = Game(now=NOW)
            for k, picture in enumerate(pictures):
                if picture is None:
                    game.show(None, GONE + 1)
                    game.show(None, 100 if pictures[k - 1] is None else 1)
                else:
                    game.show(shop(picture[0] if places else None, picture[1]))
            stores.append(game.store)
        assert tables(stores[0]._db) == tables(stores[1]._db), n
        counted += stores[0].counts() != stores[1].counts()
        sales += stores[0]._db.execute("select count(*) from sales").fetchone()[0]
    assert counted > 50 and sales > 100  # or nothing was tried
