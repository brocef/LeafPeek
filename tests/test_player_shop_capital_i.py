"""Player shop rows whose item name the capital-I rule (`gain_messages.with_capital_i`) gets wrong: the names font has no
capital I, so the row's name is decided by the item table, each l tried both ways (`gain_messages.item_name`). Rows are drawn
with the names font, as `tests/test_shop_covers.py` draws them."""

from __future__ import annotations

from dataclasses import asdict

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from leafpeek.builtin.gain_messages import with_capital_i
from leafpeek.engine import glyphs
from leafpeek.tables import items
from test_market_analyzer import Game, shop
from test_market_deals import NOW, labels, market
from test_shop_covers import BACKGROUND, FONT_SETS, INTERMEDIATE, drawn, fresh, reading, shortened, slot_of, window_with  # noqa: F401

# (as the game shows it, its full name, its category): the rule makes the first "Blue One-Iined T-Shirt", and cannot decide
# "El" or "Gl" (a capital followed only by l's) in the other two
MISREAD = [("Blue One-lined T-Shirt", "Blue One-lined T-Shirt", "Equip"),
           ("Return Scroll to El Nath", "Return Scroll to El Nath", "Use"),
           ("Orange Hard-Rimmed Gl...", "Orange Hard-Rimmed Glasses", "Equip")]
SHORTENED_WITHIN = {"windows": 150, "crossover": 153}  # as `test_shop_covers`: the last column of ink a row's line may have


def row_of(name, price="1 for 9,999 mesos"):
    """A row for sale with this name and price, and the Intermediate crop's item picture, whose count reads 8."""
    left, top, width, height = player_shop.ROW_PLACE
    row = np.empty((height, width, 3), np.uint8)
    row[:] = BACKGROUND
    row[3:3 + slots.SIZE, 0:slots.SIZE] = slot_of(INTERMEDIATE)
    line_top, line_left = player_shop.NAME_TOP - top, player_shop.TEXT_X - left
    for below, text in ((0, name), (player_shop.PRICE_BELOW, price)):
        row[line_top + below:line_top + below + player_shop.LINE, line_left:line_left + player_shop.TEXT_WIDTH] = drawn(text)
    return row


@pytest.mark.parametrize("font_set", FONT_SETS)
@pytest.mark.parametrize("shown, full, category", MISREAD)
def test_a_name_the_capital_i_rule_gets_wrong_is_read(font_set, shown, full, category):
    """Criterion 1: the row reads with its full name and the table's item, in both font sets."""
    item = items.named(full)
    assert item is not None and item.category == category
    found = reading(font_set, lambda: player_shop._row(window_with(row_of(shown)), 0))  # drawn with the set's letters too
    assert isinstance(found, player_shop.PlayerShopRow)
    assert (found.name, found.id, found.category, found.count, found.price) == (full, item.id, category, 8, 9999)


@pytest.mark.parametrize("font_set", FONT_SETS)
@pytest.mark.parametrize("name, category, expected", [("Hero's Gladius", None, []), ("Red Potion", "Use", ["+900%"])])
def test_a_read_row_whose_name_is_a_weapon_and_an_etc_item_gets_no_label(font_set, name, category, expected):
    """The Market Analyzer's shared-name item, criterion 3, with the real reader before the plugin: the row has no category, so the
    check for equipment does not stop its label. Red Potion, two IDs of one kind, shows that a label can be drawn here."""
    found = reading(font_set, lambda: player_shop._row(window_with(row_of(name, "1 for 10,000 mesos")), 0))
    assert isinstance(found, player_shop.PlayerShopRow) and (found.name, found.category, found.price) == (name, category, 10_000)
    game = Game(now=NOW)
    market(game.store, name)
    drawn = game.show(shop([{**asdict(found), "place": list(found.place)}], "Seller D"))
    assert [d.text for d in labels(drawn)] == expected


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_a_name_the_table_has_both_ways_stays_unread(font_set, monkeypatch):
    """Criterion 2: when the table has the name with an l and with an I, the line is not read as either, nor as the rule's
    guess ("Blue Inky Hat", which the rule would give alone)."""
    monkeypatch.setattr(items, "known", lambda shown, category=None: shown in ("Blue lnky Hat", "Blue Inky Hat"))
    assert reading(font_set, lambda: player_shop._row_line(drawn("Blue Inky Hat"), *player_shop.FOR_SALE, False)) is None


PARTS = 3  # the names are split into parts, each taking every third name, so that a run with workers spreads them out


@pytest.mark.parametrize("part", range(PARTS))
@pytest.mark.parametrize("font_set", FONT_SETS)
def test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item(font_set, part):
    """Criterion 3: every table name holding an l or an I that the names font can draw, shown as the game shows it in a row
    (whole when it fits, else shortened with "..."), reads either as nothing or as the item the drawn text names; every one
    the capital-I rule alone read is still read, and the names of `MISREAD` are read too. Names with neither letter are not
    touched by the decision. About 10 seconds a font set, in three parts."""
    token = extend._FONT_SET.set(font_set)
    try:
        full = glyphs.Font.load("names")
        names = sorted(n for n in items._index().by_name if ("l" in n or "I" in n) and full.can_draw(n))
        every = [shown for name in names if (shown := shortened(name, SHORTENED_WITHIN[font_set])) is not None]
        assert {shown for shown, _, _ in MISREAD} <= set(every)  # each is swept, in one part or another
        wrong, lost, read = [], [], set()
        for shown in every[part::PARTS]:
            line = drawn(shown)
            text = player_shop._row_line(line, *player_shop.FOR_SALE, False)
            found = items.shown_anywhere(text) if text else None
            raw = player_shop._text((line == player_shop.FOR_SALE[0]).all(axis=-1))
            guess = with_capital_i(raw[0]) if raw else None  # the reading before the table decided
            if found is None:
                if guess and items.shown_anywhere(guess):
                    lost.append(shown)
                continue
            read.add(shown)
            if found != items.shown_anywhere(shown):
                wrong.append((shown, text))
        assert not wrong, wrong[:10]
        assert not lost, lost[:10]
        assert {shown for shown, _, _ in MISREAD} & set(every[part::PARTS]) <= read
    finally:
        extend._FONT_SET.reset(token)
