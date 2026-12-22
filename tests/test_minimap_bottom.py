"""Where the minimap ends below (work item 2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture), on pieces of
the project owner's recordings and browser pictures. Each piece begins at the picture's top, 30 columns left of the WORLD button, is
72 columns wide and ends 3 rows below the minimap. It holds no player's name and no chat. In the two from the Free Market the map's
picture is painted grey, since a part of another player's character and of an empty balloon showed there."""

from __future__ import annotations

import pytest

from leafpeek import extend
from leafpeek.builtin import minimap as m
from leafpeek.frames import pictures
from test_windows_fonts import FIXTURES as WINDOWS

HERE = WINDOWS.parent / "minimap-frame"
# Each piece: the minimap's state, and its lower edge in rows from the top of the game.
OWN = {
    "perion-dungeon-entrance.png": ("full", 226),
    "free-market-1.png": ("full", 150),
    "free-market-1-compact.png": ("compact", 106),
    "bar-henesys.png": ("minimized", 20),
}
FROM_CHROME = {
    "chrome-mac-kerning-city.png": ("full", 218),
    "chrome-windows-compact.png": ("compact", 110),
}


def piece(name):
    return pictures.read(str(HERE / name))


@pytest.mark.parametrize("name", [*OWN, *FROM_CHROME])
def test_each_piece_holds_one_button_and_its_state(name):
    pixels = piece(name)
    shown, bottom = {**OWN, **FROM_CHROME}[name]
    assert pixels.shape == (bottom + 3, 72, 3)
    with extend._reading_as(name in FROM_CHROME):
        (x, y), = m._places(pixels)
        assert x == 30 and m.state(pixels, x, y) == shown
