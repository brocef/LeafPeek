"""The world and the channel on "Select a world/channel", and which screen before play is shown (design section 6.5).

It is given a picture that shows the book (`leafpeek.builtin.before_play.book_at`). Its places are those at 1366 x 768. All its pieces were cut from a recording of
2026-12-25 and stand together in `world-channel.png`, in grey; each is compared only with its own place. `world-channel-ring.png` says
which pixels the red ring around the chosen channel always fills. A changed layout of the game matches nothing, so nothing is read then."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin.before_play import at_normal, book_known, grid_known, like, varying
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import pictures

Place = tuple[int, int, int, int]  # left, top, width, height

SIGN: Place = (176, 96, 182, 62)
NAME: Place = (478, 358, 72, 30)
# What the sign says, and the worlds, by the place of each piece in the file. Another world gives no name.
SIGNS = {"login": (0, 0), "channels": (0, 62), "characters": (0, 124)}
WORLDS = {"Windia": (182, 0), "Zenith": (182, 30)}
BESIDE: Place = (550, 364, 10, 22)  # the paper between the longest name and the box
CONNECTING: Place = (596, 330, 130, 24)  # the heading of the box "Connecting to server"
CONNECTING_IN_FILE = (182, 60)
BOX: Place = (559, 313, 249, 142)  # the whole box
# The two ends of the scroll on which the channels stand, also while it is rolled up between two worlds, and their places in the file
SCROLL: tuple[tuple[Place, tuple[int, int]], ...] = (((358, 272, 34, 68), (182, 84)), ((968, 272, 48, 68), (216, 84)))

CHANNELS, IN_A_ROW = 40, 8
FIRST, STEP = (424, 408), (68, 32)  # the first channel's cell, and how far the next ones stand across and down
LABEL = (4, 3, 36, 13)  # "CH.n" within its cell
LABELS_IN_FILE = (0, 186)  # eight a row, side by side
RING = (-10, -8)  # where the ring's picture begins, from its cell's corner

MATCH, AHEAD = 0.9, 0.15  # of the correlation, and how far the next best must stay behind
IN_SIGHT, OUT_OF_SIGHT = 0.8, 0.4  # of the scroll's ends: 0.827 or more while it is there, 0.212 at most once it is gone
EVEN = 60  # from the darkest to the brightest pixel beside the name: at most 31, from the box's shadow, and a letter is 100 darker than the paper
LABEL_MATCH, LABELS = 0.97, 4  # two labels can be as alike as 0.974, but not four, each in its own place
RINGED, NOT_RINGED = 0.85, 0.4  # of the ring's pixels that are red: 0.93 or more in the ringed cell, 0.18 at most in any other, 0.27 beside the box
ENOUGH = 0.5  # of the ring's pixels must lie beside the box: two thirds do at channels 11 to 14, a twelfth at most at 3 to 6


@dataclass(frozen=True)
class Seen:
    """What one picture with the book shows."""

    screen: str | None  # "login", "channels" or "characters"; None when the sign cannot be told
    scroll: bool | None = None  # whether the channels' scroll is there, also rolled up; None when that cannot be told
    world: str | None = None  # the name on the scroll
    connecting: bool = False  # the box "Connecting to server" lies over the channels
    grid: bool = False  # the channels stand where they are known to
    ring: int | None = None  # the channel with the ring; None also when it cannot be told


@cache
def _file() -> np.ndarray:
    return pictures.read(TEMPLATES / "world-channel.png", cv2.IMREAD_GRAYSCALE)


@cache
def _piece(corner: tuple[int, int], width: int, height: int) -> tuple[np.ndarray, float]:
    left, top = corner
    return varying(_file()[top:top + height, left:left + width])


@cache
def ring() -> np.ndarray:
    """Which pixels are the ring's, True or False."""
    return pictures.read(TEMPLATES / "world-channel-ring.png", cv2.IMREAD_GRAYSCALE) > 0


def cell(channel: int) -> tuple[int, int]:
    """The left and top of a channel's cell."""
    down, across = divmod(channel - 1, IN_A_ROW)
    return FIRST[0] + STEP[0] * across, FIRST[1] + STEP[1] * down


def label_in_file(channel: int) -> tuple[int, int]:
    down, across = divmod(channel - 1, IN_A_ROW)
    return LABELS_IN_FILE[0] + LABEL[2] * across, LABELS_IN_FILE[1] + LABEL[3] * down


def _alike(game: np.ndarray, place: Place, corner: tuple[int, int]) -> float:
    x, y, width, height = place
    return like(game[y:y + height, x:x + width], _piece(corner, width, height))


def _which(game: np.ndarray, place: Place, among: dict[str, tuple[int, int]]) -> str | None:
    (best, name), (second, _) = sorted(((_alike(game, place, corner), name) for name, corner in among.items()), reverse=True)[:2]
    return name if best >= MATCH and best - second >= AHEAD else None


