"""Which pieces of LeafPeek's panels lie in plain view, each told by its own pixels (docs/design.md, section 12.5, "A picture for somebody else").

A window that lies over a panel can hold another player's name, and LeafPeek does not find every window. So nothing here asks what lies over a piece. **A piece counts only when its own pixels
prove that nothing does:**

- a slot, and a row of a shop: the whole light gap all round it, its own edges just inside that gap, and in a row nothing but text on the row's own colour, on its two lines
- the chosen slot: the lines of its blue frame, a light, a blue and a dark one
- the box with the mesos: its dark border all round, and a number that reads
- a coin, an arrow, the scroll bar's handle, the title, the status bar's labels: every pixel is that of LeafPeek's own picture of it
- a tab: a few pixels of one colour, which can hold no letter
- the status bar's level, job and numbers, which have no border: they read, and all beside the letters is the bar in the colour of its row

What is larger than a slot or a row has to cross its border. What is smaller, and lies wholly inside, cannot be told from an item's picture in a slot, and in a row only by its colours and its place.

What cannot be proven is left out, also where only the mouse lies over it, and where the picture's edge cuts it. All places are x, y, width and height in pixels of the interface."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin import inventory, player_shop, shop, shop_rows, slots, status_bar
from leafpeek.engine import colours
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import PanelPlace, Reader
from leafpeek.frames import pictures

Rect = tuple[int, int, int, int]
Colour = tuple[int, int, int]

# How far a pixel may be from the colour that the game draws there: in brightness, which a browser sends for every pixel, and in the channel that is farthest off, which takes some of its
# neighbours' colour.
LIGHT, CHANNEL = 5, 40
# A window, a box or a name's plate that comes into a piece from outside breaks its border at a corner, or over its own whole width or height, and a name without a plate by at least one letter.
# What breaks a border over fewer pixels than the lowest letters have, away from the corners, is a picture: an item's, or a finger of the mouse's hand.
BREAK = 4
TEXT_HIGH = 11  # a line of text


def pieces(whole: np.ndarray, name: str, place: PanelPlace) -> list[Rect]:
    """Every piece in plain view of this panel, which was found here in a browser's picture of the interface at its normal size."""
    return [(x + place.x, y + place.y, width, height) for x, y, width, height in PIECES[name](_Panel(whole, place.x, place.y))]


class _Panel:
    """The picture, asked by places in one panel."""

    def __init__(self, whole: np.ndarray, x: int, y: int) -> None:
        self._whole, self._x, self._y = whole, x, y

    def cut(self, part: Rect) -> np.ndarray | None:
        """This part of the panel; None when not all of it is in the picture."""
        x, y, width, height = part
        x, y = x + self._x, y + self._y
        if x < 0 or y < 0 or x + width > self._whole.shape[1] or y + height > self._whole.shape[0]:
            return None
        return self._whole[y:y + height, x:x + width]

    def has(self, part: Rect, *its: Colour, channel: int = CHANNEL) -> bool:
        """Whether every pixel of this part is there and has one of these colours."""
        area = self.cut(part)
        return area is not None and bool(near(area, *its, channel=channel).all())

    def closed(self, line: Rect, *its: Colour, channel: int = CHANNEL) -> bool:
        """Whether this line has only these colours, but for one break of at most BREAK pixels away from its ends: there a large item's own picture reaches over it. When it is more than one pixel
        wide, the breaks in all of its width count together."""
        area = self.cut(line)
        return area is not None and _one_break((~near(area, *its, channel=channel)).any(axis=0 if line[3] < line[2] else 1))

    def edged(self, part: Rect) -> bool:
        """Whether a slot itself begins just inside this part's edges, with its own dark line above and on the left, and its ground on the right and below. A window with the gap's own colour could
        else lie over all of it. On the left the count of the item can stand over the line, and below the item's shadow. A wide item's picture may reach over more of a side than BREAK, but then
        nothing there is as light as the gap."""
        x, y, width, height = part
        its = *SLOT_LINE, slots.EMPTY
        return self._side((x, y, width, 1), *SLOT_LINE) and self._side((x, y, 1, height), *SLOT_LINE, count=True) and \
            self._side((x + width - 1, y, 1, height), *its) and self._side((x, y + height - 1, width, 1), *its)

    def _side(self, line: Rect, *its: Colour, count: bool = False) -> bool:
        """`count`: from the row COUNT_FROM on the count's dark outline can stand on this line."""
        area = self.cut(line)
        if area is None:
            return False
        broken = ~(near(area, *its) | slots.shadow(area, slots.EMPTY, slots.NEAR_SHADOW)).reshape(-1)
        light = status_bar.brightness(area).reshape(-1) > LIGHTER
        if count:
            broken[COUNT_FROM:] &= light[COUNT_FROM:]
        return _one_break(broken) or not bool(broken[0] or broken[-1] or light[broken].any())

    def like(self, part: Rect, *looks: np.ndarray) -> bool:
        """Whether this part is one of these pictures, pixel for pixel."""
        area = self.cut(part)
        return area is not None and any(area.shape == look.shape and bool(_alike(area, look).all()) for look in looks)


