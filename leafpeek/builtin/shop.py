"""An open NPC shop: the visible rows, the chosen tabs and the player's mesos (found on `sweatbottom-shop`).

The player can move the window, so it is found by its coin. Its text is dark (white in the row selected in the stock) and not smoothed, on one colour, so any other colour in a row means that the mouse, a description or a
dialog covers it, and the row is not read. The exception is the game's own button for recharging throwing stars (found on `auto-session-20261204-105026`).
A cover of the row's own colour (in a browser's pictures, of nearly it) cannot be seen, so each line of a row must also begin where the game begins it (`ROW_PEN`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from functools import cache
from itertools import pairwise

import cv2
import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import pointer, shop_rows, slots
from leafpeek.builtin.gain_messages import font, item_name
from leafpeek.engine.colours import brightness, near, snapped
from leafpeek.engine.find import Finder
from leafpeek.engine.kept import kept
from leafpeek.engine.glyphs import SPACE, TEMPLATES, Font, columns, per_set
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser
from leafpeek.tables import items

# Everything below is relative to the window's corner.
COIN = (341, 64)  # beside the mesos total
TOTAL = (360, 67, 88, 10)  # x, y, width, height of the mesos
STOCK, OWN = 46, 276  # where names begin
ROWS, PITCH, FIRST, WIDTH = 6, 40, 131, 157  # the width to the end of the row's colour
PICTURE = {STOCK: (4, 126), OWN: (234, 126)}  # the first row's slot
INK = 51
WHITE = (255, 255, 255)  # the text of the row selected in the stock; in the player's list, a selected row's text is dark
# Both lines of every row begin at this column of their place, before the first letter's own empty column. Every line read in the real
# pictures does: 7,036 rows of LeafPeek's own capture on the Mac, 192 from Chrome on a Mac, and the five rows kept from Windows (2026-12-22).
ROW_PEN = 1
M_GAP = 5  # the fewest empty columns between a price and the M of "Mesos"; digits are closer together
PLAIN, SELECTED = (227, 217, 205), ((41, 153, 231), (63, 171, 245), (51, 140, 214))  # behind the text, as blue, green, red
BUTTON = 127  # where the black edge of the button "Rech." is in a row; its shadow is 1 pixel before it
BUTTON_COLOURS = ((28, 154, 216), (0, 162, 242))  # the second is under the mouse
TAB_ROW, TABS = 97, {"equip": 261, "use": 311, "setup": 351, "etc": 396}
# In a browser's pictures (`from_browser`) colours are near, not exact. Measured on Chrome's pictures of a doubled interface, halved:
NEAR = 12  # the window's pixels within this of its colours are taken as those colours; 96% of its rows' pixels are within 4
INK_BELOW = 100  # text is told by brightness there: the ink is 51 bright, the backgrounds at least 149 (SELECTED[2])
NEAR_BACKGROUND = 24  # a pixel this near a background colour is background; so is one beside ink, which takes some of the ink's colour
NEAR_COIN = 400  # the coin's mean squared difference per value: 40.9 at most where it is, 1,836 at least anywhere else
ALL, BUY_BACK = 26, 91
CHOSEN, NOT_CHOSEN = (129, 101, 234), (175, 172, 172)
# The part of a row's `slot` cut as the player shop cuts its slots, where the scroll tiers' pictures were measured
# (`items.tier_icons`). The NPC shop draws an item's picture where the inventory does (its 32 x 32 picture is `slot` from 2, 2, as
# `learning.py` cuts it), which is not where the player shop does: a scroll's 18 x 16 fingerprint part is at rows 6-21, columns
# 12-29 of `slot`, 2 pixels lower and 2 to the left of where that cut's fingerprint part is. Exact for Greater (an NPC shop row, auto-session-20261204-105026)
# and Intermediate (inventory slots, capture-20261208-122122); Lesser and Chaos not seen, and a picture elsewhere names nothing.
TIER_CUT = (slice(4, 36), slice(0, 32))
# How many rows at the bottom of a scroll's fingerprint part a count can cover: it is drawn from row 20 of `slot` (`slots.DIGITS_TOP`
# less its outline), and reaches the part's first column, 12, only with two digits or more. In the recordings the rows above never
# change with the count (27 items seen with counts of two digits or more, on 3,923 rows; one row differed, under the pointer).
COUNT_ROWS = 2


@dataclass(frozen=True)
class ShopItem:
    name: str  # the full name, also when the game shortened it and the tables leave one name it can be (`_named`); else as shown
    price: int
    count: int | None = None  # None when the game shows none, as for what a shop always has
    id: int | None = None  # the game's ID; None when several items have the name (docs/game-data.md)
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window, in pixels of the interface


@dataclass(frozen=True)
class Shop:
    """The visible rows, where None is a row that could not be read. Empty rows at the end are left out."""

    stock: tuple[ShopItem | None, ...]
    own: tuple[ShopItem | None, ...]  # what the player can sell
    own_tab: str | None  # "equip", "use", "setup" or "etc"
    buy_back: bool | None  # the left side lists what was sold, not the stock
    mesos: int | None
    # One entry for each row of `stock`, then of `own`. For a row that could not be read: True when something certainly lies over it, False
    # when it is certainly in plain view, None when neither is certain (`shop_rows`). None for every row that was read. Compared, since
    # the game state keeps the older of two equal values.
    covered: tuple[bool | None, ...] = ()


@cache
def _coin() -> Finder:
    return Finder(pictures.read(str(TEMPLATES / "shop.png")))


@per_set
def digits() -> Font:
    return Font.load("mesos")


class ShopWindow(PanelDefinition):
    name = "shop"
    areas = {"window": AreaSpec(0, 0, 461, 376)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _coin().places(pixels)
        if not found and from_browser():
            found = _coin().near(pixels, NEAR_COIN)
        return PanelPlace(found[0][0] - COIN[0], found[0][1] - COIN[1]) if len(found) == 1 else Reading.none("not_open")


@per_set(maxsize=256)
def _text(ink: bytes, width: int) -> str | None:
    """The only text with this ink that begins at `ROW_PEN`, every capital I as l (the font has no I), or None. A text that begins
    elsewhere has lost its beginning under a cover of the row's own colour, which cannot be seen: "500 Mesos" of "24,500 Mesos". The
    rows rarely change, so the last texts are kept."""
    pixels = np.frombuffer(ink, bool).reshape(-1, width)
    texts = font().texts(pixels, start=ROW_PEN, limit=2)
    return texts[0] if len(texts) == 1 and texts[0][0] != " " else None  # spaces could explain what is hidden: "   Elixir"


def _ink(area: np.ndarray) -> np.ndarray:
    """The text's pixels: exactly its colour in the game's own pictures; dark ones in a browser's, where its edges take some of the
    background's colour."""
    return brightness(area) < INK_BELOW if from_browser() else (area == INK).all(axis=-1)


