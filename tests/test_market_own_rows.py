"""The player's own shop: one row of its list is one row, whatever counts a part of the visit saw of it (work item
2026-12-19-market-analyzer-a-part-of-the-own-shop-that-holds-two-counts-of-one-row-makes-a-later-sale-too-high)."""

from __future__ import annotations

import itertools
import random

import pytest

from leafpeek.plugins.market_analyzer.visits import Visits, compare
from test_market_analyzer import row, shop

READ, HIDDEN, SCROLLED = True, None, False  # whether a picture shows the list's first row; HIDDEN is a bar that was not read
BELOW = [row(name, 100 * n, 5) for n, name in enumerate(("Garnet", "Topaz", "Ruby", "Amethyst", "Diamond", "Emerald"), 1)]


def opals(*counts, price=800):
    return [None if count is None else row("Opal", price, count, sold=count == 0) for count in counts]


def parts_of(looks, whole=False, unnamed=0):
    """The parts of the own shop's visit, with no store: each look is (the rows in view, READ, HIDDEN or SCROLLED), shown in two
    pictures alike. `unnamed` is how many looks come before the character's name is known."""
    looked, parts = [], []
    visits, now = Visits(parted=lambda _: looked[-1] >= unnamed), 0.0
    for number, (rows, top) in enumerate(looks):
        looked.append(number)
        for _ in range(2):
            parts += [visit for visit, ended in visits.see(shop(rows, top=top, bottom=True if whole and top is READ else None), {}, now) if ended]
            now += 1
    return parts + [visits.open]


def counts(part, name="Opal"):
    return sorted((r.count for r in part.rows.elements() if r.name == name), reverse=True)


def sales(parts, name="Opal"):
    """What each part records of an item, against the part before it."""
    return [sum(s.items for s in compare(before.rows, part.rows)[0] if s.name == name) if part.compared else 0 for before, part in zip(parts, parts[1:])]


@pytest.mark.parametrize("below", [[], BELOW[:5]], ids=["short", "long"])
def test_counts_seen_while_the_bar_is_not_read_are_one_row(below):
    parts = parts_of([(opals(4) + below, READ), (opals(3) + below, HIDDEN), (opals(2) + below, READ), (opals(1) + below, HIDDEN)], whole=not below)
    assert [counts(p) for p in parts] == [[4], [2]] and sales(parts) == [2]  # the last one sold is found once the top is read again
    parts = parts_of([(opals(4) + below, READ), (opals(3) + below, HIDDEN), (opals(2) + below, READ), (opals(1) + below, HIDDEN), (opals(1) + below, READ)],
                     whole=not below)
    assert sales(parts) == [2, 1]


def test_each_part_lists_a_row_once_and_finds_its_own_sales():
    parts = parts_of([(opals(count), top) for count, top in ((3, READ), (2, HIDDEN), (2, READ), (1, HIDDEN), (1, READ), (0, HIDDEN), (0, READ))], whole=True)
    assert [counts(p) for p in parts] == [[3], [2], [1], [0]] and sales(parts) == [1, 1, 1]


def test_no_order_of_looks_at_one_row_records_more_than_was_sold():
    tried = 0
    for looks in (2, 3, 4):
        for seen in itertools.combinations_with_replacement(range(4, -1, -1), looks):
            for tops in itertools.product((READ, HIDDEN), repeat=looks):
                tried += 1
                assert sum(sales(parts_of([(opals(c), top) for c, top in zip(seen, tops)], whole=True))) <= seen[0] - seen[-1], (seen, tops)
    assert tried == 1460


def test_one_stack_that_is_also_added_to_records_no_sale_too_many():
    """The belief that stock only falls, where it is wrong: the row can be listed once too often, and a sale missed."""
    for looks in (2, 3, 4):
        for seen in itertools.product((1, 2, 3, 4), repeat=looks):
            for tops in itertools.product((READ, HIDDEN), repeat=looks):
                fell = sum(max(0, a - b) for a, b in zip(seen, seen[1:]))
                assert sum(sales(parts_of([(opals(c), top) for c, top in zip(seen, tops)], whole=True))) <= fell, (seen, tops)
    raised = parts_of([(opals(3), READ), (opals(5), HIDDEN), (opals(4), READ)], whole=True)
    assert [counts(p) for p in raised] == [[5, 3], [4]] and sales(raised) == [0]  # one sold, and missed
    assert sales(parts_of([(opals(3), READ), (opals(5), READ), (opals(4), READ)], whole=True)) == [0, 1]


