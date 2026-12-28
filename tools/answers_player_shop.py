"""Writes Python's answers for the Rust reader of a player's shop (`leafpeek/builtin/player_shop.py` and `shop_bar.py`). Rust then has to give the same.

    python tools/answers_player_shop.py write    rust/books/player-shop.jsonl: single steps of the reader, and whole windows
    python tools/answers_player_shop.py check    says whether Python still gives the book's answers, and writes nothing
    python tools/answers_player_shop.py kept     reads the shops in the pictures of the data folder: rust-books/player-shop.jsonl there

    leafpeek-dev functions rust/books/player-shop.jsonl                              compares Rust with it
    leafpeek-dev books <data folder>/rust-books/player-shop.jsonl --pictures <data folder>

The windows are drawn as the tests of the reader draw them, with made-up titles and sellers. The data folder's pictures show other players' names, so its
book stays there and only counts are printed."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

import answers  # noqa: E402
import answers_packed  # noqa: E402
from answer_functions import _parts  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import player_shop, shop_bar  # noqa: E402
from leafpeek.engine.analysis import analyse, decided_start  # noqa: E402
from leafpeek.frames import pictures  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))  # before the root again, which the tools put first: both have a conftest.py

BOOK = answers.BOOKS / "player-shop.jsonl"
CONSTANTS = {
    "player_shop": ("COIN ROWS PITCH NAME_TOP PRICE_BELOW TEXT_X TEXT_WIDTH EDGE EDGE_ABOVE NEAR_EDGE SLOT ROW_PLACE BELOW TITLE TITLE_END TITLE_PEN ROW_PEN FIRST_INK SELLER "
                    "LONGEST_NAME SELLER_BLUE LINE TEXT_GAP PRICE_LEAST TRACK SCROLL_END ARROWS ARROW FOR_SALE SOLD NEAR_COIN NEAR_LIGHT NEAR_INK NEAR_GROUND NEAR_SOLD_INK "
                    "NEAR_SELLER NEAR_SELLER_LIGHT NEAR_SELLER_BLUE NEAR_SELLER_BLUE_LIGHT NEAR_BAR NEAR_BAR_LIGHT NEAR_ARROW NEAR_ARROW_LIGHT TIER_OFF TIER_OFF_SOLD TIER_SAME "
                    "TIER_GAP OPEN_STORE ENOUGH_OF_BUTTON NEAR_BUTTON NEAR_BUTTON_LIGHT LOG_EVERY"),
    "shop_bar": ("HEIGHT WIDTH ARROW THUMB TRACK BEGINS PLACES SIDES PLAIN GROUND PANEL NEAR_THROUGH NEAR_SHARED NEAR_SHARED_THROUGH ALIKE LEAST AGAINST AHEAD WORSE BESIDE "
                 "COLUMN ALIKE_IN_A_ROW ARROW_SEEN ARROW_DOUBT GREY_SEEN"),
}
FOUND = "found by a planted fault"
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


# What each function of the book is in Python

def _window(pixels: np.ndarray, top: int, left: int) -> list[Any] | str:
    """The window whose corner is there, read as `analyse` lets it be read: the rest of the picture is known too."""
    token = extend._FRAME.set(extend.Frame(pixels))
    try:
        unread: list[extend.Unread] = []
        shop = player_shop.read_window(pixels[top:top + 400, left:left + 512], unread)
    except (ValueError, cv2.error):  # a window that is cut off within a line of text: the reader fails, and `analyse` says so of all it reads
        return "failed"
    finally:
        extend._FRAME.reset(token)
    return [shop, [[one.part, one.code, one.facts, one.place] for one in unread]]


def _constant(name: str) -> list[float | str]:
    module, name = name.split(":")
    return list(_parts(getattr({"player_shop": player_shop, "shop_bar": shop_bar}[module], name)))


def _row(part: np.ndarray, over: np.ndarray | None) -> Any:
    """A row's part of the window, without the place that Python gives it there."""
    found = player_shop._whole_row(part, over)
    return found and (found[0] and replace(found[0], place=None), *found[1:])


def _place(pixels: np.ndarray) -> list[int] | str:
    found = player_shop.PlayerShopWindow().locate(pixels)
    return found.reason if isinstance(found, extend.Reading) else [found.x, found.y]


def _seller(pixels: np.ndarray) -> list[str | None]:
    """The name, and in which count of `_Refusals` it is."""
    counts, player_shop._refusals = player_shop._refusals, player_shop._Refusals()
    player_shop._refusals.logged = player_shop._now()  # so the count is not written, and forgotten, at once
    try:
        name, mine = player_shop._seller(pixels), player_shop._refusals
        return [name, "centring" if mine.centring else "unmatched" if mine.unmatched else None]
    finally:
        player_shop._refusals = counts


def _restored(pixels: np.ndarray) -> np.ndarray:
    return player_shop._restored_title_and_seller(pixels) if extend.from_browser() else pixels


def _steps(bar: np.ndarray) -> list[Any] | None:
    """What `shop_bar.place` works out one after the other, also where an earlier step has said no already."""
    if bar.shape[:2] != (shop_bar.HEIGHT, shop_bar.WIDTH):
        return None
    shared = extend.from_browser()
    seen = shop_bar._measured(bar, shared)
    track = shop_bar._Track(seen[shop_bar.BEGINS:shop_bar.BEGINS + shop_bar.TRACK], shared)
    best = track.best()
    return [shop_bar._arrow_in_sight(seen, shared), [best.at, best.look, best.pro, best.con, sum(best.beside), track.ahead(best)], best.share]


def _limits(colours: np.ndarray) -> np.ndarray:
    ways = [shop_bar._ranges(colours[0], way, extend.from_browser()) for way in (shop_bar.PLAIN, shop_bar.GROUND, shop_bar.PANEL)]
    return np.stack([np.stack([one.low, one.high]) for one in ways])


def _price(text: str) -> list[int] | None:
    found = player_shop.PRICE.fullmatch(text)
    return found and [int(found[1]), int(found[2].replace(",", ""))]


def _plainly(function: Callable[..., Any]) -> Callable[..., Any]:
    """A step of the reader asked about pixels that came in one of the two ways, with one system's letters."""
    def asked(pixels: np.ndarray, browser: bool, windows: bool, **more: Any) -> Any:
        with extend._reading_as(browser, "windows" if windows else "crossover"):
            return function(pixels, **more)

    return asked


