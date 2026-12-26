"""An item's picture and count, as the inventory and shops draw them (measured on `auto-session-20261204-105026`).

A count partly under the mouse pointer's hand is left unread. The readers first find the hand by its pictures, once per window
(`leafpeek.builtin.pointer`), and give each count the part of it over its slot; the colour checks below remain for covers that
are no known form of the hand (one with something drawn over it, or one never recorded)."""

from __future__ import annotations

import hashlib

import cv2
import numpy as np

from leafpeek.engine.colours import brightness, snapped
from leafpeek.engine.glyphs import overlaid, per_set
from leafpeek.extend import from_browser

SIZE = 32  # of a slot in the inventory
SOLID_COMPARED = 40  # the fewest of an item's own pixels that say which item it is
EMPTY = (213, 223, 225)
FRAME = (247, 246, 245)  # around the inventory's slots; in shops, it is the colour of an empty slot
SHADOW = (0.4, 1.0)  # how much a see-through edge or shadow darkens what is behind it
DIGITS_TOP = 21
# The digits' colour in each of their rows, as blue, green, red. Their outline is black.
FILL = np.array([(255, 255, 255)] * 4 + [(255, 255, 238), (255, 238, 221), (255, 221, 187), (255, 204, 170), (255, 204, 153)], np.uint8)
# The colours of the mouse pointer's hand, as its pictures have them (pointer.FOLDER): its creams, and its shading colours, the
# last of which only the closed hand has. The search for the hand (`pointer.HAND_COLOURS`) uses both lists.
HAND_CREAMS = np.array([(255, 255, 221), (238, 238, 221), (221, 221, 187), (204, 187, 153), (204, 187, 170)], np.uint8)
HAND_SHADES = np.array([(170, 153, 136), (119, 102, 85), (221, 204, 170), (153, 136, 102), (136, 119, 102)], np.uint8)
# What the colour checks below count as the hand, for a cover the search does not know: the creams, and (204, 204, 187), which
# is in no form of the hand. It stays because it makes the checks leave more counts unread. Measured on the game's pictures
# (work item 2026-12-14-the-pointer-s-colours-in-slots-hand-one-is-not-the-hand-s-four-of-its-shading-colours-are-missing),
# by the colour checks alone, in 892,080 places of the hand: 734 counts read short with it and 902 without. With the creams and
# the shades instead, 690, but 504 of the recordings' 42,377 counts were no longer read.
HAND = np.concatenate([HAND_CREAMS, np.array([(204, 204, 187)], np.uint8)])
# How many pixels of HAND mean that it hides the next digit (a hidden digit has at least 26). An item's picture may have more
# than that there too: the Lesser scroll's has 23 (Windows, a shop row), all of them (204, 187, 170) or (204, 204, 187).
# HAND_BODY tells them apart.
HIDES = 20
# The fewest pixels of HAND's other four colours (HAND[:4]) among them when it is the hand. The game's open hand has at least
# 7 wherever 20 or more of its pixels fall in a digit's place (439 places), each of its other forms at least 4 (pointer.FOLDER,
# tests/test_shop_covers.py); the Lesser scroll's picture has none. On the Mac's
# recordings, at the 10 places beside a count where this rule decides the count, the real hand has 21 or more. Some item
# pictures do share HAND[3], (204, 187, 153): the Mac places with 4 to 9 are item pictures, not the hand, whose slot holds only
# (204, 187, 153) and (204, 187, 170) and none of the hand's three light colours (auto-session-20261204-105026 frame 473,
# auto-new-level-digit-20261211-113610 frame 10). 4 is a low bar that only lets the hand be found where it is; an item's
# pixels of these colours only make a count unread, never wrong.
HAND_BODY = 4
# The colours the hand's pictures put beside a pixel of HAND: its outline's black, its white, and its creams and shades. In every
# form recorded (pointer.FOLDER, tests/test_shop_in_stock_rows.py) no pixel of HAND touches any other colour, nor a see-through
# pixel. An item's picture can have HAND's colours beside its own: the Auto HP and Auto MP Potion Skills' light cyan is HAND[0],
# 20 pixels of it in the place after their count's "1", some beside the picture's stronger blues. So in the game's own pictures a
# pixel of HAND counts as the hand only with these colours on its four sides (13 of those 20 do). Work item
# 2026-12-21-player-shops-on-windows-in-stock-rows-of-auto-hp-and-auto-mp-potion-skill-are-not-read-at-2560-1440-though.
BESIDE_HAND = np.concatenate([HAND, HAND_SHADES, np.array([(0, 0, 0), (255, 255, 255)], np.uint8)])