def test_two_rows_in_one_picture_stay_two():
    for top in (READ, HIDDEN):
        assert counts(parts_of([(opals(5, 3) + BELOW[:1], top)])[0]) == [5, 3]
        assert counts(parts_of([(opals(5, 5) + BELOW[:1], top)])[0]) == [5, 5]
    parts = parts_of([(opals(*c) + BELOW[:1], top) for c, top in (((5, 3), READ), ((4, 3), HIDDEN), ((4, 3), READ), ((2, 3), HIDDEN), ((2, 3), READ))])
    assert [counts(p) for p in parts] == [[5, 3], [4, 3], [3, 2]] and sales(parts) == [1, 2]


def test_a_higher_count_after_a_lower_one_is_another_row():
    assert counts(parts_of([(BELOW[:5] + opals(3), SCROLLED), (opals(5) + BELOW[:5], READ)])[-1]) == [5, 3]
    assert counts(parts_of([(opals(5) + BELOW[:5], READ), (BELOW[1:] + opals(3), SCROLLED)])[-1]) == [5]  # one row sold from, or two: not known yet
    assert counts(parts_of([(opals(5) + BELOW[:5], READ), (BELOW[1:] + opals(3), SCROLLED), (opals(5) + BELOW[:5], READ)])[-1]) == [5, 3]
    assert counts(parts_of([(opals(5) + BELOW[:4], HIDDEN), (BELOW[:4] + opals(3), HIDDEN), (opals(5) + BELOW[:4] + opals(3), HIDDEN)])[-1]) == [5, 3]  # both at once


def test_an_item_with_rows_never_seen_together_records_no_sale_in_that_part():
    """Two rows in a list that was scrolled: the part cannot be sure that they are two, and the other rows still count."""
    parts = parts_of([(opals(5) + BELOW[:5], READ), (BELOW[1:] + opals(3), SCROLLED), (opals(5) + BELOW[:5], READ),
                      (opals(4) + [row("Garnet", 100, 4)] + BELOW[1:5], READ), (BELOW[1:] + opals(2), SCROLLED), (opals(4) + [row("Garnet", 100, 4)] + BELOW[1:5], READ)])
    assert [counts(p) for p in parts] == [[5, 3], [4, 2]]
    assert sales(parts) == [0] and sales(parts, "Garnet") == [1]


def test_a_covered_place_at_the_top_does_not_bring_an_old_count_back():
    parts = parts_of([(opals(5) + BELOW[:5], READ), (opals(3) + BELOW[:5], HIDDEN), (opals(None) + BELOW[:5], READ), (opals(3) + BELOW[:5], READ)])
    assert [counts(p) for p in parts] == [[5], [3]] and sales(parts) == [2]
    parts = parts_of([(opals(5, None) + BELOW[:4], READ), (opals(3, None) + BELOW[:4], HIDDEN), (opals(None) + BELOW[4:5] + BELOW[:4], READ)])
    assert [counts(p) for p in parts] == [[5]]  # covered while the view takes a place never read before


def test_counts_seen_before_the_character_s_name_is_known_are_one_row():
    looks = [(opals(5) + BELOW[:5], READ), (opals(3) + BELOW[:5], HIDDEN), (opals(3) + BELOW[:5], HIDDEN), (opals(3) + BELOW[:5], READ)]
    parts = parts_of(looks, unnamed=2)
    assert [counts(p) for p in parts] == [[5]]
    assert counts(parts_of(looks, unnamed=9)[0]) == [5, 3]  # another player's shop is recorded as ever


def test_a_sold_row_is_the_row_that_sold_out():
    parts = parts_of([(opals(2) + BELOW[:5], READ), (opals(0) + BELOW[:5], HIDDEN), (opals(0) + BELOW[:5], READ)])
    assert [counts(p) for p in parts] == [[2], [0]] and sales(parts) == [2]


def test_another_price_is_another_row():
    assert counts(parts_of([(opals(5) + opals(3, price=700), HIDDEN)])[0]) == [5, 3]
    assert counts(parts_of([(opals(5), HIDDEN), (opals(3, price=700), HIDDEN)])[0]) == [5, 3]


def test_a_stack_that_comes_up_into_the_last_place_is_no_sale():
    """The sixth row is taken out, and the seventh, never seen before, shows the same item at the same price."""
    parts = parts_of([(opals(7) + BELOW[:4] + opals(9), READ), (opals(7) + BELOW[:4] + opals(2), READ)])
    assert [counts(p) for p in parts] == [[9, 7], [7, 2]] and sales(parts) == [0]
    parts = parts_of([(BELOW[:3] + opals(8, 6, 4), READ), (BELOW[:3] + opals(6, 4, 1), READ)])  # the fourth: two known rows move up too
    assert sales(parts) == [0]
    assert sales(parts_of([(BELOW[:5] + opals(9), READ), (BELOW[:5] + opals(2), READ)])) == [7]  # an item with one row was sold from
    assert sales(parts_of([(BELOW[:4] + opals(9, 7), READ), (BELOW[:4] + opals(2, 7), READ)])) == [7]  # and so was a row above the last place