ASKED: dict[str, Callable[..., Any]] = {
    "constant": _constant,
    "player_shop": _plainly(_window),
    "player_shop_place": _plainly(_place),
    "player_shop_row": _plainly(_row),
    "player_shop_title": _plainly(lambda pixels: player_shop._title(_restored(pixels))),
    "player_shop_seller": _plainly(lambda pixels: _seller(_restored(pixels))),
    "player_shop_button": _plainly(player_shop._own_open),
    "player_shop_scrolled": _plainly(player_shop._scrolled),
    "player_shop_price": _price,
    "shop_bar": _plainly(lambda pixels: [shop_bar.place(pixels), _steps(pixels)]),
    "shop_bar_limits": _plainly(_limits),
}


def line_of(case: Case) -> str:
    function, name, arguments = case
    return answers.line({"function": function, "case": name, "arguments": answers_packed.written(arguments), "answer": answers_packed.written(ASKED[function](**arguments))})


# The cases. What they are drawn with stands in the tests, and is only asked for when the book is written.

COVER = (110, 62, 60)  # a description's blue
AT = (20, 10)  # the window's corner in the pictures that `drawn` of tests/test_player_shop_browser.py makes: across and down
ROW = player_shop.ROW_PART
FONTS = ("crossover", "windows")


def _sent(pixels: np.ndarray, way: tuple[str, tuple[int, int]] | None) -> np.ndarray:
    """The picture as a browser sends it at double size, halved again, or as it is."""
    from chrome_like import through_browser

    return pixels if way is None else through_browser(pixels, *way[1], system=way[0])


def _case(function: str, name: str, pixels: np.ndarray, way: Any = None, windows: bool = True, **more: Any) -> Case:
    return function, name, {"pixels": pixels, "browser": way is not None, "windows": windows, **more}


def _constants() -> Iterator[Case]:
    for module, names in CONSTANTS.items():
        for name in names.split():
            yield "constant", f"{module}:{name}", {"name": f"{module}:{name}"}


def _prices() -> Iterator[Case]:
    for text in ("1 for 1 mesos", "690 for 49 mesos", "1 for 1,234,567 mesos", "1 for 999 m", "1 for 999 me", "1 for 999 mes", "1 for 999 meso", "1 for 999 mesosm", "1 for 1234 mesos",
                 "1 for 12,34 mesos", "1 for 1,2345 mesos", "1 for 1,234, mesos", "1 for ,123 mesos", "1 for  5 mesos", "1 for 5  mesos", "1 for 5 ", "1 for 5", " for 5 mesos", "for 5 mesos",
                 "1,000 for 5 mesos", "1000 for 5 mesos", "x for 5 mesos", "1 for x mesos", "1 for 1x3 mesos", "0 for 0 mesos", "1 for 000,001 mesos", "1 for 5 mesos ", "", "Leaf"):
        yield "player_shop_price", text, {"text": text}


def _bar_limits() -> Iterator[Case]:
    names = ("player-shop-track", "player-shop-arrows", "player-shop-arrows-grey", "player-shop-thumb", "player-shop-thumb-held", "player-shop-thumb-lit")
    every = np.unique(np.concatenate([shop_bar._picture(f"{name}.png")[..., :3].reshape(-1, 3) for name in names]), axis=0)[None]
    for browser in (False, True):
        yield "shop_bar_limits", "every colour of the bar", {"pixels": every, "browser": browser, "windows": True}


def _edge(first: int, last: int, answer: Callable[[int], Any]) -> tuple[int, int]:
    """Two numbers side by side between these, with different answers."""
    begin = answer(first)
    while last - first > 1:
        middle = (first + last) // 2
        first, last = (middle, last) if answer(middle) == begin else (first, middle)
    return first, last


def _bars() -> Iterator[Case]:
    import fakes
    import shop_bar as bars
    import test_shop_bar as tests

    ways = (None, ("windows", (0, 0)), ("mac", (1, 1)))

    def one(name: str, bar: np.ndarray, way: Any = None) -> Case:
        seen = bars.sent(bar, way) if way is None else _sent(np.pad(bar, ((0, 0), (8, 8), (0, 0)), mode="edge"), way)[:, 8:-8]
        return _case("shop_bar", name, seen, way)

    for picture in (*list(bars.OWN)[::4], *list(bars.BROWSER)[::9]):
        way = None if isinstance(picture, int) else ways[1]
        yield _case("shop_bar", f"real {picture}", bars.piece(picture), way)
    for look in (0, 1, 2):
        for at in (0, 1, 62, 93, 185, 186):
            yield one(f"look {look} at {at}", bars.bar(at, look))
        yield one(f"look {look} sent", bars.bar(93, look), ways[1])
    for at, box, where, _, _, narrow in ((58, 254, (5, 5), 0, 0, False), (147, 102, (-3, 109), 0, 0, True), (92, 157, (-75, 3), 0, 0, False), (124, 449, (-79, 32), 0, 0, True)):
        yield one(f"another window's, {at} under {box}", bars.under(tests.of_another_window(at, narrow), box, *where))
        yield one(f"{at} under {box}", bars.under(bars.bar(at), box, *where))
    for box in list(bars.BOXES)[::3]:
        yield one(f"77 under {box}", bars.under(bars.bar(77), box))
        yield one(f"77 under {box}, sent", bars.under(bars.bar(77), box), ways[2])
    for doubtful in (tests.without_an_arrow, tests.with_a_part_of_an_arrow, tests.with_one_grey_arrow, tests.with_half_a_grey_arrow, tests.with_an_arrow_of_two_colours, tests.with_two_thumbs,
                     tests.with_little_of_the_thumb, tests.with_a_half_thumb_besides, tests.with_three_rows_of_an_empty_track_across_the_thumb, tests.with_most_beside_the_thumb_covered,
                     tests.with_the_thumb_covered):
        yield one(doubtful.__name__, doubtful())
    yield one("an empty track", bars.bar(None))
    yield one("a grey one", bars.bar(None, arrows="grey"))
    yield one("the hand", fakes.pasted(bars.bar(93), *fakes.hand("pointing"), shop_bar.BEGINS + 100, 9))
    for name, cut in (("too low", np.s_[:-1]), ("too narrow", np.s_[:, :-1])):
        yield _case("shop_bar", name, bars.bar(93)[cut])
    yield from _bars_at_limits(bars)
    yield from _bars_just_enough(bars)