# In a browser's pictures (`from_browser`) colours are near, not exact; measured on Chrome's pictures of a doubled interface, halved.
NEAR_EMPTY = 8  # largest channel difference from EMPTY of an empty slot's pixels: 1 there; a filled slot's differ by 225
# When a picture is in plain view (`in_plain_view`). In a browser's pictures colours are near: in the owner's of 2026-12-18 the
# frame of a slot in plain view is at most 2 from its colour, while white, which other windows have, is 8 to 10 from it.
NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW = 5, 40, 8
CHOSEN_FRAME, NEAR_CHOSEN = (204, 136, 68), 12  # the line round the inventory's chosen slot, drawn over the frame; the nearness is a browser's: a dialog's blue is 18 from it
FRAME_SHOWN = 0.5  # the smallest share of each visible side of the frame in its own colour: a dark or grey box passes for an outline or a shadow
BACKGROUND_SHOWN = 40  # the fewest pixels of an empty slot's colour around the item: a box of the frame's own colour has none. Of the
# 221 pictures known on 2026-12-18, 5 have fewer, whose items fill their slot; such an item is only not said to be in plain view.
BRIGHT, DARK = 150, 60  # a count's digits are at least 197 bright there (the darkest fill, 255/204/153, is 197), their outline at most 6
# A pixel this near one of HAND's colours counts as the hand. Less than the search's NEAR_HAND_PICTURE (24, `pointer`), which
# compares a whole shape: here each pixel is judged alone, and within 24 lie a shop slot's background (FRAME) and two of FILL's rows.
NEAR_HAND = 12
# The same icons in a browser's pictures, where a neighbour's colour is only near: 20 to 25 pixels of the place after their "1" are
# near the hand's colours. No colour of the hand, nor what the blur makes of it, has more than 58 more blue than red, while the
# icons' blues beside their light cyan have up to 131 (at least 115 in a lined-up picture). So an area of hand-coloured pixels that
# touches a pixel with more than TOO_BLUE is taken for the item's own. That is measured, not certain: with the recorded forms put over
# these icons, no area held pixels of both, as the hand's black outline lies between. When fewer than HAND_LEFT others remain, the
# colours are not taken for a hand: the icons leave 6 at most, and the hand 11 or more wherever HIDES of its pixels fall in the
# place, over these icons and over harder pictures of their colours. Otherwise every pixel counts, as for any other item. Only
# the place beside a count is judged so (`beside_count`): over a whole slot (`in_plain_view`), a patch of the hand's colours with no
# outline, on an item with such a blue, would pass for the item's own (tests/test_inventory.py). In a picture from Windows that
# begins both a row and a column off, which no share has shown, the blur can weaken the icons' blues below TOO_BLUE, and some of
# their counts stay unread; a limit low enough for them (64) lost a place where the hand was. Measured on pictures made as Chrome
# sends them (tests/chrome_like.py): no real one of these icons is known. Work item
# 2026-12-21-player-shops-from-a-browser-read-a-count-whose-picture-has-the-pointer-s-lightest-cream-beside-it-as-the.
TOO_BLUE, HAND_LEFT = 80, 8
TINTED, PLACE, MIN_TINTED = 5, 8, 2  # FILL's rows from 5 on are clearly tinted; 2 such pixels anywhere in a digit's place (8 columns) show a digit (the Mac)
# Where the slot's frame is looked at for a cover beside a count (`cut_short`): below, from the last column of the next digit's place on, since
# a cover that begins there still hides a part of it; on the right, from this row of the slot on, since a cover that begins lower leaves
# the digit's upper rows, which are looked for (`_partly_hidden`). A place narrower than NARROWEST holds no digit.
SIDE_FROM, NARROWEST = 26, 5
EXACT_SHOWN = 3  # a digit beside the hand (the Mac): at least this many of its pixels show, all exactly right
SHOWN_SHARE = 0.8  # a digit beside the hand (a browser): this share of its pixels left showing right
NEAR_FILL = 32  # part of a digit beside a count: each pixel this near its row's fill colour (Chrome's are at most 24 off)
# An item on cooldown (Return Scroll to My Home): a dark band over the lower part of its slot, rising or falling as the cooldown
# runs, turns each colour into TIMES times it plus PLUS (blue, green, red), within 1; measured on capture-20261208-122122 against
# the item's description. The band's top edge is soft: its EDGE rows above the first fully darkened row are neither.
COOLDOWN_TIMES, COOLDOWN_PLUS, EDGE = 0.468, np.array([0, 18, 27]), 2
# The band in a browser's pictures (work item 2026-12-18-name-an-item-under-a-cooldown-in-a-browser-s-pictures-such-as-return-scroll-to-my-home).
# The empty slot's colour under it comes through at most 3 off, and flat colours as bright at most 2 off in Chrome's own pictures. A row
# shows the band with 2 such pixels: with 1, or with a limit of 5 or more, an item's own colours pass for it more often.
NEAR_BAND, BAND_SHOWN = 3, 2
BRIGHT_UNDER, DARK_UNDER = 89, 47  # BRIGHT and DARK as the band darkens them
# Under the band every pixel is 18.6 (black) to 137.9 (white) bright. Beyond that, with 6 to spare, something lies over it.
LEAST_UNDER, MOST_UNDER = 12.6, 143.9


