"""The Market Analyzer's lines fit its card on the overlay at the usual width, in the longest case that can come (work item
2026-12-24-market-analyzer-its-two-lines-on-the-overlay-fit-the-usual-width). The texts go the whole way: the plugin's drawing, the
host's check of it, and the overlay's own layout, with the widths that this system's canvas measures in memory. No window opens."""

from __future__ import annotations

from dataclasses import asdict

import pytest

from leafpeek import platform
from leafpeek.host import overlay_layout as layout
from leafpeek.host.plugins import Drawing
from leafpeek.host.ui_parts import read
from leafpeek.overlay import Text
from leafpeek.plugin import Area, Plugin, Row
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.under_mouse import LETTERS
from test_market_analyzer import Game, row, shop
from test_market_deals import NOW, game_with_opal, placed
from test_market_under_mouse import MANIFEST

CANVAS = platform.drawing_in_memory()
pytestmark = pytest.mark.skipif(CANVAS is None, reason="measures with the Mac's or Windows' font")
LONGEST_NAME = "W" * 12  # the game's names have at most 12 letters
VISITS, LISTINGS = 123_456, 654_321


def on_the_card(items, scale):
    """The texts of the plugin's open card, below its title, as the overlay draws them at text size 1."""
    def measure(text, size, *, face, weight):
        return CANVAS.text_widths([(text, face, weight, size)])[0]

    plugin = Plugin()
    plugin.draw(lambda state: items)
    entry = {"groups": [asdict(one) for one in MANIFEST.groups], **Drawing.of(plugin.drawing(None), MANIFEST.groups).to_json()}
    sizes = layout.Sizes(scale, 1)
    card = layout.make_card("market_analyzer", "Market Analyzer", read(entry)["panel"], layout.Cards(sizes, measure, 0), lambda id: lambda: None)
    assert card.width <= sizes.card_most
    where = layout.Rect(0, 0, card.width, layout.card_height(card, sizes, layout.MOST_LINES, False, False))
    shapes, _ = layout.card_shapes(card, sizes, measure, where, layout.MOST_LINES, False, False, 0, lambda: None, lambda: None, None)
    return [shape.text for shape in shapes if isinstance(shape, Text)]


@pytest.fixture(params=[1, 1.5, 2])
def scale(request):
    return request.param


@pytest.mark.parametrize("good, bad", [(10, 10), (1, 1), (0, 1), (1, 0)])
def test_both_lines_fit_in_the_longest_case(monkeypatch, scale, good, bad):
    game = game_with_opal()
    monkeypatch.setattr(game.store, "counts", lambda: (VISITS, LISTINGS))
    game.area = Area(100, 50, 500, 1000, "", 1)
    rows = placed(*[row("Opal", 500)] * good, *[row("Opal", 1500)] * bad)
    visits, deals = on_the_card(list(game.analyzer.rows(game.state(shop(rows, LONGEST_NAME)), {})), scale)
    assert visits == f"{VISITS} shop visits, {LISTINGS} listings kept"
    assert deals == f"{LONGEST_NAME}'s shop: {good} good and {bad} bad deal{'s' * (bad != 1)}"


def test_the_first_line_fits_without_a_database_too(tmp_path, monkeypatch, scale):
    (tmp_path / "folder").mkdir()
    store, _ = Store.opened(tmp_path / "folder")  # it cannot be opened, so the visits are only in memory
    monkeypatch.setattr(store, "counts", lambda: (VISITS, LISTINGS))
    game = Game(store, now=NOW)
    (line,) = on_the_card(list(game.analyzer.rows(game.state(None), {})), scale)
    game.store.close()
    assert line == f"Until it stops: {VISITS} visits, {LISTINGS} listings"


def test_a_line_of_as_many_letters_as_the_plugin_counts_on_fits(scale):
    assert on_the_card([Row("W" * LETTERS)], scale) == ["W" * LETTERS]