def _one_break(broken: np.ndarray) -> bool:
    at = np.flatnonzero(broken)
    return not len(at) or bool(at[0] > 0 and at[-1] < len(broken) - 1 and at[-1] - at[0] < BREAK)


def near(area: np.ndarray, *its: Colour, light: float = LIGHT, channel: int = CHANNEL) -> np.ndarray:
    """Which pixels have one of these colours."""
    found = np.zeros(area.shape[:2], bool)
    for colour in its:
        found |= colours.within(area, colour, channel) & (colours.light_off(area, colour) <= light)
    return found


def _alike(area: np.ndarray, look: np.ndarray, light: float = 8, channel: int = 160) -> np.ndarray:
    off = area.astype(np.int16) - look
    return (np.abs(off).max(axis=-1) <= channel) & (np.min([np.abs(off @ weights) for weights in colours.SENDERS], axis=0) <= light)


@cache
def _picture(name: str) -> np.ndarray:
    return pictures.read(str(TEMPLATES / f"{name}.png"))


# --- The inventory ---

GAP = slots.FRAME  # between the slots, and between the rows of a shop
# How far the gap may be from its colour, in the channel farthest off. As far as CHANNEL a pale ink, such as a light cream, would pass for the gap, and a name in it would break nothing.
GAP_CHANNEL = 20
SLOT_LINE = (193, 201, 206), (191, 202, 204)
LIGHTER = 236  # the gap is 246 bright, and the slot's ground 222
COUNT_FROM = slots.DIGITS_TOP - 1  # the first row that the count's outline can have
# The blue frame of the chosen slot lies over the gap round it. Its light line is the last row that the slot above has, and its dark one the first of the slot below.
CHOSEN = ((204, 136, 72), (198, 137, 85), (204, 152, 90), (220, 169, 123), (205, 152, 102), (169, 102, 49))
CHOSEN_LIGHT, CHOSEN_DARK = ((218, 170, 124), (234, 203, 174), (212, 168, 129)), ((122, 52, 7), (114, 51, 10), (169, 102, 49), (75, 19, 2))
# Along each side of that frame, the pixels in which all its three lines can be seen: a badge lies over its upper left corner, and the lines of the next side begin at the others. Their
# brightness tells them apart. The colour may be farther off than CHANNEL, since the item and the yellow frame of a slot that the mouse points at touch these lines.
ALONG, CHOSEN_CHANNEL = (8, 23), 90
TAB_COLOURS = (inventory.CHOSEN, *inventory.FLASHING, (187, 187, 187))
# The box with the mesos, in the inventory and in the game's shop: its dark border, and what shows at its round corners
BOX_LINE, BOX_CORNER = ((109, 84, 54), (105, 83, 57), (101, 83, 59)), ((201, 178, 155), (221, 224, 218))


def _inventory(panel: _Panel) -> Iterator[Rect]:
    title = _picture("inventory")
    if panel.like(part := (0, 0, title.shape[1], title.shape[0]), title):
        yield part
    for x in inventory.TABS.values():
        if any(panel.has(part := (x - 2, inventory.TAB_ROW, 5, 1), colour, channel=inventory.NEAR) for colour in TAB_COLOURS):
            yield part
    for row in range(inventory.ROWS):
        for column in range(inventory.COLUMNS):
            x, y = inventory.FIRST[0] + column * inventory.PITCH[0], inventory.FIRST[1] + row * inventory.PITCH[1]
            if _slot(panel, x, y):
                yield x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2
    if _number_box(panel, part := (16, 261, 145, 16), inventory.TOTAL):
        yield part
    bar = inventory.InventoryWindow.areas["scroll_bar"]
    blue, grey, handle = inventory._bar()
    for n, down in enumerate(inventory.ARROWS):
        if panel.like(part := (bar.x, bar.y + down, bar.width, inventory.ARROW), *(one[n * inventory.ARROW:(n + 1) * inventory.ARROW] for one in (blue, grey))):
            yield part
    for down in range(inventory.ARROW, inventory.ARROWS[1] - len(handle) + 1):
        if panel.like(part := (bar.x, bar.y + down, bar.width, len(handle)), handle):
            yield part


