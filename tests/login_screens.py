"""Made-up pictures of the screens before play at 1366 x 768, built from LeafPeek's own pieces on a plain ground, for tests."""

from __future__ import annotations

import cv2
import numpy as np
from test_before_play import book

from leafpeek.builtin import world_channel as w
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import pictures

PAPER, SKY = (160, 210, 250), (250, 140, 90)  # blue, green, red
RED, BOX = (20, 30, 178), (190, 215, 230)
COVERED = {3, 4, 5, 6}  # the channels whose ring the box "Connecting to server" hides but for a twelfth at most
BOOK = book()


def _paste(made, place, corner):
    (x, y, width, height), (left, top) = place, corner
    made[y:y + height, x:x + width] = w._file()[top:top + height, left:left + width, None]


def _screen(sign):
    made = BOOK.copy()
    made[90:640, 360:1080] = SKY
    made[96:158, 176:358] = SKY
    if sign is not None:
        _paste(made, w.SIGN, w.SIGNS[sign])
    return made


def login():
    return _screen("login")


def characters(sign="characters"):
    """With `sign="channels"` the picture before the sign changes: the characters are there, and the scroll is gone."""
    return _screen(sign)


def channels(ring=None, box=False, world="Windia", last=None, hand=None, labels=True, sign="channels"):
    """The channels of a world. `last` is its last channel. `world=None` is the empty scroll between two worlds. `hand` is where the pointer's
    picture stands, from the ringed cell's corner."""
    made = _screen(sign)
    made[340:590, 400:980] = PAPER
    for place, corner in w.SCROLL:
        _paste(made, place, corner)
    if world is not None:
        if world in w.WORLDS:
            _paste(made, w.NAME, w.WORLDS[world])
        else:
            cv2.putText(made, world, (480, 382), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40, 60, 90), 2)
        for channel in range(1, (last or (10 if world == "Zenith" else 40)) + 1) if labels else ():
            (x, y), (across, down, width, height) = w.cell(channel), w.LABEL
            _paste(made, (x + across, y + down, width, height), w.label_in_file(channel))
    if ring is not None:
        x, y = w.cell(ring)
        mask = w.ring()
        made[y + w.RING[1]:, x + w.RING[0]:][:mask.shape[0], :mask.shape[1]][mask] = RED
        if hand is not None:
            pointer = pictures.read(TEMPLATES / "pointer-hand" / "pointing.png", cv2.IMREAD_UNCHANGED)
            solid = pointer[..., 3] > 0
            made[y + hand[1]:, x + hand[0]:][:32, :32][solid] = pointer[..., :3][solid]
    if box:
        x, y, width, height = w.BOX
        made[y:y + height, x:x + width] = BOX
        _paste(made, w.CONNECTING, w.CONNECTING_IN_FILE)
    return made

