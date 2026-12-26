"""Made pictures with every kind of panel LeafPeek reads, for the tests of pictures that are sent in parts (`leafpeek.frames.parts`)."""

from __future__ import annotations

from collections.abc import Iterable

import change_channel_screens
import numpy as np

from leafpeek.builtin.descriptions import WHITE
from leafpeek.builtin.gain_messages import GainMessages
from leafpeek.builtin.status_bar import LABELS, StatusBar
from leafpeek.engine.analysis import ReadArea, corner
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from test_descriptions import picture as described
from test_gain_messages import write as write_message
from test_inventory import with_bar as inventory_window
from test_minimap import bar as minimap_bar
from test_player_shop_browser import drawn, row
from test_shop_row_covered import AT, npc
from test_status_bar import exp_on_the_bar, frame_with

SIZE = (1280, 720)  # of the made pictures, with the interface at its normal size
SHOP_AT, INVENTORY_AT, DESCRIPTION_AT, CHANNELS_AT = (400, 60), (1000, 60), (20, 200), (360, 100)
ROWS = (row("Moon Rock", 33333, 18), row("Blue Moon", 1111, 5))
MESSAGES = ("You received EXP (+11)", "You have gained mesos (+1380)")
# The panel of each piece that `scene` can draw, and a value read from it. A description is drawn alone, without the windows under it.
PANELS = {"status_bar": "exp", "gain_messages": "gain_lines", "minimap": "map", "change_channel": "channel_window", "inventory": "inventory", "player_shop": "player_shop", "shop": "shop",
          "descriptions": "descriptions"}
WITH_THE_CHANNELS = ("status_bar", "gain_messages", "minimap", "change_channel")
WITH_A_PLAYER_SHOP = ("status_bar", "gain_messages", "minimap", "inventory", "player_shop")
WITH_AN_NPC_SHOP = ("status_bar", "gain_messages", "minimap", "inventory", "shop")
WITH_A_DESCRIPTION = ("status_bar", "gain_messages", "minimap", "descriptions")


def paste(pixels: np.ndarray, piece: np.ndarray, at: tuple[int, int]) -> None:
    """Puts a piece on the picture, cut where it reaches over an edge."""
    (x, y), (height, width) = at, piece.shape[:2]
    left, top = max(0, -x), max(0, -y)
    part = pixels[y + top:y + height, x + left:x + width]
    part[:] = piece[top:top + part.shape[0], left:left + part.shape[1]]


def scene(shown: Iterable[str], bar: str = "level-41", exp: str | None = None, rows=ROWS, counts=None, messages=MESSAGES, name: str = "Iron Ore", shop_at=SHOP_AT,
          inventory_at=INVENTORY_AT, description_at=DESCRIPTION_AT, channels_at=CHANNELS_AT, size=SIZE) -> np.ndarray:
    """A picture in which these panels are open. `exp` is the bar's EXP text, at level 41, in place of that of `bar`. `messages`: the newest first, each its text, or that
    and how strong it still is."""
    shown = set(shown)
    pixels = np.full((size[1], size[0], 3), 90, np.uint8)
    if "status_bar" in shown:
        pixels = frame_with(bar, *size).pixels.copy() if exp is None else exp_on_the_bar(exp, "crossover", *size)
    if "minimap" in shown:
        paste(pixels, minimap_bar("Victoria Road", "Kerning City")[:24, :330], (0, 0))
    if "change_channel" in shown:
        paste(pixels, change_channel_screens.window(28), channels_at)
    if "inventory" in shown:
        window = inventory_window("middle", (0, 0), {0: "1", 6: "44", 12: "700"} if counts is None else counts)[:276, :194]
        paste(pixels, window, inventory_at)
    if "player_shop" in shown:
        paste(pixels, drawn(*rows)[AT[1]:AT[1] + 400, AT[0]:AT[0] + 512], shop_at)
    if "shop" in shown:
        paste(pixels, npc("Leaf", "Apple")[AT[1]:AT[1] + 376, AT[0]:AT[0] + 461], shop_at)
    if "descriptions" in shown:
        paste(pixels, described((name, WHITE), at=(20, 20))[10:60, 10:300], (description_at[0] - 10, description_at[1] - 10))
    if "gain_messages" in shown and "status_bar" in shown:
        area, place = GainMessages.areas["lines"], GainMessages().locate(pixels)
        part = pixels[place.y + area.y:place.y + area.y + area.height, place.x + area.x:place.x + area.x + area.width]
        for slot, line in enumerate(messages):
            text, strength = (line, 1.0) if isinstance(line, str) else line
            part[:] = write_message(part, slot, text, strength=strength)
    return pixels


READERS = [reader for extension in BUILT_IN_EXTENSIONS for reader in extension.readers]
MARGIN = 8


def places_of(areas: dict[str, ReadArea], picture: tuple[int, int]) -> dict[str, tuple[int, int, int, int]]:
    """The place of each panel that has areas, by the spec's section 6: all its readers' areas, for the status bar its badge too, with a
    margin, cut to the picture. `picture` is the interface's width and height; the places are (left, top, width, height) in it."""
    ends: dict[str, list[tuple[int, int, int, int]]] = {}
    for reader in READERS:
        if (area := areas.get(reader.name)) is not None:
            left, top = corner(area)
            ends.setdefault(reader.panel, []).append((left, top, left + area.width // area.scale, top + area.height // area.scale))
            if reader.name == "level_badge":  # the "LV." picture that the status bar is found by
                x, y = left - StatusBar.areas["level"].x, top - StatusBar.areas["level"].y
                ends[reader.panel].append((x, y, x + LABELS["lv"][2], y + LABELS["lv"][3]))
    places = {}
    for panel, found in ends.items():
        left, top = (max(0, min(each[n] for each in found) - MARGIN) for n in (0, 1))
        right, bottom = (min(picture[n], max(each[n + 2] for each in found) + MARGIN) for n in (0, 1))
        places[panel] = (left, top, right - left, bottom - top)
    return places


def only(pixels: np.ndarray, places: Iterable[tuple[int, int, int, int]]) -> np.ndarray:
    """The picture, black outside these places."""
    black = np.zeros_like(pixels)
    for left, top, width, height in places:
        part = np.s_[top:top + height, left:left + width]
        black[part] = pixels[part]
    return black


def rebuilt(interface: np.ndarray, start: tuple[int, int] | None, size: tuple[int, int]) -> np.ndarray:
    """A full-size picture (its width and height) from its halved one, made in another way than LeafPeek makes it."""
    if start is None:
        return interface
    (down, across), (width, height) = start, size
    rows = np.clip((np.arange(height) - down) // 2, 0, interface.shape[0] - 1)
    columns = np.clip((np.arange(width) - across) // 2, 0, interface.shape[1] - 1)
    return interface[rows][:, columns]