def test_rows_are_kept_in_the_order_they_were_first_seen():
    parts = parts_of([(BELOW[:1] + opals(3, 5) + BELOW[1:2], HIDDEN), (BELOW[2:4] + opals(3, 5), HIDDEN)])
    assert [(r.name, r.count) for r in parts[0].rows] == [("Garnet", 5), ("Opal", 3), ("Opal", 5), ("Topaz", 5), ("Ruby", 5), ("Amethyst", 5)]


def test_made_up_shops_left_open_record_no_sale_too_many():
    """Each item stands in the list once. Rows are covered and the bar is not read now and then, and the list is scrolled if it is long."""
    recorded = 0
    for seed in range(40):
        r = random.Random(seed)
        stock, sold, looks = [[name, r.randint(6, 9)] for name in ("Opal", "Garnet", "Topaz", "Ruby", "Amethyst", "Diamond", "Emerald", "Pearl")[:r.choice((3, 8))]], {}, []
        for _ in range(40):
            if r.random() < 0.6:
                one = r.choice(stock)
                items = r.randint(0, min(3, one[1]))
                one[1], sold[one[0]] = one[1] - items, sold.get(one[0], 0) + items
            first = r.choice((0, 0, len(stock) - 6)) if len(stock) > 6 else 0
            covered = {r.randrange(6) for _ in range(r.choice((0, 0, 2)))}
            rows = [None if at in covered else row(name, 100, count, sold=count == 0) for at, (name, count) in enumerate(stock[first:first + 6])]
            looks.append((rows, HIDDEN if r.random() < 0.5 else first == 0))
        parts = parts_of(looks, whole=len(stock) < 6)
        for name in sold:
            assert sum(sales(parts, name)) <= sold[name], (seed, name)
            recorded += sum(sales(parts, name))
    assert recorded > 400


def played(*pictures, whole=False):
    """The parts of the own shop's visit from single pictures, each its rows as given; with `whole`, of a list too short to scroll."""
    parts, visits = [], Visits(parted=lambda _: True)
    for now, rows in enumerate(pictures):
        parts += [visit for visit, ended in visits.see(shop(rows, top=True, bottom=True if whole else None), {}, now) if ended]
    return parts + [visits.open]


def test_a_sold_row_that_a_description_covers_in_every_other_picture_is_one_sale():
    """The scroll bar is read through the description too, so each of these pictures counts as one at the top (work item 2026-12-25-player-shops-read-the-
    scroll-bar-through-an-item-description-that-lies-over-it, criterion 14). One in which the row is not read says nothing about it."""
    for sold, items in ((opals(0), 5), (opals(3), 2)):
        before, after, covered = opals(5) + BELOW[:5], sold + BELOW[:5], opals(None) + BELOW[:5]
        parts = played(before, before, *[after, covered] * 3)
        assert sales(parts) == [items] and parts[1].started == 2  # when it was first seen
        assert sales(played(before, before, after, covered, covered, covered, after)) == [items]


def test_a_change_read_once_makes_no_sale():
    before, after, covered = opals(5) + BELOW[:5], opals(0) + BELOW[:5], opals(None) + BELOW[:5]
    assert len(played(before, before, after, covered, before, covered, before)) == 1  # misread once, or read rightly before and after
    assert len(played(before, before, after, covered, before, after, covered, before)) == 1  # each time it is read as before in between
    assert len(played(before, before, after, covered, covered)) == 1  # never read again
    assert len(played(before, before, after, covered, opals(3) + BELOW[:5], covered)) == 1  # read otherwise the second time


def test_two_changes_of_which_each_covers_the_other_are_not_one_change_seen_twice():
    first, other = opals(0) + BELOW[:5], opals(5) + [row("Garnet", 100, 0, sold=True)] + BELOW[1:5]
    first[1], other[0] = None, None
    before = opals(5) + BELOW[:5]
    assert len(played(before, before, first, other)) == 1


def test_a_change_waits_while_a_picture_without_its_row_shows_another():
    garnet = [row("Garnet", 100, 2)] + BELOW[1:5]
    parts = played(*[opals(5) + BELOW[:5]] * 2, opals(3) + BELOW[:5], opals(None) + garnet, opals(3) + garnet)
    assert sales(parts) == [2] and sales(parts, "Garnet") == [3] and parts[1].started == 2


def test_a_first_reading_waits_for_its_row_too():
    """The last row is covered in every other picture from the start, and then sold: its first count is known by then."""
    first, sold, covered = BELOW[:5] + opals(4), BELOW[:5] + opals(1), BELOW[:5] + opals(None)
    assert sales(played(covered, first, *[covered, first] * 2, *[covered, sold] * 2)) == [3]


