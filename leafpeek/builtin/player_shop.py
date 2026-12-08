"""A shop another player runs, as a visitor sees it: its title, the seller's name and the visible rows (measured on the owner's
captures capture-20261208-123000 to -123018, Free Market <1>).

The window is found by its coin beside the visitor's mesos and the button to buy, which the player's own shop lacks. Each row has the item's picture with the bundles in stock, its name,
and "N for P mesos". A sold row is greyed and shows no stock. Its text is not smoothed, on one colour, so any other colour in a
line means that the mouse or something else covers it, and the row is not read (None), as in NPC shops (`shop`).

The scroll bar right of the rows says which part of the list is shown: its thumb (the part that moves) at the top of the track
means the list's first row is visible, at the bottom its last row. The thumb is the same size in every shop captured, so it does
not tell the list's length. Anything on the bar but the empty track and one thumb (the pointer, say) leaves both unknown (None).

The value is a `PlayerShop`; plugins receive it as the form the Market Analyzer's spec gives:
`{"title": str | None, "seller": str | None, "rows": [{"name", "id", "category", "count", "per_bundle", "price", "sold", "place"}
or None, ...], "first_row_visible": bool | None, "last_row_visible": bool | None}`. Every row in these shops was 1 per bundle; a larger bundle is read from its "N for" the same way.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin import slots
from leafpeek.builtin.gain_messages import font, with_capital_i
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser
from leafpeek.tables import items

# Everything below is relative to the window's corner (the white line inside its border).
COIN = (110, 132)  # the coin beside the mesos, and the start of their box
BUY = (150, 92)  # part of the button "BUY ITEM"; the player's own shop window, with the same coin, has "OPEN STORE" there
MOST_COVERED = 0.5  # the pointer may cover up to this share of the button, since the player points there to buy
ROWS, PITCH = 6, 40
NAME_TOP, PRICE_BELOW, TEXT_X, TEXT_WIDTH = 161, 17, 42, 161  # a row's name line, its price line that far below, both this wide (a sold row's colour is a column narrower)
SLOT = (5, 159)  # the first row's picture, as the inventory's slots are cut (`slots.count`)
ROW_PLACE = (5, 156, 199, 36)  # the first row: x, y, width, height
TITLE = (10, 16, 494)  # its top, left and width: dark text on white
SELLER = (137, 14, 82)  # its top, left and width: white text on dark blue
LINE = 11  # the font's rows
TRACK = (204, 168, 25, 211)  # the scroll bar between its arrows: x, y, width, height; its thumb is the same width
FOR_SALE, SOLD = ((0, 0, 0), (227, 217, 205)), ((187, 187, 187), (248, 245, 242))  # ink and background, as blue, green, red
PRICE = re.compile(r"(\d+) for (\d{1,3}(?:,\d{3})*) mesos")


@dataclass(frozen=True)
class PlayerShopRow:
    name: str  # whole, even when the game shortens it
    id: int | None  # None when several items have the name
    category: str | None
    count: int  # bundles in stock; 0 when sold
    per_bundle: int
    price: int  # for a bundle
    sold: bool
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window


@dataclass(frozen=True)
class PlayerShop:
    title: str | None
    seller: str | None
    rows: tuple[PlayerShopRow | None, ...]  # the visible rows, top to bottom; None for one that cannot be read for certain
    first_row_visible: bool | None = None  # whether the list's first row is among the visible ones; None when not certain
    last_row_visible: bool | None = None  # the same for its last row


@cache
def _coin() -> Finder:
    return Finder(cv2.imread(str(TEMPLATES / "player-shop.png")))


@cache
def _buttons() -> tuple[np.ndarray, np.ndarray]:
    return cv2.imread(str(TEMPLATES / "player-shop-buy.png")), cv2.imread(str(TEMPLATES / "own-shop-button.png"))


@cache
def _bar() -> tuple[np.ndarray, np.ndarray]:
    """The empty track's one row and the thumb, cut from capture-20261208-123008."""
    return cv2.imread(str(TEMPLATES / "player-shop-track.png")), cv2.imread(str(TEMPLATES / "player-shop-thumb.png"))


def _scrolled(window: np.ndarray) -> int | None:
    """How far down the track the thumb is, 0 at the top, or None unless the track is exactly the empty track and one thumb."""
    left, top, width, height = TRACK
    track = window[top:top + height, left:left + width]
    empty, thumb = _bar()
    if track.shape != (height, width, 3):
        return None
    plain = (track == empty).all(axis=-1).all(axis=-1)  # each line of the track that is empty
    for at in range(height - len(thumb) + 1):
        if (plain[:at].all() and plain[at + len(thumb):].all()
                and (track[at:at + len(thumb)] == thumb).all()):
            return at
    return None


