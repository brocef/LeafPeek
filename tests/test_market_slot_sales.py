"""What surely sold between two sights of a shop, by the places of its rows (work item
2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not; "criterion" is its spec's).
In the texts a letter is an item and the number after it its count; `-` did not read, `!` stands before a sold row, `?` is a count that is not known, and `|` begins
a new page. An empty page was not in sight."""

from __future__ import annotations

import random
from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer.slot_sales import Place, Sight, most_sold, sold_between


def place(text, whole=False):
    if text == "-":
        return None
    sold, text = text.startswith("!"), text.lstrip("!")
    return Place((text[0], 100, 1), None if text[1:] == "?" else int(text[1:]), sold, whole)


def sight(text, known=False, whole=False):
    """`known`: whether the number of pages is, as with a page between the first and the last one in sight."""
    pages = [page.split() for page in text.split("|")]
    places = {6 * n + k: place(row, whole) for n, page in enumerate(pages) for k, row in enumerate(page, 1)}
    return Sight(places, len(pages) if known or len(pages) != 2 else None)


def sold(then, now, known=False, whole=False):
    return {kind[0]: count for kind, count in sold_between(sight(then, known, whole), sight(now, known, whole)).items()}


FIRST = "a1 b1 c1 d1 e1 f1"


@pytest.mark.parametrize("then, now, expected", [
    ("a100 b5", "a75 b5", {"a": 25}),  # the owner's example
    ("a100 b5", "!a0 b5", {"a": 100}),
    ("a100 b5", "a100 b5", {}),
    ("!a0 b5", "!a0 b2", {"b": 3}),
    ("a100 b5", "- b2", {"b": 3}),
    (f"{FIRST} | g100 h5", f"{FIRST} | g75 h5", {"g": 25}),
    (f"{FIRST} | g100 h5", " | g75 h5", {"g": 25}),  # criterion 2: the first page was not seen
    ("a9 b1 c1 d1 e1 f1 | g100 h5", "a4 b1 c1 d1 e1 f1 |", {"a": 5}),
])
def test_a_stack_sold_from_in_its_place_counts(then, now, expected):
    assert sold(then, now) == expected


def test_the_request_s_cases_count_nothing_but_what_sold():
    """Criterion 1."""
    assert sold(" | g100 h1", "g60 b1 c1 d1 e1 f1 |") == {}
    assert sold("j80 a60 c1 d1 e1 f1 | j20 a20", " | j20 a20") == {}
    assert sold("o100 o40 o20", "o100 o26 o20") == {"o": 14}


@pytest.mark.parametrize("then, now, expected", [
    ("a100 a60 b5", "a60 b5", {}),  # criterion 3: the first a went, and the second moved up
    ("a100 a60 b5", "a60 b3", {"b": 2}),
    ("b9 a100 c5", "a75 c5", {"a": 25}),
    ("a100 b1 a60", "a60 b1", {"a": 40}),  # b stands between them, so it is the first a, sold from
    ("a100", "b5", {}),
])
def test_rows_that_moved_up_are_not_sold(then, now, expected):
    assert sold(then, now) == expected


def test_a_page_in_the_middle_that_nobody_saw_can_have_moved_up():
    """The reviewer's shop of 13 rows: g is taken out, so the x of the second page and the four rows after it come in sight, and the last x is not known to be there."""
    assert sold(f"{FIRST} | x100", f"{FIRST} | x50 h1 i1 j1 k1 x100") == {}
    assert sold(f"{FIRST} | x100", f"{FIRST} | x50") == {"x": 50}  # a whole page would have to be gone


@pytest.mark.parametrize("then, now, expected", [
    ("a100 b5", "a75 b5 c9", {"a": 25}),  # criterion 4: the list grew at its end
    ("a100 b5 c1", "b5 a60 d1 e1", {}),  # rows taken out and put up
    ("a100 b5", "a100 b9", {}),
    ("a100 b5", "a60 b9", {}),  # nobody adds to a stack of an open shop
    ("a100 !b0", "a60 b5", {}),
])
def test_a_shop_set_up_anew_counts_nothing(then, now, expected):
    assert sold(then, now) == expected


@pytest.mark.parametrize("then, now, expected", [("a? b5", "a75 b5", {}), ("a100 b5", "a? b5", {}), ("a? b5", "!a0 b5", {"a": 1}), ("a100 b5", "a? b3", {"b": 2})])
def test_a_count_that_is_not_known_counts_no_more_than_is_sure(then, now, expected):
    assert sold(then, now) == expected