def _bars_just_enough(bars: Any) -> Iterator[Case]:
    """Bars with the thumb at 93 that are exactly at one limit of `shop_bar.place`, and one pixel short of it; every other step says yes to each of them."""
    top, middle, odd = shop_bar.BEGINS + 93, range(shop_bar.WIDTH)[shop_bar.MIDDLE], (30, 60, 90)
    thumb, empty = shop_bar._thumbs()[0][0], bars.bar(None)
    apart = np.abs(thumb[:, shop_bar.MIDDLE].astype(int) - shop_bar._empty()[0, shop_bar.MIDDLE]).max(-1) > shop_bar.ALIKE
    telling = [(top + int(row), middle[int(column)]) for row, column in np.argwhere(apart)]
    from_the_ends = sorted(telling, key=lambda place: min(place[0] - top, top + shop_bar.THUMB - 1 - place[0]))

    def bar(name: str, want: dict[str, float], odd_places: list[tuple[int, int]], bare: list[tuple[int, int]] = []) -> Case:  # noqa: B006
        """`want`: what the steps have to give for this, so that a case never slips off its limit unseen."""
        its = bars.bar(93)
        for place in odd_places:
            its[place] = odd
        for place in bare:
            its[place] = empty[place]
        with extend._reading_as(False, "windows"):
            found = dict(zip(("at", "look", "pro", "con", "beside", "ahead"), _steps(its)[1]), share=_steps(its)[2])
        if found["at"] != 93 or found["ahead"] < shop_bar.AHEAD or any(found[step] != value for step, value in want.items()):
            raise ValueError(f"{name}: {found}")
        return _case("shop_bar", name, its)

    least, against, beside = shop_bar.LEAST, shop_bar.AGAINST, shop_bar.BESIDE
    for many in (least, least - 1):
        yield bar(f"{many} pixels for the thumb", {"pro": many, "con": 0}, from_the_ends[many:])
    mixed = random.Random(7).sample(telling, len(telling))
    for many in (8 * against, 8 * against - 1):
        yield bar(f"8 pixels against the thumb and {many} for it", {"pro": many, "con": 8}, mixed[8 + many:], mixed[:8])
    sides = [(top + row, column) for row in range(2, shop_bar.THUMB) for column in shop_bar.SIDES]
    for many in (20 * beside, 20 * beside + 1):
        yield bar(f"20 pixels beside the thumb and {many} for it", {"pro": many, "beside": 20}, sides + from_the_ends[many:])
    half = [(top, column) for column in range(middle.start)]
    for many in (12, 11):
        yield bar(f"a column beside the thumb that fits in {24 - many} of 24 rows", {"share": (24 - many) / 24}, half + [(top + row, 0) for row in range(1, many + 1)])


def _bars_at_limits(bars: Any) -> Iterator[Case]:
    """Bars of which one pixel after the other is covered or changed, just before and just after the answer turns."""
    top, height, middle = shop_bar.BEGINS, shop_bar.THUMB, range(shop_bar.WIDTH)[shop_bar.MIDDLE]
    thumb = [(top + 93 + row, column) for row in range(height) for column in middle]
    beside = [(top + 93 + row, column) for column in shop_bar.SIDES for row in range(height)]
    arrow = [(row, column) for row in range(shop_bar.ARROW) for column in middle]
    lower = [(row + shop_bar.HEIGHT - shop_bar.ARROW, column) for row, column in arrow]
    empty, grey = bars.bar(None), bars.bar(None, arrows="grey")
    covered = np.full_like(empty, (30, 60, 90))
    one_arrow = bars.bar(93)
    one_arrow[-shop_bar.ARROW:] = (30, 60, 90)
    half = bars.bar(93)
    half[top + 93 + 8:top + 211] = (30, 60, 90)  # the thumb's first rows alone, which no other place explains
    paths = {
        "the thumb covered from above": (bars.bar(93), thumb, covered), "the thumb covered from below": (bars.bar(93), thumb[::-1], covered),
        "the thumb covered here and there": (bars.bar(93), random.Random(1).sample(thumb, len(thumb)), covered),
        "the upper part of the thumb covered here and there": (half, random.Random(2).sample(thumb[:8 * 15], 8 * 15), covered),
        "the thumb emptied here and there": (bars.bar(93), random.Random(3).sample(thumb, len(thumb)), empty),
        "the held thumb emptied here and there": (bars.bar(93, 1), random.Random(4).sample(thumb, len(thumb)), empty),
        "the sides covered here and there": (bars.bar(93), random.Random(5).sample(beside, len(beside)), covered),
        "the first column covered": (bars.bar(93), beside[:height], covered), "the last column covered": (bars.bar(93), beside[-height:], covered),
        "the sides covered column by column": (bars.bar(93), beside, covered),
        "the only arrow covered": (one_arrow, arrow, covered), "the only arrow turns grey": (one_arrow, arrow, grey), "the only arrow turns grey here and there": (one_arrow, random.Random(6).sample(arrow, len(arrow)), grey),
        "the lower arrow turns grey": (bars.bar(93), lower, grey),
        "a grey arrow comes from under a cover": (one_arrow, lower, grey),
    }
    for name, (begin, places, other) in paths.items():
        def changed(count: int) -> np.ndarray:
            bar = begin.copy()
            for place in places[:count]:
                bar[place] = other[place]
            return bar

        last = len(places)
        if shop_bar.place(changed(0)) == shop_bar.place(changed(last)):
            raise ValueError(f"nothing turns: {name}")
        for count in _edge(0, last, lambda count: shop_bar.place(changed(count))):
            yield _case("shop_bar", f"{name}, {count}", changed(count))