@per_set
def _digits() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Each digit's inside, and its outline, which is a pixel larger on every side."""
    found = {}
    for digit, rows in overlaid("counts").items():
        inside = np.pad(np.array([[p == "#" for p in row] for row in rows]), 1)
        around = np.roll(inside, 1, 0) | np.roll(inside, -1, 0) | np.roll(inside, 1, 1) | np.roll(inside, -1, 1)
        found[digit] = inside, around & ~inside
    return found


def is_empty(slot: np.ndarray) -> bool:
    inside = slot[2:30, 2:30]
    if from_browser():
        return bool((np.abs(inside.astype(np.int16) - EMPTY).max(axis=-1) <= NEAR_EMPTY).all())
    return bool((inside == EMPTY).all())


def cooled(colours: np.ndarray) -> np.ndarray:
    """These colours under a cooldown's band."""
    return np.round(COOLDOWN_TIMES * np.asarray(colours, float) + COOLDOWN_PLUS)


def shadow(part: np.ndarray, colour: tuple[int, int, int], within: float = 1.5) -> np.ndarray:
    """Which pixels are this colour darkened by the same amount in each channel, as a see-through edge or a shadow leaves it. `within`:
    how far each channel may be from that."""
    behind = np.array(colour, float)
    times = (part.astype(float) / behind).mean(axis=-1, keepdims=True)
    return (np.abs(part - times * behind) <= within).all(axis=-1) & (times[..., 0] >= SHADOW[0]) & (times[..., 0] < SHADOW[1])


def _near(area: np.ndarray, colours: np.ndarray) -> np.ndarray:
    return (np.abs(area.astype(float) - colours) <= 1).all(axis=-1)


def cooldown_top(slot: np.ndarray) -> int | None:
    """The first row of a cooldown's band over this slot, or None. The band shows where the slot's empty colour, darkened, can be
    seen; rows the item covers wholly cannot say, so a band may begin higher than this (the comparison then finds nothing)."""
    if from_browser():
        return _near_cooldown_top(slot)
    shows = _near(slot[1:SIZE - 1, 1:SIZE - 1], cooled(EMPTY)).any(axis=1)
    if not shows.any():
        return None
    top = int(np.argmax(shows)) + 1
    below = slot[top:SIZE - 1, 1:SIZE - 1]
    return None if (below == EMPTY).all(axis=-1).any() else top  # under the band nothing has the empty colour itself


def _near_cooldown_top(slot: np.ndarray) -> int | None:
    """`cooldown_top` in a browser's picture, by the same rule with near colours. It is asked for every filled slot, so it looks for the two
    ranges of colour with OpenCV, on the bytes as they are."""
    inside, band = slot[1:SIZE - 1, 1:SIZE - 1], cooled(EMPTY)
    shows = np.count_nonzero(cv2.inRange(inside, band - NEAR_BAND, band + NEAR_BAND), axis=1) >= BAND_SHOWN
    if not shows.any():
        return None
    first, empty = int(np.argmax(shows)), np.array(EMPTY, float)
    return None if cv2.inRange(inside[first:], empty - NEAR_EMPTY, empty + NEAR_EMPTY).any() else first + 1


