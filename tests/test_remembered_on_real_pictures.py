"""The Debugger's remembered parts on the owner's real covered pictures (plan step 6 of the item
2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state).

The crops in fixtures/windows/covered are cut from the owner's Windows pictures at the interface's own size: the player
shop's rows and scroll bar, and the inventory's tabs and slots, never a title, a seller or another player's name (design 14.5).
crops.json says where each comes from, what the Windows session read in it, and which picture of the same shop or inventory
came before it. Each crop is pasted at its region into a black window of its panel's size and read with the `windows` font
set, so the title and the seller are None (the scroll bar is unread in one of the 14 shop pictures, t10, where the item's picture lies over its thumb). A player's shop goes by
`leafpeek.helpers.RememberedShop` since 2026-12-24, which shows nothing old of a shop that neither names, so there a made-up title and
seller stand in for them ("full key"), or a title alone ("title only"). The expected results are those of the Windows session's simulation of the revised rule, except
that rows 1, 2, 4 and 6 of t5 to t9 and the shortened scroll rows of 184020, 184227, 184236 and 184311, unread then, are now
read by their tier's picture (the scroll-icon item, 2026-12-14), so t8 and t9 keep rows 2 and 4 from t5 to t7 as well;
and row 6 of 184541 and 184550 (Iron Truncheon), unread then only because the item table lacked the name, is read since the
tables were brought up to OSMS's files of 2026-12-09 (2026-12-14). Each inventory slot's `covered` was added on 2026-12-18, when
slots got that field; every slot that says it is in plain view was checked by eye."""

from __future__ import annotations

import re
import json
from functools import cache
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import inventory, player_shop, shop
from leafpeek.engine import glyphs
from leafpeek.host.plugins import plain
from leafpeek.plugin import Area, Row, State, Value
from leafpeek.plugins.debugger import main
from leafpeek.plugins.debugger.main import items
from on_overlay import on_display

COVERED = Path(__file__).parent / "fixtures" / "windows" / "covered"
ABOUT = json.loads((COVERED / "crops.json").read_text(encoding="utf-8"))
CROPS = {c["crop"]: c for c in ABOUT["crops"]}
AREAS = {"player_shop": Area(0, 0, 1024, 800, "", 2), "inventory": Area(100, 50, 348, 552, "", 2)}
BAR = ("first_row_visible", "last_row_visible", "scroll_position")


@cache
def reading(crop: str) -> dict:
    """The crop's value as a plugin gets it, read as the Windows session read it."""
    about = CROPS[crop]
    region, (width, height) = about["region"], ABOUT["panel_window_size"][about["panel"]]
    pixels = cv2.imread(str(COVERED / crop), cv2.IMREAD_COLOR)
    window = np.zeros((max(height, region["y"] + region["height"]), max(width, region["x"] + region["width"]), 3), np.uint8)
    window[region["y"]:region["y"] + pixels.shape[0], region["x"]:region["x"] + pixels.shape[1]] = pixels
    glyphs.clear_caches()
    token = extend._FONT_SET.set(ABOUT["font_set"])
    try:
        if about["panel"] == "player_shop":
            return plain(player_shop.read_window(window))
        return plain(inventory.InventoryReader().read(window)["inventory"].value)
    finally:
        extend._FONT_SET.reset(token)
        glyphs.clear_caches()


def _key(value: dict, key: str) -> dict:
    """The player shop's key as a test case gives it: a made-up title and seller added (the same in both pictures), the title alone, both with the
    scroll bar unread, or neither ("bar only": as read)."""
    if "rows" not in value or key == "bar only":
        return value
    named = {**value, "title": "Made-up wares", "seller": None if key == "title only" else "Seller"}
    return {**named, **{n: None for n in BAR}} if key == "no bar" else named


NUMBERED = re.compile(r" *(?:\?\+)?(\d+)\??\. ")  # a row's number, also in a player's shop whose page is not known, `?+2`, or whose last page alone is, `10?`