def _free(area: np.ndarray, ink: np.ndarray, *backgrounds: tuple[int, int, int]) -> bool:
    """Whether everything that is not text is one of these backgrounds, so nothing covers the text."""
    if from_browser():
        beside = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        return bool((beside | near(area, backgrounds, NEAR_BACKGROUND)).all())
    return bool((ink | np.any([(area == colour).all(axis=-1) for colour in backgrounds], axis=0)).all())


def _uncovered(area: np.ndarray, ink: np.ndarray) -> bool:
    return _free(area, ink, PLAIN) or _free(area, ink, *SELECTED)


def _line(area: np.ndarray) -> str | None:
    """The text as the font reads it, every capital I as l; "" when there is none, or None when something covers it or it cannot
    be read."""
    ink = _ink(area)
    if not _uncovered(area, ink) or ink[:, -2:].any():  # a text that reaches the end may go on
        return None
    return _text(ink.tobytes(), ink.shape[1]) if ink.any() else ""


def _white_line(area: np.ndarray) -> str | None:
    """The same for white text, which counts only on a selected row's colours. `area` has one more row of pixels above the text and
    one below it: they hold no text, so white in them is something white that reaches into the line (it could make an i an l)."""
    ink = (area == WHITE).all(axis=-1)
    if ink[[0, -1]].any() or ink[:, -2:].any() or not _free(area, ink, *SELECTED):
        return None
    return _text(ink[1:-1].tobytes(), ink.shape[1]) if ink.any() else ""