def count_covered(top: int | None) -> bool:
    """Whether a cooldown's band from this row covers the count wholly, its soft edge above it; False without a band."""
    return top is not None and top <= DIGITS_TOP - 1 - EDGE


def cooled_alike(slot: np.ndarray, top: int, art: np.ndarray) -> bool:
    """Whether a slot with a cooldown's band from row `top` shows this item's picture: exactly above the band's edge, darkened in it,
    in the part the fingerprint covers. Enough of the item's own pixels must be compared (SOLID_COMPARED)."""
    rows, columns = range(2, 18), slice(12, 30)
    compared = 0
    for row in rows:
        if top - EDGE <= row < top:
            continue
        mine, theirs = slot[row, columns], art[row, columns]
        same = (mine == theirs).all(axis=-1) if row < top - EDGE else _near(mine, cooled(theirs))
        if not same.all():
            return False
        compared += int((theirs != EMPTY).any(axis=-1).sum())
    return compared >= SOLID_COMPARED


def _digit_at(area: np.ndarray, inside: np.ndarray, edge: np.ndarray, cooldown: bool = False, light: np.ndarray | None = None) -> bool:
    """Whether this digit is drawn here, its outline where `edge` says. Exact colours from the game (darkened under a cooldown's
    band, within 1); brightness in a browser's picture (`light`, when it was worked out already)."""
    if from_browser():
        light, (dark, bright) = brightness(area) if light is None else light, (DARK_UNDER, BRIGHT_UNDER) if cooldown else (DARK, BRIGHT)
        return bool((light[edge] < dark).all() and (light[1:-1][inside[1:-1]] > bright).all())
    if cooldown:
        return bool(_near(area[edge], cooled((0, 0, 0))).all() and _near(area[1:-1][inside[1:-1]], cooled(_colours(inside))).all())
    return bool((area[edge] == 0).all() and (area[1:-1][inside[1:-1]] == _colours(inside)).all())


def hand_pixels(area: np.ndarray) -> int:
    """How many pixels have the colours of the pointer's hand."""
    if from_browser():
        area = snapped(area, [tuple(c) for c in HAND.tolist()], NEAR_HAND)
    return int((area[:, :, None] == HAND).all(-1).any(-1).sum())


def hand_hides(area: np.ndarray, beside_count: bool = False) -> bool:
    """Whether the pointer's hand may be here, hiding a digit or an item: `HIDES` or more pixels of its colours, `HAND_BODY` of them of its first
    four (`HAND[:4]`). Some item pictures have the fourth, (204, 187, 153), so a picture can pass too; that only leaves its count
    unread, never wrong. Where the real hand decides a count on the Mac's recordings it has 21 or more. In the game's own pictures only
    pixels with `BESIDE_HAND`'s colours on their four sides count (`_hand_like`); in a browser's, whose blur mixes the hand's outline into
    its creams, every pixel near its colours does. `beside_count`: the area is the place after a count's last digit; there, in a browser's
    picture, pixels of which nearly all are in areas beside a strong blue are not taken for the hand (`_beside_blue`)."""
    if from_browser():
        if hand_pixels(area) < HIDES:
            return False
        near = snapped(area, [tuple(c) for c in HAND.tolist()], NEAR_HAND)
        if int((near[:, :, None] == HAND[:4]).all(-1).any(-1).sum()) < HAND_BODY:
            return False
        if not beside_count:
            return True
        like = (near[:, :, None] == HAND).all(-1).any(-1)
        return int((like & ~_beside_blue(area, like)).sum()) >= HAND_LEFT
    like = _hand_like(area)
    if int(like.sum()) < HIDES:
        return False
    return int((like & (area[:, :, None] == HAND[:4]).all(-1).any(-1)).sum()) >= HAND_BODY


def _hand_like(area: np.ndarray) -> np.ndarray:
    """Which pixels have one of HAND's colours and only `BESIDE_HAND`'s on their four sides, as every pixel of HAND in the hand's
    pictures has. A side outside the area cannot be seen, so it does not count against the pixel."""
    hand = (area[:, :, None] == HAND).all(-1).any(-1)
    fits = np.pad((area[:, :, None] == BESIDE_HAND).all(-1).any(-1), 1, constant_values=True)
    return hand & fits[:-2, 1:-1] & fits[2:, 1:-1] & fits[1:-1, :-2] & fits[1:-1, 2:]