def _scrolled() -> Iterator[Case]:
    from test_player_shop import BLUE, GREY, _bar_window, _over_lines

    right = np.s_[:, 190:235]  # nothing else is asked for; the rest is black
    windows = {
        "in the middle": _bar_window(93), "at the top": _bar_window(0, arrows=BLUE), "at the bottom": _bar_window(186, arrows=BLUE), "one below the top": _bar_window(1), "one above the bottom": _bar_window(185),
        "no thumb": _bar_window(), "no thumb and blue arrows": _bar_window(arrows=BLUE), "short": _bar_window(arrows=GREY), "short by one arrow": _bar_window(arrows=("grey", None)),
        "short by the other": _bar_window(arrows=(None, "grey")), "two kinds of arrows": _bar_window(arrows=("grey", "blue")), "two thumbs": _bar_window(0, 93, arrows=BLUE),
        "two thumbs side by side": _bar_window(50, 75, arrows=BLUE), "a thumb and a grey arrow": _over_lines(_bar_window(93, arrows=("blue", "grey")), 130, 150),
        "a thumb and grey arrows, all free": _bar_window(93, arrows=GREY),
        "partly covered": _over_lines(_bar_window(93, arrows=BLUE), 130, 150), "partly covered, no arrow": _over_lines(_bar_window(93), 130, 150),
        "covered above": _over_lines(_bar_window(93, arrows=BLUE), 0, 93), "covered to the thumb's first line": _over_lines(_bar_window(93, arrows=BLUE), 80, 94), "short and partly covered": _over_lines(_bar_window(arrows=GREY), 60, 211),
        "first line covered": _over_lines(_bar_window(93), 0, 1), "last line covered": _over_lines(_bar_window(93), 210, 211),
        "cut off below the lower arrow": _bar_window(93, arrows=BLUE)[:393], "cut off in the lower arrow": _bar_window(93, arrows=BLUE)[:392], "cut off at the right": _bar_window(93, arrows=BLUE)[:, :228],
    }
    for name, window in windows.items():
        only = np.zeros_like(window)
        only[right] = window[right]
        yield _case("player_shop_scrolled", name, only)
    draw = np.random.default_rng(1)
    for name, near, light in (("inside the limits", 24, 6), ("inside the arrows' limits", 40, 9), ("outside them", 70, 12)):
        for shown in (_bar_window(93, arrows=BLUE), _bar_window(arrows=GREY))[:2 if near == 40 else 1]:
            only, bar = np.zeros_like(shown), np.s_[154:393, 204:229]
            only[bar] = np.clip(shown[bar].astype(int) + _off(draw, shown[bar].shape, near, light), 0, 255)
            yield _case("player_shop_scrolled", f"a browser's, {name}", only, ("windows", (0, 0)))
    left, top = player_shop.TRACK[:2]
    for name, (row, column), off in _single_pixels((93 + 3, 7), (player_shop.NEAR_BAR, player_shop.NEAR_BAR_LIGHT)):
        window = _bar_window(93)  # with no arrow the whole track must be like the empty one or the thumb
        window[top + row, left + column] = np.clip(window[top + row, left + column].astype(int) + off, 0, 255)
        only = np.zeros_like(window)
        only[right] = window[right]
        yield _case("player_shop_scrolled", name, only, ("windows", (0, 0)))


def _off(draw: np.random.Generator, shape: tuple[int, ...], near: int, light: float) -> np.ndarray:
    """For each pixel a change of at most `near` in each channel that makes it at most `light` brighter or darker."""
    off = draw.integers(-near, near + 1, shape)
    green = np.round((draw.uniform(-light + 0.5, light - 0.5, shape[:-1]) - off[..., 0] * 0.114 - off[..., 2] * 0.299) / 0.587)
    return np.stack([off[..., 0], np.clip(green, -near, near), off[..., 2]], -1).astype(int)


def _single_pixels(place: tuple[int, int], limits: tuple[int, float]) -> Iterator[tuple[str, tuple[int, int], tuple[int, int, int]]]:
    """One pixel exactly at the limit of a channel, a step beyond it, and as near the limit of brightness on both sides."""
    near, light = limits
    for off in ((near, 0, 0), (near + 1, 0, 0), (-near, 0, 0), (-near - 1, 0, 0), *((n, n, n) for n in (int(light), int(light) + 1, -int(light), -int(light) - 1))):
        yield f"one pixel off by {off}", place, off


def _places() -> Iterator[Case]:
    coin = cv2.imread(str(player_shop.TEMPLATES / "player-shop.png"))
    height, width = coin.shape[:2]

    def with_coins(*places: tuple[int, int], size: tuple[int, int] = (170, 160)) -> np.ndarray:
        pixels = np.full((*size, 3), 90, np.uint8)
        for left, top in places:
            pixels[top:top + height, left:left + width] = coin
        return pixels

    npc = cv2.imread(str(player_shop.TEMPLATES / "shop.png"))
    other = with_coins()
    other[20:20 + npc.shape[0], 20:20 + npc.shape[1]] = npc
    for name, pixels in (("one", with_coins((120, 140))), ("at the corner", with_coins((0, 0))), ("two", with_coins((20, 20), (100, 60))), ("none", with_coins()), ("the other shop's coin", other)):
        for way in (None, ("windows", (0, 0))):
            yield _case("player_shop_place", name, pixels, way)
    for way in (("windows", (0, 0)), ("mac", (1, 0)), ("mac", (0, 1))):
        yield _case("player_shop_place", "sent", _sent(with_coins((41, 33), size=(80, 80)), way), way)
    draw = np.random.default_rng(3)
    for far in (12, 14, 15, 16):  # the mean square is far * far: 196 and 225 round the limit
        signs = draw.choice([-1, 1], (height, width, 3))
        pixels = with_coins((41, 33), size=(80, 80))
        there = np.s_[33:33 + height, 41:41 + width]
        pixels[there] = np.where((coin.astype(int) + signs * far > 255) | (coin.astype(int) + signs * far < 0), coin.astype(int) - signs * far, coin.astype(int) + signs * far)
        yield _case("player_shop_place", f"each value {far} off", pixels, ("windows", (0, 0)))


def _upper(window: np.ndarray, rows: slice, columns: slice, way: Any = None) -> np.ndarray:
    """The window down to the end of this part of it, black but for the part, which is as it was sent."""
    out = np.zeros((rows.stop, columns.stop, 3), np.uint8)
    out[rows, columns] = _sent(window[rows, columns], way)
    return out


