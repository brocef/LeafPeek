"""The scroll bar of a player's shop for tests: real pieces of it, and drawn ones with the thumb at any place and a real description's box over
them. A bar is 239 rows of 25 pixels, both arrows with it, as `leafpeek.builtin.shop_bar.place` takes it. Where the pieces come from is
in `fixtures/shop-bar/README.md`."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from chrome_like import STARTS, SENDERS, through_browser

from leafpeek import extend
from leafpeek.builtin import player_shop, shop_bar

FOLDER = Path(__file__).parent / "fixtures/shop-bar"
PIECES = json.loads((FOLDER / "pieces.json").read_text(encoding="utf-8"))
OWN, BROWSER = ({piece["picture"]: piece for piece in PIECES[kind]} for kind in ("own", "browser"))
BOXES = {box["picture"]: box for box in PIECES["boxes"]}
DIALOG = "player-shops-20261219-123426__246"  # the game's "To sell" window over the bar of a list too short to scroll
WAYS = [None, *[(system, start) for system in SENDERS for start in STARTS]]  # the game's own pixels, then as each Chrome sends them
TOP = shop_bar.BEGINS  # the track's first row in the bar
SOLID, PANEL = 255, 2  # what a box's fourth value says of a pixel: this colour whatever is behind; or the light panel, or the ground (1), through which it shows


@cache
def _sheet(kind: str) -> np.ndarray:
    return cv2.imread(str(FOLDER / f"{kind}.png"))


def piece(picture: int | str) -> np.ndarray:
    """The bar in one real picture: a number is one of the four-page recording, a name one that a browser sent."""
    kind, known = ("own", OWN) if isinstance(picture, int) else ("browser", BROWSER)
    left = list(known).index(picture) * shop_bar.WIDTH
    return _sheet(kind)[:, left:left + shop_bar.WIDTH].copy()


def bar(place: int | None, look: int = 0, arrows: str | None = "blue") -> np.ndarray:
    """A drawn bar: the thumb at this place, or an empty track; as it is drawn (0), held (1) or with the mouse on it (2); its arrows "blue", "grey" or covered (None)."""
    drawn = piece(1)
    drawn[TOP:TOP + shop_bar.TRACK] = shop_bar._empty()
    for top, arrow in zip((0, 226), player_shop._arrows()[arrows == "grey"]):
        drawn[top:top + shop_bar.ARROW] = arrow if arrows else (30, 60, 90)
    if place is not None:
        thumb, known = shop_bar._thumbs()[look]
        drawn[TOP + place:TOP + place + shop_bar.THUMB][known] = thumb[known]
    return drawn


@cache
def _box(picture: int) -> np.ndarray:
    return cv2.imread(str(FOLDER / f"box-{picture}.png"), cv2.IMREAD_UNCHANGED)


def under(drawn: np.ndarray, picture: int, right: int | None = None, down: int | None = None) -> np.ndarray:
    """The bar with the box of this picture over it, so far right of and below the bar's corner; without them, where it lay in its picture."""
    out, box, where = drawn.copy(), _box(picture), BOXES[picture]
    right, down = where["right"] if right is None else right, where["down"] if down is None else down
    y0, x0, y1, x1 = max(down, 0), max(right, 0), min(down + box.shape[0], out.shape[0]), min(right + box.shape[1], out.shape[1])
    if y0 >= y1 or x0 >= x1:
        return out
    over, behind = box[y0 - down:y1 - down, x0 - right:x1 - right], out[y0:y1, x0:x1]
    for kind, (share, added) in ((1, shop_bar.GROUND), (PANEL, shop_bar.PANEL)):
        behind[over[..., 3] == kind] = np.clip(np.round(behind[over[..., 3] == kind] * share + added), 0, 255)
    behind[over[..., 3] == SOLID] = over[..., :3][over[..., 3] == SOLID]
    return out


def sent(drawn: np.ndarray, way: tuple[str, tuple[int, int]] | None, seed: int = 0) -> np.ndarray:
    """The bar as a browser sends it at double size, or as it is."""
    if way is None:
        return drawn
    system, start = way
    wide = np.pad(drawn, ((0, 0), (8, 8), (0, 0)), mode="edge")  # a browser mixes neighbours' colours
    return through_browser(wide, *start, seed=seed, noise=1.0, system=system)[:, 8:-8]


def place(seen: np.ndarray, shared: bool = False) -> int | None:
    """What the rule says of a bar, from LeafPeek's own capture or a browser's."""
    with extend._reading_as(shared):
        return shop_bar.place(seen)
