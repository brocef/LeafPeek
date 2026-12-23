"""Near colours, for pictures that come through a browser's screen sharing: their colours are near the game's, never exact."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import NamedTuple

import cv2
import numpy as np

# From this many pixels `snapped` works on 8-bit values with OpenCV, which gives the same copy several times faster on a large area
# (a shop window of 376 x 461 with 12 colours: 62 ms to 12). It costs about 7 microseconds a colour however small the area, so below
# this the way before is quicker, and is kept: measured today/new, 6 colours at 128 pixels 43/44 µs and at 256 pixels 72/48 µs,
# 12 colours at 192 pixels 80/87 µs and at 256 pixels 101/89 µs. Work item 2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time.
FEWEST_PIXELS = 256


def snapped(area: np.ndarray, colours: Iterable[tuple[int, int, int]], limit: int) -> np.ndarray:
    """A copy of `area` (blue, green, red) in which each pixel whose largest channel difference from its nearest colour in `colours` is
    at most `limit` takes that colour. The rest are kept, and so is a pixel equally near two of them, since it cannot be told which it is.
    Readers that compare exact colours can then read the copy as they read the game's own pixels."""
    palette = np.array(list(colours), np.int16)
    if area.ndim == 3 and area.shape[-1] == 3 and area.dtype == np.uint8 and limit < 255 and area.shape[0] * area.shape[1] >= FEWEST_PIXELS:
        return _snapped_8_bit(area, palette, limit)
    distance = np.abs(area[..., None, :].astype(np.int16) - palette).max(axis=-1)
    order = np.argsort(distance, axis=-1, kind="stable")
    nearest = np.take_along_axis(distance, order[..., :1], -1)[..., 0]
    second = np.take_along_axis(distance, order[..., 1:2], -1)[..., 0] if len(palette) > 1 else np.full(nearest.shape, np.iinfo(np.int16).max)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[order[..., 0][chosen]].astype(area.dtype)
    return result


def _snapped_8_bit(area: np.ndarray, palette: np.ndarray, limit: int) -> np.ndarray:
    """`snapped` for an 8-bit picture and a limit under 255: the same copy, worked out colour by colour. Each distance is capped at
    `limit + 1`, which changes nothing: a colour farther than the limit is never taken, and cannot tie with one within it. Of
    colours equally near, the first is kept, as the stable sort above keeps it."""
    area = np.ascontiguousarray(area)
    cap = np.uint8(limit + 1)
    nearest = np.full(area.shape[:2], cap, np.uint8)
    second = nearest.copy()
    which = np.zeros(area.shape[:2], np.uint8 if len(palette) <= 256 else np.intp)
    for number, colour in enumerate(palette.tolist()):
        difference = cv2.absdiff(area, np.full(area.shape, colour, np.uint8))
        distance = cv2.max(cv2.max(difference[..., 0], difference[..., 1]), difference[..., 2])
        np.minimum(distance, cap, out=distance)
        closer = distance < nearest
        np.minimum(second, np.where(closer, nearest, distance), out=second)
        which[closer] = number
        np.minimum(nearest, distance, out=nearest)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[which[chosen]].astype(np.uint8)
    return result


def within(area: np.ndarray, colour: tuple[int, int, int], limit: int = 0) -> np.ndarray:
    """Which pixels are at most `limit` from this colour in every channel, as true and false. OpenCV tells it for a picture of 8-bit values in
    a fraction of the time that NumPy's comparing and joining of the three channels takes, above all in a browser's WebAssembly."""
    if area.ndim != 3 or area.shape[2] != 3 or area.dtype != np.uint8 or not area.size:
        return (np.abs(area.astype(np.int16) - np.array(colour, np.int16)) <= limit).all(axis=-1)
    low, high = tuple(max(0, one - limit) for one in colour), tuple(min(255, one + limit) for one in colour)
    return cv2.inRange(area, low, high) > 0