def _titles() -> Iterator[Case]:
    from test_player_shop import _title_ending, _title_window

    rows, columns = slice(8, 24), slice(15, 512)

    def one(name: str, window: np.ndarray, fonts: str, way: Any = None) -> Case:
        return _case("player_shop_title", name, _upper(window, rows, columns, way), way, fonts == "windows")

    top, left, width = player_shop.TITLE
    for fonts in FONTS:
        with extend._reading_as(False, fonts):
            for text in ("Sale 1 Day", "lron Ore", "Vl", "VlP Part lll", "a", "@ wares ~ 50% off!", "Tobble's  cheap things"):
                if font_can(text):
                    yield one(text, _title_window(text), fonts)
            yield one("a column left", _title_window("Sale 1 Day", 1), fonts)
            yield one("a column right", _title_window("Sale 1 Day", 3), fonts)
            cut, short = _title_ending(" Day", width - 1 - player_shop.TITLE_END)
            yield one("ends just before the last columns", _title_window(short), fonts)
            yield one("cut off at a space", _title_window(cut[2]), fonts)
            _, longer = _title_ending(" Day", width - player_shop.TITLE_END)
            yield one("ends in the first of the last columns", _title_window(longer or "e"), fonts)
            window = _title_window("Sale 1 Day")
            yield one("empty", np.where(window == 0, np.uint8(255), window), fonts)
            window[top + 4, left + 300] = (255, 255, 254)
            yield one("a pixel that is not quite white", window, fonts)
            for way in (("windows", (0, 0)), ("mac", (1, 0)), ("windows", (1, 1))):
                yield one("sent", _title_window("Sale 1 Day"), fonts, way)
    for ground, limits in ((255, (player_shop.NEAR_GROUND, player_shop.NEAR_LIGHT)), (0, (player_shop.NEAR_INK, player_shop.NEAR_LIGHT))):
        for name, _, off in _single_pixels((0, 0), limits):
            with extend._reading_as(False, "windows"):
                window = _title_window("Sale 1 Day")
            part = window[top:top + player_shop.LINE, left:left + width]
            row, column = np.argwhere((part == ground).all(-1))[3]
            value = part[row, column].astype(int) + off
            if value.min() >= 0 and value.max() <= 255:
                part[row, column] = value
                small = np.zeros((24, 512, 3), np.uint8)
                small[rows, columns] = window[rows, columns]
                yield _case("player_shop_title", f"{name} from {ground}", small, ("windows", (0, 0)))


def font_can(text: str) -> bool:
    return player_shop.font().can_draw(text)


