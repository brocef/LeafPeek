"""NPC-shop rows whose name the game shortened: named in full when the tables leave one name, a scroll's tier by its picture."""

from __future__ import annotations

from pathlib import Path

import cv2
import pytest

from leafpeek.builtin import shop as shop_module, slots
from leafpeek.tables import items
from test_shop import OWN, STOCK, empty_shop, read, write

FIXTURES = Path(__file__).parent / "fixtures" / "tier-icons"
ICONS = Path(items.__file__).with_name("tier-icons")
CORNER = (454, 197)  # the window's corner in `empty_shop`


def own_tab(monkeypatch, tab):
    monkeypatch.setattr(shop_module, "_own_tab", lambda window: tab)


def slot_corner(side, row):
    x, y = shop_module.PICTURE[side - CORNER[0]]
    return CORNER[0] + x, CORNER[1] + y + row * shop_module.PITCH


def with_icon(pixels, side, row, icon, right=0, down=0):
    """The tier's crop where the NPC shop draws a scroll's picture: rows 6-21, columns 12-29 of `shop.slot`."""
    x, y = slot_corner(side, row)
    part = cv2.imread(str(ICONS / f"{icon}.png"))
    pixels[y + 6 + down:y + 22 + down, x + 12 + right:x + 30 + right] = part
    return pixels


def test_real_npc_and_inventory_pictures_cut_as_the_player_shop_cuts_give_the_tier_icons():
    row = cv2.imread(str(FIXTURES / "npc-own-dagger-greater.png"))  # auto-session-20261204-105026 frame 351, own row 5
    slot = cv2.imread(str(FIXTURES / "inventory-intermediate.png"))  # capture-20261208-122122, cut as `shop.slot` is
    assert slots.fingerprint(row[:36, :36][shop_module.TIER_CUT]) == "300c00f90de4636f"
    assert slots.fingerprint(slot[shop_module.TIER_CUT]) == "3cb8aa807af1b781"
    assert items.tier_icons()["300c00f90de4636f"] == "Greater" and items.tier_icons()["3cb8aa807af1b781"] == "Intermediate"


def test_a_shortened_stock_row_gets_its_full_name():
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Return Scroll - Nearest To...", 400)
    row = read(pixels).value.stock[0]
    assert (row.name, row.id, row.price) == ("Return Scroll - Nearest Town", None, 400)  # two IDs share the name


def test_a_shortened_own_row_gets_its_full_name_and_id(monkeypatch):
    own_tab(monkeypatch, "use")
    pixels = empty_shop()
    write(pixels, OWN, 0, "Return Scroll to Forgotten...", 250)
    row = read(pixels).value.own[0]
    assert (row.name, row.id) == ("Return Scroll to Forgotten Hollow", 2030007)


@pytest.mark.parametrize("tier", items.TIERS)
def test_a_shortened_scroll_is_named_by_its_tier_picture(monkeypatch, tier):
    own_tab(monkeypatch, "use")
    pixels = empty_shop()
    write(pixels, OWN, 0, "Dagger Attack Scroll:...", 1)
    with_icon(pixels, OWN, 0, tier.lower())
    row = read(pixels).value.own[0]
    expected = items.named(f"Dagger Attack Scroll: {tier}", {"Use"})
    assert expected is not None and (row.name, row.id) == (expected.name, expected.id)


@pytest.mark.parametrize("right, down", [(None, None), (1, 0), (0, 1), (-1, 0), (0, -1)])
def test_a_shortened_scroll_without_its_picture_in_place_keeps_its_text(monkeypatch, right, down):
    own_tab(monkeypatch, "use")
    pixels = empty_shop()
    write(pixels, OWN, 0, "Dagger Attack Scroll:...", 1)
    if right is not None:
        with_icon(pixels, OWN, 0, "greater", right, down)
    row = read(pixels).value.own[0]
    assert (row.name, row.id) == ("Dagger Attack Scroll:...", None)


def test_the_real_dagger_row_reads_as_the_greater_scroll(monkeypatch):
    own_tab(monkeypatch, "use")
    pixels = empty_shop()
    crop = cv2.imread(str(FIXTURES / "npc-own-dagger-greater.png"))
    x, y = slot_corner(OWN, 0)
    pixels[y:y + crop.shape[0], x:x + crop.shape[1]] = crop
    row = read(pixels).value.own[0]
    assert (row.name, row.id, row.price, row.count) == ("Dagger Attack Scroll: Greater", 2043302, 1, 1)


def test_a_shortened_name_of_another_category_than_the_tab_keeps_its_text(monkeypatch):
    own_tab(monkeypatch, "etc")
    pixels = empty_shop()
    write(pixels, OWN, 0, "Return Scroll to Forgotten...", 250)
    row = read(pixels).value.own[0]
    assert (row.name, row.id) == ("Return Scroll to Forgotten...", None)


def test_a_shortened_name_that_could_be_several_keeps_its_text():  # any of ten
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Return Scroll to...", 400)
    row = read(pixels).value.stock[0]
    assert (row.name, row.id) == ("Return Scroll to...", None)
