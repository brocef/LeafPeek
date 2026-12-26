"""The Market Analyzer while the owner drags an item over the list of a player's shop: the pictures are read by the reader and shown to the plugin in order (work item
2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong). A count or price that the item covers is no sale, and an item over an empty slot ends no
check. Every seller and title here is invented."""

from __future__ import annotations

import json

import pytest

from leafpeek.builtin import player_shop
from leafpeek.host.plugins import plain
from leafpeek.plugin import Value
from leafpeek.plugins.market_analyzer.visits import GONE
from leafpeek.tables import items
from test_market_checks import LOOK, Play, labels, mouse
from test_player_shop_browser import SELLER, row
from test_player_shop_dragged import dragged, seen, shop

ways = pytest.mark.parametrize("way", [None, ("windows", (0, 0)), ("mac", (1, 1))], ids=["exact", "windows", "mac-both-off"])
ELIXIR, STONE = row("Safety Charm", 122222, 23, 3), row("Moon Rock", 33333, 18)
SKIN = row("Dragon Skin", 999, 100)
ROWS = [STONE, ELIXIR, SKIN]
# Where the hand and its item are held: the hand's form, the item's number among the kept pictures, and the hand's place
OVER_A_COUNT = [("closed-thumb-out", 82, 224, 6), ("closed", 98, 224, 12), ("closed-thumb-out", 61, 257, 17)]
OVER_A_PRICE = [("closed", 5, 220, 60), ("closed-thumb-out", 40, 264, 90)]
OVER_EMPTY_SLOTS = [("closed", 43, 268, 21), ("closed-thumb-out", 61, 300, 30), ("closed", 5, 290, 100)]


def values(rows, way, held=None, number=0, thumb=None):
    """What the reader says of a shop with these rows, `held`: with an item held there. `thumb`: where the scroll bar's thumb stands; None in a list too short to scroll."""
    pixels = shop(rows, thumb)
    if held is not None:
        form, item, top, left = held
        pixels = dragged(pixels, items._kept()[1][item], form, top, left)
    return json.loads(json.dumps(plain(seen(pixels, way, number))))


class Watched(Play):
    def watch(self, value, times=3, player=SELLER, hover=None):
        """The labels of the last of so many pictures in which this stands."""
        for _ in range(times):
            state = self.state(value, player=player)
            if hover is not None:
                state.values["equipment_numbers"] = Value((hover,), self.now, True)
                state.values["descriptions"] = Value((hover,), self.now, True)
                state.areas["descriptions"] = self.area
            drawn = list(self.analyzer.rows(state, {}))
            self.now += LOOK
        return labels(drawn)

    def sales(self):
        return {name: [(sale["each"], sale["items"]) for sale in self.store.sales(name)] for name, *_ in ROWS if self.store.sales(name)}


@ways
@pytest.mark.parametrize("held", [*OVER_A_COUNT, *OVER_A_PRICE, *OVER_EMPTY_SLOTS])
def test_an_item_held_over_the_own_shop_is_no_sale(held, way):
    game, clean = Watched(), values(ROWS, way)
    under = values(ROWS, way, held)
    assert len(under["rows"]) == len(ROWS)
    for value in (clean, under, clean, under, clean):
        game.watch(value, 4)
    assert game.analyzer.visits.open.own and game.sales() == {}
    assert game.store._db.execute("select count(*) from visits").fetchone() == (1,)


@ways
@pytest.mark.parametrize("held", [*OVER_A_COUNT[:2], *OVER_EMPTY_SLOTS])
def test_a_bundle_that_sells_while_an_item_is_held_is_recorded_once(held, way):
    """When its count is in sight again, or at once where the item lies elsewhere."""
    game, fewer = Watched(), [STONE, row("Safety Charm", 122222, 22, 3), SKIN]
    for value in (values(ROWS, way), values(ROWS, way, held), values(fewer, way, held), values(fewer, way), values(fewer, way, held), values(fewer, way)):
        game.watch(value)
    assert game.sales() == {"Safety Charm": [(122222 / 3, 3)]}


@ways
@pytest.mark.parametrize("held", OVER_A_COUNT)
@pytest.mark.parametrize("first", [False, True], ids=["the later visit", "the earlier visit"])
def test_two_visits_of_another_player_s_shop_with_a_count_covered_in_one_of_them_give_no_sale(first, held, way):
    game, pictures = Watched(), [values(ROWS, way), values(ROWS, way, held)]
    for value in reversed(pictures) if first else pictures:
        game.watch(value, 4, player="Hero A")
        game.show(None, GONE + 60)
        game.show(None, GONE + 60)
    assert game.store._db.execute("select count(*), sum(finished) from visits").fetchone() == (2, 2)
    assert game.sales() == {}


# With one piece of equipment, and an item held over the empty slots below the last row

PIECES = [STONE, row("Blue Avenger", 1200000), ELIXIR]


@ways
@pytest.mark.parametrize("held", OVER_EMPTY_SLOTS)
@pytest.mark.parametrize("from_the_start", [False, True])
@pytest.mark.parametrize("thumb, page", [(None, "top"), (player_shop.SCROLL_END, "bottom")], ids=["a short list", "a last page"])
def test_an_item_held_over_an_empty_slot_ends_no_check_and_takes_no_label(thumb, page, from_the_start, held, way):
    game, clean, under = Watched(), values(PIECES, way, thumb=thumb), values(PIECES, way, held, thumb=thumb)
    game.watch(under if from_the_start else clean)
    game.watch(clean, 2, hover=mouse(1))
    before = game.watch(clean)
    assert [(check.name, check.spot, check.ended) for check in game.checks] == [("Blue Avenger", (page, 1), None)]
    for value in (under, clean, under):
        assert game.watch(value) == before
        assert [(check.name, check.spot, check.ended) for check in game.checks] == [("Blue Avenger", (page, 1), None)]