def _sellers() -> Iterator[Case]:
    from test_player_shop import _cut_window, _full_names, _long_names, _seller_window, _unmatched_window, _wider_twins

    rows, columns = slice(133, 152), slice(9, 102)
    top, left, width = player_shop.SELLER

    def one(name: str, window: np.ndarray, fonts: str, way: Any = None) -> Case:
        return _case("player_shop_seller", name, _upper(window, rows, columns, way), way, fonts == "windows")

    def centred(name: str) -> np.ndarray:
        return _cut_window(name, (width - player_shop.font().advance(name)) // 2)

    for fonts in FONTS:
        with extend._reading_as(False, fonts):
            for name in ("Tobble9", "Grimoak", "Keeer", "Vl", "Ell", "Al9", "VlP", "lllllll", "K", "Kee Rer", "Grimoak..", "Grimoak...", "Tobble9..", "Pondhopper", "Hollybell88", "Quillfern"):
                yield one(name, _seller_window(name), fonts)
            for right in (-1, 1):
                yield one(f"moved by {right}", _seller_window("Tobble9", right), fonts)
            yield one("no letters", _unmatched_window(), fonts)
            blank = _seller_window("K")
            blank[top:top + player_shop.LINE, left:left + width] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
            yield one("nothing", blank, fonts)
            draw = random.Random(7)
            edges = [*_long_names(1, range(82, 87), most=14), *_long_names(9, (82, 83, 84), letters=10, most=8), *_long_names(10, (82, 83, 84, 85), letters=11, most=8), *_long_names(3, range(86, 100), most=8)]
            for first, last in ("De", "Bo", "hs", "Bl", "Hr"):
                edges += _full_names(draw, first, last, 1)
            edges += [name for first, last in ("ln", "lr", "lv", "vn", "ll") for name in _full_names(draw, first, last, 12) if _wider_twins(name)][:5]
            edges += [f"a{name}e" for name in _long_names(9, (83,), letters=10, most=2)]
            for number, name in enumerate(edges):
                yield one(f"edge {number}", centred(name), fonts)
            for number, (name, way) in enumerate(zip(("Tobble9", "Sunnyvale", "Quillfern", edges[0]), (("windows", (0, 0)), ("mac", (0, 0)), ("windows", (1, 1)), ("mac", (0, 1))))):
                yield one(f"sent {number}", centred(name), fonts, way)
    with extend._reading_as(False, "windows"):
        plain = _seller_window("Tobble9")
    for shade in (50, 52, 255):
        window = plain.copy()
        window[top + 1, left + 46:left + 56] = shade
        yield one(f"a strip of {shade}", window, "windows")
        yield _case("player_shop_seller", f"a strip of {shade}, a browser's", _upper(window, rows, columns), ("windows", (0, 0)))
    for off in ((1, 0, 0), (0, -1, 1), (2, 0, 0), (0, 0, -2)):  # the blue may be one step off
        window = plain.copy()
        window[top + 5, left + 2] = np.array(player_shop.SELLER_BLUE[5]) + off
        yield one(f"blue off by {off}", window, "windows")
    yield _case("player_shop_seller", "cut off", _upper(plain, rows, columns)[:147])
    yield _case("player_shop_seller", "cut off, a browser's", _upper(plain, rows, columns)[:147], ("windows", (0, 0)))
    # pixels at the limits, where the order of adding red, green and blue decides: each row of the blue has its own
    draw = np.random.default_rng(11)
    weights = np.array([0.114, 0.587, 0.299], np.float64)
    for limit, colours in ((player_shop.NEAR_SELLER_BLUE_LIGHT, player_shop.SELLER_BLUE), (player_shop.NEAR_SELLER_LIGHT, [(255, 255, 255)] * player_shop.LINE)):
        for number in range(12):
            window = plain.copy()
            row = number % player_shop.LINE
            wanted = np.array(colours[row])
            off = draw.integers(-20, 21, (40000, 3))
            near = off[(np.abs(np.abs(off @ weights) - limit) < 0.0006) & ((wanted + off).max(-1) <= 255) & ((wanted + off).min(-1) >= 0)]
            place = np.argwhere((window[top + row, left:left + width] == wanted).all(-1))
            if not len(near) or not len(place):
                continue
            window[top + row, left + int(place[0][0])] = wanted + near[number % len(near)]
            yield _case("player_shop_seller", f"at the limit of brightness, {colours[0][0]}, {number}", _upper(window, rows, columns), ("windows", (0, 0)))


def _buttons() -> Iterator[Case]:
    from test_own_shop_button import CUTS, PLACE

    left, top, width, height = player_shop.OPEN_STORE

    def window(which: Any) -> np.ndarray:
        out, cut = np.zeros((132, 228, 3), np.uint8), cv2.imread(str(CUTS[which]))
        out[PLACE[1]:PLACE[1] + cut.shape[0], PLACE[0]:PLACE[0] + cut.shape[1]] = cut
        return out

    for which in CUTS:
        yield _case("player_shop_button", str(which), window(which))
    for which, way in zip(list(CUTS)[::2], product(("windows", "mac"), ((0, 0), (1, 1)))):
        yield _case("player_shop_button", f"{which} sent", _sent(window(which), way), way)
    for number, (look, tells) in enumerate(player_shop._open_store()):
        places = np.argwhere(tells)
        half = len(places) - len(places) // 2  # so many of them are at least half
        for shown in (half, half - 1):
            pixels = np.zeros((110, 228, 3), np.uint8)
            for row, column in places[:shown]:
                pixels[top + row, left + column] = look[row, column]
            yield _case("player_shop_button", f"look {number}, {shown} of {len(places)} pixels", pixels)
    yield _case("player_shop_button", "cut off", window(870)[:top + height - 1])
    yield _case("player_shop_button", "cut off at the right", window(870)[:, :left + width - 1])


def _in_font(shown: str) -> bool:
    return font_can(shown.replace("I", "l"))


def _row_of(name: str, price: str, count: int = 1, sold: bool = False, tier: str | None = None) -> np.ndarray:
    """The first row's part of a window (`ROW_PART`) with this name and price line."""
    from test_player_shop_browser import drawn, row, write

    pixels = drawn(row("a", 1, count, sold=sold, tier=tier))
    window = pixels[AT[1]:, AT[0]:]
    ink, behind = player_shop.SOLD if sold else player_shop.FOR_SALE
    for text, top in ((name, player_shop.NAME_TOP), (price, player_shop.NAME_TOP + player_shop.PRICE_BELOW)):
        window[top:top + player_shop.LINE, player_shop.TEXT_X:player_shop.TEXT_X + player_shop.TEXT_WIDTH] = behind
        if text:
            write(window, text, top, player_shop.TEXT_X, ink, player_shop.TEXT_WIDTH, start=player_shop.ROW_PEN)
    return window[ROW].copy()


# Where things are in a row's part: the row and the column.
NAME = (player_shop.NAME_TOP - ROW[0].start, player_shop.TEXT_X - ROW[1].start)
PRICE = (NAME[0] + player_shop.PRICE_BELOW, NAME[1])
SLOT = (player_shop.SLOT[1] - ROW[0].start, player_shop.SLOT[0] - ROW[1].start)


def _rows() -> Iterator[Case]:
    import fakes
    from test_player_shop_capital_i import MISREAD

    from leafpeek.builtin import slots

    def one(name: str, part: np.ndarray, fonts: str = "windows", way: Any = None, over: np.ndarray | None = None) -> Case:
        return _case("player_shop_row", name, _sent(part, way), way, fonts == "windows", over=over)

    wares = (("Red Potion", "1 for 80 mesos"), ("Leaf", "690 for 1,234,567 mesos"), ("Iron Ore", "11 for 999,999,999 mesos"), ("Qwerty Blade", "1 for 5 mesos"), ("Leaf", "1 for 12,34 mesos"),
             ("Leaf", "1 for 5 mes"), ("Leaf", ""), ("", "1 for 5 mesos"), ("Leaf", "Leaf"), ("Overall Armor STR Scroll:...", "1 for 25,000 mesos"), ("Overall Armor DEF Scroll:...", "1 for 9 mesos"),
             ("", ""))
    for fonts in FONTS:
        with extend._reading_as(False, fonts):
            for number, (name, price) in enumerate(wares):
                for sold in (False, True):
                    part = _row_of(name, price, 1 + number * 37, sold)
                    yield one(f"{name or 'nothing'}, {price or 'nothing'}{', sold' * sold}", part, fonts)
                    if (number < 5 or name.startswith("Overall")) and sold == (number % 2 == 1) and fonts == FONTS[number % 2]:
                        yield one(f"{name}, {price}{', sold' * sold}, sent", part, fonts, (("windows", (0, 0)), ("mac", (1, 1)), ("windows", (0, 1)))[number % 3])
            for tier in ("Lesser", "Intermediate", "Greater", "Chaos"):
                for sold in (False, True):
                    part = _row_of("Overall Armor STR Scroll:...", "1 for 25,000 mesos", 3, sold, tier)
                    yield one(f"a scroll of the kind {tier}{', sold' * sold}", part, fonts)
                    if fonts == "windows":
                        yield one(f"a scroll of the kind {tier}{', sold' * sold}, sent", part, fonts, ("windows", (0, 0)))
            for name, *_ in MISREAD:
                yield one(f"a capital i: {name}", _row_of(name, "1 for 80 mesos"), fonts)
    with extend._reading_as(False, "windows"):
        row, sold, scroll = _row_of("Red Potion", "1 for 80 mesos", 12), _row_of("Red Potion", "1 for 80 mesos", 12, True), _row_of("Overall Armor STR Scroll:...", "11 for 1,234,567 mesos", 45, tier="Greater")
    parts = {"the whole row": np.s_[:, :], "the name": np.s_[5:19], "the price": np.s_[22:37], "the start of the name": np.s_[5:19, 36:50], "the end of the name": np.s_[5:19, 90:], "beyond the texts": np.s_[:, 160:],
             "the picture": np.s_[:, :36], "the count": np.s_[SLOT[0] + slots.DIGITS_TOP:SLOT[0] + slots.DIGITS_TOP + 10, :20], "between the lines": np.s_[19:22], "the end of the price": np.s_[22:37, 105:125]}
    for number, (name, place) in enumerate(parts.items()):
        for shown, whole in (("for sale", row), ("sold", sold), ("a scroll", scroll)):
            for colour in (COVER, (0, 0, 0), (255, 255, 255)):
                part = whole.copy()
                part[place] = colour
                yield one(f"{shown}, {name} under {colour}", part)
                if colour == COVER and shown == ("for sale", "sold", "a scroll")[number % 3]:
                    yield one(f"{shown}, {name} covered, sent", part, way=("windows", (0, 0)))
    for number, form in enumerate(sorted(fakes.HAND_FORMS)):
        for top, left in ((2, 60), (20, 100), (-20, 5), (8, 180), (25, 30)):
            colours, where = fakes.hand(form)
            whole = (row, sold, scroll)[(number + top) % 3]
            mask = fakes.pasted(np.zeros(whole.shape[:2], np.uint8), np.ones(where.shape, np.uint8), where, top, left).astype(bool)
            pasted = fakes.pasted(whole, colours, where, top, left)
            way = ("windows", (0, 0)) if (number + top) % 7 == 0 else None
            yield one(f"the hand {form} at {top}, {left}", pasted, way=way, over=mask)
            yield one(f"the hand {form} at {top}, {left}, not seen", pasted, way=way)
    empty = np.empty_like(row)
    empty[:] = player_shop.shop_rows.GAP
    empty[SLOT[0]:SLOT[0] + slots.SIZE, :slots.SIZE] = slots.EMPTY
    empty[SLOT[0] - player_shop.EDGE_ABOVE:SLOT[0] + slots.SIZE, 0] = player_shop.EDGE
    empty[SLOT[0] - player_shop.EDGE_ABOVE, :slots.SIZE] = player_shop.EDGE
    yield one("an empty place", empty)
    yield one("an empty place, sent", empty, way=("windows", (0, 0)))
    for off in (player_shop.NEAR_EDGE, player_shop.NEAR_EDGE + 1):
        part = empty.copy()
        part[SLOT[0] - player_shop.EDGE_ABOVE:SLOT[0] + slots.SIZE, 0] = np.array(player_shop.EDGE) + off
        yield one(f"an empty place, its edge {off} off", part)
        yield _case("player_shop_row", f"an empty place, its edge {off} off, a browser's", part, ("windows", (0, 0)), over=None)
    filled = np.argwhere(np.ones((slots.SIZE, slots.SIZE), bool))
    for browser in (False, True):
        def filling(count: int) -> np.ndarray:
            part = empty.copy()
            for down, across in filled[:count]:
                part[SLOT[0] + down, across] = (60, 90, 200)
            return part

        ask = _plainly(_row)
        for count in _edge(0, len(filled), lambda count: ask(filling(count), browser, True, over=None) is None):
            yield _case("player_shop_row", f"a place with {count} pixels of something", filling(count), ("windows", (0, 0)) if browser else None, over=None)
    # A strip over the end of a price line and the gap right of it, nearly the row's own colour: its brightness alone decides whether something lies there
    ground = np.array(player_shop.FOR_SALE[1])
    with extend._reading_as(False, "windows"):
        after = PRICE[1] + player_shop.ROW_PEN + player_shop.font().advance("1 for 80 m") + 1
        plain = _row_of("Red Potion", "1 for 80 mesos")
    for off in ((0, 6, 0), (0, 7, 0)):  # 3.5 and 4.1 brighter: the limit is 4
        for name, first in (("after the m", after), ("from its third column", PRICE[1] + 3)):
            part = plain.copy()
            part[PRICE[0]:PRICE[0] + player_shop.LINE, first:] = ground + off
            yield _case("player_shop_row", f"the price line {name} is {off} off", part, ("windows", (0, 0)), over=None)
    draw = np.random.default_rng(5)
    for near, light in ((20, 5), (45, 12)):
        for shown, whole in (("for sale", row), ("sold", sold), ("a scroll", scroll))[:3 if near == 20 else 1]:
            part = whole.copy()  # only its lines and its count, as noise takes much room
            for place in (np.s_[NAME[0]:NAME[0] + 11, 36:140], np.s_[PRICE[0]:PRICE[0] + 11, 36:140], np.s_[SLOT[0] + slots.DIGITS_TOP - 1:SLOT[0] + slots.SIZE, :24]):
                part[place] = np.clip(part[place].astype(int) + _off(draw, part[place].shape, near, light), 0, 255)
            yield _case("player_shop_row", f"{shown}, each pixel up to {near} off", part, ("windows", (0, 0)), over=None)


def _whole_windows() -> Iterator[Case]:
    import fakes
    import test_player_shop_dragged as dragged
    from test_player_shop_browser import drawn, row

    from leafpeek.builtin import pointer

    mixed = (row("Red Potion", 80, 12), row("Leaf", 1_234_567, 690, 3), row("Iron Ore", 999, 1, sold=True), row("Overall Armor STR Scroll:...", 25_000, 2, tier="Greater"))

    def one(name: str, pixels: np.ndarray, way: Any = None, fonts: str = "windows") -> Case:
        # a picture packs well only where it is plain, so what the reader does not look at is
        pixels, out = _sent(pixels, way), np.full_like(pixels, 90)
        x, y = AT
        for rows, columns in ((slice(8, 24), slice(15, 512)), (slice(86, 131), slice(136, 228)), (slice(128, 154), slice(8, 133)), (slice(153, 396), slice(0, 230))):
            there = np.s_[max(0, y + rows.start):y + rows.stop, max(0, x + columns.start):x + columns.stop]
            out[there] = pixels[there]
        return _case("player_shop", name, out, way, fonts == "windows", top=y, left=x)

    for fonts in FONTS:
        with extend._reading_as(False, fonts):
            for name, pixels in (("four rows", drawn(*mixed, short=True)), ("scrolled", drawn(*mixed, *mixed[:2], thumb=93)), ("the player's own", drawn(*mixed[:2], short=True, own=True)), ("the end", drawn(*mixed, *mixed[:2], thumb=186))):
                if fonts == "windows" or name in ("four rows", "the player's own"):  # the others differ in their thumb alone, which has no letters
                    yield one(name, pixels, None, fonts)
                if (name, fonts) == ("scrolled", "windows"):  # a sent window takes much room
                    yield one(f"{name}, sent", pixels, ("windows", (0, 0)))
    with extend._reading_as(False, "windows"):
        full = drawn(*mixed, *mixed[:2], thumb=93)
    for number, (item, carry) in enumerate(product(dragged.ITEMS[:2], pointer.CARRIES)):
        x, y = AT[0] + 40 + 50 * (number % 3), AT[1] + 170 + 45 * (number % 4)
        yield one(f"an item dragged over the rows, {number}", dragged.dragged(full, item, carry, y, x))
    for form, top, left in (("open", 200, 100), ("pointing", 250, 20), ("closed", 160, 200)):
        yield one(f"the hand {form} over the rows", fakes.pasted(full, *fakes.hand(form), AT[1] + top, AT[0] + left))
    yield from _hand_below(drawn, row, dragged)
    yield _case("player_shop", "nothing", np.zeros((400, 512, 3), np.uint8), top=0, left=0)
    for height, width in ((399, 512), (300, 512), (175, 512), (153, 512), (400, 230), (400, 131)):
        for way in (None, ("windows", (0, 0)))[:2 if height == 300 else 1]:
            yield _case("player_shop", f"cut off, {height} by {width}", full[AT[1]:AT[1] + height, AT[0]:AT[0] + width], way, top=0, left=0)


def _hand_below(drawn: Any, row: Any, dragged: Any) -> Iterator[Case]:
    """An item dragged over the last row by a hand that is partly below the window, so that the search has to go on there: the lowest place at which the item
    hides the count, for which 8 of the rows of `BELOW` are needed, and the lowest at which a row that does not read is told to be perhaps covered, for which
    10 are. No place that was tried needs 11 or 12."""
    x, y = AT
    with extend._reading_as(False, "windows"):
        shop = drawn(*[row("Leaf", 5, 9)] * 5, row("Red Potion", 80, 127), thumb=93)
    for name, top, windows in (("the last row's count", 396, True), ("a last row in letters of another system", 398, False)):
        pixels = dragged.dragged(np.pad(shop, ((0, 60), (0, 0), (0, 0)), mode="edge"), dragged.ITEMS[0], "closed", top, 4, corner=(y, x))
        out, last = np.full_like(pixels, 90), np.s_[y + 350:, x:x + 230]  # the last row alone, and what is below it
        out[last] = pixels[last]
        yield _case("player_shop", f"an item over {name}, its hand partly below the window", out, windows=windows, top=y, left=x)


def cases() -> Iterator[Case]:
    for part in (_constants, _prices, _bar_limits, _bars, _scrolled, _places, _titles, _sellers, _buttons, _rows, _whole_windows):
        yield from part()


def found_cases(lines: list[str]) -> Iterator[Case]:
    """The cases that nothing here draws. They were picked out of many thousand random pictures, made of the same parts as those above, since each notices a
    fault planted in the Rust reader (`tools/rust_faults.py`) that no other case did. Their pictures stand in the book alone, and are taken over from it."""
    for one in map(json.loads, lines):
        if one["case"] == FOUND:
            yield one["function"], FOUND, answers_packed.read_back(one["arguments"])


def write() -> None:
    before = answers.lines_of(BOOK.name) if BOOK.exists() else []
    lines = [answers.head("functions"), *map(line_of, cases()), *map(line_of, found_cases(before))]
    BOOK.write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"{len(lines) - 1} answers, {BOOK.stat().st_size / 1e6:.2f} MB")