def _beside_blue(area: np.ndarray, like: np.ndarray) -> np.ndarray:
    """In a browser's picture, which of the pixels `like` belong to an area of them, joined side to side, that touches a blue no hand
    has: a pixel that is not dark, with more than TOO_BLUE more blue than red."""
    blue = (area[..., 0].astype(np.int16) - area[..., 2] > TOO_BLUE) & (brightness(area) >= DARK)
    areas = cv2.connectedComponents(like.astype(np.uint8), connectivity=4)[1]
    beside = cv2.dilate(blue.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))).astype(bool)
    return like & np.isin(areas, areas[like & beside])


def in_plain_view(window: np.ndarray, x: int, y: int, frame: tuple[int, int, int], left: bool = True) -> bool:
    """Whether the item's picture at (x, y) of the window is certainly covered by nothing, apart from the hand where its search finds it
    (`pointer.hand_over`): the hand is not there by its colours, every pixel of the one-pixel frame inside the window is the frame's
    colour, black or a shadow (an item's outline and shadow reach over it), at least FRAME_SHOWN of each side is the frame's own colour,
    and the empty slot's colour shows around the item. `frame` is the frame's colour: `FRAME` in the inventory, `EMPTY` in shops. Without
    `left`, the left side is not looked at: in shops the count is there."""
    end, picture, (height, width) = SIZE, window[y:y + SIZE, x:x + SIZE], window.shape[:2]
    near, black, dim, around = (NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW, NEAR_EMPTY) if from_browser() else (0, 0, 1.5, 0)
    if hand_hides(picture) or int((np.abs(picture.astype(np.int16) - EMPTY).max(axis=-1) <= around).sum()) < BACKGROUND_SHOWN:
        return False
    for row, column, inside in ((y - 1, np.s_[x:x + end], y > 0), (y + end, np.s_[x:x + end], y + end < height),
                                (np.s_[y:y + end], x - 1, left and x > 0), (np.s_[y:y + end], x + end, x + end < width)):
        if not inside:
            continue
        side = window[row, column]
        own = (np.abs(side.astype(np.int16) - frame) <= near).all(axis=-1)
        if own.mean() < FRAME_SHOWN or not (own | (side <= black).all(axis=-1) | shadow(side, frame, dim)).all():
            return False
    return True


def fingerprint(slot: np.ndarray) -> str:
    """The same for every slot with this item. It leaves out where the count, a time limit's clock and the frame of the chosen item are."""
    return hashlib.sha256(slot[2:18, 12:30].tobytes()).hexdigest()[:16]


def count(slot: np.ndarray, left: int = 0, cooldown: bool = False, hand: np.ndarray | None = None) -> int | None:
    """The number at the slot's bottom left, or None. `left` is where its outline begins. `cooldown`: under a cooldown's band.
    `hand`: where the pointer's hand is over the slot (a true/false mask of its size, from `pointer.hand_over` on the reader's
    window), or None where it was not found; a count is not read when the hand reaches into the place after its last digit. Another cover there
    is not seen from the slot alone: the inventory looks round it too (`count_in`). A shop's row is not read with a cover over its text, which
    begins just right of the picture: no cover 60 columns wide or more can hide a digit there and leave the row, and a description has 230."""
    text, pen = "", left
    light = brightness(slot[DIGITS_TOP - 1:]) if from_browser() else None  # once for all digits
    while True:
        for digit, (inside, outline) in _digits().items():
            area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
            edge = outline.copy()
            edge[:, 0] &= bool(text)  # the frame of the chosen item covers the first digit's left edge
            its = None if light is None else light[:inside.shape[0], pen:pen + inside.shape[1]]
            if area.shape[:2] == inside.shape and _digit_at(area, inside, edge, cooldown, its):
                text, pen = text + digit, pen + inside.shape[1]
                break
        else:
            after = slot[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + 8]
            if cooldown:  # the checks below look for the digits' own colours, which the band darkens: here any of the pointer hides one
                # (darkened digits' colours are too near items' own darkened colours to look for); the hand found by its pictures counts too,
                # since its white and its outline are none of its colours looked for here
                hidden = hand_pixels(after) > 0 or _cut_off(slot, pen) or from_browser() and _over_band(after) or \
                    hand is not None and bool(hand[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + PLACE].any())
            else:  # the hand found by its pictures first; the colour checks after it catch covers that are no known form
                hidden = (hand is not None and bool(hand[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + PLACE].any())) or hand_hides(after, beside_count=True) \
                    or _partly_hidden(slot, pen)
            return int(text) if text and not hidden else None


