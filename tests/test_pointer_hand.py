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
from chrome_like import LINED_UP, STARTS, as_shown, each_way, starts, through_browser
from fakes import pasted
from test_inventory import PICTURE, window, write_count

from leafpeek import extend
from leafpeek.builtin import inventory, pointer, slots
from leafpeek.engine.analysis import _scale, analyse
from leafpeek.frames import data, pictures
from leafpeek.tables import items

FOLDER = Path(slots.__file__).parent / "templates" / "pointer-hand"
FIXTURES = Path(__file__).parent / "fixtures"
FORMS = sorted(path.stem for path in FOLDER.glob("*.png"))
# The hand's own colours (blue, green, red), written out here so that a change to the lists in `slots` is noticed.
CREAMS = [(255, 255, 221), (238, 238, 221), (221, 221, 187), (204, 187, 153), (204, 187, 170)]
SHADES = [(170, 153, 136), (119, 102, 85), (221, 204, 170), (153, 136, 102), (136, 119, 102)]
ALLOWED = {(0, 0, 0), (255, 255, 255), *CREAMS, *SHADES}
# The small picture of a computer mouse the game sometimes draws over the hand's lower right (work item
# 2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their): its
# greys, and the reds of its left button in the form that shows it red. Only the forms named "...-mouse..." may have them.
MOUSE = {(102, 102, 102), (136, 136, 136), (170, 170, 170), (187, 187, 187), (204, 204, 204), (238, 238, 238),
         (17, 17, 170), (34, 34, 204), (34, 34, 255), (153, 153, 255), (221, 221, 255)}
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
    "pointing-thumb-mouse": ("auto-level-up-20261207-101840", "000023.png", 552, 895),
    "leaning-mouse-red": ("auto-session-20261204-105026", "000241.png", 279, 634),
}


def form(name):
    return pictures.read(FOLDER / f"{name}.png", cv2.IMREAD_UNCHANGED)


def test_the_nine_forms_are_there():
    assert FORMS == sorted(RECORDED)
    assert int((form("open")[..., 3] > 0).sum()) == 511 and int((form("pointing")[..., 3] > 0).sum()) == 396
    assert int((form("pointing-thumb-mouse")[..., 3] > 0).sum()) == 488 and int((form("leaning-mouse-red")[..., 3] > 0).sum()) == 484


