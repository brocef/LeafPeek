"""Whether a shop's row that could not be read is covered, for an NPC shop (`shop`) and a player's (`player_shop`), whose rows have the
same layout.

An unknown colour in a row's text is not enough to say so: the row itself may look in a way LeafPeek does not know, as the stock's
selected row did until its white text was read (auto-session-20261204-105026 frame 640). What is certain is a change outside the row. The rows
are kept apart by a gap of one colour, which stays the same round a plain, a selected and a sold row (every picture of the owner's
recordings, 2026-12-19: work item 2026-12-18-debugger-a-shop-row-says-whether-it-is-unreadable-or-covered-as-the-inventory-s-slots-will).
"""

from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np

from leafpeek.builtin import slots
from leafpeek.engine.colours import near
from leafpeek.extend import from_browser

GAP = (247, 246, 245)  # blue, green, red
# In a browser's pictures the gap's pixels looked at are at most 15 from its colour (16 pictures, 180 rows)
NEAR_GAP = 16
LINE = 11  # the height of a line of text
# Rows of the picture, from the top of the row's name: the gap's line above the row and the one below it, the empty lines above the name
# and between the two lines of text, and the thin line drawn between them
ABOVE, BELOW, EMPTY, DIVIDER = -7, 31, (-3, -2, -1, 11, 13, 14), 12
BESIDE = 4  # how many of the gap's columns are looked at, from the second after the text's box


def part(left: int, top: int, width: int) -> tuple[slice, slice]:
    """The part of the window looked at, for a row whose name's box begins at (left, top) and is `width` wide: the box and the gap."""
    return np.s_[top + ABOVE:top + BELOW + 1, left:left + width + 1 + BESIDE]


def covered(window: np.ndarray, text: tuple[int, int, int], known: np.ndarray, lines: Sequence[tuple[int, int]],
            unread: Sequence[tuple[int, int]], place: tuple[int, int, int, int], over: np.ndarray | None) -> bool | None:
    """True when something certainly lies over the row, False when it is certainly in plain view, None when neither is certain.

    `window` has its own colours (not `snapped`). `text` is the name's box: left, top, width. `known` says which pixels of `part` have
    a colour that the row itself can have there. `lines` are the row's lines of text, each as its first row below `top` and first
    column after `left`, and `unread` those of them that could not be read. `place` is the whole row, and `over` where the pointer's
    hand is over the window (`pointer.hand_over`), or None."""
    left, top, width = text
    seen = window[part(*text)]
    if seen.shape[:2] != known.shape or seen.shape[:2] != (BELOW - ABOVE + 1, width + 1 + BESIDE):
        return None
    in_unread = _in_lines(known.shape, width, unread)
    odd = in_unread & ~known  # the gap's colour does not belong in the text either
    if odd.any() and over is not None and (over[part(*text)] & in_unread).any():
        return True
    gap = np.zeros(known.shape, bool)
    gap[0] = gap[-1] = gap[:, width + 1:] = True
    is_gap = near(seen, [GAP], NEAR_GAP) if from_browser() else (seen == GAP).all(axis=-1)
    unknown = np.where(gap, ~is_gap, ~(known | is_gap))
    unknown[:, width] = ~is_gap[:, width] & ~known[:, width]
    unknown[DIVIDER - ABOVE] &= gap[DIVIDER - ABOVE]  # its colours are not the text's, and would join what it passes
    if odd.any():
        _, patches = cv2.connectedComponents((unknown | odd).astype(np.uint8), connectivity=8)
        return True if np.isin(patches[odd], np.unique(patches[gap & unknown])).any() else None
    x, y, across, down = place
    if (unknown & gap).any() or (over is not None and over[y:y + down, x:x + across].any()):
        return None
    if (_in_lines(known.shape, width, lines) & ~known).any() or not known[[row - ABOVE for row in EMPTY], :width - 2].all():
        return None
    # the item's picture is 2 pixels inside the row, on the colour of an empty slot, which its frame has too in a shop
    return False if slots.in_plain_view(window, x + 2, y + 2, slots.EMPTY, left=False) else None


def _in_lines(shape: tuple[int, int], width: int, lines: Sequence[tuple[int, int]]) -> np.ndarray:
    inside = np.zeros(shape, bool)
    for down, right in lines:
        inside[down - ABOVE:down - ABOVE + LINE, right:width] = True
    return inside
