"""Player shop rows covered only beyond their text, and counts beside item pictures that share some of the pointer's colours.

The crops in fixtures/windows/shop-covers are the six rows of one picture of another player's shop (Windows, read with the
`windows` font set), each cut at `player_shop.ROW_PLACE`."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from leafpeek.engine import glyphs
from test_inventory import write_count

COVERS = Path(__file__).parent / "fixtures" / "windows" / "shop-covers"
LESSER = "row-0-lesser-scroll-count-1-icon-in-hand-colours.png"
INTERMEDIATE = "row-1-reads.png"
HAND = cv2.imread(str(Path(__file__).parent / "fixtures" / "pointer-hand.png"), cv2.IMREAD_UNCHANGED)
PLACE = (11, 8)  # a digit's place beside a count: its rows and columns (`slots.count`)


@pytest.fixture(autouse=True)
def fresh():
    glyphs.clear_caches()
    yield
    glyphs.clear_caches()


def reading(font_set, function, *args):
    token = extend._FONT_SET.set(font_set)
    try:
        return function(*args)
    finally:
        extend._FONT_SET.reset(token)


def crop(name):
    return cv2.imread(str(COVERS / name))


def slot_of(name):
    """The row's item picture, as `player_shop._row` cuts it (the slot is 3 rows below the row's top)."""
    return crop(name)[3:3 + slots.SIZE, 0:slots.SIZE].copy()


def white_hand():
    """The test hand with its see-through inside filled white, as the real hand is: in each row, every see-through pixel
    between the row's first and last solid pixel. The colours, and where the hand is."""
    shown = HAND[..., 3] > 0
    colours, filled = HAND[..., :3].copy(), shown.copy()
    for row in range(HAND.shape[0]):
        solid = np.flatnonzero(shown[row])
        if len(solid):
            gap = np.zeros(HAND.shape[1], bool)
            gap[solid[0]:solid[-1] + 1] = True
            gap &= ~shown[row]
            colours[row, gap] = 255
            filled[row, gap] = True
    return colours, filled


def hand_fragment():
    """The real hand's piece in row-2's crop (rows 24 to 35, columns 183 to 198): its pixels of black, white or the hand's
    colours. That leaves out the row's background and the line under the row (row 35, columns 183 to 191)."""
    piece = crop("row-2-hand-over-price-end.png")[24:36, 183:199]
    ours = (piece == 0).all(-1) | (piece == 255).all(-1) | (piece[:, :, None] == slots.HAND).all(-1).any(-1)
    return piece, ours


def pasted(canvas, colours, where, top, left):
    """`canvas` with these colours over it where `where` says, their top left at (top, left); parts outside are cut off."""
    out = canvas.copy()
    height, width = where.shape
    y0, x0 = max(top, 0), max(left, 0)
    y1, x1 = min(top + height, canvas.shape[0]), min(left + width, canvas.shape[1])
    if y0 >= y1 or x0 >= x1:
        return out
    mask = where[y0 - top:y1 - top, x0 - left:x1 - left]
    out[y0:y1, x0:x1][mask] = colours[y0 - top:y1 - top, x0 - left:x1 - left][mask]
    return out


# Step 1: the hand beside a count needs some of its body colours (spec Design 2)

def test_the_scroll_s_count_is_read():
    """Criterion 5: the Lesser scroll's picture has 23 pixels of the hand's two shared colours beside its count, and none of
    the other four."""
    assert reading("windows", slots.count, slot_of(LESSER)) == 1


def test_the_hand_hides_a_digit_s_place_wherever_it_could():
    """Criterion 3: the test hand at every place where 20 or more of its pixels fall in a digit's place."""
    shown = HAND[..., 3] > 0
    place = np.empty((*PLACE, 3), np.uint8)
    place[:] = slots.EMPTY
    found = 0
    for top in range(-HAND.shape[0] + 1, PLACE[0]):
        for left in range(-HAND.shape[1] + 1, PLACE[1]):
            area = pasted(place, HAND[..., :3], shown, top, left)
            if slots.hand_pixels(area) >= slots.HIDES:
                found += 1
                assert slots._hand_hides(area), (top, left)
    assert found == 514


MARGIN = 8  # the row's background round the slot


def old_count(slot):
    """The count as read before `HAND_BODY`: 20 or more of the hand's colours alone hid a digit."""
    saved = slots._hand_hides
    slots._hand_hides = lambda area: slots.hand_pixels(area) >= slots.HIDES
    try:
        return slots.count(slot)
    finally:
        slots._hand_hides = saved


# "15" under the white-filled hand is read as 1 at a few places beside either scroll, with the rule before HAND_BODY as well
# (at the same places): there only 16 or 17 of the place's pixels have the hand's colours, below HIDES, and the rest of the
# hand there is white, which is no colour of HAND and is the digits' own fill in their top rows. That is the test hand's
# see-through problem, older than this item (2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-...), so this
# sweep asks only that HAND_BODY reads no count short that the old rule did not.
SAME_AS_BEFORE = {("white hand", "15")}


@pytest.mark.parametrize("picture", [LESSER, INTERMEDIATE])
@pytest.mark.parametrize("text", ["11", "15"])
@pytest.mark.parametrize("hand", ["white hand", "row-2's piece"])
def test_a_count_beside_a_scroll_is_never_read_short_under_the_hand(picture, text, hand):
    """Criterion 3: a hand over a count beside a picture that has two of the hand's colours. The white-filled test hand is
    placed 1 pixel apart wherever it overlaps the slot; the real hand's piece wherever it overlaps the digits' rows. Each
    reading is None or the true count; for "15" under the white hand, or the same as the old rule's (SAME_AS_BEFORE)."""
    token = extend._FONT_SET.set("windows")
    try:
        canvas = np.empty((slots.SIZE + 2 * MARGIN, slots.SIZE + 2 * MARGIN, 3), np.uint8)
        canvas[:] = player_shop.FOR_SALE[1]
        slot = canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]
        slot[:] = slot_of(picture)
        write_count(slot, text)
        assert slots.count(canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]) == int(text)
        if hand == "white hand":
            colours, where = white_hand()
            places = [(y, x) for y in range(-31, 32) for x in range(-31, 32)]
        else:
            colours, where = hand_fragment()
            height, width = where.shape
            top = slots.DIGITS_TOP - 1
            places = [(y, x) for y in range(top - height + 1, top + PLACE[0]) for x in range(-width + 1, slots.SIZE)]
        wrong, read, as_before = [], 0, 0
        for y, x in places:
            pixels = pasted(canvas, colours, where, MARGIN + y, MARGIN + x)
            seen = pixels[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]
            got = slots.count(seen)
            if got == int(text):
                read += 1
            elif got is not None:
                if (hand, text) in SAME_AS_BEFORE and got == old_count(seen):
                    as_before += 1
                else:
                    wrong.append((x, y, got))
        assert not wrong, wrong[:10]
        assert read > 0  # it is not refusing everything
        print(f"{picture} {text} {hand}: read at {read} of {len(places)} places, short as before at {as_before}")
    finally:
        extend._FONT_SET.reset(token)
