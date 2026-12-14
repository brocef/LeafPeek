"""The mouse pointer's hand: its pictures in every form the game draws (`leafpeek/builtin/templates/pointer-hand/`, cut from the
Mac's recordings by `tools/cut_pointer_hand.py`), the search for it over a reader's window (`leafpeek.builtin.pointer`), and
counts read beside it (work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-
check-counts-under-the)."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import cv2
import kept_pictures
import numpy as np
import pytest
from fakes import pasted
from test_inventory import PICTURE, through_browser, window, write_count

from leafpeek import extend
from leafpeek.builtin import pointer, slots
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


# The search (`pointer.hand_over`): the made-up item picture with a count, on the inventory's background, 8 pixels round it.

MARGIN = 8


def canvas(text):
    out = np.full((32 + 2 * MARGIN, 32 + 2 * MARGIN, 3), 221, np.uint8)
    write_count(slot := out[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32], text)
    slot[slots.DIGITS_TOP + 11:] = PICTURE[slots.DIGITS_TOP + 11:]
    slot[:slots.DIGITS_TOP - 1] = PICTURE[:slots.DIGITS_TOP - 1]
    return out


def shape_at(name, top, left, size):
    """Where the form, its top left at (top, left), is over a picture of this size."""
    return pasted(np.zeros((size, size), bool)[..., None], np.ones((32, 32, 1), bool), form(name)[..., 3] > 0, top, left)[..., 0]


def own_inside(name, top, left, size):
    picture = form(name)
    own = (picture[..., 3] > 0) & (picture[..., :3] != 0).any(-1) & (picture[..., :3] != 255).any(-1)
    return int(pasted(np.zeros((size, size), bool)[..., None], np.ones((32, 32, 1), bool), own, top, left)[..., 0].sum())


@contextmanager
def browser_pictures(browser):
    token = extend._BROWSER.set(browser)
    try:
        yield
    finally:
        extend._BROWSER.reset(token)


@pytest.mark.parametrize("browser", [False, True], ids=["mac", "browser"])
@pytest.mark.parametrize("name", FORMS)
def test_the_hand_is_found_wherever_it_is_over_a_slot(name, browser):
    clean, picture, step = canvas("63"), form(name), 6 if browser else 3
    size = clean.shape[0]
    with browser_pictures(browser):
        assert pointer.hand_over(through_browser(clean) if browser else clean) is None
        missed, counts = [], []
        for y in range(-31, 32, step):
            for x in range(-31, 32, step):
                top, left = MARGIN + y, MARGIN + x
                pixels = pasted(clean, picture[..., :3], picture[..., 3] > 0, top, left)
                seen = through_browser(pixels) if browser else pixels
                found = pointer.hand_over(seen)
                if own_inside(name, top, left, size) >= 8:  # pointer.HAND_SEEN
                    pasted_shape = shape_at(name, top, left, size)
                    if found is None or (not browser and (pasted_shape & ~found).any()) or not (found & pasted_shape).any():
                        missed.append((x, y))
                hand = None if found is None else found[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32]
                counts.append((x, y, slots.count(seen[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32], hand=hand)))
        assert not missed, missed[:10]
        assert not [c for c in counts if c[2] not in (None, 63)], [c for c in counts if c[2] not in (None, 63)][:10]
        assert any(got == 63 for *_, got in counts)


@pytest.mark.parametrize("browser", [False, True], ids=["mac", "browser"])
def test_nothing_is_found_in_the_kept_item_pictures(browser):
    with browser_pictures(browser):
        for path in sorted(kept_pictures.FOLDER.glob("*.png")):
            picture = np.full((32 + 2 * MARGIN, 32 + 2 * MARGIN, 3), 221, np.uint8)
            picture[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32] = pictures.read(path)
            assert pointer.hand_over(through_browser(picture) if browser else picture) is None, path.name


def test_in_a_browser_s_pictures_only_the_best_fitting_of_overlapping_placements_is_kept():
    """The closed hand pasted below a slot of 14 (Codex's case): other forms fit the blurred hand nearly as well at the same
    place, and their outlines together reached into the slot's next digit's place, so the count was left unread."""
    picture = np.full((80, 80, 3), 221, np.uint8)
    write_count(picture[:32, :32], "14")
    closed = form("closed")
    with browser_pictures(True):
        seen = through_browser(pasted(picture, closed[..., :3], closed[..., 3] > 0, 23, 1))
        assert pointer.finds(seen) == [("closed", 23, 1)]
        found = pointer.hand_over(seen)
        assert found is not None
        assert slots.count(seen[:32, :32], hand=found[:32, :32]) == 14


@pytest.mark.parametrize("browser", [False, True], ids=["mac", "browser"])
def test_a_flat_pale_area_is_not_the_hand(browser):
    """A flat grey of 240 is near the hand's light colours, but has none of its black outline."""
    flat = np.full((80, 80, 3), 240, np.uint8)
    with browser_pictures(browser):
        assert pointer.hand_over(flat) is None
        assert pointer.hand_over(through_browser(flat)) is None


def test_an_empty_inventory_from_a_browser_has_no_hand():
    pixels = through_browser(window({}), seed=0)
    with browser_pictures(True):
        assert pointer.hand_over(pixels[50:326, 100:274]) is None


# The rule (`slots.count(..., hand=)`): the pasted form's own shape given, at every place over one slot, 1 pixel apart.

THREE = ("open", "pointing", "closed")  # the forms swept over every count; the others over fewer, for the suite's time
COUNTS = {False: (("13", "14", "17", "41", "63", "100", "552"), ("14", "63", "552")), True: (("14", "17", "63", "554"), ("554",))}


def readings(name, text, browser, given=True):
    """The count read with the form at every place over the slot, its shape over the slot given (widened by a pixel in a
    browser's pictures), or not given."""
    clean, picture = canvas(text), form(name)
    size, found = clean.shape[0], []
    with browser_pictures(browser):
        for y in range(-31, 32):
            for x in range(-31, 32):
                top, left = MARGIN + y, MARGIN + x
                pixels = pasted(clean, picture[..., :3], picture[..., 3] > 0, top, left)
                seen = through_browser(pixels) if browser else pixels
                shape = shape_at(name, top, left, size)
                if browser:
                    shape = cv2.dilate(shape.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                hand = shape[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32] if given else None
                found.append((x, y, slots.count(seen[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32], hand=hand)))
    return found


@pytest.mark.parametrize("browser", [False, True], ids=["mac", "browser"])
@pytest.mark.parametrize("name", FORMS)
def test_a_count_is_never_read_short_with_the_hand_s_shape_given(name, browser):
    many, few = COUNTS[browser]
    for text in many if name in THREE else few:
        found = readings(name, text, browser)
        wrong = [(x, y, got) for x, y, got in found if got not in (None, int(text))]
        assert not wrong, (text, wrong[:10])
        assert any(got == int(text) for *_, got in found), text


def test_the_open_hand_was_read_short_without_its_shape():
    """Without the hand's shape, the older colour checks alone read 14 as 1 under the open hand: the sweep above has force."""
    assert any(got == 1 for *_, got in readings("open", "14", False, given=False))