def _slot(panel: _Panel, x: int, y: int) -> bool:
    """Whether all the gap between this slot and those beside it is in plain view, and the slot begins inside it; or the line round it belongs to the frame of the chosen slot."""
    size = slots.SIZE
    above, below, left, right = (x - 1, y - 1, size + 2, 1), (x - 1, y + size, size + 2, 1), (x - 1, y, 1, size), (x + size, y, 1, size)
    if all(panel.has(side, *CHOSEN) for side in (above, below, left, right)):
        return _chosen_frame(panel, x, y)
    if not panel.edged((x, y, size, size)):
        return False
    across, down = inventory.PITCH[0] - size, inventory.PITCH[1] - size
    for frame, first, way in ((CHOSEN_DARK, -1, -1), (CHOSEN_LIGHT, size, 1)):  # above and on the left; below and on the right
        rows, columns = ([first + way * out for out in range(wide)] for wide in (down, across))
        if not _gap(panel, [(x - 1, y + row, size + 2, 1) for row in rows], frame) or not _gap(panel, [(x + column, y, 1, size) for column in columns], frame):
            return False
    return True


def _gap(panel: _Panel, lines: list[Rect], frame: tuple[Colour, ...]) -> bool:
    """Whether the gap on one side of a slot is closed: all its lines, from the slot outwards, with their breaks counted together. One line can fall between two letters of a name without a plate; the
    whole gap is wider than what is between them. When the slot there is the chosen one, two lines of its `frame` lie over the last two."""
    areas = [panel.cut(line) for line in lines]
    if any(area is None for area in areas):
        return False
    plain = [~near(area, GAP, channel=GAP_CHANNEL).reshape(-1) for area in areas]
    beside = [*plain[:-2], ~near(areas[-2], *frame).reshape(-1), ~near(areas[-1], *CHOSEN).reshape(-1)]
    return any(_one_break(np.any(broken, axis=0)) for broken in (plain, beside))


def _chosen_frame(panel: _Panel, x: int, y: int) -> bool:
    """Whether the blue line round this slot is the middle one of the chosen slot's frame: on every side a light line lies before it, above or on the left, and a dark one after it. Blue alone proves
    nothing, since the game's dialogs have a ground of that blue in which a whole slot has room. The dark line below is not asked for: the yellow frame of the slot there lies over it."""
    size, (first, long) = slots.SIZE, ALONG

    def lines(its: tuple[Colour, ...], rows: tuple[int, ...], columns: tuple[int, ...]) -> bool:
        parts = *((x + first, y + row, long, 1) for row in rows), *((x + column, y + first, 1, long) for column in columns)
        return all(panel.has(part, *its, channel=CHOSEN_CHANNEL) for part in parts)

    return lines(CHOSEN_LIGHT, (-2, size - 1), (-2, size - 1)) and lines(CHOSEN_DARK, (0,), (0, size + 1))


def _number_box(panel: _Panel, part: Rect, number: Rect) -> bool:
    """A white box with a dark border, and in it nothing but a number at its place."""
    x, y, width, height = part
    right, bottom = x + width - 1, y + height - 1
    sides = (x + 1, y, width - 2, 1), (x + 1, bottom, width - 2, 1), (x, y + 1, 1, height - 2), (right, y + 1, 1, height - 2)
    corners = (x, y), (right, y), (x, bottom), (right, bottom)
    if not all(panel.has(side, *BOX_LINE) for side in sides) or not all(panel.has((*corner, 1, 1), *BOX_CORNER) for corner in corners):
        return False
    inside = panel.cut((x + 1, y + 1, width - 2, height - 2))
    other = ~near(inside, (255, 255, 255))
    left, top, wide, high = number
    its = np.s_[top - y - 1:top - y - 1 + high, left - x - 1:left - x - 1 + wide]
    ink = near(inside[its], (0, 0, 0), (shop.INK,) * 3)
    other[its] &= ~ink
    return not other.any() and shop.digits().read(ink) is not None


# --- The two shops, whose rows are drawn alike ---