def test_a_reading_waits_while_two_pictures_confirm_other_rows():
    """The second picture confirms the first five rows, and covers the last one, which the first had read. Six different items, seldom covered: the
    last row's count is known once it is read again."""
    first, sold, covered = BELOW[:5] + opals(5), BELOW[:5] + opals(3), BELOW[:5] + opals(None)
    parts = played(first, covered, first, sold, sold, sold)
    assert sales(parts) == [2] and parts[1].started == 3
    assert sales(played(covered, first, covered, first, sold, sold)) == [2]  # read by the second picture alone
    assert sales(played(first, covered, sold, sold, sold)) == []  # its first count was read once only
    assert len(played(first, covered, BELOW[:5], first)) == 1  # one picture with a row less, which says nothing of the row that waits


def test_a_change_waits_while_two_pictures_confirm_a_row_not_read_before():
    before, sold = opals(5) + BELOW[:4], opals(3) + BELOW[:4]
    parts = played(before + [None], before + [None], sold + [None], opals(None) + BELOW[:5], opals(None) + BELOW[:5], sold + BELOW[4:5])
    assert sales(parts) == [2] and parts[1].started == 2


def test_a_sale_has_the_time_of_its_own_reading():
    """Not that of a row misread long before, nor of one read for the first time long before."""
    before, sold = opals(5) + BELOW[:5], opals(5) + [row("Garnet", 100, 3)] + BELOW[1:5]
    hidden, garnet_hidden = opals(None) + BELOW[:5], opals(5, None) + BELOW[1:5]
    parts = played(before, before, opals(3) + BELOW[:5], *[hidden] * 37, opals(None) + sold[1:], garnet_hidden, sold, sold)
    assert sales(parts, "Garnet") == [2] and sales(parts) == [0] and parts[1].started == 40
    parts = played(hidden, hidden, before, *[hidden] * 37, opals(None) + sold[1:], sold, sold)
    assert sales(parts, "Garnet") == [2] and parts[1].started == 40


def test_a_row_put_in_long_before_does_not_date_a_sale():
    """A short list: the third row was put in and read once, then covered until the second one is sold from."""
    before, after = opals(5) + BELOW[:1], opals(5) + [row("Garnet", 100, 3)]
    parts = played(before, before, before + BELOW[1:2], *[before + [None]] * 37, after + [None], after + BELOW[1:2], after + BELOW[1:2], whole=True)
    assert sales(parts, "Garnet") == [2] and parts[1].started == 40


def test_a_sale_that_covered_rows_leave_undecided_waits_for_them():
    """The first row shows as many as the second one had, with all below it covered: sold from, or taken out, and the second one moved up?"""
    before, seen = opals(5, 3) + BELOW[:4], opals(3) + [None] * 5
    assert len(played(before, before, *[seen] * 4)) == 1
    parts = played(before, before, *[seen] * 4, opals(3, 3) + BELOW[:4])
    assert sales(parts) == [2] and parts[1].started == 2
    assert sales(played(before, before, *[seen] * 4, *[opals(3) + BELOW[:5]] * 2)) == [0]
    last = [row("Amethyst", 400, 2)]  # another row's change, read once before, waits meanwhile
    parts = played(before, before, before[:5] + last, seen, seen, opals(3, 3) + BELOW[:3] + last)
    assert sales(parts) == [2] and sales(parts, "Amethyst") == [3]


def test_made_up_runs_with_rows_covered_now_and_then_record_no_sale_too_many():
    """With the bar read in every picture: rows sold from, taken out, put in, and covered."""
    recorded = sold_in_all = 0
    for seed in range(150):
        r = random.Random(seed)
        order, sold, pictures = [[name, r.randint(1, 6)] for name in ("Opal", "Garnet", "Topaz", "Opal", "Ruby", "Amethyst", "Diamond", "Emerald")], {}, []
        for step in range(12):
            if step and r.random() < 0.7:
                one = r.choice(order[:7])
                taken = min(one[1], r.randint(1, 3))
                one[1] -= taken
                sold[one[0]] = sold.get(one[0], 0) + taken
            if step and r.random() < 0.15:
                order.remove(r.choice(order))
            for _ in range(r.randint(1, 6)):
                first = r.randrange(6)
                hidden = range(first, r.randint(first, 6)) if r.random() < 0.6 else ()
                pictures.append([None if at in hidden else row(name, 800, count, sold=count == 0) for at, (name, count) in enumerate(order[:6])])
        parts = played(*pictures)
        for name in sold:
            assert sum(sales(parts, name)) <= sold[name], (seed, name)
            recorded += sum(sales(parts, name))
        sold_in_all += sum(sold.values())
    assert recorded > 0.4 * sold_in_all
