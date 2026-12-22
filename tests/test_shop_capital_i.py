"""NPC-shop rows whose item name the word-start rule for capital I's (`gain_messages.with_capital_i`) gets wrong: the names font
has no capital I, so the row's name is decided by the item table, each l tried both ways (`gain_messages.item_name`), on the
player's side among the chosen tab's category. Rows are drawn with the names font, as `tests/test_shop.py` draws them."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import descriptions, shop
from leafpeek.engine import glyphs
from leafpeek.engine.analysis import ReadArea
from leafpeek.extend import Reading
from leafpeek.tables import items

FONT_SETS = ["crossover", "windows"]
LAST = {"crossover": 153, "windows": 152}  # the last column of ink in a row: crossover's "Dagger Attack Scroll: Grea..." ends there
MISREAD = [("Blue One-lined T-Shirt", "Blue One-lined T-Shirt", "equip"),
           ("Return Scroll to El Nath", "Return Scroll to El Nath", "use"),
           ("Orange Hard-Rimmed Gl...", "Orange Hard-Rimmed Glasses", "equip")]
NO_PICTURE = np.zeros((36, 36, 3), np.uint8)


@pytest.fixture(params=FONT_SETS)
def font_set(request):
    glyphs.clear_caches()
    token = extend._FONT_SET.set(request.param)
    yield request.param
    extend._FONT_SET.reset(token)
    glyphs.clear_caches()


def window_of(texts, side=shop.OWN):
    """A shop window, empty but for up to six rows with these names at 10 mesos, the capital I drawn as the game draws it."""
    letters = glyphs.Font.load("names")
    window = np.empty((376, 461, 3), np.uint8)
    window[:] = shop.PLAIN
    for row, text in enumerate(texts):
        top = shop.FIRST + row * shop.PITCH
        window[top:top + 11, side:side + shop.WIDTH][letters.draw(text, shop.WIDTH, start=shop.ROW_PEN)] = shop.INK
        window[top + 18:top + 29, side + 15:side + shop.WIDTH][letters.draw("10 Mesos", shop.WIDTH - 15, start=shop.ROW_PEN)] = shop.INK
    return window


@pytest.mark.parametrize("shown, full, tab", MISREAD)
@pytest.mark.parametrize("known_tab", [True, False])
def test_a_name_the_word_start_rule_gets_wrong_is_read(font_set, shown, full, tab, known_tab):
    item = items.named(full)
    assert item is not None and item.id is not None
    row, = shop._rows(window_of([shown]), shop.OWN, items.in_tab(tab) if known_tab else None)
    assert row is not None and (row.name, row.id, row.price) == (full, item.id, 10)


def test_a_name_the_table_has_both_ways_stays_unread(font_set, monkeypatch):
    monkeypatch.setattr(items, "known", lambda shown, category=None: shown in ("Blue lnky Hat", "Blue Inky Hat"))
    assert shop._rows(window_of(["Blue Inky Hat"]), shop.OWN) == (None,)


def test_the_chosen_tab_settles_a_name_that_two_categories_spell_differently(font_set, monkeypatch):
    monkeypatch.setattr(items, "known", lambda shown, category=None: (shown, category) in {
        ("Blue lnky Hat", "Etc"), ("Blue Inky Hat", "Equip"), ("Blue lnky Hat", None), ("Blue Inky Hat", None)})
    for tab, expected in (("etc", "Blue lnky Hat"), ("equip", "Blue Inky Hat")):
        row, = shop._rows(window_of(["Blue Inky Hat"]), shop.OWN, items.in_tab(tab))
        assert row is not None and row.name == expected


def test_a_name_the_table_lacks_is_kept_with_the_rule_s_guess(font_set):
    row, = shop._rows(window_of(["Imaginary Ink"]), shop.OWN, items.in_tab("etc"))
    assert row is not None and (row.name, row.id) == ("Imaginary Ink", None)


def test_the_unread_row_under_the_mouse_gives_its_name_for_learning_letters(font_set):
    """`descriptions._row_text` reads the name line of a row whose price is covered, with its capital I's decided the same way."""
    window = window_of(["Return Scroll to El Nath"])
    window[shop.FIRST + 18:shop.FIRST + 29, shop.OWN + 20:shop.OWN + 60] = 0  # something over the price
    own = shop._rows(window, shop.OWN, items.in_tab("use"))
    assert own == (None,)
    readings = {"shop": Reading.of(shop.Shop((), own, "use", False, None))}
    areas = {"shop": ReadArea(0, 0, window.shape[1], window.shape[0], "")}
    assert descriptions._row_text(window, readings, areas, shop.OWN + 10, shop.FIRST + 4) == ["Return Scroll to El Nath"]


def test_every_drawn_name_with_an_l_or_an_i_reads_as_itself(font_set):
    """Every table name holding an l or an I that the names font can draw, shown as the game shows it (whole when it fits, else
    shortened), on the shop's side and in its own tab: the row has the name and item that the drawn text has in the tables."""
    letters = glyphs.Font.load("names")

    def fits(text):
        return np.flatnonzero(letters.draw(text, 600, start=shop.ROW_PEN).any(axis=0))[-1] <= LAST[font_set]

    shown: dict[str | None, set[str]] = {}
    for name, found in items._index().by_name.items():
        if not ("l" in name or "I" in name) or not letters.can_draw(name):
            continue
        text = name if fits(name) else next(t for end in range(len(name) - 1, 0, -1) if fits(t := name[:end] + "..."))
        for tab in (None, *(tab for tab in ("equip", "use", "setup", "etc") if any(i.category in items.TABS[tab] for i in found))):
            shown.setdefault(tab, set()).add(text)
    wrong = []
    for tab, texts in shown.items():
        among, rows = items.in_tab(tab), sorted(texts)
        for at in range(0, len(rows), shop.ROWS):
            part = rows[at:at + shop.ROWS]
            for text, row in zip(part, shop._rows(window_of(part), shop.OWN, among), strict=True):
                full, item = shop._named(text, among, NO_PICTURE)
                if row is None or (row.name, row.id) != (full, item.id if item else None):
                    wrong.append((tab, text, row))
    assert len(shown[None]) > 2500 and not wrong, wrong[:10]