def remembered(before: str | dict, after: str, key: str = "full key") -> tuple[list[int], list[int]]:
    """The places the Debugger draws from its memory when `after` is shown after `before` (a crop, or a value made up): wholly,
    and in part (a field of the entry, such as its count). Every row drawn in `REMEMBERED` counts, whatever its text says; one
    that is not one of the two kinds fails the test."""
    panel = CROPS[after]["panel"]
    memory = main.Remembered()
    for time, value in ((1.0, before if isinstance(before, dict) else reading(before)), (4.0, reading(after))):
        state = State(time, {panel: Value(_key(value, key), time, True)}, {panel: AREAS[panel]}, 2)
        drawing = on_display(items(state, memory=memory))
    rows = [r.parts[0].removesuffix(main.LEFT) for r in drawing if isinstance(r, Row) and r.colour == main.REMEMBERED and NUMBERED.match(r.parts[0])]
    whole = [text for text in rows if text.endswith(", from 3 s ago")]
    part = [text for text in rows if text.endswith(" from 3 s ago") and not text.endswith(", from 3 s ago")]
    assert len(whole) + len(part) == len(rows), rows
    # a last page's rows are numbered from the shop's first page: here as places in the picture, 1 to 6
    six = reading(after).get("scroll_position") == player_shop.SCROLL_END and key != "no bar"
    return tuple([int(NUMBERED.match(text)[1]) - 6 * six for text in kind] for kind in (whole, part))


@pytest.mark.parametrize("crop", CROPS)
def test_each_crop_reads_as_on_windows(crop):
    found = reading(crop)
    expected = CROPS[crop]["reading"]
    if "slots" in expected:  # they were read before a slot told what else it could be, and none of these items shares its picture
        expected = {**expected, "slots": [{**slot, "could_be": []} for slot in expected["slots"]]}
    assert {n: found.get(n) for n in expected} == expected
    places = found["rows"] if "rows" in found else found["slots"]
    unread = [n for n, p in enumerate(places, 1) if p is None or ("empty" in p and not p["empty"] and not p["name"])]
    assert unread == CROPS[crop]["not_read"]


KEPT = [  # the Windows session's simulation of the revised rule: before, after, kept wholly, kept for their count only
    *[(f"ps-{a}.png", f"ps-{b}.png", [2, 3, 4], []) for a in ("t5", "t6", "t7") for b in ("t8", "t9")],
    ("inv-t4.png", "inv-t5.png", [19, 24, 25], []),
    ("inv-t4.png", "inv-t6.png", [19, 24, 25], [20]),
    ("inv-t9.png", "inv-t8.png", [20, 25], [15]),  # backwards in time: t9 was taken before t8's pointer moved
    ("inv-t1.png", "inv-t2.png", [27], []),
    ("inv-t6.png", "inv-t8.png", [20], [15]),
]


KEYS = ["full key", "title only", "no bar"]


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("before, after, whole, count", KEPT, ids=[f"{b[:-4]} to {a[:-4]}" for b, a, _, _ in KEPT])
def test_covered_places_in_real_pictures_are_remembered(before, after, whole, count, key):
    """Criterion 16. The same answer whatever is known of the key."""
    assert remembered(before, after, key) == (whole, count)


@pytest.mark.parametrize("before, after", [(before, after) for before, after, _, _ in KEPT if before.startswith("ps-")])
def test_a_shop_that_neither_title_nor_seller_names_shows_nothing_old(before, after):
    """Two shops can have the same rows, and the rows alone decided here until 2026-12-24."""
    assert remembered(before, after, "bar only") == ([], [])


@pytest.mark.parametrize("key", KEYS)
def test_every_pair_of_the_same_shop_or_inventory_keeps_what_the_windows_simulation_kept(key):
    """Every earlier-to-later pair in crops.json, nothing kept that the simulation did not keep, nothing missed."""
    for pair in ABOUT["pairs_same_shop_in_time_order"]:
        assert remembered(pair["before"], pair["after"], key) == (pair["kept"], pair["kept_count_only"]), pair


@pytest.mark.parametrize("key", KEYS)
def test_two_different_shops_never_share_a_row(key):
    """All 156 pairs of two different shops are refused, 184311 to t10 and t11 among them (the seller and title covered)."""
    pairs = ABOUT["pairs_other_shops"]
    assert len(pairs) == 156 and {("ps-184311.png", "ps-t10.png"), ("ps-184311.png", "ps-t11.png")} <= {(p["before"], p["after"]) for p in pairs}
    for pair in pairs:
        assert remembered(pair["before"], pair["after"], key) == ([], []), pair


def _moved(value: dict, by: int) -> dict:
    """The list moved by `by` places (down the list when positive), the places past its end not read, each keeping its place."""
    name = "rows" if "rows" in value else "slots"
    places = value[name]
    blank = None if name == "rows" else {"name": None, "count": None, "id": None, "empty": False}
    moved = [places[n + by] if 0 <= n + by < len(places) else blank for n in range(len(places))]
    return {**value, name: [None if p is None else {**p, "place": places[n]["place"] if places[n] else p["place"]} for n, p in enumerate(moved)]}


