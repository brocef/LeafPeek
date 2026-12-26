"""Which parts of a picture of the game may be shown to somebody else, and which hold other players' names (docs/design.md, section 12.5, "A picture for somebody else").

It is a list of what may be shown, not of what must be hidden: everything else is covered, so a name that nobody thought of is covered too. `WITHHELD`
(leafpeek/host/readings_file.py) holds the same rule for text. The panels are looked for in the picture itself, not taken from what the engine read: its places can be of the
picture before, and it leaves out what no plugin needs. **Where it is not sure, it covers.** A part that could have been shown is a small loss, and a name that stays is not.

Of each panel only the pieces are shown whose own pixels prove that nothing lies over them (`leafpeek.host.plain_view`). What is said to be `hidden` is for the player's frame, which shows the
rest of the picture: the names whose place LeafPeek knows.

All numbers are pixels of the interface, as x, y, width and height from the panel's place."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import cache

import cv2
import numpy as np

from leafpeek import extend
from leafpeek.builtin import descriptions, player_shop, shop, status_bar
from leafpeek.engine import analysis
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.extend import PanelPlace, Reading
from leafpeek.frames import pictures
from leafpeek.host import plain_view

Rect = tuple[int, int, int, int]

COVER = (120, 120, 120)  # the one colour of all that is covered: no text, no empty slot and no description's box has it
SHOP_ROWS, SHOP_COIN = (5, 154, 224, 242), (110, 132, 14, 18)  # the rows with their scroll bar, from its upper arrow on; and the coin, by which the window is found
# Where in each window no name of its own stands. What is shown of these places are the pieces in plain view.
SHOWN: Mapping[str, tuple[Rect, ...]] = {
    # The badge, by which the bar and the double size are found; the level; the job; HP, MP and EXP with their labels
    "status_bar": ((0, 0, 27, 13), (33, 0, 34, 13), (67, -6, 128, 11), (207, -7, 107, 12), (316, -7, 109, 12), (428, -7, 129, 12)),
    "player_shop": (SHOP_COIN, SHOP_ROWS),
    "shop": ((0, 0, 461, 376),),
    "inventory": ((0, 0, 174, 276), (180, 44, 14, 206)),
}
# See-through, or drawn on the scene, where players' names stand: nothing of them is shown, unless the player adds it. The window "Change Channel" has no names, and nobody
# has asked for it in a picture yet.
NOT_SHOWN = frozenset({"descriptions", "gain_messages", "minimap", "change_channel"})

# The window of a player's shop is 523 columns wide and 406 rows high: measured on 180 different shops, 251 of Chrome's pictures from Windows and 173 of the owner's own captures on both
# systems, at six places on the screen. In all of them the column before it, the one after it, and the row above and below differ from shop to shop, and its own edges do not. MARGIN more is
# covered, since a browser mixes neighbours' colours.
SHOP_WINDOW, MARGIN = (0, 0, 523, 406), 4
CHARACTER_NAME = (67, 6, 130, 15)  # its letters are in rows 8 to 18. The job's part, which is shown, ends above it, and the level's beside it

# The shop's coin is looked for more loosely to cover than to read (`player_shop.NEAR_COIN`), since from a Mac at normal size the shop does not read, and its names are there all the same. The mean
# squared difference per value was at most 234 where the coin was (59 captures, each sent as Chrome does from both systems at the four starts), and at least 2,615 elsewhere. Only the coin of
# the game's own shop is like it (414 to 522 there): one that is more like that shop's (`shop.png`) is left out.
ANY_COIN = 1000
# A second mark tells that the window is a shop's, before any of it is shown: another window can have the same coin. The better arrow of the scroll bar was at most 77 off in 631 pictures of a
# player's shop. Of the six tabs of the game's shop, at least five had one of their two colours within 24 in 253 pictures, and all six within 40.
NEAR_ARROW, NEAR_TAB, FEWEST_TABS = 400, 40, 4

# The line with the name of an item's maker stands `descriptions.OWNER` rows above the item's name, in a box that begins as much higher. In 22 of 338 descriptions that Chrome sent from
# Windows it was there, in the columns 75 to 137 of the box. Its whole place is covered, from the top of such a box to the row above the name, as wide as the widest box, unless it is
# certain that no box is there: with the line at least 0.82 of the place had the box's colours (those 22, and 100 made ones sent as Chrome does from both systems at normal size), and
# without it at most 0.29 (316 and 100).
MAKER_ABOVE = descriptions.ABOVE_NAME + descriptions.OWNER
MAKER_MARGIN = 6
MAKER_LOOK, NO_BOX = (4, -34, 216, 18), 0.15  # from the box's left edge and the name's top, clear of the box's border and of the row where a box without the line begins
BOX_HEIGHT = 420  # more than any description has below its name
# So many columns and rows in the box's own colours, without a letter between, are a box. In 825 looks at a window without a description near it, such a strip was found twice; in 208 of 240 with one near, it
# was. One that belongs to no description that was found hides the whole part.
STRIP = 60, 6


@dataclass(frozen=True)
class Showable:
    """Places in the picture's own pixels, cut at its edges. What is in `hidden` is covered last, over everything else."""

    shown: tuple[Rect, ...]
    hidden: tuple[Rect, ...]


