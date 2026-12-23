"""Which row now gets the check of an earlier visit of the same shop (`later.py`; the plan's step 1 of part 2, work item
2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover). Each letter is one piece's item and price.

A list is written as its rows: `AbB.` is A for sale, B sold, B for sale, and a row in sight that did not read. After a space begins the page at
the end of a list of which nothing between was seen, so that its numbers are likely only, from `7?`."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.plugins.market_analyzer.checks import Check, needs_hover
from leafpeek.plugins.market_analyzer.later import NEW, UNSEEN, Earlier, Shown, changed, name_of, origins, taken_over, ways
from leafpeek.tables import equipment

NAMES = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", sorted({piece.name for piece in equipment.every() if needs_hover(piece.name)})))
EVERY = "every slot"


def kind(letter, price=5):
    return NAMES[letter.upper()], price, 1


def check(letter, number, read=None):
    """A check whose numbers say which slot it was hovered in; `read` is the same number unless given."""
    return Check(*kind(letter)[:1], None, *kind(letter)[1:], (("DEX", number, 0),), 0, None, None, None, float(number if read is None else read), letter.islower())


def slots(text, hovered=(), price=None):
    """`hovered`: EVERY, or the slots whose check that visit made itself. `price`: another price for some letters."""
    first, _, last = text.partition(" ")
    found = {}
    for start, page, certain in ((1, first, True), (7, last, False)):
        for slot, letter in enumerate(page, start):
            what = None if letter == "." else (kind(letter, (price or {}).get(letter, 5)), letter.islower())
            found[slot] = Shown(what, certain, check(letter, slot) if what and (hovered == EVERY or slot in hovered) else None)
    return found


def visit(text, hovered=EVERY, price=None, **given):
    return Earlier(slots(text, hovered, price), **given)


def seen(text, **given):
    """A visit in which nothing was hovered."""
    return visit(text, (), **given)


ALL = object()  # the list's end was seen: `total` is the last slot


def takes(now, *earlier, total=ALL, hovers=None):
    """For each slot now the slot in which its check was hovered, or None. `hovers`: this visit's own checks, by slot."""
    shown = slots(now)
    for slot, own in (hovers or {}).items():
        shown[slot] = Shown(shown[slot].what, shown[slot].certain, own)
    found = taken_over(earlier, shown, max(shown) if total is ALL else total, {name_of(own) for own in (hovers or {}).values()})
    assert all(one.sold is shown[slot].what[1] and one.ended is None for slot, one in found.items())
    return [found[slot].stats[0][1] if slot in found else None for slot in shown]


def to(first, last):
    return list(range(first, last + 1))


NONE = [None]
AL = "ABCDEFGHIJKL"

# One earlier visit, every row of it hovered

ONE = {
    "same place": ("ABB", "AbB", [1, 2, 3]),
    "taken out": ("ABBC", "BBC", [2, 3, 4]),
    "one of two alike": ("ABBC", "ABC", [1, None, 4]),
    "all alike, one out": ("BBBBBB BBBBBB", "BBBBBB BBBBB", NONE * 11),
    "`7?` both times": ("ABCDEF GHH", "ABCDEF GHh", to(1, 9)),
    "the page between, seen then": ("ABCDEFGHIJKLMNN", "ABCDEF MNN", [*to(1, 6), 13, 14, 15]),
    "the page between, seen now": ("ABCDEF MNN", "ABCDEFGHIJKLMNN", [*to(1, 6), *NONE * 6, 7, 8, 9]),
    "the shop shrank": ("ABCDEFGHIJKLM", "ACDEFG HIJKLM", [1, *to(3, 13)]),
    "the shop shrank, two alike": ("ABCDEFGHIJKLL", "ACDEFG HIJKLL", [1, *to(3, 13)]),
    "set up anew": ("ABCDEE", "EDBEAC", [None, 4, 2, None, 1, 3]),
    "a new one for the old": ("ABCDEF", "ACDEFB", [1, 3, 4, 5, 6, None]),
    "another shop's rows": ("ABCDEF", "UVWXYZ", NONE * 6),
    "sold, and for sale again": ("ABcD", "ABCD", [1, 2, None, 4]),
    "only one alike, sold, and for sale in a shop set up anew": ("ABCDEf", "FEDCBA", [None, 5, 4, 3, 2, 1]),
}


@pytest.mark.parametrize("before, now, expected", ONE.values(), ids=ONE)
def test_one_earlier_visit(before, now, expected):
    assert takes(now, visit(before)) == expected