LIGHT = np.array([0.114, 0.587, 0.299], np.float32)  # BT.601's weights for blue, green and red, as Chrome on Windows sends brightness
NO_COLOUR = (255, 0, 255)  # what `restored` gives a pixel that is none of the colours looked for; no text or background is this pink


def _bright(pixels: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """How bright each pixel is, or how far off in brightness, by a sender's weights (`LIGHT` or `LIGHT_MAC`), in 32 bits.

    Worked out channel by channel, never as a matrix product (`pixels @ weights`): NumPy takes another way there for one pixel than for many,
    and the last bit can differ. A pixel exactly at a limit would then fit or not by how many others are tested with it."""
    pixels = pixels.astype(np.float32)
    return pixels[..., 0] * weights[0] + pixels[..., 1] * weights[1] + pixels[..., 2] * weights[2]


def restored(area: np.ndarray, colours: Iterable[tuple[object, int]], light: float) -> np.ndarray:
    """A copy of `area` in which each pixel near one of `colours` has exactly that colour, and every other pixel `NO_COLOUR`, so that the
    rules for the game's own pixels, which take any other colour for a cover, can read it. Near is at most `light` from its brightness and,
    in each channel, at most the limit given with it: a browser sends brightness for every pixel, so it can be held to much more tightly
    than colour, which neighbours share. A colour may be one for each row of `area`, as an array of (rows, 1, 3)."""
    out = np.empty_like(area)
    out[:] = NO_COLOUR
    for colour, limit in colours:
        if isinstance(colour, tuple):
            fits = within(area, colour, limit)  # the channels first; brightness is worked out only for the pixels left
            fits[fits] = np.abs(_bright(area[fits], LIGHT) - _bright(np.array(colour), LIGHT)) <= light
            out[fits] = colour
        else:
            colour = np.asarray(colour, np.int16)
            # A matrix product, unlike `_bright`: every pixel of the line is always tested here, so its answer cannot depend on how many are.
            # Channel by channel, the last bit would differ from this at some of the seller's limits.
            fits = np.abs(area.astype(np.float32) @ LIGHT - colour.astype(np.float32) @ LIGHT) <= light
            fits &= np.abs(area.astype(np.int16) - colour).max(axis=-1) <= limit
            out[fits] = np.broadcast_to(colour, area.shape)[fits].astype(area.dtype)
    return out


LIGHT_MAC = np.array([0.0722, 0.7152, 0.2126], np.float32)  # BT.709's, as Chrome on a Mac sends it
SENDERS = (LIGHT, LIGHT_MAC)


class Ink(NamedTuple):
    """A text's colour, and how far from it a browser's pixel may be."""

    colour: tuple[int, int, int]
    light: float  # in brightness
    channel: int  # in the channel that is farthest off
    redder: bool = False  # whether the pixel must also have more red than blue, for a red or orange ink on a ground that is always blue


def light_off(area: np.ndarray, colour: tuple[int, int, int], sender: np.ndarray | None = None) -> np.ndarray:
    """How far each pixel is from a colour in brightness, by this sender's weights (`LIGHT` or `LIGHT_MAC`), or with None by those that fit
    the pixel better, where it is not known which system sent the picture."""
    off = area.astype(np.float32) - np.array(colour, np.float32)
    return np.min([np.abs(_bright(off, weights)) for weights in (SENDERS if sender is None else (sender,))], axis=0)


def in_inks(area: np.ndarray, inks: Sequence[Ink], sender: np.ndarray | None = None) -> np.ndarray:
    """A copy of `area` in exact colours, as `restored` gives, for inks whose limits differ: each pixel takes the colour of the ink that it
    fits and is nearest to in its farthest channel, and `NO_COLOUR` when it fits none."""
    out = np.empty_like(area)
    out[:] = NO_COLOUR
    nearest = np.full(area.shape[:2], 256, np.int16)
    for ink in inks:
        ys, xs = np.nonzero(within(area, ink.colour, ink.channel))  # the rest is worked out only for these pixels
        if not len(ys):
            continue
        seen = area[ys, xs]
        channel = np.abs(seen.astype(np.int16) - np.array(ink.colour, np.int16)).max(axis=-1)
        fits = (channel < nearest[ys, xs]) & (light_off(seen, ink.colour, sender) <= ink.light)
        if ink.redder:
            fits &= seen[..., 2] > seen[..., 0]
        ys, xs = ys[fits], xs[fits]
        out[ys, xs], nearest[ys, xs] = ink.colour, channel[fits]
    return out


def brightness(area: np.ndarray) -> np.ndarray:
    """How bright each pixel is, from 0 to 255: BT.709, the weights a browser's video uses (blue, green, red). Brightness comes through
    a browser for every pixel, while colour is shared between neighbours."""
    area = area.astype(float)
    return 0.0722 * area[..., 0] + 0.7152 * area[..., 1] + 0.2126 * area[..., 2]


# Brightness and the two values of colour that video has, from blue, green and red (BT.709), and back.
_TO_VIDEO = np.array([[0.0722, 0.7152, 0.2126], [0.5, -0.3854, -0.1146], [-0.0458, -0.4542, 0.5]])
_FROM_VIDEO = np.linalg.inv(_TO_VIDEO)
_AROUND = 2  # pixels repeated around each picture in `as_sent`, so that none takes colour from the next one


def as_sent(pictures: np.ndarray, down: int, across: int) -> np.ndarray:
    """Pictures of one size (number, height, width, colour), in the game's exact colours, as Chrome on a Mac would send them in a doubled
    interface that begins `down` rows and `across` columns (0 or 1) into its 2 x 2 blocks of colour, halved again as the engine does.

    Chrome sends brightness for every pixel, in 219 steps, and one colour for each block: that of its left column, the two rows averaged.
    Each pixel then gets a colour blended between the blocks around it. Measured on Chrome's own pictures, as is the tests' helper, which is
    written apart from this one on purpose (tests/chrome_like.py; work item 2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-
    one-row-or-column-off-the-game-s-doubled-pixels)."""
    many, height, width = pictures.shape[:3]
    if not many:
        return pictures.copy()
    tall, wide = height + 2 * _AROUND, width + 2 * _AROUND
    page = np.pad(pictures, ((0, 0), (_AROUND, _AROUND), (_AROUND, _AROUND), (0, 0)), mode="edge").reshape(many * tall, wide, 3)  # one below the other
    doubled = np.pad(page.repeat(2, 0).repeat(2, 1), ((down, 2 - down), (across, 2 - across), (0, 0)), mode="edge")
    video = doubled.astype(float) / 255 @ _TO_VIDEO.T
    video[..., 0] = np.round(219 * video[..., 0]) / 219
    for n in (1, 2):
        left = 224 * video[:, ::2, n]
        blocks = np.round((left[::2] + left[1::2]) / 2)
        video[..., n] = cv2.resize(blocks, video.shape[1::-1], interpolation=cv2.INTER_LINEAR) / 224
    sent = np.clip(np.round(video @ _FROM_VIDEO.T * 255), 0, 255).astype(np.uint8)
    halved = cv2.resize(sent[down:down + 2 * many * tall, across:across + 2 * wide], (wide, many * tall), interpolation=cv2.INTER_AREA)
    return halved.reshape(many, tall, wide, 3)[:, _AROUND:_AROUND + height, _AROUND:_AROUND + width].copy()


def near(area: np.ndarray, colours: Iterable[tuple[int, int, int]], limit: int) -> np.ndarray:
    """Where a pixel's largest channel difference from one of `colours` is at most `limit`."""
    found = np.zeros(area.shape[:-1], bool)
    for colour in colours:
        found |= within(area, tuple(map(int, colour)), limit)
    return found
