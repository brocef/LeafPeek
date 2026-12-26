"""The owner's recording of two changes of channel (25 December 2026, 1366 x 768, 96 pictures, numbered from 0 here): on channel 28, then 18, then 35.
An announcement runs all the while, and the character stays in Perion. And made pictures of the window "Change Channel"."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.builtin import change_channel
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import data, pictures

NAME = "change-channel-1"
DARK = frozenset({*range(43, 50), *range(67, 74)})  # fading or black, on the way to another channel


def recording() -> Path:
    """Its folder, before or after it was sorted; a test without it is skipped. Only for tests marked `owner_data`."""
    for folder in (data.recording_path(NAME), data.data_folder(make=False) / "tasks" / "change-channel" / NAME):
        if folder.exists():
            return folder
    pytest.skip("needs the project owner's recordings")


def frames() -> list[Path]:
    return sorted((recording() / "frames").glob("*.png"))


# --- A made window, from the pieces that LeafPeek compares with ---------------------------------------------------------------------------------

BLUE, LEFT, PLAIN, LIGHT = change_channel.CURRENT, change_channel.OTHER, change_channel.PLAIN, (201, 201, 201)
WIDE, HIGH = (change_channel.ChannelPanel.areas["window"].width, change_channel.ChannelPanel.areas["window"].height)


def place(channel: int) -> tuple[slice, slice]:
    """Where this channel's button is in `window`."""
    down, across = divmod(channel - 1, change_channel.IN_A_ROW)
    x, y = change_channel.FIRST[0] + change_channel.STEP[0] * across, change_channel.FIRST[1] + change_channel.STEP[1] * down
    return slice(y, y + change_channel.BUTTON[1]), slice(x, x + change_channel.BUTTON[0])


def window(current: int, clicked: int | None = None, under_mouse: int | None = None) -> np.ndarray:
    """The part of the window that is read, with its title's corner at (0, 0). A button has an edge, and white letters in the window's own pixels of "CH.1"."""
    file = pictures.read(str(TEMPLATES / "change-channel.png"))
    (rows, columns), (x, y, width, height) = change_channel.TITLE, change_channel.NAME
    made = np.full((HIGH, WIDE, 3), 255, np.uint8)
    made[:rows, :columns] = file[:rows, :columns]
    made[rows + 6:change_channel.FIRST[1] - 8, :] = file[-1, width - 1]
    made[y:y + height, x:x + width] = file[rows:, :width]
    for channel in range(1, change_channel.CHANNELS + 1):
        colour = BLUE if channel == (clicked or current) else LEFT if channel == current else LIGHT if channel == under_mouse else PLAIN
        button = made[place(channel)]
        button[:] = colour
        button[0], button[-1], button[:, 0], button[:, -1] = ([value * 3 // 5 for value in colour],) * 4
        cv2.putText(button, f"CH.{channel}", (10, 14), cv2.FONT_HERSHEY_PLAIN, 0.8, (255, 255, 255))
    return made
