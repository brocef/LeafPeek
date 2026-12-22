"""The pages of another player's shop: rows on different parts of its list are added up when the visit proves that they are different
parts (work item 2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the).

A page is written as letters, one for each kind of row; a small letter is a sold row and "?" a row that is not read. Every shop here is made up."""

from __future__ import annotations

from collections import Counter

from leafpeek.plugins.market_analyzer.pages import Pages
from leafpeek.plugins.market_analyzer.visits import Row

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