def apart(every: int = 1) -> list[str]:
    """The cases of the book, or each so many-th of them, to which this computer's Python gives another answer."""
    found = []
    for one in map(json.loads, answers.lines_of(BOOK.name)[::every]):
        now = ASKED[one["function"]](**answers_packed.read_back(one["arguments"]))
        if not answers_packed.same(answers.written(now), one["answer"]):
            found.append(f"{one['function']} {one['case']}")
    return found


def _kept_line(job: tuple[str, str, bool, str, bool]) -> str | None:
    """The line of one picture of the data folder: None without a player's shop, unless it is to be read all the same."""
    root, name, browser, letters, always = job
    path = Path(root) / name
    pixels = pictures.read(path)
    if pixels is None:
        return None
    areas: dict[str, Any] = {}
    unread: list[Any] = []
    readings = analyse(pixels, [player_shop.EXTENSION], areas, browser=browser, font_set=letters, unread=unread)
    if not always and readings["player_shop"].reason == "not_open":
        return None
    scale = 1 if decided_start(pixels, player_shop.EXTENSION.panels[0]).start is None else 2
    said = {"scale": scale, "readings": {value: {"value": answers.written(one.value), "reason": one.reason} for value, one in readings.items()}}
    return answers.line({"picture": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "browser": browser, "letters": letters, **said,
                         "areas": answers.written(areas), "unread": answers.written(unread)})


def kept() -> None:
    """Every picture of the data folder with a player's shop, by both rules, and each fortieth of the others. Nothing of them is printed but counts."""
    from compare_reader import kept_pictures
    from leafpeek.frames import data

    folder = data.leafpeek_folder()
    jobs = [(str(folder), path.relative_to(folder).as_posix(), one.browser, answers.LETTERS[computer], number % 40 == 0)
            for one in kept_pictures(folder, 10**9) for number, (path, computer) in enumerate(one.pictures)]
    first = json.loads(answers.head("analyse")) | {"panels": ["player_shop"]}
    with ProcessPoolExecutor(answers.WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        lines = [one for one in workers.map(_kept_line, jobs, chunksize=8) if one is not None]
    count = answers.write(folder / "rust-books" / "player-shop.jsonl", [answers.line(first), *lines])
    print(f"kept: {count} answers from {len(jobs)} pictures")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "kept"))
    what, start = parser.parse_args().what, time.monotonic()
    found: list[str] = []
    if what == "check":
        found = apart()
        print(*found, f"{len(answers.lines_of(BOOK.name))} answers, {len(found)} differ", sep="\n")
    else:
        {"write": write, "kept": kept}[what]()
    print(f"{time.monotonic() - start:.0f} s")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