def _shown_after(before: dict, after: dict, panel: str) -> list[str]:
    memory = main.Remembered()
    for time, value in ((1.0, before), (4.0, after)):
        drawing = on_display(items(State(time, {panel: Value(value, time, True)}, {panel: AREAS[panel]}, 2), memory=memory))
    return [r.parts[0] for r in drawing if isinstance(r, Row) and r.colour == main.REMEMBERED]


@pytest.mark.parametrize("by", [-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
def test_a_shop_list_moved_by_whole_rows_is_refused(by):
    for crop in (c for c in CROPS if c.startswith("ps-")):
        value = reading(crop)
        assert not _shown_after(_key(value, "full key"), _key(_moved(value, by), "no bar"), "player_shop"), crop


@pytest.mark.parametrize("by", [1, 5, 10, -1, -5, -10])
def test_an_inventory_moved_is_refused(by):
    for crop in (c for c in CROPS if c.startswith("inv-")):
        value = reading(crop)
        assert not _shown_after(value, _moved(value, by), "inventory"), crop


# The Mac: an NPC shop, cut from the owner's recording `sweatbottom-shop` (frames 13 to 52), the window only, its mesos painted
# over. There is no Mac pair of one player shop, so player shops are covered by the Windows crops above.

MAC = Path(__file__).parent / "fixtures" / "remembered" / "sweatbottom-shop"
NPC_AREA = Area(500, 50, 922, 752, "", 2)


@cache
def npc_reading(frame: int) -> dict:
    window = cv2.imread(str(MAC / f"frame-{frame:03d}.png"), cv2.IMREAD_COLOR)
    glyphs.clear_caches()
    token = extend._FONT_SET.set("crossover")  # the Mac's
    try:
        return plain(shop.ShopReader().read(window)["shop"].value)
    finally:
        extend._FONT_SET.reset(token)
        glyphs.clear_caches()


def test_an_npc_shop_on_the_mac_keeps_its_covered_rows():
    """Each picture given straight after the one before, as the Debugger would see them (the planner's check of the revised
    rule, 2026-12-13). Rows count stock first, then the player's own list (3 + 6 in frames 49 to 52, 6 + 6 before)."""
    expected = {15: [9, 11, 12], 27: [], 28: [1], 29: [3, 4, 5, 6, 9, 10, 11, 12], 31: [3, 4, 5, 6, 10, 11, 12],
                49: [], 50: [], 51: [], 52: []}
    memory, found = main.Remembered(), {}
    for time, frame in enumerate((13, 15, 27, 28, 29, 31, 49, 50, 51, 52), 1):
        drawing = on_display(items(State(float(time), {"shop": Value(npc_reading(frame), float(time), True)}, {"shop": NPC_AREA}, 2), memory=memory))
        found[frame] = [int(r.parts[0].split(".")[0]) for r in drawing if isinstance(r, Row) and r.colour == main.REMEMBERED]
    del found[13]
    stock = {frame: len(npc_reading(frame)["stock"]) for frame in (49, 50, 51)}
    expected.update({50: [stock[50] + 1], 51: [stock[51] + n for n in (2, 3, 4, 5)]})  # own rows 1, and 2 to 5
    assert found == expected


def _made_up_clear_before(crop: str) -> dict:
    """The crop's own reading with each row not read filled with a made-up row at its place, the same bar fields: a picture of
    the same shop with nothing covered, which no real picture gives for these shops."""
    value = reading(crop)
    rows = [row if row is not None else {"name": f"Made-up {n}", "id": None, "category": "Etc", "count": 1, "per_bundle": 1,
                                          "price": 1000 + n, "sold": False, "place": [5, 156 + 40 * n, 199, 36]}
            for n, row in enumerate(value["rows"])]
    return {**value, "rows": rows}


MADE_UP = [c for c in CROPS if "kept_against_a_made_up_clear_before" in CROPS[c]]


@pytest.mark.parametrize("crop", MADE_UP)
def test_each_covered_shop_picture_keeps_its_rows_against_a_clear_picture_of_it(crop):
    """Criterion 16 for the covered pictures that have no earlier real picture with those rows read (184311, t10 and t11
    among them): against a clear picture made from their own reading, every covered row is remembered, as the Windows
    session's simulation found (`kept_against_a_made_up_clear_before`). Row 6 of 184541 and 184550, unread then only because
    the item table lacked Iron Truncheon, is read since the tables' refresh of 2026-12-14, so they keep nothing."""
    assert len(MADE_UP) == 14
    assert remembered(_made_up_clear_before(crop), crop) == (CROPS[crop]["kept_against_a_made_up_clear_before"], [])
