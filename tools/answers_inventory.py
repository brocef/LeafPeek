"""The answer book of the inventory for the Rust version: the inventory's reader, slots on cooldown and beside the pointer's hand, an item being dragged, the hand
given from one window to the next, pictures learned in play, and the tables of items and of shared pictures. The form is that of tools/answers.py, with its arrays packed (answers_packed.py).

    python tools/answers_inventory.py write          writes rust/books/inventory.jsonl
    python tools/answers_inventory.py check          says whether Python still gives its answers, and writes nothing
    python tools/answers_inventory.py wide <file>    many more cases by chance (`--count`), into a file outside the repository: for `leafpeek-dev functions`
    python tools/answers_inventory.py odd <file>     so many cases near the limits, of which the book has some (`ODD`)
    python tools/answers_inventory.py tests <file>   what Python's own tests ask of these functions, at most `--count` of each function in each test
    python tools/answers_inventory.py kept           the slots, windows and scroll bars of the data folder's pictures, into rust-books/inventory.jsonl there

The data folder's pictures show other players' names, so that book stays there and only counts are printed."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import answers  # it puts this tree first on the import path
import answer_functions
import answers_engine
import answers_engine_learning
import answers_packed

ROOT = answers.ROOT
sys.path.insert(0, str(ROOT / "tests"))

import fakes  # noqa: E402
from chrome_like import STARTS, through_browser  # noqa: E402
from kept_pictures import cleared, kept  # noqa: E402
from test_browser_cooldown import SHORT as SHORT_UNDER, banded  # noqa: E402
from test_inventory import CONTENTS, GREYS, PINKS, with_items, write_count  # noqa: E402
from test_learning import made  # noqa: E402

from leafpeek import extend  # noqa: E402
from leafpeek.builtin import inventory, pointer, slots  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402
from leafpeek.tables import icons, items  # noqa: E402

BOOK = answers.BOOKS / "inventory.jsonl"
MODULES = (inventory, items, pointer, slots)
CONSTANTS = {
    "inventory": ("COLUMNS ROWS FIRST PITCH TAB_ROW TABS CHOSEN FLASHING TOTAL SLOT_FRAME NEAR_TITLE ARROW ARROWS HANDLE_EDGE NEAR_BAR NEAR_BAR_LIGHT NEAR"),
    "items": "SAME_SENT SAME_SENT_UNDER",
    "pointer": "DRAGGED AROUND CARRIES BESIDE",
    "slots": "FRAME",
}
TABS = (*inventory.TABS, None)
WINDOW, BAR = (inventory.InventoryWindow.areas[name] for name in ("window", "scroll_bar"))
PART = (276, 174)  # the window's height and width
Case = tuple[str, str, dict[str, Any]]


def _reading(given: dict[str, Any], function: Callable[[], Any], picture: np.ndarray | None = None) -> Any:
    """What a function gives while a picture is read as `browser`, `letters` and `start` say. With `picture`, that is the one the readers share."""
    frame = None if picture is None else extend.Frame(picture, start=given.get("start"))
    token = extend._FRAME.set(frame)
    try:
        with extend._reading_as(given["browser"], given.get("letters", "crossover")):
            return function()
    finally:
        extend._FRAME.reset(token)


def _place(at: list[int]) -> tuple[slice, slice]:
    top, left, height, width = at
    return np.s_[top:top + height, left:left + width]


def _start(start: list[int] | None) -> tuple[int, int] | None:
    return None if start is None else tuple(start)


def constant(name: str) -> list[float | str]:
    module, one = name.split(":")
    return list(answer_functions._parts(getattr(next(m for m in MODULES if m.__name__.endswith(f".{module}")), one)))


def tab(row: np.ndarray, browser: bool) -> str | None:
    """The tab told from the window's row `TAB_ROW`."""
    whole = np.zeros((inventory.TAB_ROW + 1, *row.shape[1:]), np.uint8)
    whole[inventory.TAB_ROW:] = row
    return _reading({"browser": browser}, lambda: inventory._tab(whole))


def mesos(area: np.ndarray, **given: Any) -> int | None:
    x, y, width, height = inventory.TOTAL
    whole = np.zeros((y + height, x + width, 3), np.uint8)
    whole[y:, x:] = area
    return _reading(given, lambda: inventory._mesos(whole))


def slot(part: np.ndarray, x: int, y: int, tab: str | None, over: np.ndarray | None, **given: Any) -> inventory.Slot:
    start = _start(given["start"])
    return _reading(given, lambda: inventory._whole_slot(part, x, y, tab, over, start))


def slot_in_turn(part: np.ndarray, asked: list[dict[str, Any]]) -> list[inventory.Slot]:
    """The same pixels asked about in several ways one after the other. Python answers each with nothing remembered; Rust remembers its answers from one to the
    next, so that it answers wrongly when something that the answer depends on is no part of what it remembers them by."""
    return [slot(part, **one) for one in asked]


def located(picture: np.ndarray, browser: bool) -> list[int] | str:
    """Where the window's title is found, or why it is not."""
    found = _reading({"browser": browser}, lambda: inventory.InventoryWindow().locate(picture))
    return found.reason if isinstance(found, extend.Reading) else [found.x, found.y]


def panel() -> dict[str, Any]:
    """Where each reader's part of the window is, and which values are announced when they change."""
    areas = {reader.name: inventory.InventoryWindow.areas[reader.area] for reader in inventory.EXTENSION.readers}
    return {"areas": {name: [area.x, area.y, area.width, area.height] for name, area in areas.items()},
            "announced": {value.name: value.announced for value in inventory.EXTENSION.values}}


def read_window(reader: str, picture: np.ndarray, window: list[int], **given: Any) -> dict[str, Any]:
    """What one of the two readers gives for its area at this place of the picture (top, left, height, width)."""
    given["start"], picture = _start(given["start"]), np.ascontiguousarray(picture)
    its = next(one for one in inventory.EXTENSION.readers if one.name == reader)
    found = _reading(given, lambda: its.read(picture[_place(window)]), picture)
    return {name: {"value": reading.value, "reason": reading.reason} for name, reading in found.items()}


def hands_in_turn(picture: np.ndarray, windows: list[list[int]], browser: bool) -> list[Any]:
    """What `pointer.finds` gives for each of these windows of one picture, one after the other."""
    picture = np.ascontiguousarray(picture)
    return _reading({"browser": browser}, lambda: [[list(one) for one in pointer.finds(picture[_place(at)])] for at in windows], picture)


def dragged(picture: np.ndarray, window: list[int], beside: list[int], below: int, browser: bool, alone: bool) -> np.ndarray | None:
    """`pointer.hand_dragging`: as the readers ask it, or `alone`, as it is asked after them."""
    picture = np.ascontiguousarray(picture)
    return _reading({"browser": browser}, lambda: pointer.hand_dragging(picture, *window, tuple(beside), below), None if alone else picture)


def hand_over(picture: np.ndarray, browser: bool) -> list[Any]:
    """`pointer.hand_over` as the NPC shop asks it, without an item that could be dragged; and each hand's own shape."""
    return _reading({"browser": browser}, lambda: [pointer.hand_over(picture), [[name, pointer.solid(name)] for name, _, _ in pointer.search(picture)]])


def counted(slot: np.ndarray, left: int, cooldown: bool, hand: np.ndarray | None, **given: Any) -> int | None:
    return _reading(given, lambda: slots.count(slot, left, cooldown, hand))


class Learned:
    """Learned pictures as `items.nearest` asks for them."""

    def __init__(self, arts: np.ndarray) -> None:
        self.fingerprints, self.pictures, self.cooled = tuple(map(slots.fingerprint, arts)), arts, slots.cooled(arts).astype(np.uint8)

    def sent(self, start: items.Start) -> tuple[np.ndarray, np.ndarray]:
        sent = items.as_sent(self.pictures, *start)
        return sent, slots.cooled(sent).astype(np.uint8)


def nearest(slot: np.ndarray, learned: np.ndarray | None, start: list[int] | None) -> list[Any]:
    """The fingerprint of the picture that a browser's slot is nearest to, the first row of a band, and whether the mouse covers the slot."""
    found, top = _reading({"browser": True}, lambda: inventory.nearest(slot, None if learned is None else Learned(learned), _start(start)))
    # The picture itself only in the game's own colours: OpenCV's last digits are part of the others
    own = found and start in (None, [0, 0], (0, 0))
    return [found and found[0], top, found and _reading({"browser": True}, lambda: inventory.under_hand(slot, found[1])), found[1] if own else None]


def _item(item: items.Item) -> list[Any]:
    return [item.name, item.category, list(item.ids), item.sub_category, item.cash, sorted(item.sub_categories), item.one_item]