def test_a_new_price_asks_again():
    shown = slots("ABCD", price={"C": 6})
    assert sorted(taken_over([visit("ABCD")], shown, 4, frozenset())) == [1, 2, 4]


def test_alike_rows_ask_when_the_next_page_shows_that_one_went_and_a_hover_tells_which():
    before = visit("BBBBBB BBBBBB")
    assert takes("BBBBBB", before, total=None) == to(1, 6)
    assert takes("BBBBBB BBBBB", before) == NONE * 11
    # what the sixth had stands in the fifth slot: one of the first five went, and those below it are the ones after it
    assert takes("BBBBBB BBBBB", before, hovers={5: check("B", 6, read=99)}) == [*NONE * 5, *to(7, 12)]


def test_a_piece_taken_out_counts_for_the_next_page_when_that_is_seen():
    assert takes("ACDEFG", visit(AL), total=None) == [1, *to(3, 7)]
    assert takes("ACDEFG HIJKL", visit(AL)) == [1, *to(3, 12)]
    # in a shop of two pages, G is the seventh row or, had a page lain between, the thirteenth, until the last page is seen
    assert takes("ACDEFG", visit("ABCDEF GHIJKL"), total=None) == [1, 3, 4, 5, 6, None]
    assert takes("ACDEFG HIJKL", visit("ABCDEF GHIJKL")) == [1, *to(3, 12)]


def test_a_hover_that_reads_other_numbers_leaves_the_others_their_checks():
    assert takes("BBB", visit("BBB"), hovers={2: check("B", 50)}) == [1, None, 3]


LOOSE = check("B", 9)


@pytest.mark.parametrize("now, given, expected", [
    ("ABC", seen("ABC", loose=(LOOSE,)), [None, 9, None]),
    ("ABB", seen("ABC", loose=(LOOSE,)), NONE * 3),
    ("ABC", seen("ABCB", loose=(LOOSE,)), NONE * 3),
    ("ABC", Earlier({}, (LOOSE,), Counter({kind("A"): 1, kind("B"): 1})), [None, 9, None]),
    ("AbC", Earlier({}, (LOOSE,), Counter({kind("A"): 1, kind("B"): 1})), [None, 9, None]),
    ("ABC", Earlier({}, (LOOSE,), Counter({kind("B"): 2})), NONE * 3),
    ("ABB", Earlier({}, (LOOSE,), Counter({kind("B"): 1})), NONE * 3),
    ("ABC", seen("ABC", loose=(LOOSE, check("B", 8))), NONE * 3),  # which of the two it is, nobody can say
    ("ABC", Earlier({}, (check("b", 9),), Counter({kind("B"): 1})), NONE * 3),  # what sold does not come back
])
def test_a_check_without_a_slot_goes_to_the_only_row_alike_to_it_then_and_now(now, given, expected):
    assert takes(now, given) == expected


ONE_B = Counter({kind("A"): 1, kind("B"): 1})


@pytest.mark.parametrize("now, total, given, expected", [
    ("ABC", None, seen("ABC", loose=(LOOSE,)), NONE * 3),  # the end was not seen now
    ("A.B", ALL, seen("ABC", loose=(LOOSE,)), NONE * 3),  # a row that did not read can be a B too
    ("ABCDEF G", ALL, seen("ABC", loose=(LOOSE,)), NONE * 7),  # nor whether a page lies between
    ("ABC", ALL, seen("AB.", loose=(LOOSE,)), NONE * 3),  # the same in that visit
    ("ABC", ALL, seen("ABCDEF", loose=(LOOSE,)), NONE * 3),
    ("ABC", ALL, seen("ABCDEF G", loose=(LOOSE,)), NONE * 3),
    ("ABC", None, Earlier({}, (LOOSE,), ONE_B), NONE * 3),  # from before slots were stored
    ("ABC", ALL, Earlier({}, (LOOSE,), ONE_B), [None, 9, None]),
])
def test_a_check_without_a_slot_is_given_only_where_every_page_was_seen_then_and_now(now, total, given, expected):
    assert takes(now, given, total=total) == expected


# Three visits, the first with every row hovered and the second with none