def cut_short(window: np.ndarray, x: int, y: int, number: int, over: np.ndarray | None = None) -> bool:
    """Whether the count read in the inventory's slot at (x, y) of the window may be only the beginning of a longer one, whose next digit lies
    under something other than the hand: an item's description, or another window. Such a cover is larger than the slot. When it hides the next
    digit and not the last one read, its left edge is right of that one, so it also hides the slot's frame below the place after the
    count and right of it, and leaves the frame below the last digit. So the count is in doubt when none of the first shows and some of the
    second does. The digit's own place cannot tell: an item's picture may have any colour there. A box that begins below the digits
    leaves the frame on the right, and in the last column, whose right side is outside the window's area, it hides the frame below the last
    digit too, unless its corner lies just there. An item's glow over the frame leaves some of it. `over`: where the pointer's hand is
    over the window (`pointer.hand_over`), whose pixels say nothing here, or None."""
    widths = [_digits()[digit][0].shape[1] for digit in str(number)]
    pen, below, side = x + sum(widths), y + SIZE, x + SIZE

    def frame(line: tuple[slice | int, slice | int], inner: tuple[slice | int, slice | int]) -> np.ndarray:
        """For each pixel of this line of the frame that the hand leaves, whether it is the frame's. `inner`: the slot's own line beside it, which
        never has the frame's colour, so where it does, a cover of that colour lies over both."""
        shown = _framed_so(window[line]) & ~_framed_so(window[inner], chosen=False)
        return shown if over is None else shown[~over[line]]

    end = min(side, window.shape[1])  # the reader's area cuts the last column's slots
    if below >= window.shape[0] or end - pen < NARROWEST:
        return False
    beyond, under = slice(min(pen + PLACE, end) - 1, end), slice(pen - widths[-1], pen)
    places = [frame(np.s_[below, beyond], np.s_[below - 1, beyond])]
    if side < window.shape[1]:
        rows = slice(y + SIDE_FROM, below)
        places.append(frame(np.s_[rows, side], np.s_[rows, side - 1]))
    place, last = np.concatenate(places), frame(np.s_[below, under], np.s_[below - 1, under])
    return bool(place.size and not place.any() and (last.any() or not last.size))


def _framed_so(line: np.ndarray, chosen: bool = True) -> np.ndarray:
    """Which of these pixels have the colour of the inventory's frame, or with `chosen` that of the line round the chosen slot."""
    line, (near_frame, near_chosen) = line.astype(np.int16), (NEAR_FRAME, NEAR_CHOSEN) if from_browser() else (0, 0)
    found = np.abs(line - FRAME).max(axis=-1) <= near_frame
    return found | (np.abs(line - CHOSEN_FRAME).max(axis=-1) <= near_chosen) if chosen else found


def count_in(window: np.ndarray, x: int, y: int, cooldown: bool = False, over: np.ndarray | None = None) -> int | None:
    """`count` of the inventory's slot at (x, y) of the window, or None where it may be `cut_short`. `over`: where the pointer's hand is over
    the window, or None."""
    inside = np.s_[y:y + SIZE, x:x + SIZE]
    found = count(window[inside], cooldown=cooldown, hand=None if over is None else over[inside])
    return None if found is None or cut_short(window, x, y, found, over) else found


def _over_band(area: np.ndarray) -> bool:
    """Whether something lies over a cooldown's band here, in a browser's picture: a pixel darker or brighter than any under the band, such as
    the black outline or the white of a hand that its search did not find."""
    light = brightness(area)
    return bool(((light < LEAST_UNDER) | (light > MOST_UNDER)).any())


def _cut_off(slot: np.ndarray, pen: int) -> bool:
    """Whether a further digit under a cooldown's band is cut off at the slot's right edge, as in the last column of slots: 2000 is not 200."""
    for inside, outline in _digits().values():
        area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
        width = area.shape[1]
        if 5 <= width < inside.shape[1] and _digit_at(area, inside[:, :width], outline[:, :width], cooldown=True):  # under 5, no room for a digit
            return True
    return False


