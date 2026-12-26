"""A second player's shop opened within 2 seconds of the first, its seller not read, is not taken for the first one (work item
2026-12-21-market-analyzer-a-shop-opened-within-2-seconds-of-another-with-its-seller-not-read-is-taken-for-the-first).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugin import Text
from test_market_analyzer import WHOLE, Game, row, shop, traded

TITLE = "Made-up wares"  # `shop`'s own
FIRST = [row("Opal", 900, 5), row("Garnet", 700, 3), row("Topaz", 400, 2)]
SECOND = [row("Opal", 1100, 1), row("Ruby", 50, 2), row("Garnet", 700, 9)]  # the same items as the first's, never at the same price and count
UNKNOWN = "Seller's name not read, so nothing is recorded"


def _game() -> Game:
    """Three other shops list Opal at 1000 and sold one, so a row of it gets a percent."""
    game = Game()
    for seller in ("Seller E", "Seller F", "Seller G"):
        traded(game.store, seller, "Opal", 1000, game.now - 100)
    return game


def _said(drawn) -> tuple[str, list[str]]:
    """The panel's last row and the percents beside the rows."""
    return [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)][-1], [t.text for t in drawn if isinstance(t, Text) and t.text.endswith("%")]


def _all(game: Game) -> list[list[tuple]]:
    return [[tuple(r) for r in game.store._db.execute(f"select * from {table}")] for table in ("visits", "listings", "sales")]


@pytest.mark.parametrize("title", [None, "", TITLE], ids=["title not read", "no title", "the same title"])
def test_a_second_shop_is_not_named_after_the_first(title):
    game = _game()
    game.show(shop(FIRST, "Seller A"))
    assert _said(game.show(shop(SECOND, None, title=title))) == (UNKNOWN, ["+10%"])


def test_a_second_shop_with_no_row_and_no_title_read_is_not_named_after_the_first():
    game = _game()
    game.show(shop(FIRST, "Seller A"))
    assert _said(game.show(shop([None] * 3, None, title=None))) == (UNKNOWN, [])


def test_the_player_s_own_shop_is_not_said_of_another_opened_right_after_it():
    game = _game()
    for _ in range(2):
        game.show(shop(FIRST, "Seller A"), player="Seller A")
    assert _said(game.show(shop(SECOND, None), player="Seller A")) == (UNKNOWN, ["+10%"])


@pytest.mark.parametrize("title", [None, TITLE], ids=["title not read", "the same title"])
def test_nothing_of_a_second_shop_is_stored_under_the_first(title):
    """Held before the change too: `Visits.see` takes in only a shop whose seller is read."""
    game, alone = _game(), _game()
    for _ in range(3):
        game.show(shop(FIRST, "Seller A"))
        alone.show(shop(FIRST, "Seller A"))
    for _ in range(8):  # until the first visit has ended, 4 seconds later
        game.show(shop(SECOND, None, title=title))
        alone.show(None)
    assert game.analyzer.visits.open is None and _all(game) == _all(alone)


@pytest.mark.parametrize("title", [None, TITLE], ids=["title not read", "title read"])
@pytest.mark.parametrize("rows", [FIRST, [None, *FIRST[1:]], [row("Opal", 900, 4), *FIRST[1:]]], ids=["the same rows", "a row covered", "a row sold from"])
def test_the_mouse_over_the_seller_s_name_changes_nothing(title, rows):
    """The purpose of the open visit's name: the panel and the labels stay, and the visit goes on when the name is read again."""
    game = _game()
    before = _said(game.show({**shop(FIRST, "Seller A"), **WHOLE}))
    visit = game.analyzer.visits.open
    assert before[0].startswith("Seller A's shop") and before[1] == ["-10%"]
    assert _said(game.show({**shop(rows, None, title=title), **WHOLE})) == before
    game.show(shop(FIRST, "Seller A"))
    assert game.analyzer.visits.open is visit


def test_a_row_the_mouse_covered_on_its_way_to_the_name_is_still_known():
    game = _game()
    game.show(shop(FIRST, "Seller A"))
    game.show(shop([None, FIRST[1], None], "Seller A"))
    assert _said(game.show(shop([FIRST[0], None, None], None, title=None))) == ("Seller A's shop: 1 good and 0 bad deals", ["-10%"])


def test_a_box_over_the_seller_and_every_row_leaves_the_shop_its_name_while_its_title_is_read():
    game = _game()
    game.show(shop(FIRST, "Seller A"))
    assert _said(game.show(shop([None] * 3, None)))[0].startswith("Seller A's shop")


def test_the_player_s_own_shop_keeps_its_name_under_the_mouse_from_its_first_picture():
    """Its rows count as the visit's only once two pictures read them alike, so the newest picture's are asked too."""
    game = _game()
    game.show(shop(FIRST, "Seller A"), player="Seller A")
    assert _said(game.show(shop(FIRST, None, title=None), player="Seller A"))[0] == "Your shop"