def _name_line(area: np.ndarray, among: frozenset[str] | None, white: bool = False) -> str | None:
    """A row's name, as `_line` (or `_white_line`), with its capital I's decided by the table of items: each l is tried both ways
    (`gain_messages.item_name`) in the one category of `among` (the chosen tab's on the player's side; any, when None). None when
    the table has several of the readings; a name it has in none is kept with the word-start rule's guess."""
    text = _white_line(area) if white else _line(area)
    return item_name(text, next(iter(among)) if among is not None and len(among) == 1 else None) if text else text


def _rechargeable(line: np.ndarray) -> bool:
    """Whether the row of this name has the button for recharging. The mouse may cover a part of it."""
    if from_browser():  # the column beside the black edge takes some of its colour; two in, the button's own colour comes through
        edge, inside = line[1:9, BUTTON], line[1:9, BUTTON + 2]
        return bool((brightness(edge) < INK_BELOW).all() and any((inside == colour).all() for colour in BUTTON_COLOURS))
    edge, inside = line[1:9, BUTTON], line[1:9, BUTTON + 1]
    return bool((edge == 0).all() and any((inside == colour).all() for colour in BUTTON_COLOURS))


def _price_before_recharge(area: np.ndarray) -> str | None:
    """The price's number, where the game writes the price of recharging over the end of "Mesos". Everything up to the M must be free."""
    ink, letters = _ink(area), font().glyphs
    m = letters["M"]
    for (_, end), (left, _) in pairwise(columns(ink)):
        if left - end < M_GAP:
            continue
        right = left + m.ink.shape[1]
        if not np.array_equal(ink[:, left:right], m.ink) or not _uncovered(area[:, :right], ink[:, :right]):
            return None
        price = _text(ink[:, :left].tobytes(), left)
        return price if price and left - end == letters[price[-1]].after + SPACE + m.before else None
    return None


def slot(window: np.ndarray, side: int, row: int) -> np.ndarray:
    """A row's picture. The count begins at its corner, and the picture itself 2 pixels further."""
    x, y = PICTURE[side]
    return window[y + row * PITCH:y + row * PITCH + 36, x:x + 36]


def _tier_icon(picture: np.ndarray, count: int | None) -> str | None:
    """The fingerprint of the tier's icon a row's `slot` shows. Under a count of two digits or more, which covers the part's last rows,
    the icon whose other rows are exactly the same, or None. Otherwise the part's own fingerprint."""
    cut = picture[TIER_CUT]
    return slots.fingerprint(cut) if count is None or count < 10 else items.icon_above(cut[items.FINGERPRINT][:-COUNT_ROWS])


def _named(shown: str, among: frozenset[str] | None, picture: np.ndarray, count: int | None = None) -> tuple[str, items.Item | None]:
    """The row's name and item. A name the game shortened ("Return Scroll - Nearest To...") is given in full when the tables leave
    one name it can be, of the chosen tab's category on the player's side, else of any: an equipment scroll's tier is told by its
    picture (`picture`, the row's `slot`, with its `count`). Otherwise the shown text and None, as for a name not in the tables."""
    if not shown.endswith("..."):
        item = items.named(shown, among)
        return item.name if item else shown, item  # the table's spelling, which can have a curly apostrophe
    return items.shown_anywhere(shown, _tier_icon(picture, count), among) or (shown, None)