def _tinted(slot: np.ndarray, pen: int) -> bool:
    """Whether a further digit's place shows its tinted fill (the Mac's exact colours): the lower rows of the digits' fill
    have colours (cream to orange, each row its own) that item pictures seldom have, so even a sliver of a digit beside the
    pointer shows. The whole place is looked at, since a 2, 3, 5 or 7 has little fill on its left, and the pointer may cover
    just that. Row 4's colour (255, 255, 238) is left out: it is nearly white, and item pictures have lines of it."""
    rows = slice(DIGITS_TOP - 1 + 1 + TINTED, DIGITS_TOP - 1 + 1 + len(FILL))
    return int((slot[rows, pen:pen + PLACE] == FILL[TINTED:, None]).all(-1).sum()) >= MIN_TINTED


def _beside_hand(slot: np.ndarray, pen: int) -> bool:
    """Whether a digit fits here wherever the pointer's hand leaves it showing. The hand, and a pixel around it for its
    outline (and, in a browser's pictures, the blur), may cover any part. On the Mac every pixel left showing must be exactly
    the digit's, a few at least; in a browser's pictures, where colours are not exact, most of them (none need be fill: a 1,
    4 or 7 whose lower stroke the hand covers may show only outline). Only where the hand is: elsewhere this would be
    guessing."""
    browser = from_browser()
    rows, across = (max(inside.shape[n] for inside, _ in _digits().values()) for n in (0, 1))
    place = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + rows, pen:pen + across]  # all that any digit covers
    if place.size and browser:
        near_hand = snapped(place, [tuple(c) for c in HAND.tolist()], NEAR_HAND)
        near_hand = (near_hand[:, :, None] == HAND).all(-1).any(-1)
    else:
        near_hand = (place[:, :, None] == HAND).all(-1).any(-1)
    if not near_hand.any():
        return False
    for inside, outline in _digits().values():
        area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
        width = area.shape[1]
        if width < 5:
            continue
        inside, outline = inside[:, :width], outline[:, :width]
        hand = near_hand[:area.shape[0], :width]
        if not hand.any():
            continue
        hand = cv2.dilate(hand.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        shown = int(((inside | outline) & ~hand).sum())
        if browser:
            light = brightness(area)
            fill = inside & ~hand & (light > BRIGHT)
            right = int(fill.sum()) + int((outline & ~hand & (light < DARK)).sum())
            if right >= SHOWN_SHARE * shown:
                return True
        else:
            colours = np.pad(FILL, ((1, 1), (0, 0)))[:area.shape[0], None]
            right = int((inside & ~hand & (area == colours).all(-1)).sum()) + int((outline & ~hand & (area == 0).all(-1)).sum())
            if shown >= EXACT_SHOWN and right == shown:
                return True
    return False


def _partly_hidden(slot: np.ndarray, pen: int) -> bool:
    """Whether part of another digit can be seen here: its upper or lower rows, or its left side where the last column of slots is cut off."""
    if _beside_hand(slot, pen) or (not from_browser() and _tinted(slot, pen)):
        return True
    if from_browser():  # once for all digits, at the place of the widest
        rows, across = (max(inside.shape[n] for inside, _ in _digits().values()) for n in (0, 1))
        place = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + rows, pen:pen + across]
        fill = np.pad(FILL, ((1, 1), (0, 0))).astype(np.int16)[:place.shape[0], None]
        filled, dark = (np.abs(place.astype(np.int16) - fill) <= NEAR_FILL).all(-1), brightness(place) < DARK
    for inside, outline in _digits().values():
        area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
        width = area.shape[1]
        if width < 5:  # no room for a digit
            continue
        inside, outline = inside[:, :width], outline[:, :width]
        if from_browser():  # each row of a digit has its own fill colour, which item art seldom has; brightness alone would match it
            its = np.s_[:area.shape[0], :width]
            right = np.where(inside, filled[its], np.where(outline, dark[its], True))
        else:
            right = np.where(inside, (area == np.pad(FILL, ((1, 1), (0, 0)))[:, None]).all(-1), np.where(outline, (area == 0).all(-1), True))
        if right[:4].all() or right[-4:].all():
            return True
    return False


def _colours(inside: np.ndarray) -> np.ndarray:
    return np.broadcast_to(FILL[:, None], (*inside[1:-1].shape, 3))[inside[1:-1]]
