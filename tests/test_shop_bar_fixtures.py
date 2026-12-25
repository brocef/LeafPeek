"""What the other tests of the scroll bar rest on is true: the box's blend, the drawn bars, and the two looks of the thumb under the mouse."""

from __future__ import annotations

import fakes
import numpy as np
import pytest
from shop_bar import BOXES, BROWSER, FOLDER, OWN, SOLID, TOP, _box, bar, piece, under

from leafpeek.builtin import shop_bar

@pytest.mark.parametrize("picture", BOXES)
def test_a_drawn_bar_under_its_own_box_is_the_real_one(picture):
    """The blend: within 1.6 in each colour, over the thumb, the track and the arrows alike."""
    drawn, real, where = under(bar(OWN[picture]["place"]), picture), piece(picture), BOXES[picture]
    rows = np.s_[where["down"]:where["down"] + _box(picture).shape[0]]
    off = np.abs(drawn[rows].astype(int) - real[rows]).max(-1)
    assert off.size > 2000 and off.max() <= shop_bar.NEAR_THROUGH


def test_the_pieces_are_the_ones_listed():
    assert len(OWN) == 25 and len(BROWSER) == 27 and len(BOXES) == 12
    assert {place: sum(one["place"] == place for one in OWN.values()) >= 4 for place in (0, 62, 124, 186)} == {0: True, 62: True, 124: True, 186: True}
    assert sorted(path.name for path in FOLDER.iterdir()) == sorted(["README.md", "browser.png", "own.png", "pieces.json", *[f"box-{n}.png" for n in BOXES]])


def test_a_box_keeps_nothing_of_what_was_behind_it():
    for picture in BOXES:
        box = _box(picture)
        assert set(np.unique(box[..., 3])) <= {0, 1, 2, SOLID} and not box[box[..., 3] != SOLID][:, :3].any()


@pytest.mark.parametrize("picture, look", [(1, 0), (57, 0), (228, 1), (232, 1), (407, 1), (247, 2)])
def test_a_look_of_the_thumb_is_every_pixel_that_the_hand_leaves(picture, look):
    """As it is drawn, held, and with the mouse on it: what differs in the real pieces has a colour of the hand or of its red arrows."""
    of_hand = {tuple(pixel[:3]) for form in fakes.HAND_FORMS.values() for pixel in form[form[..., 3] > 0].tolist()}
    top = TOP + OWN[picture]["place"]
    seen, (thumb, known) = piece(picture)[top:top + shop_bar.THUMB], shop_bar._thumbs()[look]
    other = known & (seen != thumb).any(-1)
    assert {tuple(pixel) for pixel in seen[other].tolist()} <= of_hand and other.sum() < known.sum() / 2


def test_the_looks_are_three_and_the_light_one_leaves_out_what_the_hand_hid():
    known = [int(known.sum()) for _, known in shop_bar._thumbs()]
    assert known == [625, 625, 488] and not shop_bar._thumbs()[2][1][16:, 12:].any()
