"""The mouse pointer's hand: its pictures in every form the game draws (`leafpeek/builtin/templates/pointer-hand/`, cut from the
Mac's recordings by `tools/cut_pointer_hand.py`), the search for it over a reader's window (`leafpeek.builtin.pointer`), and
counts read beside it (work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-
check-counts-under-the)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.builtin import slots
from leafpeek.engine.analysis import _scale
from leafpeek.frames import data, pictures

FOLDER = Path(slots.__file__).parent / "templates" / "pointer-hand"
FORMS = sorted(path.stem for path in FOLDER.glob("*.png"))
# The hand's shading colours, which slots.HAND does not list (blue, green, red).
SHADES = [(170, 153, 136), (119, 102, 85), (221, 204, 170), (153, 136, 102), (136, 119, 102)]
ALLOWED = {(0, 0, 0), (255, 255, 255), *map(tuple, slots.HAND[:5].tolist()), *SHADES}
# Where each form appears exactly in the Mac's recordings, as `tools/cut_pointer_hand.py` printed it: the recording, the
# frame, and the 32 by 32 picture's top and left in the frame as the readers see it (halved when the interface is doubled).
RECORDED = {
    "pointing": ("auto-level-up-20261207-101840", "000001.png", 431, 864),
    "open": ("auto-level-up-20261207-101840", "000003.png", 302, 584),
    "closed-thumb-out": ("auto-level-up-20261207-101840", "000014.png", 342, 613),
    "closed": ("auto-level-up-20261207-101840", "000009.png", 344, 607),
    "leaning-far": ("auto-level-up-20261207-101840", "000040.png", 279, 657),
    "leaning": ("auto-session-20261204-105026", "000079.png", 345, 427),
    "pointing-thumb": ("auto-session-20261204-105026", "000147.png", 494, 428),
}


def form(name):
    return pictures.read(FOLDER / f"{name}.png", cv2.IMREAD_UNCHANGED)


def test_the_seven_forms_are_there():
    assert FORMS == sorted(RECORDED)
    assert int((form("open")[..., 3] > 0).sum()) == 511 and int((form("pointing")[..., 3] > 0).sum()) == 396


@pytest.mark.parametrize("name", FORMS)
def test_each_form_is_a_whole_hand(name):
    """Solid exactly where the hand is drawn: its colours only, closed by its black outline, nothing see-through inside it."""
    picture = form(name)
    assert picture.shape == (32, 32, 4)
    solid = picture[..., 3] > 0
    assert set(picture[..., 3].ravel().tolist()) <= {0, 255}
    assert {tuple(c) for c in picture[..., :3][solid].tolist()} <= ALLOWED
    outside = (~solid).astype(np.uint8)  # every see-through pixel can be reached from the picture's border
    filled = np.pad(outside, 1, constant_values=1)
    cv2.floodFill(filled, None, (0, 0), 2)
    assert ((filled[1:-1, 1:-1] == 2) | solid).all()
    beside = cv2.dilate(outside, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & solid
    assert (picture[..., :3][beside] == 0).all()  # every solid pixel next to a see-through one is the outline


@pytest.mark.owner_data
@pytest.mark.parametrize("name", FORMS)
def test_each_form_is_where_it_was_recorded(name):
    recording, frame, top, left = RECORDED[name]
    path = data.recording_path(recording) / "frames" / frame
    if not path.exists():
        pytest.skip(f"needs the recording {recording}")
    pixels = pictures.read(path)
    pixels = pixels[::2, ::2] if _scale(pixels) == 2 else pixels
    picture = form(name)
    solid = picture[..., 3] > 0
    assert (pixels[top:top + 32, left:left + 32][solid] == picture[..., :3][solid]).all()