OWN = [1, *to(3, 12)]
THREE = {
    "a page not seen": ("ABCDEF GHIJKL", seen("ACDEFG"), "ACDEFG HIJKL", OWN),
    "a page not seen, two alike": ("ABCDEF GHIJKK", seen("ACDEFG"), "ACDEFG HIJKK", OWN),
    "the same, all alike": ("BBBBBB BBBBBB", seen("BBBBBB"), "BBBBBB BBBBB", NONE * 11),
    "a row not read": ("ABC", seen("A.C"), "ABC", [1, 2, 3]),
    "a row not read, alike": ("BBB", seen("B.B"), "BBB", [1, 2, 3]),
    "the last page guessed": (AL + "BB", seen("ABCDEF BB"), AL + "BBMNOPBB", [*to(1, 14), *NONE * 6]),
    "another price, by slots": ("ABCD", seen("ABCD", price={"B": 6}), "ABCD", [1, None, 3, 4]),
    "the same price, by slots": ("ABCD", seen("ABCD"), "ABCD", [1, 2, 3, 4]),
    "another price, by listings alone": ("ABCD", Earlier({}, listings=Counter([kind("A"), kind("B", 6)])), "ABCD", [1, None, 3, 4]),
    "the same price, by listings alone": ("ABCD", Earlier({}, listings=Counter([kind("A"), kind("B")])), "ABCD", [1, 2, 3, 4]),
    "sold in between": ("ABCD", seen("AbCD"), "ABCD", [1, None, 3, 4]),
    "not there yet": ("ACB", seen("AC"), "ACB", [1, 2, None]),
    "not there yet, beside the same": ("ACB", seen("ACB"), "ACB", [1, 2, 3]),
    "an end": ("ABC", seen("ABC", ended=frozenset({name_of(check("B", 2))})), "ABC", [1, None, 3]),
    "another list, seen whole": ("ABCD", seen("XYZ"), "ABCD", NONE * 4),
    "another list, with a row not read": ("ABCD", seen("X.Z"), "ABCD", [1, 2, 3, 4]),
    "another list, of a full page": ("ABCD", seen("UVWXYZ"), "ABCD", [1, 2, 3, 4]),
    "two that it can be": ("ABCD", seen("ABBCD"), "ABCD", [1, None, 3, 4]),
    "an empty shop": ("ABC", Earlier({}), "ABC", NONE * 3),
    "a covered shop": ("ABC", seen("..."), "ABC", [1, 2, 3]),
    "a newer check that ended": ("ABC", Earlier({**slots("ABC"), 2: Shown((kind("B"), False), True, check("B", 20))}, ended=frozenset({name_of(check("B", 20))})),
                                 "ABC", [1, None, 3]),
}


@pytest.mark.parametrize("first, second, third, expected", THREE.values(), ids=THREE)
def test_three_visits(first, second, third, expected):
    assert takes(third, second, visit(first)) == expected


def test_an_end_in_the_same_visit_or_a_later_one_counts_and_the_visit_s_own_checks_are_left_out():
    ended = frozenset({name_of(check("B", 2))})
    assert takes("ABC", visit("ABC", ended=ended)) == [1, None, 3]
    assert takes("ABC", visit("ABC", (2,)), seen("ABC", ended=ended)) == [None, 2, None]  # it ended before it held again
    found = taken_over([visit("ABC")], slots("ABC"), 3, {name_of(check("B", 2))})
    assert sorted(found) == [1, 3]


def test_an_end_of_a_piece_with_other_slots_left_is_another_piece_s():
    other = replace(check("B", 2), slots=5)
    assert takes("ABC", visit("ABC", ended=frozenset({name_of(other)}))) == [1, 2, 3]
    assert sorted(taken_over([visit("ABC")], slots("ABC"), 3, {name_of(other)})) == [1, 2, 3]


def test_the_newest_visit_in_which_the_slot_was_hovered_gives_the_check():
    newer = Earlier({**slots("ABC"), 2: Shown((kind("B"), False), True, check("B", 20))})
    assert takes("ABC", newer, seen("ABC"), visit("ABC")) == [1, 20, 3]


def test_a_check_goes_to_one_row_only():
    """Two visits that have the same check in two slots, as when one of them misread the page."""
    one = check("B", 2)
    newer, older = ({**slots(text, ()), slot: Shown((kind("B"), False), True, one)} for text, slot in ((".B", 2), ("B.", 1)))
    assert takes("BB", Earlier(newer), Earlier(older)) == [None, 2]
    assert takes("BB", Earlier(older), Earlier(newer)) == [2, None]


def test_a_visit_without_a_hover_that_shows_the_same_as_a_newer_one_is_not_compared_again(monkeypatch):
    from leafpeek.plugins.market_analyzer import later

    compared = []
    monkeypatch.setattr(later, "origins", lambda *given: compared.append(1) or origins(*given))
    assert takes("ABC", *[seen("ABC")] * 5, visit("ABC")) == [1, 2, 3] and len(compared) == 2
    compared.clear()
    assert takes("ABC", visit("ABC"), *[seen("ABC")] * 5, visit("ABC")) == [1, 2, 3] and len(compared) == 1  # no row is left to look for