def _world(game: np.ndarray) -> str | None:
    """The name on the scroll. One that goes on after a known one, as "WINDIA 2" would, is another world's."""
    x, y, width, height = BESIDE
    beside = cv2.cvtColor(game[y:y + height, x:x + width], cv2.COLOR_BGR2GRAY)
    return _which(game, NAME, WORLDS) if int(beside.max()) - int(beside.min()) <= EVEN else None


def _scroll(game: np.ndarray) -> bool | None:
    ends = [_alike(game, place, corner) for place, corner in SCROLL]
    return True if max(ends) >= IN_SIGHT else False if max(ends) < OUT_OF_SIGHT else None


def _labels(game: np.ndarray) -> list[int]:
    """The channels whose labels are there, each in its own cell."""
    found = []
    for channel in range(1, CHANNELS + 1):
        (x, y), (across, down, width, height) = cell(channel), LABEL
        if _alike(game, (x + across, y + down, width, height), label_in_file(channel)) >= LABEL_MATCH:
            found.append(channel)
    return found


def red(piece: np.ndarray) -> np.ndarray:
    """The pixels as red as the ring: not the orange of the channels' load bars, nor the pink of their empty ends."""
    blue, green, red = cv2.split(piece)
    return (cv2.subtract(red, green) >= 70) & (green < 100) & (blue < 100)


@cache
def _beside_ring() -> np.ndarray:
    """The pixels of a label that the ring around its own cell leaves free, True or False: it covers the letter C, its soft edge a pixel more."""
    x, y, width, height = LABEL
    wide = cv2.dilate(ring().astype(np.uint8), np.ones((3, 3), np.uint8))
    return wide[y - RING[1]:y - RING[1] + height, x - RING[0]:x - RING[0] + width] == 0


def _exists(game: np.ndarray, channel: int, labels: list[int]) -> bool:
    """Whether the ringed channel is there: a later one's label is, or its own beside the ring, as it must be for a world's last channel."""
    if channel <= labels[-1]:
        return True
    (x, y), (left, top), (across, down, width, height), free = cell(channel), label_in_file(channel), LABEL, _beside_ring()
    own = game[y + down:y + down + height, x + across:x + across + width][free]
    return like(own[None], varying(_file()[top:top + height, left:left + width][free][None])) >= LABEL_MATCH


@cache
def _beside_box(channel: int) -> np.ndarray:
    """Which pixels of the ring around this channel the box leaves free, True or False."""
    (x, y), (left, top, width, height), free = cell(channel), BOX, ring().copy()
    x, y = left - x - RING[0], top - y - RING[1]  # the box's corner, from the ring's
    free[max(0, y):max(0, y + height), max(0, x):max(0, x + width)] = False
    return free


@cache
def box_over(channel: int) -> bool:
    """Whether the box "Connecting to server" hides a part of this channel's ring."""
    return bool((_beside_box(channel) != ring()).any())


def _ring(game: np.ndarray, labels: list[int], box: bool) -> int | None:
    """The one channel with the ring, among those that exist. Under the box only what it leaves free of each ring is asked for, and a channel with
    too little of that is left out."""
    shares = []
    height, width = ring().shape
    left, top = FIRST[0] + RING[0], FIRST[1] + RING[1]
    grid = red(game[top:top + STEP[1] * (CHANNELS // IN_A_ROW - 1) + height, left:left + STEP[0] * (IN_A_ROW - 1) + width])
    for channel in range(1, CHANNELS + 1):
        mask = _beside_box(channel) if box else ring()
        if mask.sum() < ENOUGH * ring().sum():
            continue
        x, y = cell(channel)
        x, y = x - FIRST[0], y - FIRST[1]
        shares.append((float(grid[y:y + height, x:x + width][mask].mean()), channel))
    (best, channel), (second, _) = sorted(shares, reverse=True)[:2]
    return channel if best >= RINGED and second <= NOT_RINGED and _exists(game, channel, labels) else None


def read(book: np.ndarray) -> Seen:
    """What a picture with the book shows, perhaps with a title bar above. A larger size among those where the book is known is made small first, and
    gives everything but the channels, whose places were not measured there. Nothing at any other size."""
    if not book_known(book):
        return Seen(None)
    game = at_normal(book)
    screen = _which(game, SIGN, SIGNS)
    if screen in ("login", "characters"):
        return Seen(screen)
    world = _world(game)
    scroll = True if world is not None else _scroll(game)
    if not scroll:
        return Seen(screen, scroll)
    # With the scroll in sight these are the channels, also when something covers the sign
    labels = _labels(game) if grid_known(book) else []
    grid = len(labels) >= LABELS
    box = _alike(game, CONNECTING, CONNECTING_IN_FILE) >= MATCH
    return Seen("channels", True, world, box, grid, _ring(game, labels, box) if grid else None)