ROW_HIGH, SLOT_WIDE, TEXT_LEFT, TEXT_WIDE = 35, 35, 37, 162  # of a row: the item's picture, and the box with its text beside it, from the row's corner
SOLD_GAP = (253, 253, 252)  # the light line above a sold row, left of it, and between its picture and its text
NAME_LINE, NPC_PRICE_BELOW, TEXT_FROM = 5, 18, 2  # the first row of the name, how far below it the game's shop has the price, and the first column in which a letter was seen
DIVIDER, DIVIDER_COLOUR = 17, (255, 255, 253)  # the row of the thin line between the two lines of text
GAP_LEFT, GAP_RIGHT = 3, 5  # how many columns of the gap's colour stand beside a row
NPC_COIN = (42, 20, 13, 13)  # the small coin in the text of a row of the game's shop


def _row(panel: _Panel, x: int, y: int, ink: Colour, npc: bool = False) -> bool:
    """Whether the gap all round the row and between its picture and its text is there, the row's own edges stand inside it, and nothing but text on the row's own colour is in the box."""
    wide, down, text = TEXT_LEFT + TEXT_WIDE + 2, ROW_HIGH + 2, (x + TEXT_LEFT, y, TEXT_WIDE, ROW_HIGH)
    outside = (x - 1, y - 2, wide, 1), (x - 1, y + ROW_HIGH, wide, 2), (x - GAP_LEFT, y - 1, GAP_LEFT - 1, down), (x + TEXT_LEFT + TEXT_WIDE, y - 1, GAP_RIGHT, down)
    if not all(panel.closed(line, GAP, channel=GAP_CHANNEL) for line in outside):
        return False
    if all(panel.closed(line, GAP, channel=GAP_CHANNEL) for line in ((x - 1, y - 1, wide, 1), (x - GAP_LEFT, y - 1, GAP_LEFT, down), (x + SLOT_WIDE, y - 1, 2, down))):
        looks = ((ink,), (shop.PLAIN,)), (((shop.INK,) * 3, shop.WHITE), shop.SELECTED)
        return panel.edged((x, y, SLOT_WIDE, ROW_HIGH)) and any(_only_text(panel.cut(text), *its, npc) for its in looks)
    # A sold row is as light as the gap. Its text's box has a darker line on the right and at the bottom, and its slot at the bottom.
    left, top, width, height = text
    light = (x - 1, y - 1, wide - 2, 1), (x - 1, y - 1, 1, down - 2), (x + SLOT_WIDE, y - 1, 2, down - 2)
    dark = (left + width - 1, top, 1, height), (left, top + height - 1, width, 1)
    return all(panel.closed(line, SOLD_GAP) for line in light) and all(panel.has(line, shop.PLAIN) for line in dark) and \
        panel.closed((x + 1, y + ROW_HIGH - 1, SLOT_WIDE - 1, 1), slots.EMPTY) and _only_text(panel.cut((left, top, width - 1, height - 1)), player_shop.SOLD[:1], player_shop.SOLD[1:], npc)


def _only_text(area: np.ndarray, ink: Iterable[Colour], ground: Iterable[Colour], npc: bool) -> bool:
    """Whether the box has the row's own colour everywhere, but for letters on its two lines."""
    known = near(area, *ground)
    for top in (NAME_LINE, NAME_LINE + (NPC_PRICE_BELOW if npc else player_shop.PRICE_BELOW)):
        line = np.s_[top:top + shop_rows.LINE, TEXT_FROM:]
        known[line] |= near(area[line], *ink)
    known[DIVIDER - 1:DIVIDER + 2] |= near(area[DIVIDER - 1:DIVIDER + 2], DIVIDER_COLOUR)
    if npc:
        left, top, width, height = NPC_COIN
        known[top:top + height, left - TEXT_LEFT:left - TEXT_LEFT + width] = True
    return bool(known.all())


def _rows(panel: _Panel, x: int, top: int, ink: Colour, npc: bool = False) -> Iterator[Rect]:
    for row in range(shop.ROWS):
        if _row(panel, x, y := top + row * shop.PITCH, ink, npc):
            wide = TEXT_LEFT + TEXT_WIDE + 2
            yield x - 1, y - 2, wide, ROW_HIGH + 4
            if panel.has(part := (x - 1 + wide, y - 2, shop_rows.BESIDE, ROW_HIGH + 4), GAP, channel=GAP_CHANNEL):  # by which a reader tells that nothing covers the row
                yield part