# A row is cut out of the window with everything it is told from: its picture, its lines and the gap round it (`shop_rows.part`). In
# that part its name begins at (TEXT, TOP), and its picture at (0, SLOT_TOP).
TEXT, TOP, SLOT_TOP = STOCK - PICTURE[STOCK][0], -shop_rows.ABOVE, PICTURE[STOCK][1] - FIRST - shop_rows.ABOVE


def _part(x: int, row: int) -> tuple[slice, slice]:
    top = FIRST + row * PITCH
    return np.s_[top + shop_rows.ABOVE:top + shop_rows.BELOW + 1, PICTURE[x][0]:x + WIDTH + 1 + shop_rows.BESIDE]


def _rows(window: np.ndarray, x: int, among: frozenset[str] | None = None, over: np.ndarray | None = None) -> tuple[ShopItem | None, ...]:
    """`over`: where the pointer's hand is over the window (`pointer.hand_over`), or None."""
    return _side(window, x, among, over)[0]


def _side(window: np.ndarray, x: int, among: frozenset[str] | None, over: np.ndarray | None) -> tuple[tuple[ShopItem | None, ...], tuple[bool | None, ...]]:
    """`_rows`, and what `Shop.covered` says of each."""
    found: list[ShopItem | None] = []
    covered: list[bool | None] = []
    for row in range(ROWS):
        part = _part(x, row)
        hand = None if over is None or not over[part].any() else over[part]
        read = _row(window[part], x == STOCK, among, hand)
        if read is None:
            break
        item, its = read
        left, first = PICTURE[x]
        found.append(item and replace(item, place=(left, first + row * PITCH, x + WIDTH - left, 36)))
        covered.append(its)
    return tuple(found), tuple(covered)


@kept(most=48)  # two windows' rows and as many again, 33 KB each
def _row(given: np.ndarray, stock: bool, among: frozenset[str] | None, over: np.ndarray | None) -> tuple[ShopItem | None, bool | None] | None:
    """The row in this part of the window (`_part`), without its place, and what `Shop.covered` says of it; or None where the list has
    ended. `over`: where the pointer's hand is over the part, or None."""
    part = snapped(given, COLOURS, NEAR) if from_browser() else given
    end = TEXT + WIDTH
    line, below = part[TOP:TOP + 11, TEXT:end], part[TOP + 18:TOP + 29, TEXT + 15:end]
    recharge = _rechargeable(line)
    # A line of dark text has no white pixel, so no other row is read differently. A browser's white was never measured.
    white = stock and not from_browser() and bool((line == WHITE).all(axis=-1).any())
    if white:
        line, below = part[TOP - 1:TOP + 12, TEXT:end], part[TOP + 17:TOP + 30, TEXT + 15:end]
    name = _name_line(line[:, :BUTTON - 1] if recharge else line, among, white)
    if name == "":
        return None
    price = re.fullmatch(r"(\d{1,3}(?:,\d{3})*)" + ("" if recharge else " Mesos"), (_price_before_recharge(below) if recharge else _white_line(below) if white else _line(below)) or "")
    if not name or not price:
        return None, _covered(part, given, over)
    inside = np.s_[SLOT_TOP:SLOT_TOP + 36, :36]
    picture = part[inside]
    count = slots.count(picture, hand=None if over is None else over[inside])
    name, item = _named(name, among, picture, count)
    return ShopItem(name, int(price[1].replace(",", "")), count, item.id if item else None), None


NEAR_INK = 16  # in a browser's pictures, the text's dark pixels are at most 8 from its colour (67,523 of them); a dark box's are not near it
COIN_PLACE = (slice(15, 28), slice(0, 13))  # a row's small coin, from the top and left of its name: no text, and not the row's one colour


