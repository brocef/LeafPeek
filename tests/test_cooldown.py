"""Items on cooldown: a dark band over the lower part of the slot (Return Scroll to My Home, capture-20261208-122122)."""

from __future__ import annotations

import fakes
import numpy as np
import pytest
from kept_pictures import kept
from test_inventory import write_count

from leafpeek.builtin import inventory, pointer, slots
from leafpeek.tables import items

KEPT = list(zip(*items._kept()))


def banded(art, top):
    """The picture under a cooldown's band from row `top`, with its soft edge: the two rows above it half darkened."""
    picture = art.copy()
    picture[top:] = slots.cooled(art[top:])
    picture[top - slots.EDGE:top] = np.round((art[top - slots.EDGE:top].astype(float) + picture[top:top + 1].astype(float).repeat(slots.EDGE, 0)) / 2)
    picture[0] = art[0]  # the frame's row is not darkened
    return picture.astype(np.uint8)


def test_no_kept_picture_looks_like_a_cooldown():
    assert [items.pictured(f) for f, art in KEPT if slots.cooldown_top(art) is not None] == []


@pytest.mark.parametrize("top", [8, 12, 16, 20, 26])
def test_a_kept_item_under_a_cooldown_is_named_and_never_as_another(top):
    named = 0
    for fingerprint, art in KEPT:
        picture = banded(art, top)
        found = slots.cooldown_top(picture)
        if found is None:  # the item covers every row of the band: nothing can be said
            continue
        name = items.cooled(picture, found)
        assert name in (None, items.pictured(fingerprint)), (items.pictured(fingerprint), name)
        named += name is not None
    assert named >= len(KEPT) * 0.8


def test_the_count_is_read_under_the_band():
    with_count = [(f, art) for f, art in KEPT if slots.count(art) is not None]
    assert with_count
    for fingerprint, art in with_count[:20]:
        picture = banded(art, 12)
        slot = inventory._slot(picture, "use")
        if slot.name is not None:
            assert slot.count == slots.count(art), items.pictured(fingerprint)


def test_an_unknown_item_under_a_cooldown_gets_no_name():
    art = KEPT[0][1].copy()
    art[4:16, 14:28] = 7  # no item looks like this
    assert slots.cooldown_top(banded(art, 12)) is not None
    assert inventory._slot(banded(art, 12), "use").name is None



def test_a_count_whose_next_digit_the_pointer_partly_covers_is_not_shortened_under_the_band():
    """Found in review: Magic Potion 96 with a few of the hand's pixels on the 6 read as 9 under the band."""
    fingerprint, art = next((f, a) for f, a in KEPT if (slots.count(a) or 0) >= 10)
    two_digits = banded(art, 12)
    second = slots._digits()["0"][0].shape[1]  # where the second digit begins, near enough
    two_digits[24:27, 1 + second + 2:1 + second + 4] = slots.HAND[0]  # 6 pixels of the pointer's hand
    assert inventory._slot(two_digits, "use").count is None


# Places of the hand, its top left there from the slot's, where it hides the second digit of a count under the band and shows only its white
# or its outline in that digit's place. Found by trying every place (work item 2026-12-19-inventory-a-count-under-a-cooldown-s-band-...).
@pytest.mark.parametrize("text, top, form, y, x", [("96", 12, "closed-thumb-out", 12, 11), ("96", 12, "closed-thumb-out", 21, 5), ("96", 12, "open", 23, 9),
                                                   ("554", 9, "pointing", 22, 11), ("554", 9, "leaning-mouse-red", 21, 14)])
def test_a_count_whose_next_digit_the_hand_covers_is_not_read_short_under_the_band(text, top, form, y, x):
    """Through the search for the hand, as the reader finds it: 96 was read as 9, and 554 as 5."""
    art = kept("Red Potion")
    write_count(art, text)
    clean = np.full((96, 96, 3), slots.FRAME, np.uint8)
    clean[32:64, 32:64] = banded(art, top)
    for pixels, count in ((clean, int(text)), (fakes.pasted(clean, *fakes.hand(form), 32 + y, 32 + x), None)):
        over = pointer.hand_over(pixels)
        assert slots.count(pixels[32:64, 32:64], cooldown=True, hand=None if over is None else over[32:64, 32:64]) == count


def test_a_count_cut_off_at_the_window_s_edge_is_not_read_short_under_the_band():
    """The last column's slots are 30 pixels wide in the reader's window: 2000 was read as 200."""
    for text, count in (("2000", None), ("200", 200), ("1000", 1000), ("17", 17)):
        art = kept("Return Scroll to My Home")
        write_count(art, text)
        slot = inventory._slot(banded(art, 9)[:, :30], "use")
        assert (slot.name, slot.count) == ("Return Scroll to My Home", count)