def showable(pixels: np.ndarray, font_set: str = "crossover") -> Showable | None:
    """What of this picture of a browser's share may be shown. None when a panel could not be looked for, or when more places look like a description than the game draws: then nothing is
    known of the picture, and nobody should get it."""
    with extend._reading_as(True, font_set):
        panels = analysis.panels_by_name(BUILT_IN_EXTENSIONS)
        decided = analysis.decided_start(pixels, panels[analysis.STATUS_BAR])
        whole = np.ascontiguousarray(decided.pixels).view()
        whole.flags.writeable = False
        places = {name: decided.bar if name == analysis.STATUS_BAR and decided.bar is not None else analysis._locate(panel, whole) for name, panel in panels.items()}
        if any(isinstance(place, Reading) and place.reason == "failed" for place in places.values()):
            return None
        boxes = _descriptions(whole)
        if boxes is None:
            return None
        shown, hidden = [], []
        for name, parts in SHOWN.items():
            if not isinstance(place := places[name], PanelPlace):
                continue
            its = [_moved(one, place.x, place.y) for one in parts]
            if name == analysis.STATUS_BAR or _is_its_window(name, whole, place) and not any(_under_a_box(whole, one, boxes) for one in its):
                shown += plain_view.pieces(whole, name, place)
            else:
                hidden += its
        hidden += [part for box in boxes for part in _maker(whole, box)]
        shops, found = _shops(whole), places["player_shop"]
        if isinstance(found, PanelPlace):  # the same window can be a pixel off by the looser search
            shops = {(x, y) for x, y in shops if max(abs(x - found.x), abs(y - found.y)) > 2}
            hidden += [_moved(part, found.x, found.y) for part in _around(SHOP_WINDOW, SHOWN["player_shop"])]
        hidden += [_moved(part, x, y) for x, y in shops for part in _around(SHOP_WINDOW, ())]
        bar = places[analysis.STATUS_BAR]
        if isinstance(bar, PanelPlace):
            hidden.append(_moved(CHARACTER_NAME, bar.x, bar.y))
    size = (1, 0, 0) if decided.start is None else (2, *decided.start)
    every = [_in_the_picture(part, *size, pixels.shape) for part in hidden]
    if not isinstance(bar, PanelPlace):
        every += _where_the_size_is_not_known(pixels)
    return Showable(tuple(filter(None, (_in_the_picture(part, *size, pixels.shape) for part in shown))), tuple(filter(None, every)))


def _where_the_size_is_not_known(pixels: np.ndarray) -> list[Rect | None]:
    """What is covered without the status bar, by which the interface's size is told: the character's name where the bar usually is, and players' shops, both at either size."""
    x, y = status_bar.expected_place(pixels.shape)
    found = [_in_the_picture(_moved(CHARACTER_NAME, x, y), 1, 0, 0, pixels.shape)]
    if pixels.shape[0] < 1440:
        return found
    for down, across in analysis.STARTS:
        half = analysis._halved(pixels, down, across)
        x, y = status_bar.expected_place(half.shape)
        found += [_in_the_picture(part, 2, down, across, pixels.shape)
                  for part in (_moved(CHARACTER_NAME, x, y), *(_moved(part, *at) for at in _shops(half) for part in _around(SHOP_WINDOW, ())))]
    return found


