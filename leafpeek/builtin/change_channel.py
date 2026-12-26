"""The game's window "Change Channel": the world and the channel the character is on (design section 6.5).

The window has a button for each of the 40 channels. The current one is blue until the player clicks another. Then that one is blue, and the current
one dark. Only the current channel is read, never which one was clicked. Any button that something covers may be the dark one, so while
none is dark each of the others must be seen to be plain, or lighter as under the mouse. A world whose name is not known gives nothing.

`change-channel.png` has the window's title above the world's name with a piece of the bare bar after it, cut from the owner's recording of
2026-12-25 at 1366 x 768. In the game's own pictures both must be exact, in a browser's near."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

import numpy as np

from leafpeek.engine.colours import within
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser
from leafpeek.frames import pictures

TITLE = (14, 88)  # rows and columns of the title in the file; the name stands below it
# Everything below is counted from the title's corner:
NAME, NAME_ENDS = (35, 24, 62, 18), 46  # the world's name with the bare bar after it: x, y, width and height; and where the name itself ends
WORLD = "Windia"
CHANNELS, IN_A_ROW = 40, 8
FIRST, STEP, BUTTON = (2, 59), (70, 22), (68, 20)  # the first channel's button, how far the next ones stand across and down, and their size
CURRENT, OTHER = (221, 170, 54), (106, 106, 106)  # as blue, green, red: the blue button, and the dark one
PLAIN = ((177, 177, 177), (201, 201, 201))  # any other button, and the one under the mouse
# The share of a button's pixels in its own colour. The letters and the edge take the rest, and the pointer's hand some more: 0.56 to 0.77 were seen,
# and 0.01 at most of any other of these colours. More than MOST is a cover of that colour, since it has no letters.
LEAST, MOST = 0.4, 0.85
# In a browser's pictures: how far the title and the name may be from the game's (mean squared; 7 and 73 were the most in pictures made as Chrome sends
# them from both systems, and one pixel beside its place the title has 2,700), and the bare bar (1), and how far a button's blue (7) and grey (0)
NEAR_TITLE, NEAR_NAME, NEAR_BAR, NEAR_BLUE, NEAR_GREY = 400, 200, 30, 16, 8


@dataclass(frozen=True)
class ChannelWindow:
    server: str
    channel: int  # the one the character is on, not one that was clicked


@cache
def _file() -> np.ndarray:
    return pictures.read(str(TEMPLATES / "change-channel.png"))


@cache
def _title() -> Finder:
    return Finder(_file()[:TITLE[0], :TITLE[1]])


class ChannelPanel(PanelDefinition):
    name = "change_channel"
    areas = {"window": AreaSpec(0, 0, FIRST[0] + STEP[0] * (IN_A_ROW - 1) + BUTTON[0], FIRST[1] + STEP[1] * (CHANNELS // IN_A_ROW - 1) + BUTTON[1])}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _title().places_or_near(pixels, NEAR_TITLE) if from_browser() else _title().places(pixels)
        return PanelPlace(*found[0]) if len(found) == 1 else Reading.none("not_open")


def _known_world(area: np.ndarray) -> bool:
    """Whether the name is Windia's, with nothing after it, as "WINDIA 2" would have."""
    x, y, width, height = NAME
    off = (area[y:y + height, x:x + width].astype(np.int32) - _file()[TITLE[0]:, :width]) ** 2
    if not from_browser():
        return not off.any()
    return bool(off[:, :NAME_ENDS].mean() <= NEAR_NAME and off[:, NAME_ENDS:].mean() <= NEAR_BAR)


def _has(button: np.ndarray, colour: tuple[int, int, int], near: int) -> bool:
    return LEAST <= within(button, colour, near if from_browser() else 0).mean() <= MOST


class ChannelReader(Reader):
    """`channel_window`: the world and the current channel, while the window shows both. The engine alone goes by it, and offers `server` and `channel`."""

    name, panel, area, produces = "change_channel", "change_channel", "window", ("channel_window",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        if not _known_world(area):
            return {"channel_window": Reading.none("unknown_world")}
        current, others, plain = [], [], 0
        for number in range(CHANNELS):
            down, across = divmod(number, IN_A_ROW)
            x, y = FIRST[0] + STEP[0] * across, FIRST[1] + STEP[1] * down
            button = area[y:y + BUTTON[1], x:x + BUTTON[0]]
            if any(_has(button, colour, NEAR_GREY) for colour in PLAIN):
                plain += 1
            elif _has(button, CURRENT, NEAR_BLUE):
                current.append(number + 1)
            elif _has(button, OTHER, NEAR_GREY):
                others.append(number + 1)
        if len(others) == 1:
            return {"channel_window": Reading.of(ChannelWindow(WORLD, others[0]))}
        if not others and len(current) == 1 and plain == CHANNELS - 1:
            return {"channel_window": Reading.of(ChannelWindow(WORLD, current[0]))}
        return {"channel_window": Reading.none("covered")}


EXTENSION = Extension("change_channel", panels=[ChannelPanel()], readers=[ChannelReader()], values=[ValueDefinition("channel_window", announced=False)])
