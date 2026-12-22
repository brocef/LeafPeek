"""Each shop row's recorded value and market value beside its deal percent, on the game and on the Market Analyzer's page (work item
2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import sys
from dataclasses import replace

import pytest

from leafpeek.host.overlay_layout import Sizes, game_shapes
from leafpeek.host.ui_parts import check_shape, read_shape
from leafpeek.plugin import Area, Text, Value, shape_message
from leafpeek.plugins.market_analyzer import main, prices
from test_market_analyzer import Game, listed, row, shop

DAY = prices.DAY
NOW = 10_000_000.0
ME = "Hero A"


# How prices are written (criterion 6)

@pytest.mark.parametrize("each, expected", [
    (0.45, "0.45"), (0.001, "<0.01"), (1_050, "1,050"), (99_999, "99,999"), (99_999.4, "99,999"), (99_999.5, "100K"), (100_000, "100K"),
    (1_234_000, "1.23M"), (999_500, "1.00M")])
def test_a_price_beside_a_row_is_whole_below_100_000_and_three_figures_above(each, expected):
    assert prices.brief(each) == expected


# The words beside a row (criteria 1, 4 and 5)

@pytest.mark.parametrize("each, market, bundled, expected", [
    (1_050, 1_190, False, ("1,050, market 1,190", "market 1,190")),
    (1_050_000, 1_200_000, False, ("1.05M, market 1.20M", "market 1.20M")),
    (299_999 / 700, 435, True, ("429 each, market 435", "market 435 each")),
    (1_050, None, False, ("1,050, market ?",)),
    (299_999 / 700, None, True, ("429 each, market ?",))])
def test_the_words_of_the_two_values_the_fullest_first(each, market, bundled, expected):
    assert prices.value_words(each, market, bundled) == expected


# How wide the texts are (criterion 10)

FIGURES = ["0.45", "7", "88.88", "999", "1,050", "1,190", "88,888", "99,999", "100K", "888K", "1.05M", "1.20M", "88.8M", "888M", "1.23B", "<0.01"]
EACH = ("", " each")
VALUES = [f"{a}{e}, market {b}" for a in FIGURES for e in EACH for b in FIGURES + ["?"]] + [f"market {b}{e}" for b in FIGURES for e in EACH]
OWN = [f"yours {a}{e}{age}" for a in FIGURES + ["900-1,200", "1,050,000", "900,000-1,200,000"] for e in EACH for age in ("", ", 3d ago", ", 13d ago")]
PERCENTS = [f"{p:+d}%" if p else "0%" for p in range(-100, 1100)]


def boxes(texts, measure):
    """The box the overlay draws behind each text, as the host turns a plugin's `Text` into a label."""
    shapes = [read_shape(check_shape(shape_message(text))) for text in texts]
    return [game_shapes([shape], Sizes(1, 1), None, measure)[0] for shape in shapes]


@pytest.mark.skipif(sys.platform != "darwin", reason="the Mac's own font measures")
@pytest.mark.parametrize("size", [6, 10, 13.2, 15, 20, 25, 50])
def test_no_text_is_wider_than_the_plugin_counts(size):
    """`size` is the text's, for text sizes 0.6 to 2.5 and the interface at 1 and 2."""
    from leafpeek.platform.mac.overlay import measure as appkit

    def measure(text, size, face, weight):
        return appkit(text, face, weight, size)

    for percent, texts in ((True, PERCENTS), (False, VALUES + OWN)):
        drawn = boxes([Text(0, 0, text, "#000000", size, background="#ffffff") for text in texts], measure)
        assert [t for t, box in zip(texts, drawn) if box.width > main.wide(t, percent) * size or box.height > main.TALL * size + 1e-9] == []


# On the game

def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def placed(*rows):
    """Rows one under another, as the shop window places them (40 pixels apart from y 156)."""
    return [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]


def market(game, name="Opal", each=1000, when=NOW - 100):
    """Three other shops listed an item at a price, which is then its market value."""
    for seller in ("Seller E", "Seller F", "Seller G"):
        listed(game.store, seller, name, each, when)


def game_with(*own_rows, days=0, prices_of=(("Opal", 1000),)):
    """A game with the shop window's area, in which the player's own shop listed `own_rows` `days` days ago and three shops list each item."""
    game = Game(now=NOW - days * DAY - 200)
    game.area = Area(100, 50, 512, 400, "", 1)
    if own_rows:
        for _ in range(3):
            game.show(shop(list(own_rows), ME, top=True), player=ME)
        game.show(None, 3)
        game.show(None)
    game.now = NOW
    for name, each in prices_of:
        market(game, name, each)
    return game


def test_the_own_price_begins_right_of_the_percent_s_box():
    game = game_with(row("Opal", 1050))
    percent, own = labels(game.show(shop(placed(row("Opal", 880)), "Seller D"), settings={"show_values": False}))
    assert percent.text == "-12%" and own.x >= percent.x + main.wide("-12%", True) * 10


def drawn_at(game, *rows, text_size=1.0, seller="Seller D", player=None, descriptions=None, **settings):
    """What one picture of a shop with these rows draws, at a text size of the player's. `descriptions` is (area, descriptions)."""
    state = replace(game.state(shop(placed(*rows), seller), player=player), text_size=text_size)
    if descriptions is not None:
        area, found = descriptions
        state = replace(state, values={**state.values, "descriptions": Value(found, game.now, True)}, areas={**state.areas, "descriptions": area})
    return list(game.analyzer.rows(state, settings))


def told(drawn):
    return [d.text for d in labels(drawn)]


@pytest.mark.parametrize("text_size, name, expected", [
    (1, "Opal", [("-12%", 339, 218), ("yours 1,050", 385.2, 218)]), (1, "Garnet", [("-12%", 339, 258)]), (1, "Topaz", [("yours 77", 339, 298)]),
    (1, "Ruby", []), (2.5, "Opal", [("-12%", 339, 209)]), (2.5, "Garnet", [("-12%", 339, 249)]), (2.5, "Topaz", [("yours 77", 339, 289)]), (2.5, "Ruby", [])])
def test_where_the_percent_and_the_own_price_stand_without_the_values(text_size, name, expected):
    """A percent and an own price, each alone, and neither."""
    game = game_with(row("Opal", 1050), row("Topaz", 77), prices_of=(("Opal", 1000), ("Garnet", 1000)))
    names = ["Opal", "Garnet", "Topaz", "Ruby"]
    drawn = labels(drawn_at(game, *(row(n, 880) for n in names), text_size=text_size, show_values=False))
    here = [d for d in drawn if (d.y - 200) // 40 == names.index(name)]
    assert [(d.text, d.x, d.y, d.size) for d in here] == [(text, pytest.approx(x), pytest.approx(y), 10 * text_size) for text, x, y in expected]