def _player_shop(panel: _Panel) -> Iterator[Rect]:
    coin = _picture("player-shop")
    if not panel.like(part := (*player_shop.COIN, coin.shape[1], coin.shape[0]), coin):
        return
    yield part
    yield from _rows(panel, player_shop.ROW_PLACE[0], player_shop.ROW_PLACE[1], (0, 0, 0))
    left, top, width, height = player_shop.TRACK
    for n, down in enumerate(player_shop.ARROWS):
        if panel.like(part := (left, down, width, player_shop.ARROW), *(pair[n] for pair in player_shop._arrows())):
            yield part
    empty, thumb = player_shop._bar()
    plain = [panel.like((left, top + down, width, 1), empty) for down in range(height)]
    for down in range(height - len(thumb) + 1):
        if panel.like((left, top + down, width, len(thumb)), thumb):
            plain[down:down + len(thumb)] = [True] * len(thumb)
    ends = np.flatnonzero(np.diff([False, *plain, False]))
    for first, end in zip(ends[::2].tolist(), ends[1::2].tolist()):
        if end - first > TEXT_HIGH:  # a window of nearly the track's grey can look like it in single lines
            yield left, top + first, width, end - first


def _shop(panel: _Panel) -> Iterator[Rect]:
    coin = _picture("shop")
    if not panel.like(part := (*shop.COIN, coin.shape[1], coin.shape[0]), coin):
        return
    yield part
    if _number_box(panel, part := (358, 63, 92, 16), shop.TOTAL):
        yield part
    for x in (*shop.TABS.values(), shop.ALL, shop.BUY_BACK):
        if any(panel.has(part := (x - 2, shop.TAB_ROW, 5, 1), colour, channel=shop.NEAR) for colour in (shop.CHOSEN, shop.NOT_CHOSEN)):
            yield part
    for x, y in shop.PICTURE.values():
        yield from _rows(panel, x, y, (shop.INK,) * 3, npc=True)


# --- The status bar ---

TILES = (0, 11), (12, 23)  # the columns of the level's two orange tiles, in all rows of its place
NUMBERS = {"hp": (225, 89), "mp": (335, 90), "exp": (451, 102)}  # after each label, as far as the bar is of one colour in each row
NUMBER_ROWS = -7, 12
READERS = {"hp": status_bar.Hp, "mp": status_bar.Mp, "exp": status_bar.Exp}
DARK = 60  # the bar beside the level's tiles is at most 35 bright
BAR_LIGHT, BAR_CHANNEL = 5, 90  # how far the bar may be from its colour: at most 4.3 in brightness, and 74 in a channel at normal size, beside a green bracket
BEHIND = ((98, 93, 88), *status_bar.BEHIND["job"])  # the bar's colour in each of these rows


def _status_bar(panel: _Panel) -> Iterator[Rect]:
    """Its texts stand on the bar without a border of their own, and the character's name is written there too. So each has to read as what belongs there: a level, a job that LeafPeek knows, a
    number."""
    if not panel.like(status_bar.LABELS["lv"], _picture("lv")):
        return
    yield status_bar.LABELS["lv"]
    areas = {name: (its.x, its.y, its.width, its.height) for name, its in status_bar.StatusBar.areas.items()}

    def reads(reader: type[Reader], name: str) -> bool:
        area = panel.cut(areas[name])
        return area is not None and reader().read(area)[name].value is not None

    if reads(status_bar.Level, "level") and _beside_the_tiles(panel.cut(areas["level"])):
        yield areas["level"]
    if reads(status_bar.Job, "job"):
        yield areas["job"]
    top, height = NUMBER_ROWS
    for name, (left, width) in NUMBERS.items():
        if panel.like(label := status_bar.LABELS[name], _picture(name)):
            yield label
            if reads(READERS[name], name) and _on_the_bar(panel.cut(part := (left, top, width, height))):
                yield part


def _beside_the_tiles(area: np.ndarray) -> bool:
    """Whether all but the level's two tiles is the dark bar."""
    tiles = np.zeros(area.shape[:2], bool)
    for first, end in TILES:
        tiles[:, first:end] = True
    return bool((status_bar.brightness(area)[~tiles] < DARK).all())


def _on_the_bar(area: np.ndarray) -> bool:
    """Whether everything but the bright letters and the pixels beside them is the bar."""
    ink = status_bar.number_ink(area)
    beside = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return all(bool((near(row[None], colour, light=BAR_LIGHT, channel=BAR_CHANNEL)[0] | skip).all()) for row, colour, skip in zip(area, BEHIND, beside))


PIECES: Mapping[str, Callable[[_Panel], Iterator[Rect]]] = {"status_bar": _status_bar, "player_shop": _player_shop, "shop": _shop, "inventory": _inventory}
