"""The whole list of the player's own shop, followed page by page while it is stocked (`stocking.Listed`; work item
2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open, criterion 22). Every item here is made up."""

from __future__ import annotations

import random
from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer.stocking import Listed, Page, page_of
from leafpeek.plugins.market_analyzer.visits import Row


def row(name, count=50, price=800):
    return Row(name, None, "Etc", price, 1, count, False)


def page(rows, number):
    """One page of a list, and the scroll bar beside it."""
    last = max(0, (len(rows) - 1) // 6)
    number = min(number, last)
    return rows[6 * number:6 * number + 6], Page(number == 0, number == last, round(186 * number / last) if last else 0)


def show(listed, rows, number, times=2, cover=()):
    shown, bar = page(rows, number)
    for _ in range(times):
        listed.take([None if k in cover else one for k, one in enumerate(shown)], bar, True)


@pytest.mark.parametrize("covered", [False, True])
def test_whatever_is_done_in_sight_the_list_is_never_known_wrong(covered):
    """Rows are put up at the end and taken back from the page in sight, many of them alike, and each step is seen. Where the list is said to be known, no row is
    missing from it. It can have one too many: of two alike on two pages one was taken out, and the page in sight looks as before."""
    known = right = steps = 0
    for seed in range(400):
        rnd, rows, listed, at = random.Random(seed), [], Listed(), 0
        for _ in range(30):
            if len(rows) < 18 and (not rows or rnd.random() < 0.7):
                rows, at = [*rows, row(rnd.choice("AAABCDEFGHIJKLMNOP"), rnd.choice([20, 40, 60]))], 9
            else:
                if rnd.random() < 0.4:
                    at = rnd.randrange(3)
                    show(listed, rows, at)
                here = min(at, (len(rows) - 1) // 6) * 6
                gone = rnd.randrange(here, min(here + 6, len(rows)))
                rows = rows[:gone] + rows[gone + 1:]
            if covered and rnd.random() < 0.3:
                show(listed, rows, at, 1, {rnd.randrange(6), rnd.randrange(6)})
            show(listed, rows, at)
            steps += 1
            if listed.known() is not None:
                known += 1
                right += listed.known() == rows
                assert not Counter(rows) - Counter(listed.known()), seed
    assert right > 0.98 * known and known > 0.6 * steps


def test_a_row_put_up_leaves_the_pages_before_it_known():
    """Also a third page, of whose second one the scroll bar never said where it is."""
    rows, listed = [], Listed()
    for k in range(16):
        rows.append(row(f"Item {k % 12}"))
        show(listed, rows, 9)
        assert listed.known() == rows and listed.certain()


@pytest.mark.parametrize("last", [["G", "H"], ["A", "A"]], ids=["others", "alike"])
def test_a_page_that_shows_other_rows_leaves_the_others_unknown(last):
    """Something was taken out where nobody saw it: a row of the second page stands one place further up."""
    rows, listed = [row(name) for name in ["A", "B", "C", "D", "E", "F", *last, "I"]], Listed()
    show(listed, rows, 0)
    show(listed, rows, 1)
    assert listed.known() == rows
    show(listed, rows[1:], 1)
    assert listed.known() is None


def test_after_a_gap_each_page_has_to_be_seen_again():
    rows, listed = [row(name) for name in "ABCDEFGH"], Listed()
    show(listed, rows, 0)
    show(listed, rows, 1)
    listed.forget()
    show(listed, rows, 1)
    assert listed.known() is None
    show(listed, rows, 0, 1)
    assert listed.known() == rows and not listed.certain()  # one picture alone is not believed
    show(listed, rows, 0, 1)
    assert listed.certain()


def test_a_covered_count_is_not_certain_until_it_is_read_twice():
    rows, listed = [row(name) for name in "ABC"], Listed()
    show(listed, rows, 0)
    show(listed, rows, 0, 1, {1})
    assert listed.known() == rows and not listed.certain()
    show(listed, rows, 0)
    assert listed.certain()


def test_a_scroll_bar_that_does_not_read_says_nothing():
    assert page_of(None, None, None) is None and page_of(False, False, None) is None
    listed = Listed()
    listed.take([row("A")], None, True)
    assert listed.known() is None


def names(rows):
    return None if rows is None else "".join(one.name for one in rows)


@pytest.mark.parametrize("before, after, expected", [
    ("ABCDEFGHI", "ABCDEFGI", "ABCDEFGI"),  # G still stands where it was
    ("ABCDEFGHI", "ABCDEFHI", None),  # H can stand there because a row of the first page is gone
    ("ABCDEFGH", "ABCDEFGG", None),  # and which G this is, nobody can say
    ("ABCDEFGHIJKLM", "ABCDEFGHIJKL", "ABCDEFGHIJKL"),  # the third page is gone
    ("ABCDEFGHIJKL", "ABCDEFG", None),  # five rows at once: something was missed
], ids=["a row of the last page", "its first row", "another like the first", "the last page", "too many"])
def test_what_the_last_page_says_of_the_pages_before_it(before, after, expected):
    listed, rows = Listed(), [row(name) for name in before]
    for n in range(1, len(rows) + 1):
        show(listed, rows[:n], 9)
    assert names(listed.known()) == before
    if expected is None and after == "ABCDEFG":
        show(listed, rows, 0)  # the last page was not in sight just before
    show(listed, [row(name) for name in after], 9)
    assert names(listed.known()) == expected


def test_a_place_after_the_last_row_that_is_covered():
    """While the shop is stocked a row can have been put up there. Once it is open, none can."""
    listed, rows = Listed(), [row(name) for name in "AB"]
    show(listed, rows, 0)
    whole = Page(True, True, 0)
    listed.take([*rows, None], whole, True)
    assert listed.known() is None
    listed.take(rows, whole, True)
    listed.take([*rows, None], whole, False)
    assert listed.certain()


def test_a_row_like_it_with_another_count_is_another_row():
    """The first page's last row is taken back, and one of the same item with fewer comes up to its place."""
    rows, listed = [*(row(name) for name in "ABCDE"), row("Z", 100), row("Z", 60), row("G")], Listed()
    show(listed, rows, 0)
    show(listed, rows, 1)
    show(listed, rows, 0)
    rows.pop(5)
    show(listed, rows, 0)
    assert listed.known() == rows


def test_a_page_between_the_two_that_were_seen_is_put_between_them():
    rows, listed = [row(f"Item {k}") for k in range(15)], Listed()
    show(listed, rows, 0)
    show(listed, rows, 2)
    assert listed.known() == rows[:6] + rows[12:]  # nothing says yet that there is another page
    show(listed, rows, 1)
    assert listed.known() == rows and listed.certain()


def test_a_list_with_a_row_that_never_was_read_is_not_known():
    rows, listed = [row(name) for name in "ABC"], Listed()
    show(listed, rows, 0, cover={1})
    show(listed, rows, 0, cover={1})
    assert listed.known() is None and not listed.certain()
    show(listed, rows, 0)
    assert listed.known() == rows and listed.certain()


def test_the_thumb_s_place_says_that_a_list_has_more_pages_than_were_seen():
    """The second of four pages has the thumb at a third of the bar, and not at its middle, so it is not the one page between the first and the last."""
    rows, listed = [row(f"Item {k}") for k in range(20)], Listed()
    show(listed, rows, 0)
    show(listed, rows, 3)
    assert listed.known() == rows[:6] + rows[18:]
    show(listed, rows, 1)
    assert listed.known() is None
    for number in (0, 2, 3):
        show(listed, rows, number)
    assert listed.known() == rows and listed.certain()
