"""The count beside the white cloud of the "Moon and Sun Cape", whose colours are those of the digits' fill (work item
2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why; "criterion" is its spec's).
The list is cut from a report of the owner's: columns 0 to 230 and rows 150 to 400 of the shop's window."""

from __future__ import annotations

import tomllib
from pathlib import Path

import cv2
import numpy as np
import pytest

from fakes import HAND_FORMS, hand, pasted
from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from test_inventory import write_count

REPOSITORY = Path(__file__).parents[1]
LIST = Path(__file__).parent / "fixtures" / "windows" / "shop-list-with-an-unread-cape.png"
ROW = 3  # the cape's


def window():
    given = cv2.imread(str(LIST))
    whole = np.zeros((400, 512, 3), np.uint8)
    whole[150:, :given.shape[1]] = given
    return whole


def cape(text="1"):
    """The cape's slot with this count, its own 1 taken away first: what it covers of the picture is not known, and is the slot's background."""
    x, y = player_shop.SLOT
    slot = window()[y + ROW * player_shop.PITCH:, x:x + slots.SIZE][:slots.SIZE].copy()
    if text != "1":
        slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 1:5] = slots.EMPTY
        write_count(slot, text)
    return slot


@pytest.fixture(autouse=True)
def windows_letters():
    token = extend._FONT_SET.set("windows")
    yield
    extend._FONT_SET.reset(token)


def test_the_real_list_reads_with_the_cape():
    """Criterion 4."""
    shop = player_shop.read_window(window())
    assert [(row.name, row.count, row.price) for row in shop.rows] == [
        ("Detective Glass", 1, 328_888), ("Pink Sunglasses", 1, 89_888), ("Heart Balloon", 1, 1_288_888), ("Moon and Sun Cape", 1, 248_888), ("Red Duke", 1, 5_888),
        ("Blue Duke", 1, 19_999)]


COUNTS = ["1", *map(str, range(11, 20)), "21"]


@pytest.mark.parametrize("text", COUNTS)
def test_each_count_beside_the_cloud_is_read(text):
    assert slots.count(cape(text)) == int(text)


def box(width=12, height=14):
    """A plain box of a colour that neither the hand nor a digit has."""
    return np.full((height, width, 3), (120, 90, 60), np.uint8), np.ones((height, width), bool)


@pytest.mark.parametrize("cover", [*sorted(HAND_FORMS), "box", "cape"])
def test_no_count_beside_the_cloud_is_read_short_for_it(cover, monkeypatch):
    """Criterion 5: each cover at every place over the slot, 1 pixel apart. A plain box can hide a digit wholly, of any item, and nothing shows it then; so what is asked is that
    the kept picture gives no count but the true one that the checks alone did not give. The hand's shape is given as the reader gives it, and no hand makes a count short. "cape" is
    another slot with the cape, at every place but the very same, where it would be the slot."""
    if cover in HAND_FORMS:
        colours, where = hand(cover)
    else:
        colours, where = box() if cover == "box" else (cape("1"), np.ones((slots.SIZE, slots.SIZE), bool))
    height, width = where.shape
    read = 0
    for text in COUNTS:
        slot = cape(text)
        for y in range(slots.DIGITS_TOP - height, slots.SIZE):
            for x in range(-width + 1, slots.SIZE):
                if cover == "cape" and (y, x) == (0, 0):
                    continue
                seen = pasted(slot, colours, where, y, x)
                shape = pasted(np.zeros((*slot.shape[:2], 1), bool), np.ones((*where.shape, 1), bool), where, y, x)[..., 0] if cover in HAND_FORMS else None
                got = slots.count(seen, hand=shape)
                read += got == int(text)
                if got not in (None, int(text)):
                    assert cover not in HAND_FORMS, (text, x, y, got)
                    with monkeypatch.context() as without:
                        without.setattr(slots, "_known_plain", lambda slot, pen: False)
                        assert slots.count(seen, hand=shape) == got, (text, x, y, got)
    assert read > 0


def test_one_other_pixel_in_the_next_digit_s_place_leaves_the_count_unread():
    top, slot = slots.DIGITS_TOP - 1, cape("1")
    for y in range(top, top + 11):
        for x in range(5, 5 + slots.PLACE):
            seen = slot.copy()
            seen[y, x] = seen[y, x] ^ 1
            assert not slots._known_plain(seen, 5)
    assert slots._known_plain(slot, 5)


def test_the_kept_pictures_are_in_an_installed_copy():
    patterns = tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["leafpeek"]
    packed = {path for pattern in patterns for path in (REPOSITORY / "leafpeek").glob(pattern)}
    assert slots.ART and all(slots.TEMPLATES / name in packed for name in slots.ART)