def _known(part: np.ndarray) -> np.ndarray:
    """Which pixels of a row's `shop_rows.part` have a colour the row itself can have: its text's, its background's, and the coin."""
    area = part[shop_rows.part(TEXT, TOP, WIDTH)]
    selected = bool((part[TOP - 2, TEXT:TEXT + WIDTH] == SELECTED[0]).all(axis=-1).any())
    backgrounds = SELECTED if selected else (PLAIN,)
    if from_browser():  # beside the text, a pixel takes some of its colour; white text was never recorded there, so it is not known
        text = near(area, [(INK, INK, INK)], NEAR_INK)
        known = cv2.dilate(text.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) | near(area, backgrounds, NEAR_BACKGROUND)
    else:
        texts = ((INK, INK, INK), WHITE) if selected else ((INK, INK, INK),)
        known = np.any([(area == colour).all(axis=-1) for colour in (*texts, *backgrounds)], axis=0)
    known[-shop_rows.ABOVE:][COIN_PLACE] = True
    return known


def _covered(part: np.ndarray, given: np.ndarray, over: np.ndarray | None) -> bool | None:
    """What `Shop.covered` says of the row in this part of the window, which could not be read. `given` is the part before its near
    colours were put onto the exact ones."""
    lines = ((0, 0), (18, 15))  # any unknown colour in either leaves the row unread
    return shop_rows.covered(given, (TEXT, TOP, WIDTH), _known(part), lines, lines, (0, SLOT_TOP, TEXT + WIDTH, 36), over)


def _is(tabs: np.ndarray, x: int, colour: tuple[int, int, int]) -> bool:
    """`tabs`: the window's row TAB_ROW alone."""
    return tuple(tabs[0, x].tolist()) == colour


def _own_tab(tabs: np.ndarray) -> str | None:
    chosen = [tab for tab, x in TABS.items() if _is(tabs, x, CHOSEN)]
    others = sum(_is(tabs, x, NOT_CHOSEN) for x in TABS.values())
    return chosen[0] if len(chosen) == 1 and others == len(TABS) - 1 else None


def _buy_back(tabs: np.ndarray) -> bool | None:
    if _is(tabs, BUY_BACK, CHOSEN):
        return True
    return False if _is(tabs, ALL, CHOSEN) else None


def _mesos(window: np.ndarray) -> int | None:
    x, y, width, height = TOTAL
    area = window[y:y + height, x:x + width]
    if from_browser():
        area = snapped(area, COLOURS, NEAR)
    ink = _ink(area)
    if not _free(area, ink, (255, 255, 255)):
        return None
    text = digits().read(ink)
    return int(text.replace(",", "")) if re.fullmatch(r"\d{1,3}(,\d{3})*", text or "") else None


COLOURS = ((INK, INK, INK), PLAIN, *SELECTED, *BUTTON_COLOURS, CHOSEN, NOT_CHOSEN, (0, 0, 0), (255, 255, 255))


class ShopReader(Reader):
    name, panel, area, produces = "shop", "shop", "window", ("shop",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        over = pointer.hand_over(area)
        # A browser's near colours are put onto the exact ones only in the parts read: the row of the tabs here, the rows in `_row`
        tabs = snapped(area[TAB_ROW:TAB_ROW + 1], COLOURS, NEAR) if from_browser() else area[TAB_ROW:TAB_ROW + 1]
        own_tab = _own_tab(tabs)
        # What the player can sell is of the chosen tab's category; the stock may be of any
        (stock, covered), (own, own_covered) = _side(area, STOCK, None, over), _side(area, OWN, items.in_tab(own_tab), over)
        return {"shop": Reading.of(Shop(stock, own, own_tab, _buy_back(tabs), _mesos(area), covered + own_covered))}


EXTENSION = Extension("shop", panels=[ShopWindow()], readers=[ShopReader()], values=[ValueDefinition("shop", announced=False)])