@pytest.mark.parametrize("then, now, expected", [("s700 b1", "!s700 b1", {"s": 1}), ("s700 b1", "!s0 b1", {"s": 1}), ("s700 b1", "s500 b1", {}), ("s700 s500", "s500", {})])
def test_a_whole_stack_is_one_item_and_sells_whole(then, now, expected):
    assert sold(then, now, whole=True) == expected


def test_nothing_is_said_without_a_place_in_both():
    assert sold_between(Sight({}, None), sight("a5")) == sold_between(sight("a5"), Sight({}, None)) == Counter()
    assert sold("a100 b1 c1 d1 e1 f1 |", " | a50") == {}


def looked(r, shop, how):
    """What a visit sees of the shop. A page between the ends gives the number of pages; few rows do not read."""
    count = max(1, -(-len(shop) // 6))
    pages = {"all": range(count), "one": [r.randrange(count)], "ends": sorted({0, count - 1})}[how]
    known = count == 1 or any(0 < page < count - 1 for page in pages)
    return Sight({6 * (page if known else min(page, 1)) + k: None if r.random() < 0.04 else Place(kind, left, not left)
                  for page in pages for k, (kind, left) in enumerate(shop[6 * page:6 * page + 6], 1)}, count if known else None)


@pytest.mark.parametrize("out, least", [(0, 0.6), (1, 0.55)])
def test_in_no_made_up_shop_more_is_counted_than_was_sold(out, least):
    """Criterion 7, pair by pair, so that a sale that is missed hides none that is made up. `out`: rows taken out between the two sights."""
    true, found = 0, 0
    for seed in range(4000):
        r = random.Random(seed)
        rows = r.choice([1, 3, 5, 6, 7, 8, 10, 12, 13, 14, 16, 18])
        kinds = r.choice([2, 5, rows, 2 * rows])
        shop = [((f"Item {k}", 100 + k, 1), r.choice([1, 5, 20, 50, 100])) for k in (r.randrange(kinds) for _ in range(rows))]
        gone = set(r.sample(range(rows), min(out, rows - 1)))
        later, sales = [], Counter()
        for n, (kind, left) in enumerate(shop):
            if n not in gone:
                items = r.randint(1, left) if r.random() < 0.35 else 0
                sales[kind] += items
                later.append((kind, left - items))
        how = r.choice(["all", "all", "one", "ends"])
        counted = sold_between(looked(r, shop, how), looked(r, later, r.choice([how, "all"])))
        assert counted <= sales, seed
        true, found = true + sales.total(), found + counted.total()
    assert found >= least * true


@pytest.mark.parametrize("mine, theirs, expected", [
    ("a100 b5", "a75 b5", {"a": 25}),
    ("a100 b5", "a? b5", {"a": 100}),  # sold from or not: all of it can have been
    ("a100 b5", "- b5", {"a": 100}),
    ("a? b5", "a50 b5", {"a": 1}),  # against a count that is not known, a later sight finds one at most, when the row is sold
    ("a75 b5", "a100 b5", {}),  # the other's sight of this place is the older one
    ("a100 b5", "a75 b9", {"a": 25}),
    ("a9 b5", "b5 a9", None),  # a shop set up anew: nobody can tell
])
def test_the_most_that_can_have_sold_until_another_sight(mine, theirs, expected):
    found = most_sold(sight(mine), sight(theirs))
    assert (None if found is None else {kind[0]: count for kind, count in found.items()}) == expected


def test_the_most_that_can_have_sold_leaves_nothing_for_a_later_sight_to_find_again():
    """Criterion 14, pair by pair: a later visit finds against a sight no more than the most that sold until another LeafPeek's sight, and what sold after that."""
    said = 0
    for seed in range(3000):
        r = random.Random(seed)
        shop = [((f"Item {k}", 100 + k, 1), r.choice([1, 5, 20, 100])) for k in (r.randrange(r.choice([2, 5, 20])) for _ in range(r.choice([1, 3, 6, 7, 9, 13, 18])))]
        shops, sales = [shop], []
        for _ in range(2):
            fewer = [(kind, left - (r.randint(1, left) if left and r.random() < 0.35 else 0)) for kind, left in shops[-1]]
            sales.append(Counter({kind: sum(old - new for (one, old), (_, new) in zip(shops[-1], fewer) if one == kind) for kind, _ in shop}))
            shops.append(fewer)
        mine, theirs, later = (looked(r, one, r.choice(["all", "one", "ends"])) for one in shops)
        most = most_sold(mine, theirs)
        if most is not None:
            said += 1
            assert sold_between(mine, later) <= most + sales[1], seed
    assert said > 2000