@pytest.mark.parametrize("name", FORMS)
def test_each_form_is_a_whole_hand(name):
    """Solid exactly where the hand is drawn: its colours only, closed by its black outline, nothing see-through inside it."""
    picture = form(name)
    assert picture.shape == (32, 32, 4)
    solid = picture[..., 3] > 0
    assert set(picture[..., 3].ravel().tolist()) <= {0, 255}
    assert {tuple(c) for c in picture[..., :3][solid].tolist()} <= (ALLOWED | MOUSE if "mouse" in name else ALLOWED)
    outside = (~solid).astype(np.uint8)  # every see-through pixel can be reached from the picture's border
    filled = np.pad(outside, 1, constant_values=1)
    cv2.floodFill(filled, None, (0, 0), 2)
    assert ((filled[1:-1, 1:-1] == 2) | solid).all()
    beside = cv2.dilate(outside, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & solid
    assert (picture[..., :3][beside] == 0).all()  # every solid pixel next to a see-through one is the outline


def test_the_hand_s_colours_are_those_of_its_pictures():
    """The two lists in `slots` are the hand's true colours: together, every colour of the forms' pictures but black, white and
    the mouse picture's, and no other."""
    drawn = {tuple(c) for name in FORMS for c in form(name)[..., :3][form(name)[..., 3] > 0].tolist()}
    assert drawn - MOUSE - {(0, 0, 0), (255, 255, 255)} == {*CREAMS, *SHADES}
    assert [tuple(c) for c in slots.HAND_CREAMS.tolist()] == CREAMS
    assert [tuple(c) for c in slots.HAND_SHADES.tolist()] == SHADES
    assert pointer.HAND_COLOURS == {*CREAMS, *SHADES}


def test_the_colour_checks_count_the_creams_and_one_colour_the_hand_does_not_have():
    """(204, 204, 187) is in no form; `slots.HAND` keeps it because without it more counts are read short (its comment)."""
    assert not any((form(name)[..., :3][form(name)[..., 3] > 0] == (204, 204, 187)).all(-1).any() for name in FORMS)
    assert [tuple(c) for c in slots.HAND.tolist()] == [*CREAMS, (204, 204, 187)]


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
    picture = form(name)  # its own pixels: of the hand's own colours, not the mouse picture's drawn over it
    own = (picture[..., 3] > 0) & np.array([tuple(c) in pointer.HAND_COLOURS for c in picture[..., :3].reshape(-1, 3).tolist()]).reshape(32, 32)
    return int(pasted(np.zeros((size, size), bool)[..., None], np.ones((32, 32, 1), bool), own, top, left)[..., 0].sum())


@contextmanager
def browser_pictures(browser):
    token = extend._BROWSER.set(bool(browser))
    try:
        yield
    finally:
        extend._BROWSER.reset(token)


@each_way
@pytest.mark.parametrize("name", FORMS)
def test_the_hand_is_found_wherever_it_is_over_a_slot(name, browser):
    clean, picture, step = canvas("63"), form(name), 6 if browser else 3
    # In a browser's pictures the forms with the mouse picture are not searched (pointer.BROWSER_FORMS_ONLY_UNCOVERED): the
    # uncovered form finds that hand where enough of it is inside, and the count read is still never short.
    covered_in_browser = browser and "mouse" in name
    size = clean.shape[0]
    with browser_pictures(browser):
        assert pointer.hand_over(as_shown(clean, browser)) is None
        missed, counts = [], []
        for y in range(-31, 32, step):
            for x in range(-31, 32, step):
                top, left = MARGIN + y, MARGIN + x
                pixels = pasted(clean, picture[..., :3], picture[..., 3] > 0, top, left)
                seen = as_shown(pixels, browser)
                found = pointer.hand_over(seen)
                if covered_in_browser:  # found as the uncovered form, where enough of it is inside; whole, at least
                    if (y, x) == (-1, -1) and found is None:
                        missed.append((x, y))
                elif own_inside(name, top, left, size) >= 8:  # pointer.HAND_SEEN
                    pasted_shape = shape_at(name, top, left, size)
                    if found is None or (not browser and (pasted_shape & ~found).any()) or not (found & pasted_shape).any():
                        missed.append((x, y))
                hand = None if found is None else found[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32]
                counts.append((x, y, slots.count(seen[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32], hand=hand)))
        assert not missed, missed[:10]
        assert not [c for c in counts if c[2] not in (None, 63)], [c for c in counts if c[2] not in (None, 63)][:10]
        assert any(got == 63 for *_, got in counts)


@each_way
def test_nothing_is_found_in_the_kept_item_pictures(browser):
    with browser_pictures(browser):
        for path in sorted(kept_pictures.FOLDER.glob("*.png")):
            picture = np.full((32 + 2 * MARGIN, 32 + 2 * MARGIN, 3), 221, np.uint8)
            picture[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32] = pictures.read(path)
            assert pointer.hand_over(as_shown(picture, browser)) is None, path.name


@starts
def test_in_a_browser_s_pictures_only_the_best_fitting_of_overlapping_placements_is_kept(start):
    """The closed hand pasted below a slot of 14 (Codex's case): other forms fit the blurred hand nearly as well at the same
    place, and their outlines together reached into the slot's next digit's place, so the count was left unread."""
    picture = np.full((80, 80, 3), 221, np.uint8)
    write_count(picture[:32, :32], "14")
    closed = form("closed")
    with browser_pictures(True):
        seen = through_browser(pasted(picture, closed[..., :3], closed[..., 3] > 0, 23, 1), *start)
        assert pointer.finds(seen) == [("closed", 23, 1)]
        found = pointer.hand_over(seen)
        assert found is not None
        assert slots.count(seen[:32, :32], hand=found[:32, :32]) == 14


@each_way
def test_a_flat_pale_area_is_not_the_hand(browser):
    """A flat grey of 240 is near the hand's light colours, but has none of its black outline."""
    flat = np.full((80, 80, 3), 240, np.uint8)
    with browser_pictures(browser):
        assert pointer.hand_over(flat) is None
        assert pointer.hand_over(through_browser(flat, *browser or LINED_UP)) is None


@each_way
@pytest.mark.parametrize("name", ["pointing-thumb-mouse", "leaning-mouse-red"])
def test_the_mouse_picture_alone_is_not_the_hand(name, browser):
    """Only the hand's own colours make a find: the mouse picture's greys and reds, with its outline, are common in windows.
    The form placed at the picture's top left corner so that only the mouse is inside (before its greys were left out of the
    form's own colours, this was a find)."""
    picture = form(name)
    pixels = pasted(canvas("63"), picture[..., :3], picture[..., 3] > 0, -24, -21)
    inside = picture[24:, 21:]
    assert not any(tuple(c) in pointer.HAND_COLOURS for c in inside[..., :3][inside[..., 3] > 0].tolist())
    with browser_pictures(browser):
        assert pointer.hand_over(as_shown(pixels, browser)) is None


@starts
def test_an_empty_inventory_from_a_browser_has_no_hand(start):
    pixels = through_browser(window({}), *start)
    with browser_pictures(True):
        assert pointer.hand_over(pixels[50:326, 100:274]) is None


# The rule (`slots.count(..., hand=)`): the pasted form's own shape given, at every place over one slot, 1 pixel apart.

THREE = ("open", "pointing", "closed")  # the forms swept over every count; the others over fewer, for the suite's time
COUNTS = {False: (("13", "14", "17", "41", "63", "100", "552"), ("14", "63", "552")), True: (("14", "17", "63", "554"), ("554",))}


def readings(name, text, browser, given=True):
    """The count read with the form at every place over the slot, its shape over the slot given (widened by a pixel in a
    browser's pictures), or not given. At the starts that are off, at every third place, for the suite's time."""
    clean, picture = canvas(text), form(name)
    places = range(-31, 32, 3 if browser and browser != LINED_UP else 1)
    size, found = clean.shape[0], []
    with browser_pictures(browser):
        for y in places:
            for x in places:
                top, left = MARGIN + y, MARGIN + x
                pixels = pasted(clean, picture[..., :3], picture[..., 3] > 0, top, left)
                seen = as_shown(pixels, browser)
                shape = shape_at(name, top, left, size)
                if browser:
                    shape = cv2.dilate(shape.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                hand = shape[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32] if given else None
                found.append((x, y, slots.count(seen[MARGIN:MARGIN + 32, MARGIN:MARGIN + 32], hand=hand)))
    return found


# One case for each form, way of arriving and count, so that a run with workers spreads them out.
@pytest.mark.parametrize("name, browser, text", [
    pytest.param(name, browser, text, id=f"{name}-{way}-{text}")
    for name in FORMS
    for way, browser in zip(["exact", "lined-up", "row-off", "column-off", "both-off"], [False, *STARTS])
    for text in COUNTS[bool(browser)][0 if name in THREE else 1]])
def test_a_count_is_never_read_short_with_the_hand_s_shape_given(name, browser, text):
    found = readings(name, text, browser)
    wrong = [(x, y, got) for x, y, got in found if got not in (None, int(text))]
    assert not wrong, (text, wrong[:10])
    assert any(got == int(text) for *_, got in found), text


# An item being dragged: the game draws its picture at half strength up and left of the closed hand (`pointer.DRAGGED`), and a digit under it reads no
# more. Seen in one picture of the owner's Windows recording of 2026-12-22, where 23 was read as 2.

DRAG_SIDE, DRAG_SLOT = 112, 40  # the canvas, wide enough for the hand and the item wherever they lie over the slot, and the slot's top left in it
_ROUND = np.hypot(*(np.mgrid[:32, :32] - 15.5)) < 15
CARRIED = {"dark": (np.full((32, 32, 3), 20, np.uint8), _ROUND), "light": (np.full((32, 32, 3), 245, np.uint8), _ROUND), "patterned": (PICTURE, np.ones((32, 32), bool))}


def test_a_count_under_a_dragged_item_is_not_read_short_as_recorded():
    """Crossbow arrows, 23 of them, with a bottle carried over the 3. The Lemons beside them are in plain view."""
    seen = pictures.read(FIXTURES / "windows" / "inventory-item-dragged-over-a-count.png")
    area = np.full((276, 174, 3), 221, np.uint8)
    area[104:214, 68:180] = seen[:, :106]  # where it was cut from the reader's window
    read = {slot.place[:2]: (slot.name, slot.count) for slot in inventory.InventoryReader().read(area)["inventory"].value.slots}
    assert read[108, 112][1] is None
    assert read[144, 112] == ("Lemon", 96)


@pytest.mark.parametrize("cut, covered, counts", [
    ("11", "Return Scroll to Sleepywood", {"Return Scroll to Kerning City": 7, "Return Scroll to Forgotten Hollow": 7, "Return Scroll to My Home": 13, "Arrows for Crossbows": 750}),
    ("13", "Return Scroll to My Home", {"Return Scroll to Sleepywood": 11, "Return Scroll to Forgotten Hollow": 7, "Arrows for Crossbows": 750, "Arrows for Bows": 1000})])
def test_the_mac_draws_a_dragged_item_in_the_same_place(cut, covered, counts):
    """Two pictures of the owner's Mac recording of 2026-12-04, with a quiver carried up to a count: that one is not read short, and those in plain view read."""
    seen = pictures.read(FIXTURES / f"inventory-quiver-dragged-over-{cut}.png")
    area = np.full((276, 174, 3), 221, np.uint8)
    area[170:274] = seen  # where it was cut from the reader's window
    read = {slot.name: slot.count for slot in inventory.InventoryReader().read(area)["inventory"].value.slots if slot.name}
    assert read[covered] is None
    assert {name: read[name] for name in counts} == counts


@each_way
@pytest.mark.parametrize("item", CARRIED)
@pytest.mark.parametrize("name", ["closed", "closed-thumb-out"])
def test_a_count_under_a_dragged_item_is_never_read_short(name, item, browser):
    """The hand and the item beside it over a slot, a pixel around the item's measured place too: the count, or none."""
    colours, where = CARRIED[item]
    picture, wrong, right = form(name), [], set()
    for text in ("23", "100", "554"):
        clean = np.full((DRAG_SIDE, DRAG_SIDE, 3), 221, np.uint8)
        its = np.s_[DRAG_SLOT:DRAG_SLOT + 32, DRAG_SLOT:DRAG_SLOT + 32]
        clean[its] = PICTURE
        write_count(clean[its], text)
        for n, (y, x) in enumerate((y, x) for y in range(-12, 32, 4 if browser else 3) for x in range(-24, 36, 4 if browser else 2)):
            top, left = DRAG_SLOT + y, DRAG_SLOT + x
            down, across = pointer.DRAGGED[0] + n % 3 - 1, pointer.DRAGGED[1] + n // 3 % 3 - 1
            mixed = clean.copy()
            under = mixed[top + down:top + down + 32, left + across:left + across + 32]
            under[where] = ((under[where].astype(int) + colours[where]) // 2).astype(np.uint8)
            seen = as_shown(pasted(mixed, picture[..., :3], picture[..., 3] > 0, top, left), browser)
            with browser_pictures(browser):
                over = pointer.hand_over(seen, dragging=True)
                got = slots.count(seen[its], hand=None if over is None else over[its])
            if got == int(text):
                right.add(text)
            if got not in (None, int(text)):
                wrong.append((text, got, x, y))
    assert not wrong, (len(wrong), wrong[:10])
    assert right == {"23", "100", "554"}


EDGES = [*range(-28, -18, 3), -26, 160, *range(165, 182, 2)]  # the hand's left in the reader's window, where its item reaches a slot at the window's edge


@each_way
@pytest.mark.parametrize("name", pointer.CARRIES)
def test_a_count_at_the_window_s_edge_under_a_dragged_item_is_never_read_short(name, browser):
    """There the hand can be outside the reader's window, wholly or but for a few pixels, and the item is not."""
    colours, where = CARRIED["patterned"]
    picture, wrong, right = form(name), [], []
    for text in ("554", "100"):
        for left in EDGES:
            for top in range(56, 78, 7 if browser else 3):
                pixels = window({number: text for number in (0, 4, 5, 9)})[20:190, 60:320]  # enough of the picture for the hand and the item
                y, x = 30 + top + pointer.DRAGGED[0], 40 + left + pointer.DRAGGED[1]
                under = pixels[y:y + 32, x:x + 32]
                under[where] = ((under[where].astype(int) + colours[where]) // 2).astype(np.uint8)
                seen = as_shown(pasted(pixels, picture[..., :3], picture[..., 3] > 0, 30 + top, 40 + left), browser)
                with browser_pictures(browser):
                    over = pointer.hand_dragging(seen, 30, 40, 90, 174)
                    for x, y in ((0, 44), (144, 44)):
                        its = np.s_[y:y + 32, x:x + 32]
                        got = slots.count(seen[30:120, 40:214][its], hand=None if over is None else over[its])
                        right += [text] * (got == int(text))
                        if got not in (None, int(text)):
                            wrong.append((text, got, left, top))
    assert not wrong, (len(wrong), wrong[:10])
    assert set(right) == {"554", "100"}


def test_the_inventory_s_reader_looks_for_the_hand_beside_its_window(monkeypatch):
    """The reader cuts its window from the picture. The hand is wholly right of it, the item over the last column's 554."""
    monkeypatch.setattr(items, "_pictures", lambda: {slots.fingerprint(PICTURE): "Red Potion"})
    colours, where = CARRIED["patterned"]
    picture = form("closed")
    for left in range(166, 176):
        pixels = window({number: "554" for number in (4, 9)})
        y, x = 50 + 66 + pointer.DRAGGED[0], 100 + left + pointer.DRAGGED[1]
        under = pixels[y:y + 32, x:x + 32]
        under[where] = ((under[where].astype(int) + colours[where]) // 2).astype(np.uint8)
        seen = pasted(pixels, picture[..., :3], picture[..., 3] > 0, 50 + 66, 100 + left)
        assert {slot.count for slot in analyse(seen, [inventory.EXTENSION])["inventory"].value.slots} <= {554, None}, left


@pytest.mark.parametrize("at", [(0, 0), (2, 0), (1280 - 174, 720 - 276)])
def test_an_inventory_at_the_picture_s_edge_has_its_hand_found_too(at):
    pixels, picture = np.full((720, 1280, 3), 221, np.uint8), form("closed")
    pasted_at = pasted(pixels, picture[..., :3], picture[..., 3] > 0, at[1] + 100, at[0] + 60)
    over = pointer.hand_dragging(pasted_at, at[1], at[0], 276, 174)
    assert over.shape == (276, 174)
    alone = pointer.hand_over(pasted_at[at[1]:at[1] + 276, at[0]:at[0] + 174], dragging=True)
    assert (over == alone).all()


def test_the_open_hand_was_read_short_without_its_shape():
    """Without the hand's shape, the older colour checks alone read 14 as 1 under the open hand: the sweep above has force."""
    assert any(got == 1 for *_, got in readings("open", "14", False, given=False))


# The cutting tool (`tools/cut_pointer_hand.py`), on drawn frames: what it sees of each form, and what it keeps.


def _tool():
    import importlib.util

    path = Path(__file__).parents[1] / "tools" / "cut_pointer_hand.py"
    spec = importlib.util.spec_from_file_location("cut_pointer_hand", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _seen(tool, name):
    """The region the tool finds where the form is drawn on a plain grey frame (only one: a mouse picture drawn over the hand
    has too few of the hand's cream colours to be a region of its own)."""
    picture = form(name)
    frame = pasted(np.full((96, 96, 3), 128, np.uint8), picture[..., :3], picture[..., 3] > 0, 30, 30)
    found = tool.regions(frame)
    assert len(found) == 1, name
    return found[0][2]


@pytest.mark.parametrize("name", FORMS)
def test_the_cutting_tool_knows_each_form_by_what_it_sees(name):
    """`--check` names each picture, those with the mouse picture drawn over the hand included (by the hand's part, the
    largest part closed by black)."""
    tool = _tool()
    assert tool.which(_seen(tool, name), FOLDER) == name


@pytest.mark.parametrize("covered, under", [("pointing-thumb-mouse", "pointing-thumb"), ("leaning-mouse-red", "leaning")])
def test_the_cutting_tool_keeps_the_hand_with_the_mouse_picture_as_a_form(covered, under):
    tool = _tool()
    groups = {_seen(tool, under): [("r", f"{n}.png", n, n) for n in range(5)], _seen(tool, covered): [("r", f"{n}.png", n, n) for n in range(3)]}
    forms, left_out, drawn_over = tool.sorted_out(groups)
    assert sorted(forms, key=len) == sorted(groups, key=len) and not left_out
    assert list(drawn_over) == [_seen(tool, covered)]


def test_the_check_tells_a_different_mouse_picture_from_the_known_one(monkeypatch):
    """`--check` names a covered hand by its hand's part, then needs the whole picture, mouse included, in the frame: the same
    hand with the mouse drawn in other colours is a new form (on Windows, say)."""
    tool = _tool()
    known = form("pointing-thumb-mouse")
    other = known.copy()
    greys = np.isin(other[..., 0], [102, 136, 170, 187, 204, 238]) & (other[..., 0] == other[..., 1]) & (other[..., 1] == other[..., 2])
    other[greys, :3] = (34, 34, 204)  # the mouse's greys drawn red
    for picture, expected in ((known, True), (other, False)):
        frame = pasted(np.full((96, 96, 3), 128, np.uint8), picture[..., :3], picture[..., 3] > 0, 30, 30)
        monkeypatch.setattr(tool, "_frame", lambda recording, name, frame=frame: frame)
        seen = tool.regions(frame)
        assert len(seen) == 1 and tool.which(seen[0][2], FOLDER) == "pointing-thumb-mouse"
        assert (tool.place_of(known, ("r", "f.png", seen[0][0], seen[0][1])) is not None) == expected


def test_the_check_tells_a_different_mouse_picture_without_the_uncovered_hand(monkeypatch, capsys):
    """Whether `--check` needs the whole picture is decided by the picture it names, not by the recordings checked: a hand with
    a different mouse picture, in recordings that show the plain hand at fewer than 3 places, is still new."""
    tool = _tool()
    other = form("pointing-thumb-mouse").copy()
    greys = np.isin(other[..., 0], [102, 136, 170, 187, 204, 238]) & (other[..., 0] == other[..., 1]) & (other[..., 1] == other[..., 2])
    other[greys, :3] = (34, 34, 204)  # the mouse's greys drawn red
    frame = pasted(np.full((96, 96, 3), 128, np.uint8), other[..., :3], other[..., 3] > 0, 30, 30)
    (top, left, seen), = tool.regions(frame)
    monkeypatch.setattr(tool, "_frame", lambda recording, name: frame)
    monkeypatch.setattr(tool, "search", lambda *_: {seen: [("r", "f.png", top, left + n) for n in range(3)]})
    assert tool.main(["r", "--check"]) == 1
    assert f"{tool.fingerprint(seen)}: new" in capsys.readouterr().out
    assert tool.drawn_over(form("pointing-thumb-mouse")) and tool.drawn_over(form("leaning-mouse-red"))
    assert not tool.drawn_over(form("pointing-thumb"))


def searched_in_full(area):
    """The search in the game's pictures as it was before its cheap first test: each form's correlation over the whole area
    (work item 2026-12-14-the-shop-recording-s-50-ms-frame-test-fails-under-load-since-the-pointer-s-hand-search-17-7-ms-a-
    frame-alone). The first test may only make the search quicker, never change what it finds."""
    height, width = area.shape[:2]
    forms, colours = pointer._forms()
    own = np.logical_or.reduce([(area == c).all(-1) for c in colours])
    if int(own.sum()) < pointer.HAND_SEEN:
        return []
    padded, out, found = np.pad(own.astype(np.float32), pointer.OUT), pointer.OUT, []
    for (name, solid, picture, mine, *_), own_in in zip(forms, (table[:, :] for table in pointer._inside(height, width)[0])):
        got = cv2.matchTemplate(padded, mine.astype(np.float32), cv2.TM_CCORR)
        for y, x in zip(*np.nonzero((got >= own_in - 0.5) & (own_in >= pointer.HAND_SEEN - 0.5))):
            top, left = int(y) - out, int(x) - out
            (y0, y1), (x0, x1) = pointer._overlap(top, height), pointer._overlap(left, width)
            part = solid[y0 - top:y1 - top, x0 - left:x1 - left]
            if (area[y0:y1, x0:x1][part] == picture[y0 - top:y1 - top, x0 - left:x1 - left][part]).all():
                found.append((name, top, left))
    return found


def test_the_first_test_finds_what_a_search_in_full_finds():
    """Hands of every form anywhere over generated windows, often cut by an edge or one over another, among scattered pixels
    and blocks of the hand's own colours that are not a hand."""
    rng, forms = np.random.default_rng(5), pointer._forms()[0]
    colours = np.array(pointer._forms()[1], np.uint8)
    found = 0
    for n in range(150):
        height, width = int(rng.integers(8, 160)), int(rng.integers(8, 200))
        area = rng.integers(0, 256, (height, width, 3), dtype=np.uint8)
        scattered = rng.random((height, width)) < rng.choice([0.0, 0.05, 0.3])
        area[scattered] = colours[rng.integers(0, len(colours), int(scattered.sum()))]
        for _ in range(int(rng.integers(0, 3))):  # a block of one own colour: never a hand, but every square in it is full
            top, left = int(rng.integers(0, height)), int(rng.integers(0, width))
            area[top:top + int(rng.integers(4, 40)), left:left + int(rng.integers(4, 40))] = colours[rng.integers(0, len(colours))]
        for _ in range(int(rng.integers(0, 3))):
            _, solid, picture = forms[int(rng.integers(0, len(forms)))][:3]
            top, left = int(rng.integers(-pointer.OUT, height)), int(rng.integers(-pointer.OUT, width))
            (y0, y1), (x0, x1) = pointer._overlap(top, height), pointer._overlap(left, width)
            part = solid[y0 - top:y1 - top, x0 - left:x1 - left]
            area[y0:y1, x0:x1][part] = picture[y0 - top:y1 - top, x0 - left:x1 - left][part]
        expected = searched_in_full(area)
        assert pointer.search(area) == expected, n
        found += bool(expected)
    assert found >= 50  # the hands were found often enough for the comparison to mean something


def test_the_counts_inside_an_area_are_those_of_a_correlation_over_it():
    """For any size, though only an area of 32 by 32 is counted: as whole tables, parts of them, and single placements. And as a fact about sizes: they take
    no more room however many there were, where each size once took a table of its own for every form."""
    forms, random = pointer._forms()[0], np.random.default_rng(3)
    sizes = [(1, 1), (31, 32), (32, 33), (33, 31), (63, 64), (5, 300), (407, 492), *random.integers(1, 200, (20, 2)).tolist()]
    for height, width in sizes:
        padded = pointer._padded(np.ones((height, width), bool))
        for which, tables in zip((3, 1), pointer._inside(height, width)):
            form = int(random.integers(len(forms)))
            table, whole = tables[form], np.rint(cv2.matchTemplate(padded, forms[form][which].astype(np.float32), cv2.TM_CCORR))
            assert table.shape == whole.shape and np.array_equal(table[:, :], whole)
            top, left = int(random.integers(whole.shape[0])), int(random.integers(whole.shape[1]))
            assert np.array_equal(table[top:top + 40, left:left + 9], whole[top:top + 40, left:left + 9]) and table[top, left] == whole[top, left]
            ys, xs = random.integers(whole.shape[0], size=30), random.integers(whole.shape[1], size=30)
            assert np.array_equal(table[ys, xs], whole[ys, xs])
        fewest = np.minimum.reduce([table[:, :] for table in pointer._inside(height, width)[0]])
        assert np.array_equal(pointer._fewest_inside(height, width), np.maximum(fewest, pointer.HAND_SEEN))
    large = [pointer._small_inside(min(height, 32), min(width, 32)) for height, width in ((407, 492), (1440, 2560), (33, 900))]
    assert large[0] is large[1] is large[2]