def _is_its_window(name: str, whole: np.ndarray, place: PanelPlace) -> bool:
    """Whether a second mark says so too, for the two shops, which are found by their coin alone."""
    if name == "player_shop":
        left, width = player_shop.TRACK[0], player_shop.TRACK[2]
        looks = [arrow for pair in player_shop._arrows() for arrow in pair]
        parts = [_piece(whole, (place.x + left, place.y + top, width, player_shop.ARROW)) for top in player_shop.ARROWS]
        return any(part.shape == look.shape and _off(part, look) <= NEAR_ARROW for part in parts for look in looks)
    if name == "shop":
        points = [_piece(whole, (place.x + x, place.y + shop.TAB_ROW, 1, 1)).reshape(-1, 3) for x in (*shop.TABS.values(), shop.ALL, shop.BUY_BACK)]
        return sum(len(one) == 1 and any(int(np.abs(one[0].astype(int) - colour).max()) <= NEAR_TAB for colour in (shop.CHOSEN, shop.NOT_CHOSEN)) for one in points) >= FEWEST_TABS
    return True


@cache
def _coin_pictures() -> tuple[np.ndarray, np.ndarray]:
    return pictures.read(str(TEMPLATES / "player-shop.png")), pictures.read(str(TEMPLATES / "shop.png"))


def _shops(whole: np.ndarray) -> set[tuple[int, int]]:
    """The corner of every window that can be a player's shop: by its coin, or where something lies over that, by both arrows of its scroll bar."""
    return _by_coin(whole) | _by_arrows(whole)


def _by_arrows(whole: np.ndarray) -> set[tuple[int, int]]:
    """Other lists have the same arrows, but not as far apart."""
    (left, _, width, _), (first, second), high = player_shop.TRACK, player_shop.ARROWS, player_shop.ARROW
    if whole.shape[0] < second - first + high or whole.shape[1] < width:
        return set()

    def looks(piece: np.ndarray, which: int) -> np.ndarray:
        """Where the upper or the lower arrow can be, in either colour: by green alone, which takes a third of the time and at most three times the difference."""
        green = cv2.extractChannel(piece, 1)
        return np.min([cv2.matchTemplate(green, np.ascontiguousarray(pair[which][..., 1]), cv2.TM_SQDIFF) / pair[which][..., 1].size for pair in player_shop._arrows()], axis=0) < 3 * NEAR_ARROW

    found = set()
    for y, x in np.argwhere(looks(whole[:whole.shape[0] - second + first], 0) & looks(whole[second - first:], 1)).tolist():
        pieces = whole[y:y + high, x:x + width], whole[y + second - first:y + second - first + high, x:x + width]
        if all(min(_off(piece, pair[n]) for pair in player_shop._arrows()) <= NEAR_ARROW for n, piece in enumerate(pieces)):
            found.add((x - left, y - first))
    return found


def _by_coin(whole: np.ndarray) -> set[tuple[int, int]]:
    coin, other = _coin_pictures()
    if whole.shape[0] < coin.shape[0] or whole.shape[1] < coin.shape[1]:
        return set()
    off = cv2.matchTemplate(whole, coin, cv2.TM_SQDIFF) / coin.size
    found = set()
    for y, x in np.argwhere((off < ANY_COIN) & (off == cv2.erode(off, np.ones((5, 5), np.uint8)))).tolist():
        around = _piece(whole, (x - 3, y - 3, other.shape[1] + 6, other.shape[0] + 6))
        as_other = cv2.matchTemplate(np.ascontiguousarray(around), other, cv2.TM_SQDIFF).min() / other.size if around.shape[0] >= other.shape[0] and around.shape[1] >= other.shape[1] else np.inf
        if off[y, x] <= as_other:
            found.add((x - player_shop.COIN[0], y - player_shop.COIN[1]))
    return found


