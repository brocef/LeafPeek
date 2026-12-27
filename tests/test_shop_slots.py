"""The true place of a row in a player's shop (`leafpeek.helpers.shop_slots`), the number the Debugger shows and the checks go by."""

from __future__ import annotations

from itertools import permutations

import pytest

from leafpeek.helpers.shop_slots import ShopSlots, slot_of
from leafpeek.plugin import State, Value

UNREAD = (None, None, None)


def rows(first, last, name="Item"):
    return [{"name": f"{name} {n}", "price": n, "per_bundle": 1, "count": 1, "sold": False} for n in range(first, last + 1)]


def bar(page, pages):
    return (page == 0, page == pages - 1, round(186 * page / (pages - 1)) if pages > 1 else 0)


def shown(slots, items, at, seller="Seller", title="Shop"):
    slots.take({"seller": seller, "title": title, "rows": items, "first_row_visible": at[0], "last_row_visible": at[1], "scroll_position": at[2]})
    return [slots.text(k) for k in range(len(items))]


def numbers(first, last, mark=""):
    return [f"{n}{mark}" for n in range(first, last + 1)]


def turned(slots, count, page, **given):
    """The page of a shop with this many items."""
    first, last = 6 * page + 1, min(6 * page + 6, count)
    return shown(slots, rows(first, last), bar(page, max(1, -(-count // 6))), **given)


@pytest.mark.parametrize("count", [1, 6, 7, 12, 13, 14, 18, 24, 30])
def test_every_row_has_its_true_number_down_and_up(count):
    slots, pages = ShopSlots(), -(-count // 6)
    down = [turned(slots, count, page) for page in range(pages)]
    up = [turned(slots, count, page) for page in reversed(range(pages))][::-1]
    true = [numbers(6 * page + 1, min(6 * page + 6, count)) for page in range(pages)]
    if count == 30:  # where the thumb stands says more than two pages, and which only once a quarter is seen
        assert slots.pages == 5
    if pages == 2:  # a longer shop shows its last page there too
        true[1] = [f"{n}?" for n in true[1]]
    assert down == true and up == true


def test_from_the_top_to_the_bottom_the_page_is_only_likely_until_one_between_is_seen():
    slots = ShopSlots()
    turned(slots, 14, 0)
    assert turned(slots, 14, 2) == ["7?", "8?"]
    assert turned(slots, 14, 1) == numbers(7, 12) and turned(slots, 14, 2) == ["13", "14"]


def test_a_list_that_changed_its_length_while_another_page_was_seen():
    """The bar jumps for the same rows: no wrong number without a question mark (the review of the slots)."""
    slots = ShopSlots()
    assert shown(slots, rows(7, 12), bar(1, 4)) == numbers(7, 12)
    assert shown(slots, rows(7, 12), bar(1, 3)) == numbers(7, 12) and slots.pages == 3  # 19 rows, then 18
    assert shown(slots, rows(7, 12), bar(1, 4)) == numbers(7, 12) and slots.pages == 4
    assert shown(slots, rows(50, 55), bar(1, 3)) == numbers(7, 12) and slots.pages == 3  # the bar alone says it
    slots = ShopSlots()
    shown(slots, rows(7, 12), bar(1, 3))
    assert shown(slots, rows(7, 12), bar(1, 2)) == numbers(7, 12, "?")  # 13 rows, then 12
    slots = ShopSlots()
    shown(slots, rows(7, 12), bar(1, 3))
    shown(slots, rows(1, 6), bar(0, 3))
    assert shown(slots, rows(8, 13), bar(1, 2)) == numbers(7, 12, "?")  # one of them taken out meanwhile


def looked(slots, items, page, **given):
    """The page of a shop with these rows, as the game shows it."""
    return shown(slots, items[6 * page:6 * page + 6], bar(page, -(-len(items) // 6)), **given)


def orders(count):
    """Every order in which a shop's pages can be looked at, and each page once more after it."""
    return [(*order, *order) for order in permutations(range(-(-count // 6)))]


def true_numbers(count, page):
    return numbers(6 * page + 1, min(6 * page + 6, count))


@pytest.mark.parametrize("like", [(0,), (5,), (7,), (0, 7), (0, 1), (8, 9)], ids=lambda like: "like row " + " and ".join(str(k + 1) for k in like))
@pytest.mark.parametrize("count", [13, 14, 19, 20])
def test_a_short_last_page_like_rows_of_another_is_the_same_list(count, like):
    """The item of 2026-12-27: one row says nothing about the list. Once all pages were seen, each row has its number."""
    items = rows(1, count)
    for k, one in zip(range(count - (count - 1) % 6 - 1, count), like):
        items[k] = items[one]
    for order in orders(count):
        slots = ShopSlots()
        for page in order[:len(order) // 2]:
            looked(slots, items, page)
        assert slots.number == 0, order
        for page in order[len(order) // 2:]:
            assert looked(slots, items, page) == true_numbers(count, page), order


@pytest.mark.parametrize("gone", [1, 2])
@pytest.mark.parametrize("at", [0, 6, 9, 11])
@pytest.mark.parametrize("unread", [(), (1,), (0, 2, 4)])
def test_a_middle_page_that_became_the_last_is_of_another_list(unread, at, gone):
    """13 rows are 12 or 11 once one or two are taken out while the second page was in sight: nothing of the list before stays, also when some rows of it do not read."""
    for before in ((0, 1), (1,), (0, 2, 1), (2, 0, 1)):
        slots, items = ShopSlots(), rows(1, 13)
        for page in before:
            looked(slots, items, page)
        number = slots.number
        del items[at:at + gone]
        items = [None if k - 6 in unread else one for k, one in enumerate(items)]
        assert looked(slots, items, 1) == [f"{n}?" for n in true_numbers(13 - gone, 1)], (before, at)
        assert slots.number > number and slots.pages is None


def test_a_last_page_that_is_followed_by_another_now_is_of_another_list():
    """12 rows are 13: the page between the ends is the one that was the last."""
    slots, items = ShopSlots(), rows(1, 12)
    looked(slots, items, 0)
    looked(slots, items, 1)
    items += rows(13, 13)
    assert looked(slots, items, 1) == numbers(7, 12) and slots.number == 1
    assert looked(slots, items, 2) == ["13"]


@pytest.mark.parametrize("count", [13, 14, 19])
def test_another_shop_leaves_nothing_of_the_one_before(count):
    """Also where its last page has a row like one of the shop before."""
    for order in permutations(range(-(-count // 6))):
        slots = ShopSlots()
        for page in order:
            turned(slots, count, page)
        other = [*rows(31, 36), *rows(1, 1)]
        number = slots.number
        looked(slots, other, 1, seller="Another")
        assert slots.number == number + 1 and slots.pages is None and slots.text(0) == "7?"


def test_a_shop_of_alike_rows_forgets_nothing_at_a_page_turn():
    """Alike rows on two pages do not say that the bar moved and not the page (the owner's earrings shop)."""
    slots, same = ShopSlots(), [rows(1, 1)[0]] * 6
    for _ in range(2):
        for page in range(3):
            found = shown(slots, same, bar(page, 3))
    assert found == numbers(13, 18) and slots.number == 0 and slots.pages == 3


def test_rows_that_another_page_has_twice_do_not_say_that_the_list_changed():
    slots, (a, b, c, d) = ShopSlots(), rows(1, 4)
    shown(slots, [a, a, b, b, c, d], bar(0, 3))
    shown(slots, [a, b, *rows(20, 23)][:3], bar(1, 3))
    assert slots.number == 0


@pytest.mark.parametrize("pages", range(2, 12))
def test_every_number_of_pages(pages):
    slots = ShopSlots()
    for page in range(pages):
        found = turned(slots, 6 * pages, page)
    last = numbers(6 * pages - 5, 6 * pages)
    assert found == ([f"{n}?" for n in last] if pages == 2 else last) and slots.pages == (None if pages == 2 else pages)


def test_a_hidden_bar_keeps_the_page_while_the_rows_are_that_page_s():
    slots = ShopSlots()
    turned(slots, 14, 1)
    assert shown(slots, [None, *rows(8, 12)], UNREAD) == numbers(7, 12)
    assert shown(slots, rows(1, 6), UNREAD) == [f"?+{k}" for k in range(1, 7)]
    assert shown(slots, rows(7, 12), UNREAD) == [f"?+{k}" for k in range(1, 7)]  # unknown until the bar is read again


def test_a_bar_that_was_never_read_gives_no_plain_number():
    assert shown(ShopSlots(), rows(1, 6), UNREAD) == [f"?+{k}" for k in range(1, 7)]
    slots = ShopSlots()
    assert shown(slots, rows(1, 6), (False, False, None))[0] == "?+1" and slots.spot(0) is None and not slots.read


def test_a_list_that_was_whole_and_goes_on_now_has_a_likely_second_page():
    assert slot_of(("bottom", 0), 1) == (7, False)
    slots = ShopSlots()
    turned(slots, 14, 1)
    turned(slots, 3, 0)
    assert slots.pages == 1 and shown(slots, rows(7, 8), bar(1, 2)) == ["7?", "8?"]


def test_a_shop_out_of_sight_is_forgotten_and_a_picture_is_taken_once():
    slots, value = ShopSlots(), {"rows": rows(7, 12), "first_row_visible": False, "last_row_visible": False, "scroll_position": 93}
    seen = State(1.0, {"player_shop": Value(value, 1.0, True)}, {}, 1)
    slots.follow(seen)
    assert slots.text(0) == "7"
    slots.follow(State(2.0, {"player_shop": Value(value, 1.0, False)}, {}, 1))
    assert slots.text(0) == "?+1" and slots.number == 1
    slots.follow(State(3.0, {}, {}, 1))
    assert slots.number == 1


@pytest.mark.parametrize("other", [{"seller": "Another"}, {"title": "Another"}])
def test_another_shop_starts_anew(other):
    slots = ShopSlots()
    turned(slots, 14, 1)
    number = slots.number
    assert turned(slots, 14, 2, **other) == ["7?", "8?"] and slots.number == number + 1
    turned(slots, 14, 1, **other)
    assert turned(slots, 14, 2, seller=None, title=None) == ["13", "14"]  # covered names are no other shop
    assert turned(slots, 14, 2) == ["7?", "8?"]  # and the shop before them is still known: this is another


def test_a_list_that_changed_starts_anew():
    slots = ShopSlots()
    turned(slots, 14, 1)
    turned(slots, 14, 2)
    assert shown(slots, rows(14, 14), bar(2, 3)) == ["7?"]


def test_a_sale_changes_nothing():
    slots = ShopSlots()
    turned(slots, 14, 1)
    sold = [{**row, "sold": True, "count": 0} for row in rows(7, 12)]
    assert shown(slots, sold, bar(1, 3)) == numbers(7, 12) and slots.number == 0


def test_a_page_turned_under_a_description_is_known_at_once_where_the_bar_reads():
    """Its thumb reads through the description (`leafpeek.builtin.shop_bar`), so the page is the bar's own though no row reads."""
    slots = ShopSlots()
    turned(slots, 24, 0)
    turned(slots, 24, 1)
    assert shown(slots, [None] * 6, bar(2, 4)) == numbers(13, 18)
    assert shown(slots, [None] * 6, UNREAD) == [f"?+{n}" for n in range(1, 7)]  # with the bar really hidden, nothing says it
