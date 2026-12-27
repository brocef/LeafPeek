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
import json
import random
import sys
import time
from collections.abc import Callable, Iterator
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

BOOK = answers.BOOKS / "player-shop.jsonl"
CONSTANTS = {
    "player_shop": ("COIN ROWS PITCH NAME_TOP PRICE_BELOW TEXT_X TEXT_WIDTH EDGE EDGE_ABOVE NEAR_EDGE SLOT ROW_PLACE BELOW TITLE TITLE_END TITLE_PEN ROW_PEN FIRST_INK SELLER "
                    "LONGEST_NAME SELLER_BLUE LINE TEXT_GAP PRICE_LEAST TRACK SCROLL_END ARROWS ARROW FOR_SALE SOLD NEAR_COIN NEAR_LIGHT NEAR_INK NEAR_GROUND NEAR_SOLD_INK "
                    "NEAR_SELLER NEAR_SELLER_LIGHT NEAR_SELLER_BLUE NEAR_SELLER_BLUE_LIGHT NEAR_BAR NEAR_BAR_LIGHT NEAR_ARROW NEAR_ARROW_LIGHT TIER_OFF TIER_OFF_SOLD TIER_SAME "
                    "TIER_GAP OPEN_STORE ENOUGH_OF_BUTTON NEAR_BUTTON NEAR_BUTTON_LIGHT LOG_EVERY"),
    "shop_bar": ("HEIGHT WIDTH ARROW THUMB TRACK BEGINS PLACES SIDES PLAIN GROUND PANEL NEAR_THROUGH NEAR_SHARED NEAR_SHARED_THROUGH ALIKE LEAST AGAINST AHEAD WORSE BESIDE "
                 "COLUMN ALIKE_IN_A_ROW ARROW_SEEN ARROW_DOUBT GREY_SEEN"),
}
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


# What each function of the book is in Python

def _window(pixels: np.ndarray, top: int, left: int) -> list[Any]:
    """The window whose corner is there, read as `analyse` lets it be read: the rest of the picture is known too."""
    token = extend._FRAME.set(extend.Frame(pixels))
    try:
        unread: list[extend.Unread] = []
        shop = player_shop.read_window(pixels[top:top + 400, left:left + 512], unread)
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


def _steps(bar: np.ndarray) -> list[Any]:
    """What `shop_bar.place` works out one after the other, also where an earlier step has said no already."""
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
    "shop_bar_place": _plainly(shop_bar.place),
    "shop_bar_steps": _plainly(_steps),
    "shop_bar_limits": _plainly(_limits),
}


def line_of(case: Case) -> str:
    function, name, arguments = case
    return answers.line({"function": function, "case": name, "arguments": answers_packed.written(arguments), "answer": answers_packed.written(ASKED[function](**arguments))})
