"""tools/learn_pictures.py never keeps an item's picture with the mouse pointer's hand over it, and says what it left out."""

from __future__ import annotations

import json

import cv2
import numpy as np
import pytest

from fakes import hand, pasted
from leafpeek.builtin import inventory, pointer, shop, slots
from leafpeek.engine.analysis import _scale
from test_curly_apostrophe import learn_pictures
from test_inventory import PICTURE, window
from test_shop import OWN, empty_shop, write
from test_status_bar import frame_with

SLOT = {"shop": (325, 690), "inventory": (94, 100)}  # the top and left of the item's 32 by 32 picture in the whole picture
CORNER, EDGE = (20, 13), (21, 13)  # the place of the hand's picture from the slot's top left: over its last rows, and with only its outline there
PRINT = slots.fingerprint(PICTURE)


def picture_of(place):
    """A whole picture with one item in the shop (a row named Screw) or in the inventory, in plain view."""
    if place == "shop":
        pixels = empty_shop()
        write(pixels, OWN, 0, "Screw", 400)
    else:
        pixels = window({})
        pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS["etc"]] = inventory.CHOSEN
    top, left = SLOT[place]
    pixels[top:top + 32, left:left + 32] = PICTURE
    return pixels


def covered(place, at=CORNER):
    return pasted(picture_of(place), *hand("closed"), SLOT[place][0] + at[0], SLOT[place][1] + at[1])


@pytest.fixture
def learn(tmp_path, monkeypatch, capsys):
    """Runs the tool over these whole pictures, with this table: the table afterwards, the kept pictures, and what it printed."""
    def run(pictures, table):
        tool, path = learn_pictures(), tmp_path / "pictures.json"
        path.write_text(json.dumps({"pictures": table}), encoding="utf-8")
        monkeypatch.setattr(tool, "TABLE", path)
        monkeypatch.setattr(tool, "PICTURES", tmp_path / "item-pictures")
        monkeypatch.setattr(tool, "frames", lambda recording: [(f"{i}.png", pixels) for i, pixels in enumerate(pictures)])
        tool.main(["recording"])
        kept = {p.stem: cv2.imread(str(p)) for p in (tmp_path / "item-pictures").glob("*.png")}
        return json.loads(path.read_text(encoding="utf-8"))["pictures"], kept, capsys.readouterr().out
    return run


@pytest.mark.parametrize("at", [CORNER, EDGE], ids=["corner", "edge"])
@pytest.mark.parametrize("place", ["shop", "inventory"])
def test_the_first_picture_without_the_hand_is_kept(place, at, learn):
    """The hand over the last rows changes no fingerprint. Where only its outline reaches the slot, it is found only in the whole window."""
    under = covered(place, at)
    top, left = SLOT[place]
    slot = under[top:top + 32, left:left + 32]
    assert slots.fingerprint(slot) == PRINT and (slot != PICTURE).any() and bool(pointer.search(slot)) == (at == CORNER)
    table, kept, said = learn([under] * 3 + [picture_of(place)] * 3, {} if place == "shop" else {PRINT: "Screw"})
    assert table == {PRINT: "Screw"} and list(kept) == [PRINT]
    assert np.array_equal(kept[PRINT], PICTURE)
    assert "hand" not in said


@pytest.mark.parametrize("place", ["shop", "inventory"])
def test_a_known_item_always_under_the_hand_gets_no_picture_and_is_named(place, learn):
    table, kept, said = learn([covered(place)] * 3, {PRINT: "Screw"})
    assert table == {PRINT: "Screw"} and not kept
    assert "picture left out, the pointer's hand is in every one: Screw" in said


def test_a_new_shop_item_always_under_the_hand_is_not_added(learn):
    """The hand may lie over the part its fingerprint covers, and then the fingerprint is not the item's."""
    table, kept, said = learn([covered("shop")] * 3, {})
    assert table == {} and not kept
    assert "left out, the pointer's hand is in every picture: Screw" in said


def test_a_picture_under_the_hand_still_shows_that_two_items_share_it(learn):
    table, kept, said = learn([covered("shop")] * 3, {PRINT: "Leaf"})
    assert table == {PRINT: None} and not kept
    assert "SAME PICTURE" in said


def test_the_places_are_the_tool_s():
    """The tests above put the item where the tool cuts it."""
    pixels = picture_of("shop")
    place = shop.ShopWindow().locate(pixels)
    cut = shop.slot(pixels[place.y:place.y + 376, place.x:place.x + 461], shop.OWN, 0)[2:34, 2:34]
    assert np.array_equal(cut, PICTURE)


def _normal_tall():
    return frame_with("level-41", 1280, 1600).pixels  # a large display, the interface at normal size


def _doubled():
    return frame_with("level-41", 1280, 800).pixels.repeat(2, 0).repeat(2, 1)  # every pixel of the interface repeated exactly


def _normal_small():
    return frame_with("level-41").pixels


@pytest.mark.parametrize("made, scale", [(_normal_tall, 1), (_doubled, 2), (_normal_small, 1)], ids=["tall-normal", "exact-double", "small"])
def test_a_frame_is_halved_exactly_when_the_engine_halves_it(made, scale, tmp_path):
    """The tool reads each frame as the engine does: halved only when `_scale` finds the interface an exact double, whatever its height."""
    pixels = made()
    assert _scale(pixels) == scale  # the made picture is what the case says
    (tmp_path / "rec/frames").mkdir(parents=True)
    cv2.imwrite(str(tmp_path / "rec/frames/000001.png"), pixels)
    [(name, read)] = list(learn_pictures().frames(str(tmp_path / "rec")))
    assert name == "000001.png"
    assert np.array_equal(read, pixels if scale == 1 else pixels[::2, ::2])
