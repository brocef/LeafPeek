"""A row that one picture alone showed as sold, and the next one that reads it for sale, sold nothing (work item
2026-12-23-market-analyzer-one-picture-that-misreads-a-row-as-sold-records-no-sale). Every name here is invented."""

from __future__ import annotations

from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer.checks import Check, Checks, kind
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, Row, Visits, row_of
from test_market_analyzer import Game, row, shop

WHOLE, TOP, MIDDLE, END, HIDDEN = (True, True, 0), (True, False, 0), (False, False, 93), (False, True, 186), (None, None, None)  # what the scroll bar says
LETTERS = {letter: (name, 100 * n) for n, (letter, name) in enumerate(zip("ABCDEFGH", ("Opal", "Garnet", "Topaz", "Ruby", "Amethyst", "Diamond", "Emerald", "Sapphire")), 1)}


def rows_of(text, count=5):
    """A letter for each row: a small one is sold, a dot was not read."""
    return [None if c == "." else row(*LETTERS[c.upper()], count=0 if c.islower() else count, sold=c.islower()) for c in text]


def picture(text, bar=WHOLE, count=5):
    return {**shop(rows_of(text, count)), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}


def gathered(*pictures, wait=None):
    """The rows of a visit that saw these pictures, a second apart: a text, or a text and what the bar says. None: the shop is out of sight, for `wait` seconds."""
    visits, now = Visits(), 0.0
    for one in pictures:
        if one is None:
            for _ in range(2):
                visits.see(None, {}, now + GONE)
                now += wait
        else:
            text, bar = one if isinstance(one, tuple) else (one, WHOLE)
            visits.see(picture(text, bar), {}, now)
        now += 1.0
    return Counter({("abcdefgh" if r.sold else "ABCDEFGH")[r.price // 100 - 1]: n for r, n in (visits.open or visits.ended["Seller A", None]).rows.items()})


@pytest.mark.parametrize("pictures", [
    ("AB", "aB", "AB"),
    ("aB", "AB"),  # the first picture of the visit
    ("AB", "aB", ".B", "AB"),  # covered in the next one
    ("AB", "aB", ("AB", HIDDEN), "AB"),  # a picture that does not say which page it shows says nothing, and the one after it does
    ("AB", "aB", "AB", "aB", "AB"),  # twice, not in a row
    ("AB", "aB", "Ab", "AB"),  # another row in the next one
    (("ABCDEF", TOP), ("ABcDEF", TOP), ("ABCDEF", TOP)),  # more rows follow, none of them alike
    (("ABCDEF", TOP), ("ABCDEf", TOP), ("ABCDEF", TOP)),
])
def test_a_row_sold_in_one_picture_and_for_sale_in_the_next_is_no_sale(pictures):
    assert not [letter for letter in gathered(*pictures) if letter.islower()]


@pytest.mark.parametrize("pictures", [
    ("AB", "aB"),  # the last picture before the shop closes
    ("AB", "aB", "aB", "AB"),  # two pictures: it sold, and the same item was put up again
    ("AB", "ab", "a.", "A.", "AB"),  # the same, while the other sold row is covered
    ("AAB", "aAB", "AB"),  # cleared at once, and the next one moved up
    ("AAA", "aAA", "AA"),
    (("AAAAAA", TOP), ("AAaAAA", TOP), ("AAAAAA", TOP)),  # the same in a longer list, where the page stays full
    (("ABCDDD", TOP), ("ABCdDD", TOP), ("ABCDDE", TOP)),
    (("ABCDEF", TOP), ("aBCDEF", TOP), ("GH", END), ("ABCDEF", TOP)),  # another page was looked at since
    (("ABCDEF", TOP), ("aBCDEF", TOP), ("GH", END)),
    (("ABCDEF", MIDDLE), ("aBCDEF", MIDDLE), ("ABCDEF", TOP)),  # two pages alike
])
def test_a_sale_that_can_be_real_stays(pictures):
    assert sum(times for letter, times in gathered(*pictures).items() if letter.islower()) > 0


def test_a_sale_in_the_last_picture_stays_when_the_shop_is_opened_again():
    """Within a minute it is the same visit, and the seller can have put the item up again meanwhile."""
    found = gathered("AB", "aB", None, "AB", wait=5.0)
    assert GONE < 10.0 < JOIN and found == {"A": 1, "B": 1, "a": 1}


def test_only_the_misread_row_goes_and_the_sold_ones_beside_it_stay():
    assert gathered("aAB", "aaB", "aAB") == {"a": 1, "A": 1, "B": 1}
    assert gathered("aAB", "aaB", "aaB", "aAB") == {"a": 2, "A": 1, "B": 1}


def test_a_stack_misread_as_sold_that_then_shows_fewer_sold_only_those():
    game = Game()
    for now, (text, count) in enumerate((("AB", 5), (None, 0), ("AB", 5), ("aB", 5), ("AB", 3), (None, 0))):
        if text is None:
            game.show(None, GONE + 1)
            game.show(None, JOIN + 1)
        else:
            game.show(picture(text, count=count))
    listed = [(one["name"], one["sold"], one["count"]) for one in game.store.listings() if one["visit"] == 2 and one["name"] == "Opal"]
    assert sorted(listed) == [("Opal", False, 3), ("Opal", False, 5)]
    assert game.store.sold("Opal") == []


def test_what_is_on_the_page_as_sold_goes_with_the_next_write():
    """The first picture of a visit is written at once."""
    game = Game()
    game.show(picture("aB"))
    assert [one["price"] for one in game.store.sold("Opal")] == [100]
    game.visit(rows_of("AB"))  # its bar is not read
    assert [one["price"] for one in game.store.sold("Opal")] == [100]
    game = Game()
    for text in ("aB", "AB"):
        game.show(picture(text))
    game.show(None, GONE + 1)
    game.show(None)
    assert game.store.sold("Opal") == [] and [one["sold"] for one in game.store.listings("Opal")] == [False]


# The checks go by the same rule (`checks.misread`)

def hat(price=5, sold=False):
    return Row("Blue Avenger", None, "Equip", price, 1, int(not sold), sold)


def after(*pictures, page, at):
    """The one check, of row `at`, after these pictures of a page."""
    checks = Checks()
    for now, rows in enumerate(pictures):
        checks.see(rows, page is None, [(page or "top", k) for k in range(len(rows))], float(now), page or "top", 1 if page is None else None)
        if now == 0:
            checks.add(Check("Blue Avenger", None, rows[at].price, 1, (("DEX", 1, 0),), 0, None, None, None, 0.0, spot=(page or "top", at)))
    one, = checks
    return one.sold, checks.state(pictures[-1][at], (page or "top", at))


def test_a_check_is_not_given_back_where_the_sold_piece_can_have_been_cleared():
    """An alike one can have moved up from below, and nobody can say."""
    six, sold = [hat()] * 6, [hat(), hat(), hat(sold=True), hat(), hat(), hat()]
    assert after(six, sold, six, page="top", at=2) == (True, False)
    assert after(six, sold, six, page=None, at=2) == (False, True)  # the list ends here: with one cleared, five would be left
    others = [hat(n) for n in range(5, 11)]
    assert after(others, [hat(5), hat(6), hat(7, sold=True), *others[3:]], others, page="top", at=2) == (False, True)


def test_a_check_of_a_piece_sold_in_the_last_picture_stays_sold_when_the_shop_is_opened_again():
    visits, now = Visits(), 0.0
    for text in ("AB", "aB"):
        visits.see(picture(text), {}, now)
        rows = [row_of(raw) for raw in rows_of(text)]
        visits.open.checks.see(rows, True, [("top", 0), ("top", 1)], now, "top", 1)
        if text == "AB":
            visits.open.checks.add(Check(*kind(rows[0])[:1], None, *kind(rows[0])[1:], (("DEX", 1, 0),), 0, None, None, None, now, spot=("top", 0)))
        now += 1.0
    for _ in range(2):
        visits.see(None, {}, now + GONE)
        now += GONE + 1
    visits.see(picture("AB"), {}, now)
    visits.open.checks.see([row_of(raw) for raw in rows_of("AB")], True, [("top", 0), ("top", 1)], now, "top", 1)
    assert [one.sold for one in visits.open.checks] == [True]