def test_rows_that_need_no_hover_are_not_looked_for():
    shown = {1: Shown((("Opal", 5, 1), False))}
    assert taken_over([Earlier(shown, (replace(LOOSE, name="Opal"),))], shown, 1, frozenset()) == {}
    assert taken_over([], slots("ABC"), 3, frozenset()) == {}


# What sold does not come back (work item 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-..., section 4)

SOLD = {  # the first visit, with every row hovered; the second, and the slots whose first check it had as sold; the shop now
    "one of two alike sold, was cleared, and another was put up": ("AA", "Aa", {2: 2}, "AA", [1, None]),
    "the same in the first slot": ("AA", "aA", {1: 1}, "AA", [None, 2]),
    "one put up before the sold one was cleared": ("AB", "AbB", {2: 2}, "B", NONE),
    "both sold, and one was put up": ("AA", "aa", {1: 1, 2: 2}, "aA", [1, None]),
    "over a page that only the second visit saw": ("CBBCCB", "CBBCcB BC", {5: 5}, "CBBBCB", [1, 2, 3, None, None, 6]),
    "still there, sold": ("AA", "Aa", {2: 2}, "Aa", [1, 2]),
}


@pytest.mark.parametrize("first, second, sold, now, expected", SOLD.values(), ids=SOLD)
def test_a_check_that_a_later_visit_has_as_sold_goes_to_no_row_for_sale(first, second, sold, now, expected):
    names = frozenset(name_of(check(first[slot - 1], slot)) for slot in sold)
    assert takes(now, seen(second, sold=names), visit(first)) == expected


def test_a_sale_seen_in_any_later_visit_counts_and_no_older_check_takes_the_place():
    sold = frozenset({name_of(check("A", 20))})
    newer = Earlier({**slots("AA"), 2: Shown((kind("A"), False), True, check("A", 20))})
    assert takes("AA", seen("Aa"), seen("Aa", sold=sold), seen("Aa"), newer, visit("AA")) == [1, None]


# The comparison of two lists itself

def test_what_is_a_change():
    a, sold, other = (Shown((kind(letter), letter.islower())) for letter in "AaB")
    assert [changed(a, a), changed(a, sold), changed(sold, sold)] == [0, 0, 0]
    assert [changed(sold, a), changed(a, other), changed(a, Shown((kind("A", 6), False)))] == [1, 1, 1]
    assert [changed(None, a), changed(a, Shown(None)), changed(Shown(None), a)] == [0, 0, 0]
    one, two = (Shown(a.what, True, check("A", number)) for number in (1, 2))
    assert [changed(one, two), changed(one, one), changed(one, a)] == [1, 0, 0]


def test_the_ways_with_the_fewest_changes():
    assert ways(slots("ABBC"), slots("ABC"), 3, 1) == (1, {1: {1}, 2: {2, 3}, 3: {4}})
    assert ways(slots("AB"), slots("ABC"), 3, 1) == (0, {1: {1}, 2: {2}, 3: {NEW}})
    assert ways(slots("ABCDEF"), slots("DEF"), 3, 2) is None  # three went
    assert ways(slots("ABCDEF"), slots("DEF"), 3, 3) == (3, {1: {4}, 2: {5}, 3: {6}})
    assert ways(slots("ABCDEF"), slots("ABXDYF"), 6, 1) is None


def test_of_two_equally_good_places_of_a_last_page_every_origin_is_given():
    found = origins(visit("ABCDEF GHIJKL"), slots("ACDEFG"), None)
    assert found == {1: {1}, 2: {3}, 3: {4}, 4: {5}, 5: {6}, 6: {7, UNSEEN}}
    # fifteen alike rows then: three taken out, or three put up on a page further down, which counts as much
    assert origins(visit("B" * 15), slots("BBBBBB BBBBBB"), 12)[1] == {1, 2, 3, 4}


def test_more_changes_than_a_third_of_the_rows_known_is_a_shop_set_up_anew():
    assert origins(visit("ABCDEF"), slots("ABCDXY"), 6) is not None
    assert origins(visit("ABCDEF"), slots("ABCXYZ"), 6) is None
    assert origins(visit("ABC..."), slots("ABXDEY"), 6) is not None and origins(visit("AB...."), slots("AXCDEF"), 6) is None