@dataclass(frozen=True)
class _Box:
    """A description: its left edge, and the first and the last row in which its name can begin."""

    left: int
    first: int
    last: int


def _descriptions(whole: np.ndarray) -> list[_Box] | None:
    """Every description, by its dot, or by its white line where the dot is not seen. None when the search gives up."""
    dots, lines = descriptions._dots(whole), descriptions._near_line_boxes(whole)
    if lines is None:
        return None
    left, top = descriptions.DOT_AT
    return [_Box(x - left, y - top, y - top) for x, y in dots] + \
           [_Box(x, line - descriptions.LINE.stop, line - descriptions.LINE.start) for x, line in lines if not descriptions._has_its_dot(x, line, dots)]


def _maker(whole: np.ndarray, box: _Box) -> list[Rect]:
    """What is covered for the maker's line of this box."""
    look = _piece(whole, _moved(MAKER_LOOK, box.left, box.first))
    if box.first == box.last and look.size and descriptions._tinted(look, descriptions.NEAR_TINT).mean() < NO_BOX:
        return []
    top = box.first - MAKER_ABOVE
    return [(box.left - MAKER_MARGIN, top, descriptions.WIDEST + 2 * MAKER_MARGIN, box.last - top)]


def _under_a_box(whole: np.ndarray, part: Rect, boxes: Iterable[_Box]) -> bool:
    """Whether a description lies over this part of a window that was not found, whose maker's line would stay."""
    x, y, *_ = part
    piece = _piece(whole, part)
    x, y = max(0, x), max(0, y)
    wide, high = STRIP
    if piece.shape[0] < high or piece.shape[1] < wide:
        return False
    its = descriptions._tinted(piece, descriptions.NEAR_TINT).astype(np.uint8)
    for box in boxes:
        left, right = (max(0, box.left + end - x) for end in (-MAKER_MARGIN, descriptions.WIDEST + MAKER_MARGIN))
        top, bottom = (max(0, end - y) for end in (box.first - MAKER_ABOVE, box.last + BOX_HEIGHT))
        its[top:bottom, left:right] = 0
    return bool(cv2.erode(its, np.ones((high, wide), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0).any())


def _off(part: np.ndarray, look: np.ndarray) -> float:
    return float(((part.astype(int) - look) ** 2).mean())


def _piece(whole: np.ndarray, part: Rect) -> np.ndarray:
    """This part of the picture, as far as it lies in it."""
    x, y, width, height = part
    return whole[max(0, y):max(0, y + height), max(0, x):max(0, x + width)]


def _moved(part: Rect, x: int, y: int) -> Rect:
    return part[0] + x, part[1] + y, part[2], part[3]


def _around(window: Rect, holes: Iterable[Rect]) -> list[Rect]:
    """The window and MARGIN around it, without the holes."""
    x, y, width, height = window
    holes = list(holes)
    left, top, right, bottom = x - MARGIN, y - MARGIN, x + width + MARGIN, y + height + MARGIN
    rows = sorted({top, bottom, *(end for _, at, _, high in holes for end in (at, at + high))})
    parts = []
    for above, below in zip(rows, rows[1:]):
        start = left
        for at, _, wide, _ in sorted(hole for hole in holes if hole[1] <= above and below <= hole[1] + hole[3]):
            parts.append((start, above, at - start, below - above))
            start = at + wide
        parts.append((start, above, right - start, below - above))
    return [part for part in parts if part[2] > 0]


def _in_the_picture(part: Rect, scale: int, down: int, across: int, shape: tuple[int, ...]) -> Rect | None:
    """A part of the interface in the picture's own pixels, cut at its edges; None when nothing of it is in the picture."""
    x, y, width, height = part
    left, top = max(0, scale * x + across), max(0, scale * y + down)
    right, bottom = min(shape[1], scale * (x + width) + across), min(shape[0], scale * (y + height) + down)
    return (left, top, right - left, bottom - top) if right > left and bottom > top else None