def _visiting(pixels: np.ndarray, x: int, y: int) -> bool:
    """Whether the window at this corner is a visitor's: most of the button to buy is there exactly, and more of it than of the
    own shop's button. So the pointer over the button does not hide the window, as it would if every pixel had to match."""
    buy, own = _buttons()
    part = pixels[y + BUY[1]:y + BUY[1] + buy.shape[0], x + BUY[0]:x + BUY[0] + buy.shape[1]]
    if part.shape != buy.shape:
        return False
    alike, like_own = (part == buy).all(axis=-1).mean(), (part == own).all(axis=-1).mean()
    return bool(alike >= 1 - MOST_COVERED and alike > like_own)


class PlayerShopWindow(PanelDefinition):
    name = "player_shop"
    areas = {"window": AreaSpec(0, 0, 512, 400)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        if from_browser():  # not measured on a browser's pictures yet
            return Reading.none("not_open")
        found = _coin().places(pixels)
        if len(found) != 1 or not _visiting(pixels, x := found[0][0] - COIN[0], y := found[0][1] - COIN[1]):
            return Reading.none("not_open")  # the player's own shop window has the same coin
        return PanelPlace(x, y)


def _text(ink: np.ndarray) -> str | None:
    """The only text with this ink, "" when there is none, or None."""
    if not ink.any():
        return ""
    texts = font().texts(ink[:, int(np.argmax(ink.any(axis=0))):], limit=2)
    return with_capital_i(texts[0]) if len(texts) == 1 else None


def _line(area: np.ndarray, ink_colour: tuple[int, int, int], background: tuple[int, int, int]) -> str | None:
    """The text of a line, "" when it has none, or None when anything but its ink and background is there, or it reaches the end."""
    ink = (area == ink_colour).all(axis=-1)
    if not (ink | (area == background).all(axis=-1)).all() or ink[:, -2:].any():
        return None
    return _text(ink)


def _row(window: np.ndarray, row: int) -> PlayerShopRow | str | None:
    """A row's reading, "" past the last row, or None when it cannot be read for certain."""
    top = NAME_TOP + row * PITCH
    line, below = window[top:top + LINE, TEXT_X:TEXT_X + TEXT_WIDTH], window[top + PRICE_BELOW:top + PRICE_BELOW + LINE, TEXT_X:TEXT_X + TEXT_WIDTH]
    sold = bool((line == SOLD[1]).all(axis=-1).any())
    name, price = _line(line, *(SOLD if sold else FOR_SALE)), _line(below, *(SOLD if sold else FOR_SALE))
    if name == "" and price == "":
        return ""
    found = PRICE.fullmatch(price or "")
    named = items.shown_anywhere(name) if name else None  # several items may share the name: then the row has no ID
    if not found or named is None:
        return None
    full, item = named
    x, y = SLOT[0], SLOT[1] + row * PITCH
    count = 0 if sold else slots.count(window[y:y + slots.SIZE, x:x + slots.SIZE])
    if count is None:
        return None
    left, first, width, height = ROW_PLACE
    return PlayerShopRow(full, item.id if item else None, item.category if item else None, count, int(found[1]),
                         int(found[2].replace(",", "")), sold, (left, first + row * PITCH, width, height))


def read_window(window: np.ndarray) -> PlayerShop:
    rows: list[PlayerShopRow | None] = []
    for row in range(ROWS):
        found = _row(window, row)
        if found == "":
            break
        rows.append(found or None)
    top, left, width = TITLE
    title = _text((window[top:top + LINE, left:left + width] == 0).all(axis=-1)) or None
    top, left, width = SELLER
    seller = _text((window[top:top + LINE, left:left + width] == 255).all(axis=-1)) or None
    if len(rows) < ROWS:  # an empty row: the whole list fits, whatever the scroll bar shows
        return PlayerShop(title, seller, tuple(rows), True, True)
    at = _scrolled(window)
    end = TRACK[3] - len(_bar()[1])
    return PlayerShop(title, seller, tuple(rows), None if at is None else at == 0, None if at is None else at == end)


class PlayerShopReader(Reader):
    name, panel, area, produces = "player_shop", "player_shop", "window", ("player_shop",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        return {"player_shop": Reading.of(read_window(area))}


EXTENSION = Extension("player_shop", panels=[PlayerShopWindow()], readers=[PlayerShopReader()],
                      values=[ValueDefinition("player_shop", announced=False)])
