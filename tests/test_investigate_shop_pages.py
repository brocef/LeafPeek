"""tools/investigate/shop_pages.py on made-up readings: what it finds of the pages of a shop's list."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools" / "investigate"))
import shop_pages  # noqa: E402
from shop_pages import Letters, Row, Seen  # noqa: E402


def row(item, price=1000, count=1, sold=False):
    return Row((item, 1, price), count, sold)


def page(*items):
    return tuple(None if i is None else row(i) for i in items)


SAME = page("a", "b", "c", "d", "e", "f")


def pictures(*shown):
    """One picture every half second: (thumb, rows) each."""
    return [Seen(n / 2, f"{n + 1:06d}.png", rows, thumb) for n, (thumb, rows) in enumerate(shown)]


def test_a_stay_is_two_pictures_in_a_row_with_the_same_thumb_and_rows():
    seen = pictures((0, SAME), (0, SAME), (93, SAME), (186, SAME), (186, SAME), (186, SAME))
    assert [(s.first, s.last) for s in shop_pages.stays(seen)] == [(0, 1), (3, 5)]


def test_a_picture_with_the_thumb_or_a_row_unread_ends_a_stay_and_takes_none():
    half = page("a", "b", None, "d", "e", "f")
    seen = pictures((0, SAME), (None, SAME), (0, SAME), (0, half), (0, SAME), (0, SAME))
    assert [(s.first, s.last) for s in shop_pages.stays(seen)] == [(4, 5)]


def test_the_same_picture_twice_is_no_stay():
    seen = [Seen(1.0, "000001.png", SAME, 0), Seen(1.0, "000002.png", SAME, 0)]
    assert shop_pages.stays(seen) == []


def test_scrolls_that_fit_are_those_whose_rows_are_shared():
    assert shop_pages.shifts(SAME, page("c", "d", "e", "f", "g", "h")) == [2]
    assert shop_pages.shifts(SAME, page("g", "h", "i", "j", "k", "l")) == []
    one = page(*"aaaaaa")
    assert shop_pages.shifts(one, one) == [1, 2, 3, 4, 5]  # one item on every place: any scroll fits


def test_held_places_fit_one_list_when_they_are_the_ends_and_even_steps():
    assert shop_pages.even([0, 93, 186])
    assert shop_pages.even([0, 62, 124, 186])
    assert not shop_pages.even([0, 90, 186])
    assert not shop_pages.even([0, 93])
    assert not shop_pages.even([0])


def test_rows_are_letters_by_kind_lower_case_when_sold():
    letters = Letters()
    shown = Seen(0, "x", (row("a"), row("b"), row("a", price=5), row("b", sold=True, count=0), None), 186)
    assert letters.page(shown) == "ABCb?."
    assert [letters.of(("k", 1, n)) for n in range(24)][-1] == "AA"


def test_the_summary_names_the_pages_and_no_player():
    seen = pictures((0, SAME), (0, SAME), (None, SAME), (93, SAME), (93, SAME), (186, SAME), (186, SAME))
    said = "\n".join(shop_pages.summary(seen, Letters()))
    assert "thumb places held: 0 93 186; steps 93 93; 0, 186 and even steps between: yes" in said
    assert "0 -> 93: thumbs between -;" in said
    assert "1 different page(s)" in said
    assert "0 to 93: scrolls of 1 to 5 rows that fit: none" in said