def item(name: str) -> dict[str, Any]:
    found = items.all_named(name)
    return {"all": [_item(one) for one in found], "several": items.several(name), "ids": [(one := items.named(name)) and one.id, *[(one := items.named(name, {c})) and one.id for c in CATEGORIES]],
            "known": [items.known(name), *[items.known(name, c) for c in CATEGORIES]], "identified": [(one := items.identify(name, c)) and one.name for c in CATEGORIES],
            "icon": icons.find(name), "pictured": items.picture_known(name)}


CATEGORIES = ("Equip", "Use", "Setup", "Etc", "Cash")


def _checksum(lines: list[Any]) -> list[Any]:
    """How many lines there are, and a checksum of them (FNV-1a in 64 bits), for tables that are too long for a book."""
    found = 0xcbf29ce484222325
    for byte in "".join(json.dumps(answers.written(line), ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines).encode():
        found = (found ^ byte) * 0x100000001b3 & 0xffffffffffffffff
    return [len(lines), f"{found:016x}"]


def table(what: str) -> list[Any]:
    """One of the tables as a whole."""
    every = items.table()
    names = sorted({one.name for one in every})
    lines: dict[str, Callable[[], list[Any]]] = {
        "items": lambda: [_item(one) for one in every],
        "ids": lambda: [[i, items.by_id(i).name, items.osms_url(i), items.gender(i), icons.find(i)] for i in sorted(i for one in every for i in one.ids)],
        "genders": lambda: [[one.of_gender("M"), one.of_gender("F")] for one in every],
        "names": lambda: [[items.several(name), icons.find(name), items.picture_known(name)] for name in names],
        "categories": lambda: [list(items.names(category)) for category in CATEGORIES],
        "tabs": lambda: [[icons.name_in_tab(name, tab), list(icons.could_be(name, tab))] for name in names for tab in (*TABS, "other")],
        "pictures": lambda: [[f, items.pictured(f), items.has_picture(f), items.shipped(f)] for f in sorted(items._pictures())],
    }
    return _checksum(lines[what]())


ASKED: dict[str, Callable[..., Any]] = {
    "constant": constant,
    "inventory_tab": tab,
    "inventory_mesos": mesos,
    "inventory_slot": slot,
    "slot_in_turn": slot_in_turn,
    "cooled_alike": slots.cooled_alike,
    "engine_learner": answers_engine_learning.engine_learner,
    "located": located,
    "panel": panel,
    "read_window": read_window,
    "hands_in_turn": hands_in_turn,
    "dragged": dragged,
    "hand_over": hand_over,
    "counted": counted,
    "cooldown_top": lambda slot, browser: _reading({"browser": browser}, lambda: slots.cooldown_top(slot)),
    "nearest": nearest,
    "as_sent": lambda picture, start: items.as_sent(picture[None], *start)[0],
    "same_picture": icons.same_picture,
    "item": item,
    "by_id": lambda item_id: [items.osms_url(item_id), items.gender(item_id), icons.find(item_id)],
    "table": table,
}


# The cases.

EMPTY, FRAME = np.array(slots.EMPTY, np.uint8), np.array(slots.FRAME, np.uint8)
SCROLL = "Return Scroll to My Home"
WAYS: tuple[tuple[bool, tuple[int, int] | None], ...] = ((False, None), *((True, start) for start in STARTS))


def counted_art(name: str | np.ndarray, count: str = "") -> np.ndarray:
    """An item's picture with this count over it."""
    art = kept(name) if isinstance(name, str) else name.copy()
    write_count(art, count)
    return art


def framed(art: np.ndarray, frame: tuple[int, int, int] = slots.FRAME, around: int = 8) -> np.ndarray:
    """A slot with the window's colour round it."""
    pixels = np.full((slots.SIZE + 2 * around, slots.SIZE + 2 * around, 3), frame, np.uint8)
    pixels[around:-around, around:-around] = art
    return pixels


def as_seen(pixels: np.ndarray, way: tuple[bool, tuple[int, int] | None], seed: int = 0) -> np.ndarray:
    browser, start = way
    return through_browser(pixels, *start, seed=seed) if browser else pixels


def slot_case(name: str, pixels: np.ndarray, way: tuple[bool, tuple[int, int] | None], tab: str | None = "use", over: np.ndarray | None = None, letters: str = "crossover",
              cut: tuple[int, int, int, int] = (1, 1, 1, 1)) -> Case:
    """A slot of a picture made by `framed`, with its frame; `cut`: how many pixels of it are left above, below, left and right (negative: of the slot itself)."""
    above, below, before, after = cut
    middle = pixels.shape[0] // 2 - slots.SIZE // 2
    its = np.s_[middle - above:middle + slots.SIZE + below, middle - before:middle + slots.SIZE + after]
    return "inventory_slot", name, {"part": pixels[its].copy(), "x": before, "y": above, "tab": tab, "over": None if over is None else over[its].copy(),
                                    "start": way[1], "browser": way[0], "letters": letters}


def way_name(way: tuple[bool, tuple[int, int] | None]) -> str:
    return "exact" if not way[0] else "sent {}{}".format(*way[1])


def _slots() -> Iterator[Case]:
    for way in WAYS:
        its = way_name(way)
        yield slot_case(f"{its}, empty", as_seen(framed(np.full((32, 32, 3), EMPTY)), way), way)
        for name, count, tab in (("Red Potion", "63", "use"), ("Pet Food", "55", None), ("Blood Avarice", "", "equip"), ("Fire Boar's Tooth", "3", "etc"), ("Screw", "2000", "etc"),
                                 ("Torn Ledger Page", "4", "etc"), ("Torn Ledger Page", "4", "use")):
            if name == "Torn Ledger Page":
                name = SHARED_PICTURE
            yield slot_case(f"{its}, {name} {count} in {tab}", as_seen(framed(counted_art(name, count)), way), way, tab)
        for row in (1, 9, 18, 19, 27):
            yield slot_case(f"{its}, on cooldown from row {row}", as_seen(framed(banded(counted_art(SCROLL, "17"), row)), way), way)
        yield slot_case(f"{its}, on cooldown, cut off at the right", as_seen(framed(banded(counted_art(SCROLL, "2000"), 9)), way), way, cut=(1, 1, 1, -2))
        yield slot_case(f"{its}, unknown", as_seen(framed(made(1)), way), way)
        yield slot_case(f"{its}, unknown at a corner", as_seen(framed(made(1)), way), way, cut=(1, 0, 0, -2))
        grey = framed(made(1))
        grey[:, :9] = 128
        yield slot_case(f"{its}, unknown, its left side covered", as_seen(grey, way), way)
        over = np.zeros((48, 48), bool)
        for spot, (y, x) in {"in the slot's corner": (39, 39), "in the frame alone": (40, 20), "after the count": (33, 21)}.items():
            over[:] = False
            over[y, x] = True
            for item, art in (("unknown", made(1)), ("Red Potion", counted_art("Red Potion", "6"))):
                yield slot_case(f"{its}, {item}, the hand {spot}", as_seen(framed(art), way), way, over=over)
    yield from _plain()
    # The mouse over items of its own colours: how many pixels of the hand's colours still let the item be named
    for count in (18, 19, 20, 21, 22):
        art = kept("Red Potion")
        place = [(y, x) for y in range(2, 18) for x in range(12, 30) if (art[y, x] == EMPTY).all()][:count]
        for y, x in place:
            art[y, x] = slots.HAND[0]
        yield slot_case(f"{count} pixels of the hand's colour", framed(art), (True, None))
        yield slot_case(f"exact, {count} pixels of the hand's colour", framed(art), (False, None))


def _plain() -> Iterator[Case]:
    """An unknown item exactly at the limits of plain view."""
    dark = np.full((32, 32, 3), (40, 90, 160), np.uint8)
    for count in (39, 40, 41):  # pixels of the empty colour, some of them in the last row and the last column
        for side in ("last column", "last row"):
            art = dark.copy()
            spots = [(n, 31) for n in range(32)] if side == "last column" else [(31, n) for n in range(32)]
            for y, x in (spots + [(5, n) for n in range(5, 20)])[:count]:
                art[y, x] = EMPTY
            for browser in (False, True):
                yield slot_case(f"{count} pixels of the empty colour, {side}, {browser}", framed(art), (browser, None))
    for y, x in ((7, 7), (7, 40), (40, 7), (40, 40)):  # a corner of the frame belongs to no side
        pixels = framed(made(1))
        pixels[y, x] = 90
        for browser in (False, True):
            yield slot_case(f"the frame's corner at {y}, {x} covered, {browser}", pixels, (browser, None))
    for columns in (3, 4, 5):  # the hand's colours beside a blue: the item may still be covered
        art = np.full((32, 32, 3), EMPTY)
        art[3:10, 3:3 + columns], art[3:10, 3 + columns] = slots.HAND[0], (255, 120, 20)
        art[12:18, 14:28] = (40, 90, 160)
        for browser in (False, True):
            yield slot_case(f"{columns} columns of the hand's colour beside a blue, {browser}", framed(art), (browser, None))


SHARED_PICTURE = next(name for f in sorted(items._kept()[0]) if (name := items.pictured(f)) and icons.name_in_tab(name, "etc") is None and icons.name_in_tab(name, "use") is not None)


def under_hand(text: str, row: int, form: str, y: int, x: int, way: tuple[bool, tuple[int, int] | None]) -> tuple[np.ndarray, np.ndarray | None]:
    """The scroll with this count on cooldown, and the hand with its top left at (y, x) of the slot, with the hand's mask, in the middle of a picture."""
    canvas = np.full((96, 96, 3), slots.FRAME, np.uint8)
    canvas[32:64, 32:64] = banded(counted_art(SCROLL, text), row)
    seen = as_seen(fakes.pasted(canvas, *fakes.hand(form), 32 + y, 32 + x), way)
    return seen, _reading({"browser": way[0]}, lambda: pointer.hand_over(seen))


def _under_the_hand() -> Iterator[Case]:
    for n, (text, row, form, y, x) in enumerate(SHORT_UNDER):
        way = WAYS[n % len(WAYS)]
        seen, over = under_hand(text, row, form, y, x, way)
        yield slot_case(f"{way_name(way)}, {text} on cooldown from row {row} under {form} at {y}, {x}", seen, way, over=over)
    forms = sorted(fakes.HAND_FORMS)
    for n, (y, x) in enumerate((y, x) for y in range(-10, 32, 8) for x in range(-18, 32, 9)):
        way, form = WAYS[n % len(WAYS)], forms[n % len(forms)]
        seen, over = under_hand("554", 9, form, y, x, way)
        yield slot_case(f"{way_name(way)}, 554 on cooldown under {form} at {y}, {x}", seen, way, over=over)


def _counts() -> Iterator[Case]:
    """Counts on cooldown, exactly at each limit."""
    def case(name: str, slot: np.ndarray, browser: bool, hand: np.ndarray | None = None, cooldown: bool = True, left: int = 0, letters: str = "crossover") -> Case:
        return "counted", name, {"slot": slot, "left": left, "cooldown": cooldown, "hand": hand, "browser": browser, "letters": letters}

    dark = lambda text: slots.cooled(counted_art(np.full((32, 32, 3), EMPTY), text)).astype(np.uint8)  # noqa: E731
    top = slots.DIGITS_TOP - 1
    for browser in (False, True):
        way = "sent" if browser else "exact"
        for text in ("7", "17", "96", "200", "1000", "2000"):
            for letters in ("crossover", "windows"):
                yield case(f"{way}, {text}, letters {letters}", dark(text), browser, letters=letters)
        for text in ("200", "2000", "1111", "554"):
            for width in (32, 30, 29, 28, 27, 26):
                yield case(f"{way}, {text} in a slot {width} wide", dark(text)[:, :width], browser)
        after = top + 5, 13  # the place after 17 is columns 13 to 20
        for colour in ((255, 255, 221), (204, 204, 187), (0, 0, 0), (255, 255, 255), (170, 153, 136)):
            slot = dark("17")
            slot[after] = colour
            yield case(f"{way}, one pixel of {colour} after the count", slot, browser)
        for value in range(9, 17):  # the brightness of a grey is its value: least and most under the band
            for grey in (value, value + 129):
                slot = dark("17")
                slot[after] = grey
                yield case(f"{way}, a pixel {grey} bright after the count", slot, browser)
        for shift in (0, 1, 2):
            for channel in range(3):
                slot = dark("17")
                slot[top:top + 11, :13, channel] += np.uint8(shift)
                yield case(f"{way}, the count's channel {channel} {shift} brighter", slot, browser)
        for grey in (*range(44, 50), *range(87, 92)):  # the outline's most and the digits' least brightness under the band
            for inside in (False, True):
                slot, (its, edge) = dark("7"), _reading({"browser": browser}, slots._digits)["7"]
                slot[top:top + its.shape[0], :its.shape[1]][its if inside else edge] = grey
                yield case(f"{way}, the {'digit' if inside else 'outline'} {grey} bright", slot, browser)
    cape, shown = np.full((32, 32, 3), EMPTY), slots._art()[0]
    cape[top:top + 11, slots.ART_LEFT:slots.ART_LEFT + shown.shape[1]] = shown[:, :32 - slots.ART_LEFT]
    for text in ("1", "7", "11", "17", "71", "77", "111", "117", "200", "444", "1111", "2000"):  # over the one picture that is known where a count ends
        for browser in (False, True):
            slot = counted_art(cape, text)
            yield case(f"{text} over the cape, {browser}", slot, browser, cooldown=False)
            yield case(f"{text} over the cape, 30 wide, {browser}", slot[:, :30], browser, cooldown=False)
    for row in (4, 5, 7):  # two pixels of a digit's own colours, in the last column of the next digit's place and one further
        for column in (20, 21):
            slot = counted_art(np.full((32, 32, 3), EMPTY), "17")
            slot[top + 1 + row:top + 3 + row, column] = slots.FILL[row:row + 2]
            yield case(f"digits' colours at row {row}, column {column}", slot, False, cooldown=False)
    for colour in ((0, 16, 0), (0, 17, 0), (0, 17, 2), (1, 17, 2), (0, 18, 0)):  # just darker and just brighter than anything under a band
        slot = dark("17")
        slot[after] = colour
        yield case(f"sent, one pixel of {colour} after the count", slot, True)
    mask = np.zeros((32, 32), bool)
    for y, x in ((top, 13), (top - 1, 13), (top + 10, 20), (top + 11, 20), (top + 10, 21), (top, 12)):
        mask[:] = False
        mask[y, x] = True
        for browser in (False, True):
            for cooldown in (False, True):
                slot = dark("17") if cooldown else counted_art(np.full((32, 32, 3), EMPTY), "17")
                yield case(f"{'sent' if browser else 'exact'}, the hand at {y}, {x}, {'on cooldown' if cooldown else 'plain'}", slot, browser, mask.copy(), cooldown)
    yield case("nothing", np.zeros((0, 0, 3), np.uint8), False)
    yield case("two columns further", np.roll(counted_art(np.full((32, 32, 3), EMPTY), "17"), 2, 1), False, cooldown=False, left=2)


def _in_turn() -> Iterator[Case]:
    """The same pixels with one thing after the other changed that is told beside them."""
    def case(name: str, pixels: np.ndarray, ways: list[dict[str, Any]], differ: list[tuple[int, int]]) -> Case:
        """`differ`: which of the ways must have different answers, or the case would show nothing."""
        part = pixels[7:41, 7:41].copy()
        usual = {"x": 1, "y": 1, "tab": "use", "over": None, "start": None, "browser": False, "letters": "crossover"}
        asked = [usual | way for way in ways]
        found = slot_in_turn(part, asked)
        if any(found[one] == found[other] for one, other in differ):
            raise ValueError(f"{name}: {found}")
        return "slot_in_turn", name, {"part": part, "asked": asked + asked}  # the second time all of them are remembered

    potion = framed(counted_art("Red Potion", "63"))
    yield case("another tab", framed(counted_art(SHARED_PICTURE, "4")), [{"tab": tab} for tab in ("use", "etc", None)], [(0, 1), (1, 2)])
    hands = [None]
    for y, x in ((1 + slots.DIGITS_TOP + 4, 1 + 17), (4, 25)):  # where a further digit of the count would be, and far from it
        hands.append(np.zeros((34, 34), bool))
        hands[-1][y, x] = True
    yield case("another hand's mask", potion, [{"over": hand} for hand in hands], [(0, 1), (1, 2)])
    yield case("another hand's mask over an unknown item", framed(made(1)), [{"over": hand} for hand in hands[:2]], [(0, 1)])
    yield case("another place", potion, [{"x": x, "y": y} for x, y in ((1, 1), (0, 1), (1, 0))], [(0, 1), (0, 2)])
    for start in ((1, 0), (0, 1)):
        # an item that a picture sent from this start no longer shows nearly enough in the game's own colours
        for art, name in ((art, items.pictured(f)) for f, art in zip(*items._kept())):
            sent = items.as_sent(art[None], *start)[0]
            named = [_reading({"browser": True}, lambda: inventory._slot(sent, "use", None, its)).name for its in (start, (0, 0))]  # noqa: B023
            if named == [name, None]:
                break
        else:
            raise ValueError(f"every item is named without its start {start}")
        yield case(f"another start than {start}", framed(sent), [{"start": list(its) if its else None, "browser": True} for its in (start, (0, 0), None, (1, 1))], [(0, 1), (0, 2)])
    near = framed(np.clip(kept("Red Potion").astype(int) + 3, 0, 255).astype(np.uint8))
    yield case("a browser's or the game's own", near, [{"browser": browser} for browser in (False, True)], [(0, 1)])


def _few_compared() -> Iterator[Case]:
    """Items with so few pixels of their own that one more or one less decides whether a slot under a cooldown's band shows them. No picture that comes with
    LeafPeek is so small, but one that was learned in play can be."""
    top = 9  # so the band's soft edge is rows 7 and 8, which are not compared
    rows, columns = items.FINGERPRINT
    least = slots.SOLID_COMPARED
    for many in (least - 1, least):
        art = np.full((32, 32, 3), EMPTY)
        above = [(y, x) for y in range(rows.start, top - slots.EDGE) for x in range(columns.start, columns.stop)][:15]
        below = [(y, x) for y in range(top, rows.stop) for x in range(columns.start, columns.stop - 4)][:many - len(above)]
        edge = [(y, x) for y in range(top - slots.EDGE, top) for x in range(columns.start, columns.stop - 4)]
        outside = [(y, x) for y in range(18, 22) for x in range(14, 24)]
        for y, x in above + below + edge + outside:
            art[y, x] = (40, 90 + 5 * (x % 7), 160)
        slot = banded(art, top)
        if slots.cooldown_top(slot) != top or slots.cooled_alike(slot, top, art) != (many == least):
            raise ValueError(f"{many} pixels are not at the limit")
        yield "cooled_alike", f"{many} of the item's own pixels compared", {"slot": slot, "top": top, "art": art}
        # The same as it goes in play: the item was learned in plain view, and its slot has no name when it is under a band
        window = framed(slot)
        its = inventory.Inventory("etc", (inventory.Slot(place=(8, 8, 32, 32)),), None)
        steps = [["picture", slots.fingerprint(art), 0, "Odd Leaf", False],
                 ["complete", 1, {"inventory": answers_engine.reading_of(extend.Reading.of(its))}, {"inventory": answers.written(answers_engine_learning.ReadArea(0, 0, 48, 48, ""))}]]
        learned = answers_engine_learning.engine_learner({}, [answers_packed.written(art), answers_packed.written(window)], steps)[1][0][0]["name"]
        if learned != ("Odd Leaf" if many == least else None):
            raise ValueError(f"with {many} pixels the learned item is {learned}")
        yield "engine_learner", f"a learned item with {many} of its own pixels compared under a band", {"files": {}, "pictures": [answers_packed.written(art), answers_packed.written(window)], "steps": steps}


def _bands() -> Iterator[Case]:
    under = slots.cooled(slots.EMPTY)
    for browser in (False, True):
        way = "sent" if browser else "exact"
        for row in (0, 1, 2, 17, 29, 30, 31):
            slot = np.full((32, 32, 3), EMPTY)
            slot[row:] = under
            yield "cooldown_top", f"{way}, from row {row}", {"slot": slot, "browser": browser}
        for shift in range(-5, 6):
            for channel in range(3):
                slot = np.full((32, 32, 3), 40, np.uint8)
                colour = under.copy()
                colour[channel] += shift
                slot[12, 4:6] = colour
                yield "cooldown_top", f"{way}, two pixels, channel {channel} {shift} off", {"slot": slot, "browser": browser}
        for many in (0, 1, 2, 3):
            slot = np.full((32, 32, 3), 40, np.uint8)
            slot[12, 0:many], slot[15, 4:4 + many] = under, under
            yield "cooldown_top", f"{way}, {many} pixels in a row", {"slot": slot, "browser": browser}
        for off in (0, 1, 8, 9):
            for row in (11, 12, 30, 31):
                slot = np.full((32, 32, 3), 40, np.uint8)
                slot[12, 4:8], slot[row, 20] = under, EMPTY - np.uint8(off)
                yield "cooldown_top", f"{way}, a pixel {off} from the empty colour in row {row}", {"slot": slot, "browser": browser}
    yield "cooldown_top", "30 wide", {"slot": slot[:, :30], "browser": False}


def _with_off(own: np.ndarray, many: int, top: int | None) -> np.ndarray:
    """An item's picture with so many pixels of the part compared clearly different, as tests/test_items.py makes it."""
    shown = own.copy()
    if top is not None:
        shown[top:] = slots.cooled(shown[top:])
    part = shown[items.FINGERPRINT].reshape(-1, 3)
    part[:many] = np.where(part[:many] > 127, 0, 255)
    shown[items.FINGERPRINT] = part.reshape(16, 18, 3)
    return shown


def _nearest() -> Iterator[Case]:
    own = kept("Screw")
    for start, limits in ((None, (30, 20)), ((0, 0), (30, 20)), ((1, 0), (26, 17)), ((0, 1), (26, 17)), ((1, 1), (26, 17))):
        base = own if start in (None, (0, 0)) else items.as_sent(own[None], *start)[0]
        for top, limit in ((None, limits[0]), (1, limits[1]), (9, limits[1])):
            for many in (limit, limit + 1):
                yield "nearest", f"Screw, {many} pixels off, a band from {top}, start {start}", {"slot": _with_off(base, many, top), "learned": None, "start": start}
    # The items that look most different from one start to another: each start has forms of its own
    arts = items._kept()[1]
    sent = {start: items.as_sent(arts, *start) for start in STARTS[1:]}
    part = (slice(None), *items.FINGERPRINT)
    for one_start, other in ((STARTS[1], STARTS[2]), (STARTS[1], STARTS[3]), (STARTS[2], STARTS[3])):
        apart = (np.abs(sent[one_start][part].astype(int) - sent[other][part]).max(-1) > items.OFF).sum((1, 2))
        for number in np.argsort(-apart, kind="stable")[:2].tolist():
            for start in (one_start, other):
                yield "nearest", f"as sent, picture {number}, start {start}", {"slot": sent[start][number], "learned": None, "start": start}
    one = made(1)
    for off in (31, 32, 33, 34):  # how far a pixel may be off, with one pixel fewer allowed
        slot = _with_off(own, 30, None)
        slot[17, 29] = np.where(own[17, 29] > 127, own[17, 29] - off, own[17, 29] + off)
        yield "nearest", f"30 pixels far off and one {off} off", {"slot": slot, "learned": None, "start": None}
    for off in (14, 15, 16):
        slot = _with_off(own, 20, 1)
        slot[17, 29] = np.where(slot[17, 29] > 60, slot[17, 29] - off, slot[17, 29] + off)
        yield "nearest", f"20 pixels far off under a band and one {off} off", {"slot": slot, "learned": None, "start": None}
    for start in (None, (1, 0), (1, 1)):
        for gap in (13, 14, 15, 16):  # a second picture that differs from the first in so many pixels
            other = one.copy()
            other[4:18, 12:28].reshape(-1, 3)[:0] = 0
            for n in range(gap):
                other[4 + n // 16, 12 + n % 16] = 255 - other[4 + n // 16, 12 + n % 16] // 2
            slot = one if start in (None, (0, 0)) else items.as_sent(one[None], *start)[0]
            yield "nearest", f"two learned pictures {gap} apart, start {start}", {"slot": slot, "learned": np.array([one, other]), "start": start}
    for n, (art, start) in enumerate((art, start) for art in (one, kept(SCROLL)) for start in STARTS):
        slot = through_browser(framed(banded(art, 9)), *start, seed=n)[8:40, 8:40]
        yield "nearest", f"learned, on cooldown {n}", {"slot": slot, "learned": np.array([one, made(2)]), "start": start}
    twice = kept("Red Potion")
    yield "nearest", "the same picture learned twice", {"slot": one, "learned": np.array([one, one]), "start": None}
    changed = twice.copy()
    changed[5:8, 20:22] = 255 - changed[5:8, 20:22]
    yield "nearest", "a learned picture nearly like a kept one", {"slot": twice, "learned": np.array([changed]), "start": None}
    for name in ("Fire Boar's Tooth", "Wild Boar Tooth"):
        yield "nearest", name, {"slot": kept(name), "learned": None, "start": None}
    for y, x in ((2, 4), (6, 10), (12, 16)):
        slot = fakes.pasted(framed(kept("Pet Food"), around=32), *fakes.hand("open"), 32 + y, 32 + x)[32:64, 32:64]
        yield "nearest", f"Pet Food under the hand at {y}, {x}", {"slot": slot, "learned": None, "start": (1, 0)}


def _tabs() -> Iterator[Case]:
    def row(colours: dict[str, tuple[int, int, int]], moved: tuple[int, int, int] = (0, 0, 0)) -> np.ndarray:
        its = np.full((1, 174, 3), 240, np.uint8)
        for name, colour in colours.items():
            its[0, inventory.TABS[name]] = np.clip(np.add(colour, moved), 0, 255)
        return its

    for browser in (False, True):
        for colour in (inventory.CHOSEN, *PINKS, *GREYS):
            for its in (*inventory.TABS, "use etc", "equip deco"):
                yield "inventory_tab", f"{colour} in {its}, {browser}", {"row": row(dict.fromkeys(its.split(), colour)), "browser": browser}
            for off in (-13, -12, -1, 1, 12, 13):
                yield "inventory_tab", f"{colour} {off} off, {browser}", {"row": row({"etc": colour}, (off, 0, -off)), "browser": browser}
        yield "inventory_tab", f"none, {browser}", {"row": row({}), "browser": browser}


def _mesos() -> Iterator[Case]:
    x, y, width, height = inventory.TOTAL
    from leafpeek.builtin.shop import digits

    def area(text: str, right: int = 4) -> np.ndarray:
        ink = drawn_digits(text)
        its = np.full((height, width, 3), 255, np.uint8)
        top = (height - ink.shape[0]) // 2
        its[top:top + ink.shape[0], width - right - ink.shape[1]:width - right][ink] = 0
        return its

    for letters in ("crossover", "windows"):
        drawn_digits = lambda text: _reading({"browser": False, "letters": letters}, lambda: digits().draw(text, 90, 1))[:, :90]  # noqa: E731
        for text in ("0", "1", "12", "987", "1,234", "56,789", "1,234,567", "88,888,888", "1234", "12,34", ",123", "1,23"):
            for browser in (False, True):
                yield "inventory_mesos", f"{text}, {letters}, {browser}", {"area": area(text, 0), "browser": browser, "letters": letters}
        for off in (1, 12, 13):
            its = area("1,234", 0)
            its = np.where(its > 127, its - off, its + off).astype(np.uint8)
            for browser in (False, True):
                yield "inventory_mesos", f"1,234, {off} off, {letters}, {browser}", {"area": its, "browser": browser, "letters": letters}
        its = area("1,234", 0)
        its[0, 0] = 128
        yield "inventory_mesos", f"one grey pixel, {letters}", {"area": its, "browser": True, "letters": letters}
    yield "inventory_mesos", "blank", {"area": np.full((height, width, 3), 255, np.uint8), "browser": False, "letters": "crossover"}


def _bars() -> Iterator[Case]:
    folder = ROOT / "tests" / "fixtures" / "inventory-bar"
    whole = [0, 0, BAR.height, BAR.width]

    def case(name: str, bar: np.ndarray, browser: bool) -> Case:
        return "read_window", name, {"reader": "inventory_part", "picture": bar, "window": whole, "browser": browser, "letters": "crossover", "start": None}

    bars = {path.stem: pictures.read(str(path)) for path in sorted(folder.glob("*.png"))}
    for name, bar in bars.items():
        for browser in (False, True):
            yield case(f"{name}, {browser}", bar, browser)
    blue, grey, handle = inventory._bar()
    clean = bars["whole"].copy()
    clean[:13], clean[189:202] = blue[:13], blue[13:]
    for row in (12, 13, 14, 164, 165):
        bar = clean.copy()
        bar[row:row + len(handle)] = handle
        yield case(f"the handle from row {row}", bar, False)
    two = clean.copy()
    two[20:45] = two[100:125] = handle
    yield case("two handles", two, False)
    mixed = bars["whole"].copy()
    mixed[:13] = blue[:13]
    yield case("arrows of both colours", mixed, False)
    grey_with = bars["whole"].copy()
    grey_with[50:75] = handle
    yield case("grey arrows with a handle", grey_with, False)
    for hidden in ((0,), (189,), (0, 189)):
        for name in ("top", "whole"):
            bar = bars[name].copy()
            for top in hidden:
                bar[top:top + 13] = 90
            yield case(f"{name}, arrows at {hidden} covered", bar, False)
    flat = np.array([(b, g, r) for b in range(-60, 61) for g in range(-60, 61) for r in range(-60, 61) if abs(114 * b + 587 * g + 299 * r) == 10_000])
    # The upper arrow is covered, so the lower one alone tells. One pixel of it is off by exactly the brightness allowed, where the last bit decides
    at = next((int(y), int(x)) for y, x in np.argwhere((blue[13:] >= 60).all(-1) & (blue[13:] <= 195).all(-1)))
    for change in [*map(tuple, flat[::3].tolist()), (60, 0, 0), (61, 0, 0), (-60, 0, 0), (-61, 0, 0), (0, 17, 0), (0, 18, 0), (0, 0, 33), (0, 0, 34)]:
        bar = bars["top"].copy()
        bar[:13] = 90
        bar[189 + at[0], at[1]] = np.add(blue[13 + at[0], at[1]], change)
        yield case(f"a pixel of the lower arrow {change} off", bar, True)


def _titles() -> Iterator[Case]:
    yield "panel", "panel", {}
    title = pictures.read(str(inventory.TEMPLATES / "inventory.png"))[..., :3]
    height, width = title.shape[:2]
    for browser in (False, True):
        for name, places in {"one": [(9, 14)], "two": [(9, 14), (9 + height + 3, 20)], "none": [], "at the edge": [(0, 0)], "cut off": [(-1, 5)]}.items():
            picture = np.full((2 * height + 30, width + 40, 3), 200, np.uint8)
            for y, x in places:
                its = title[max(0, -y):]
                picture[max(0, y):max(0, y) + len(its), x:x + width] = its
            yield "located", f"{name}, {browser}", {"picture": picture, "browser": browser}
    # Every pixel 20 off gives just the limit, which is not near enough any more; of the others so many hundredths are 19 off
    for hundredths in (0, 5, 30, 60, 100):
        off = np.where(np.random.default_rng(1).random((height, width, 1)) * 100 < hundredths, 19, 20)
        for more in (0, 1):
            picture = np.full((height + 20, width + 20, 3), 200, np.uint8)
            picture[8:8 + height, 7:7 + width] = np.where(title > 127, title.astype(int) - off - more, title.astype(int) + off + more)
            yield "located", f"{hundredths} of 100 pixels {19 + more} off, the rest {20 + more}", {"picture": picture, "browser": True}


def _windows() -> Iterator[Case]:
    def case(name: str, pixels: np.ndarray, way: tuple[bool, tuple[int, int] | None], place: tuple[int, int] = (100, 50), rows: int = 2, around: tuple[int, int] = (8, 24),
             letters: str = "crossover") -> Case:
        """The window's first rows of slots, with a little of the picture beside it."""
        left, top, height = place[0] - around[0], place[1], 44 + 34 * rows
        seen = as_seen(pixels[top:top + height, max(0, left):place[0] + 174 + around[1]].copy(), way)
        return "read_window", name, {"reader": "inventory", "picture": seen, "window": [0, place[0] - max(0, left), height, 174], "browser": way[0], "letters": letters, "start": way[1]}

    contents = {n: one for n, one in CONTENTS.items() if n < 10} | {4: ("Orange Potion", "2000")}
    for way in WAYS[:4:3]:
        yield case(way_name(way), with_items(contents), way)
    marked = with_items({7: ("Red Potion", "6")})[50:50 + 112, 92:92 + 200].copy()
    for row in (32, 33, 34):  # the tab is told by one row alone, and by one pixel of it
        pixels = marked.copy()
        pixels[31:36, 8:182] = 240
        pixels[row, 8 + inventory.TABS["use"]] = inventory.CHOSEN
        yield "read_window", f"the chosen tab in row {row}", {"reader": "inventory", "picture": pixels, "window": [0, 8, 112, 174], "browser": False, "letters": "crossover", "start": None}
    x, y = inventory.FIRST[0] + inventory.PITCH[0], inventory.FIRST[1] + inventory.PITCH[1]
    for name, side in {"above": (y - 1, slice(x, x + 32)), "below": (y + 32, slice(x, x + 32)), "left": (slice(y, y + 32), x - 1), "right": (slice(y, y + 32), x + 32), "nothing": (0, 0)}.items():
        pixels = marked.copy()  # an unknown item, and one side of its frame covered
        pixels[y:y + 32, 8 + x:8 + x + 32] = made(1)
        down, across = side
        pixels[down, slice(across.start + 8, across.stop + 8) if isinstance(across, slice) else across + 8] = 90
        yield "read_window", f"an unknown item covered {name}", {"reader": "inventory", "picture": pixels, "window": [0, 8, 112, 174], "browser": False, "letters": "crossover", "start": None}
    colours, where = fakes.hand("closed")
    for top in range(106, 112):  # a closed hand that leaves the window at its lower edge
        pixels = np.concatenate([marked, np.full((30, 200, 3), slots.FRAME, np.uint8)])
        yield "read_window", f"a closed hand from row {top}", {"reader": "inventory", "picture": fakes.pasted(pixels, colours, where, top, 60), "window": [0, 8, 112, 174], "browser": False,
                                                               "letters": "crossover", "start": None}
    # A closed hand beside the window, whose item reaches a slot; and hands that carry nothing, or are too far
    for form in ("closed", "closed-thumb-out", "open"):
        colours, where = fakes.hand(form)
        for left in (-31, -28, 172, 188, 189):
            pixels = fakes.pasted(with_items({5: ("Red Potion", "63"), 9: ("Pet Food", "55")}), colours, where, 50 + 90, 100 + left)
            yield case(f"{form} at column {left}", pixels, WAYS[0], rows=2)
    colours, where = fakes.hand("closed")
    yield case("sent, a closed hand over a slot", fakes.pasted(with_items(contents), colours, where, 50 + 50, 100 + 70), WAYS[2])
    whole = with_items(CONTENTS)
    yield "read_window", "the whole window", {"reader": "inventory", "picture": whole[50:50 + PART[0], 100:100 + PART[1]].copy(), "window": [0, 0, *PART], "browser": False, "letters": "windows", "start": None}


def _hands() -> Iterator[Case]:
    ground = np.full((90, 120, 3), slots.FRAME, np.uint8)
    windows = [[0, 0, 90, 60], [0, 60, 90, 60], [40, 20, 50, 80], [0, 0, 20, 120]]
    for form in ("closed", "open", "leaning-mouse-red"):
        for top, left in ((30, 20), (30, 45), (30, 70), (-4, 20), (62, 50)):
            picture = fakes.pasted(ground, *fakes.hand(form), top, left)
            for turn in (windows, windows[::-1]):
                yield "hands_in_turn", f"{form} at {top}, {left}, {'first' if turn is windows else 'last'} window first", {"picture": picture, "windows": turn, "browser": False}
        yield "hands_in_turn", f"sent, {form}", {"picture": through_browser(picture), "windows": windows, "browser": True}
        # The second window shows ever fewer of the hand's own pixels: from HAND_SEEN on it has the hand
        picture = fakes.pasted(ground, *fakes.hand(form), 30, 40)
        yield "hands_in_turn", f"{form}, cut off column by column", {"picture": picture, "windows": [[0, 0, 90, 120], *([0, n, 90, 120 - n] for n in range(56, 74))], "browser": False}
        yield "hands_in_turn", f"{form}, cut off row by row", {"picture": picture, "windows": [[0, 0, 90, 120], *([n, 0, 90 - n, 120] for n in range(48, 64)), [0, 0, 32, 120], [0, 0, 36, 120]], "browser": False}
    # A hand of which one pixel too few of its own is in sight, while other pixels of the hand's colours are elsewhere in the window
    for form, top, left in (("leaning", 62, 50), ("open", 30, 115)):
        picture = fakes.pasted(ground, *fakes.hand(form), top + 20 * (form == "leaning"), left)
        picture[10, 5:12] = slots.HAND[0]
        if _reading({"browser": False}, lambda: pointer.search(picture)):  # noqa: B023
            raise ValueError(f"{form} is found")
        yield "hands_in_turn", f"{form} with too few of its own pixels in sight", {"picture": picture, "windows": [[0, 0, 90, 120]], "browser": False}
    # Two whole hands: neither is taken as the pointer. And a hand over black, where other forms fit too
    two = fakes.pasted(fakes.pasted(ground, *fakes.hand("open"), 4, 4), *fakes.hand("closed"), 50, 70)
    yield "hands_in_turn", "two hands", {"picture": two, "windows": [[0, 0, 90, 120], *windows], "browser": False}
    yield "hands_in_turn", "two hands, one in the first window", {"picture": two, "windows": windows, "browser": False}
    for form in sorted(fakes.HAND_FORMS):
        black = fakes.pasted(np.zeros_like(ground), *fakes.hand(form), 30, 45)
        yield "hands_in_turn", f"{form} over black", {"picture": black, "windows": [windows[1], windows[0], [0, 0, 90, 120]], "browser": False}
    for form in sorted(fakes.HAND_FORMS):
        for top, left in ((30, 52), (30, 12), (6, 90), (80, 60)):
            for browser, alone in ((False, False), (False, True), (True, False)):
                picture = fakes.pasted(ground, *fakes.hand(form), top, left)
                if browser and top == 80:
                    continue
                yield "dragged", f"{form} at {top}, {left}, {browser}, {alone}", {"picture": through_browser(picture) if browser else picture, "window": [10, 30, 60, 50], "beside": [4, 16], "below": 12,
                                                                                    "browser": browser, "alone": alone}
    for form in sorted(fakes.HAND_FORMS):
        for top, left in ((30, 52), (-6, 100)):
            picture = fakes.pasted(ground, *fakes.hand(form), top, left)
            yield "hand_over", f"{form} at {top}, {left}", {"picture": picture, "browser": False}
        yield "hand_over", f"sent, {form}", {"picture": through_browser(fakes.pasted(ground, *fakes.hand(form), 30, 52)), "browser": True}
    picture = fakes.pasted(ground, *fakes.hand("closed"), 20, 100)
    for at, beside, below in (([10, 2, 60, 40], (4, 16), 0), ([10, 70, 60, 40], (4, 16), 0), ([10, 70, 60, 50], (4, 16), 0), ([50, 60, 60, 60], (0, 0), 12), ([10, 70, 60, 60], (4, 16), 0)):
        yield "dragged", f"{at}, {beside}, {below}", {"picture": picture, "window": at, "beside": list(beside), "below": below, "browser": False, "alone": False}


def _tables() -> Iterator[Case]:
    for what in ("items", "ids", "genders", "names", "categories", "tabs", "pictures"):
        yield "table", what, {"what": what}
    for name in ("Leaf", "Red Potion", "Elixir", "Zelya's Golden Statue", "Zelya’s Golden Statue", "Torn Ledger Page", "Nothing Such", "", "Blue Snail Sh...", "...", "Dark Marble", "Horny Mushroo..."):
        yield "item", name, {"name": name}
    for one, other in (("Aquamarine", "Sparkling Rock"), ("Sparkling Rock", "Aquamarine"), ("Leaf", "Red Potion"), ("Nothing Such", "Leaf"), ("Aquamarine", "Aquamarine")):
        yield "same_picture", f"{one}, {other}", {"name": one, "other": other}
    for number in (1_002_000, 1_002_001, 999_999, 1_000_000, 1_001_000, 1_999_999, 2_000_000, 0, 4_294_967_295):
        yield "by_id", str(number), {"item_id": number}


def cases() -> Iterator[Case]:
    for module, names in CONSTANTS.items():
        for name in names.split():
            yield "constant", f"{module}:{name}", {"name": f"{module}:{name}"}
    for part in (_tables, _tabs, _mesos, _bands, _counts, _few_compared, _nearest, _slots, _in_turn, _under_the_hand, _bars, _hands, _titles, _windows):
        yield from part()
    yield from map(odd, ODD)


def by_chance(count: int, seed: int) -> Iterator[Case]:
    """Many slots and windows by chance: any item or none, any count, any band, any hand, each way."""
    draw, arts = random.Random(seed), [cleared(art) for art in items._kept()[1]]
    forms = sorted(fakes.HAND_FORMS)
    for n in range(count):
        way, rng = draw.choice(WAYS), np.random.default_rng(draw.randrange(1 << 30))
        art = draw.choice((draw.choice(arts), draw.choice(arts), made(draw.randrange(50)), np.full((32, 32, 3), EMPTY))).copy()
        write_count(art, draw.choice(("", str(draw.randrange(10)), str(draw.randrange(100)), str(draw.randrange(1000)), str(draw.randrange(3000)))))
        if draw.random() < 0.5:
            art = banded(art, draw.randrange(1, 32))
        pixels = framed(art, around=32)
        if draw.random() < 0.6:
            pixels = fakes.pasted(pixels, *fakes.hand(draw.choice(forms)), draw.randrange(0, 64), draw.randrange(0, 64))
        if draw.random() < 0.3:
            y, x = draw.randrange(24, 60), draw.randrange(24, 60)
            pixels[y:y + draw.randrange(1, 12), x:x + draw.randrange(1, 12)] = draw.choice((0, 255, 128, slots.FRAME, slots.EMPTY, slots.HAND[draw.randrange(6)], rng.integers(0, 256, 3)))
        seen = as_seen(pixels, way, n)
        over = _reading({"browser": way[0]}, lambda: pointer.hand_over(seen, dragging=draw.random() < 0.5))
        cut = draw.choice(((1, 1, 1, 1), (1, 1, 1, 1), (1, 1, 0, 1), (1, 1, 1, -2)))
        _, name, given = slot_case(f"by chance {n}", seen, way, draw.choice(TABS), over, draw.choice(("crossover", "windows")), cut)
        if given["over"] is not None and not given["over"].any():
            given["over"] = None
        yield "inventory_slot", name, given
        its = seen[32:64, 32:64]
        if way[0]:
            yield "nearest", name, {"slot": its, "learned": np.array([made(draw.randrange(50)) for _ in range(draw.randrange(4))], np.uint8).reshape(-1, 32, 32, 3), "start": way[1]}
        if n % 10 == 0:
            top, left = draw.randrange(0, 20), draw.randrange(0, 40)
            yield "dragged", name, {"picture": seen, "window": [top, left, draw.randrange(20, 90), draw.randrange(20, 70)], "beside": [draw.randrange(20), draw.randrange(20)], "below": draw.randrange(14),
                                    "browser": way[0], "alone": draw.random() < 0.5}


# Cases by chance near the limits. `odd` makes many; a planted fault (tools/rust_faults.py) that only some of these notice has one of them here, by its number.
ODD = (32, 120, 128, 187, 254, 256, 540, 576, 584, 1091, 1132, 1491, 2052, 2466, 2597, 2697, 3590, 3651, 4067, 4646, 5567, 5692, 6818, 7110, 8790, 8930, 9242, 9452, 10074, 10210, 11387,
       11922, 12306, 12417, 12718, 15165, 15436, 15678, 15907)


def odd(n: int) -> Case:
    """The case of this number: always the same one."""
    draw = random.Random(n)
    kind, name, browser = n % 8, f"odd {n}", draw.random() < 0.5
    given = {"browser": browser, "letters": "crossover"}
    near = lambda: draw.randrange(9) if draw.random() < 0.7 else draw.randrange(32)  # noqa: E731

    def shifted(colour: Any, by: int) -> np.ndarray:
        """The colour with each channel up to `by` off, and one of them by just that."""
        moves = [draw.randint(-by, by) for _ in range(3)]
        moves[draw.randrange(3)] = draw.choice((-by, by))
        return np.clip(np.add(colour, moves), 0, 255).astype(np.uint8)

    if kind == 0:  # an empty slot with one pixel that is not
        slot = np.full((34, 34, 3), slots.FRAME, np.uint8)
        slot[1:33, 1:33] = EMPTY
        at = [draw.choice((0, 1, 2, 3, 15, 28, 29, 30, 31)) for _ in range(2)]
        slot[1 + at[0], 1 + at[1]] = shifted(EMPTY, draw.choice((1, 7, 8, 9)))
        return "inventory_slot", name, {"part": slot, "x": 1, "y": 1, "tab": "use", "over": None, "start": None, **given}
    if kind in (1, 2):  # a count with pixels changed in and after it
        cooldown, text = kind == 1, draw.choice(("7", "17", "96", "200", "554", "1111", "2000", "10"))
        art = np.full((32, 32, 3), EMPTY) if draw.random() < 0.5 else kept(draw.choice(("Pet Food", SCROLL, "Red Potion")))
        write_count(art, text)
        slot = slots.cooled(art).astype(np.uint8) if cooldown else art
        top = slots.DIGITS_TOP - 1
        for _ in range(draw.choice((0, 1, 1, 2, 3, 12))):
            y, x = draw.randrange(top, top + 11), draw.randrange(0, 32)
            slot[y, x] = draw.choice((shifted(slot[y, x], draw.choice((1, 2, 3, 50, 51))), slots.HAND[draw.randrange(len(slots.HAND))], (draw.randrange(200, 256), 120, 20), (0, 0, 0), (255, 255, 255)))
        if draw.random() < 0.4:  # a patch of the hand's colours with some blue at its side
            y, x, side = draw.randrange(top, top + 8), draw.randrange(6, 28), draw.randrange(2, 7)
            slot[y:y + side, x:x + side] = slots.HAND[draw.randrange(4)]
            if draw.random() < 0.5:
                slot[y, min(31, x + side)] = (255, 120, draw.randrange(120, 200))
        hand = None
        if draw.random() < 0.3:
            hand = np.zeros((32, 32), bool)
            hand[draw.randrange(top - 2, 32), draw.randrange(32)] = True
        return "counted", name, {"slot": slot[:, :draw.choice((32, 32, 32, 31, 30, 29, 28, 27, 26, 25))], "left": 0, "cooldown": cooldown, "hand": hand, **given}
    if kind == 3:  # an item without a name, its frame partly hidden, at the edge of what is seen
        pixels = framed(made(draw.randrange(6)), around=8)
        colour = draw.choice((shifted(slots.FRAME, draw.choice((0, 1, 11, 12, 13))), shifted((0, 0, 0), draw.choice((1, 24, 25))), np.array(slots.FRAME) * draw.uniform(0.3, 1.05) + draw.uniform(-9, 9),
                              shifted(slots.FRAME, 90)))
        many, across = draw.choice((0, 1, 14, 15, 16, 17, 31, 32)), draw.choice((7, 40))
        side = np.s_[8:8 + many, across] if draw.random() < 0.5 else np.s_[across, 8:8 + many]
        pixels[side] = np.clip(np.round(colour), 0, 255)
        if draw.random() < 0.3:
            pixels[side[0], side[1]] = np.clip(np.round(np.array(slots.FRAME) * draw.uniform(0.3, 1.0) + [draw.uniform(-9, 9) for _ in range(3)]), 0, 255)
        cut = tuple(draw.choice((0, 1, 1, 1)) for _ in range(4))
        _, _, its = slot_case(name, pixels, (browser, None), "use", None, "crossover", cut)  # type: ignore[arg-type]
        return "inventory_slot", name, its
    if kind == 4:  # a kept item under a band, with a pixel changed by its edge
        art, row = draw.choice(items._kept()[1]).copy(), draw.randrange(1, 32)
        slot = banded(cleared(art), row)
        if draw.random() < 0.7:
            y, x = min(31, max(0, row + draw.randrange(-4, 3))), draw.randrange(12, 30)
            slot[y, x] = shifted(slot[y, x], draw.choice((1, 2)))
        return slot_case(name, framed(slot), (browser, None))
    if kind == 5:  # a slot near a learned picture or two, off by about the limits
        one = kept(draw.choice(("Screw", "Pet Food"))) if draw.random() < 0.5 else made(draw.randrange(4))
        start, top = draw.choice((None, *STARTS)), draw.choice((None, None, draw.randrange(1, 32)))
        base = one if start in (None, (0, 0)) else items.as_sent(one[None], *start)[0]
        slot = base.astype(np.int16)
        if top is not None:
            slot[top:] = slots.cooled(base[top:])
        for spot in draw.sample(range(16 * 18), draw.choice((3, 16, 17, 18, 20, 21, 26, 27, 30, 31))):
            y, x = items.FINGERPRINT[0].start + spot // 18, items.FINGERPRINT[1].start + spot % 18
            by = draw.choice((31, 32, 33, 60)) if top is None or y < top else draw.choice((14, 15, 16, 30))
            slot[y, x] += np.where(slot[y, x] > 127, -by, by)
        return "nearest", name, {"slot": np.clip(slot, 0, 255).astype(np.uint8), "learned": np.array([one, made(5)]), "start": start}
    height, width = draw.randrange(20, 70), draw.randrange(20, 70)  # the hand somewhere near a window's edge, its pixels a little off
    picture = np.full((height + 60, width + 60, 3), draw.choice((slots.FRAME, slots.EMPTY, (0, 0, 0), (120, 90, 60))), np.uint8)
    top, left = draw.choice((draw.randrange(0, 26), draw.randrange(height + 2, height + 30), draw.randrange(height + 28))), draw.choice((draw.randrange(0, 26), draw.randrange(width + 2, width + 30)))
    picture = fakes.pasted(picture, *fakes.hand(draw.choice(sorted(fakes.HAND_FORMS))), top, left)
    if browser:
        off = np.random.default_rng(n).integers(-1, 2, picture.shape) * draw.choice((0, 8, 23, 24, 25))
        few = np.random.default_rng(n + 1).random(picture.shape[:2]) < draw.choice((0.05, 0.1, 0.15, 0.2, 1.0))
        picture = np.clip(picture + off * few[..., None], 0, 255).astype(np.uint8)
    elif draw.random() < 0.3:
        picture[min(height + 59, top + draw.randrange(32)), min(width + 59, left + draw.randrange(32))] = draw.choice(slots.HAND)
    window = [30, 30, height, width]
    if kind == 6:
        return "hands_in_turn", name, {"picture": picture, "windows": [window, [0, 0, *picture.shape[:2]], window] if draw.random() < 0.7 else [window], "browser": browser}
    return "dragged", name, {"picture": picture, "window": window, "beside": [draw.randrange(20), draw.randrange(20)], "below": draw.randrange(14), "browser": browser, "alone": draw.random() < 0.5}


# What Python's own tests ask.

TESTS = ("inventory", "browser_cooldown", "cooldown", "shared_pictures", "one_pointer_finder", "pointer_browser_search", "pointer_hand", "items", "chrome_like", "plain_view")


class Notes:
    """A plugin for pytest that writes down what the tests ask of the functions of this part, each question once. The answer is asked for again
    afterwards, since some tests put other tables or other forms of the hand in the place of LeafPeek's own."""

    def __init__(self, most: int) -> None:
        self.most, self.lines, self._seen, self._asked = most, {}, set(), Counter()  # type: ignore[var-annotated]

    def note(self, function: str, **arguments: Any) -> None:
        its = self.lines.setdefault(function, [])
        test = function, os.environ.get("PYTEST_CURRENT_TEST", "").split("[")[0].split(" ")[0]
        if self._asked[test] >= self.most:
            return
        given = answers_packed.written(arguments)
        key = hash((function, json.dumps(given)))
        if key not in self._seen:
            self._seen.add(key)
            its.append(given)
            self._asked[test] += 1

    def written(self) -> Iterator[str]:
        yield answers.head("functions")
        for function, its in self.lines.items():
            ask = ASKED.get(function) or answer_functions.ASKED[function]
            for number, given in enumerate(its):
                yield answers.line({"function": function, "case": str(number), "arguments": given, "answer": answers_packed.written(ask(**answers_packed.read_back(given)))})

    def follow(self, owner: Any, name: str, function: str, asked: Callable[..., dict[str, Any] | None]) -> None:
        own = getattr(owner, name)

        def instead(*given: Any, **named: Any) -> Any:
            its = asked(*given, **named)
            if its is not None:
                self.note(function, **its)
            return own(*given, **named)

        instead.__dict__.update(getattr(own, "__dict__", {}))
        setattr(owner, name, instead)

    def pytest_collection_finish(self) -> None:
        read = lambda: {"browser": extend.from_browser(), "letters": extend.font_set()}  # noqa: E731
        colours = lambda part: part.ndim == 3 and part.shape[2] == 3 and part.dtype == np.uint8  # noqa: E731
        self.follow(inventory, "_whole_slot", "inventory_slot", lambda part, x, y, tab, over, start: {"part": part, "x": x, "y": y, "tab": tab, "over": over, "start": start, **read()})
        self.follow(inventory, "_tab", "inventory_tab", lambda window: {"row": window[inventory.TAB_ROW:inventory.TAB_ROW + 1], "browser": extend.from_browser()})
        x, y, width, height = inventory.TOTAL
        self.follow(inventory, "_mesos", "inventory_mesos", lambda window: {"area": window[y:y + height, x:x + width], **read()})
        self.follow(slots, "cooldown_top", "cooldown_top", lambda slot: {"slot": slot, "browser": extend.from_browser()} if slot.shape == (32, 32, 3) else None)
        self.follow(slots, "count", "counted", lambda slot, left=0, cooldown=False, hand=None: {"slot": slot, "left": left, "cooldown": cooldown, "hand": hand, **read()} if colours(slot) else None)
        self.follow(pointer, "search", "hands", lambda area: {"pixels": area, "browser": extend.from_browser()} if colours(area) else None)
        self.follow(inventory.InventoryPart, "read", "read_window",
                    lambda its, area: {"reader": "inventory_part", "picture": area, "window": [0, 0, *area.shape[:2]], "start": None, **read()} if area.shape == (BAR.height, BAR.width, 3) else None)
        self.follow(inventory.InventoryWindow, "locate", "located", lambda its, pixels: {"picture": pixels, "browser": extend.from_browser()} if pixels.size < 1_500_000 else None)


def noted(most: int) -> tuple[int, Notes]:
    import pytest

    notes = Notes(most)
    return pytest.main(["-n", "0", "-q", "-p", "no:cacheprovider", *(str(ROOT / "tests" / f"test_{name}.py") for name in TESTS)], plugins=[notes]), notes


def lines(found: Iterator[Case]) -> Iterator[str]:
    yield answers.head("functions")
    for function, name, arguments in found:
        yield answers.line({"function": function, "case": name, "arguments": answers_packed.written(arguments),
                            "answer": answers_packed.written(ASKED[function](**arguments))})


def recorded() -> Iterator[Case]:
    """The inventories in the data folder's pictures: each window and scroll bar as its reader is given it, and each slot that no window before had."""
    from compare_reader import kept_pictures
    from leafpeek.engine.analysis import analyse, interface

    seen: set[bytes] = set()
    for one in kept_pictures(data.leafpeek_folder()):
        for path, computer in one.pictures:
            pixels = pictures.read(path)
            areas: dict[str, Any] = {}
            if pixels is None:
                continue
            analyse(pixels, [answers.status_bar.EXTENSION, inventory.EXTENSION], areas, browser=one.browser, font_set=answers.LETTERS[computer])
            area = areas.get("inventory")
            if area is None or area.reason == "off_screen":
                continue
            before, after = min(pointer.BESIDE[0], (area.x - area.across) // area.scale), pointer.BESIDE[1]
            start = (area.down, area.across) if area.scale == 2 else None
            wide = pixels[area.y:area.y + area.height, area.x - before * area.scale:area.x + area.width + after * area.scale]
            from dataclasses import replace
            its = np.ascontiguousarray(interface(wide, replace(area, down=0, across=0)))
            if its.tobytes() in seen:
                continue
            seen.add(its.tobytes())
            given = {"browser": one.browser, "letters": answers.LETTERS[computer], "start": start}
            yield "read_window", str(len(seen)), {"reader": "inventory", "picture": its, "window": [0, before, *PART], **given}
            bar = areas.get("inventory_part")
            if bar is not None and bar.reason != "off_screen":
                its = np.ascontiguousarray(interface(pixels[bar.y:bar.y + bar.height, bar.x:bar.x + bar.width], replace(bar, down=0, across=0)))
                if its.tobytes() not in seen:
                    seen.add(its.tobytes())
                    yield "read_window", str(len(seen)), {"reader": "inventory_part", "picture": its, "window": [0, 0, BAR.height, BAR.width], **given}


def apart() -> list[str]:
    """The cases of the book to which this computer's Python gives another answer."""
    found = []
    for one in map(json.loads, answers.lines_of(BOOK.name)):
        if not answers_packed.same(answers.written(ASKED[one["function"]](**answers_packed.read_back(one["arguments"]))), one["answer"]):
            found.append(f"{one['function']}: {one['case']}")
    return found


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "wide", "kept", "odd", "tests"))
    asked.add_argument("file", nargs="?", type=Path)
    asked.add_argument("--count", type=int, default=2000)
    asked.add_argument("--seed", type=int, default=1)
    given, start = asked.parse_args(), time.monotonic()
    different: list[str] = []
    if given.what == "write":
        print(f"{answers.write(BOOK, lines(cases()))} answers, {BOOK.stat().st_size / 1e6:.2f} MB")
    elif given.what == "check":
        different = apart()
        print(*different, f"{len(answers.lines_of(BOOK.name))} answers, {len(different)} differ", sep="\n")
    elif given.what in ("wide", "odd", "tests"):
        if given.file is None or given.file.resolve().is_relative_to(ROOT):
            asked.error("this needs a file outside the repository")
        if given.what == "tests":
            ended, notes = noted(given.count)
            print(f"the tests ended with {ended}; {({name: len(its) for name, its in notes.lines.items()})}")
            print(f"{answers.write(given.file, notes.written())} answers")
            return int(ended)
        print(f"{answers.write(given.file, lines(by_chance(given.count, given.seed) if given.what == 'wide' else map(odd, range(given.count))))} answers")
    else:
        print(f"{answers.write(data.leafpeek_folder() / 'rust-books' / BOOK.name, lines(recorded()))} answers")
    print(f"{time.monotonic() - start:.0f} s")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
