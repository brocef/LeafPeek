"""The job and the character's name in a browser's pictures: read in plain view, and never another name under a cover. The names are
drawn ones; the owner's real pictures stay in the data folder, and the tests that read them are skipped without it."""

from __future__ import annotations

from functools import cache

import cv2
import numpy as np
import pytest

from chrome_like import chrome_like, halved
from conftest import owner_data_folder
from leafpeek import extend
from leafpeek.builtin import pointer
from leafpeek.builtin.status_bar import BEHIND, EXTENSION, JOBS, FoldedName, Job, Name, StatusBar
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import Font
from leafpeek.frames import data
from test_status_bar import frame_with

NAMES = ("hana", "hero", "Roxy")  # h less its top two rows is n, and y less its bottom two rows is v
PLAIN = (*NAMES, "Snowfox", "Quartz77", "wWmMgjpq")
STARTS = [(0, 0), (1, 0), (0, 1), (1, 1)]  # the row and column of its 2 x 2 block that the piece below begins at
SIZES = [1, 2]
DARK = (27, 27, 27)  # the column left of the bar, as recorded beside the name (27 to 34 beside the job)
EDGE = (69, 62, 56)  # what the game draws directly above, below and beside a letter
WINDOWS_BAR = ((62, 57, 49), (63, 58, 49))  # both in every row, in 33 pictures from Windows
_DOWN, _ACROSS = np.mgrid[:11, :128]
MIXES = {"chequered": (_DOWN + _ACROSS) % 2 == 0, "columns": _ACROSS % 2 == 0, "pairs": _ACROSS // 2 % 2 == 0, "halves": _ACROSS < 64,
         "random": np.random.default_rng(0).random((11, 128)) < 0.5, "mostly one": np.random.default_rng(1).random((11, 128)) < 0.9}
LEFT, ABOVE, ROWS = 8, 4, 18  # the piece sent: this much beside and above the area, an even number of rows
GREYS = [(grey,) * 3 for grey in range(48, 68)]
CHECKS = owner_data_folder(data.leafpeek_folder()) / "browser-check"  # Chrome 158 on the Mac, 1366 x 768, interface at normal size
SHARES = {0: sorted((CHECKS / "20261205-210557").glob("*.png")), 1: sorted((CHECKS / "20261206-000030").glob("*.png"))}  # by `across`
RECORDED = data.recording_path("auto-new-level-digit-20261211-113610") / "frames/000001.png"  # the same character and job


@cache
def bar(which: str) -> np.ndarray:
    """The bar around the name's or the job's area, with nothing written there."""
    pixels = frame_with("level-41").pixels
    place, area = StatusBar().locate(pixels), StatusBar.areas[which]
    top, left = place.y + area.y - ABOVE, place.x + area.x - LEFT
    piece = pixels[top:top + ROWS, left:left + LEFT + area.width].copy()
    piece[ABOVE:ABOVE + area.height, LEFT:] = np.array(BEHIND[which], np.uint8)[:, None]
    piece[ABOVE:ABOVE + area.height, :LEFT] = DARK  # beside the name this picture is painted over
    return piece


def drawn(text: str, which: str = "name", font_set: str = "crossover", mixed: np.ndarray | None = None) -> np.ndarray:
    """The piece with a name or job in it, as the game draws one: white letters with a faint edge. `mixed` says where the bar has the
    first of the two colours it mixes in pictures from Windows; the rest has the second."""
    piece = bar(which).copy()
    ink = Font.load("names", font_set).draw(text, piece.shape[1] - LEFT, start=4)
    area = piece[ABOVE:ABOVE + ink.shape[0], LEFT:]
    if mixed is not None:
        area[:] = np.where(mixed[..., None], *np.array(WINDOWS_BAR, np.uint8))
    area[cv2.dilate(ink.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))) > 0] = EDGE
    area[ink] = 255
    return piece


def covered(name: str, rows: slice, columns: slice, colour: tuple[int, int, int]) -> np.ndarray:
    piece = drawn(name)
    piece[ABOVE:ABOVE + 11, LEFT:][rows, columns] = colour
    return piece


def sent(pieces: list[np.ndarray], start: tuple[int, int], size: int) -> list[np.ndarray]:
    """The name's area of each piece, as the core gets it from Chrome. They are sent as one tall picture, which is quicker."""
    tall = np.concatenate(pieces)
    picture = chrome_like(tall.repeat(size, 0).repeat(size, 1), *start)
    picture = halved(picture) if size == 2 else picture
    return [picture[top + ABOVE:top + ABOVE + 11, LEFT:] for top in range(0, len(picture), ROWS)]


def read(area: np.ndarray, browser: bool = True, font_set: str = "crossover") -> str | None:
    """The name as read, with I written as l; `character_name` must then be the same name or none."""
    with extend._reading_as(browser, font_set):
        folded, name = (reader.read(area)[value].value for reader, value in ((FoldedName(), "character_name_folded"), (Name(), "character_name")))
    assert name in (None, folded)
    return folded


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_a_name_under_a_cover_from_above_or_below_is_never_read_as_another(start, size):
    """Greys about as bright as the bar, and colours near its own: Chrome halves the tint of what is a row high."""
    colours = [*GREYS, (60, 50, 45), (0, 0, 0), (255, 255, 255), (62, 58, 52), (61, 58, 53), (60, 58, 54)]
    for name in NAMES:
        pieces = [covered(name, rows, slice(0, width), colour) for count in range(1, 10) for rows in (slice(0, count), slice(-count, None))
                  for width in (30, 128) for colour in colours]
        assert {read(area) for area in sent(pieces, start, size)} <= {None, name}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_a_name_whose_last_letters_are_under_a_greyer_cover_is_not_read_as_a_shorter_one(start, size):
    """It is as bright as the bar, and begins after the edge of the last letter left, so only the bar's tint tells it. At normal size
    with blocks that start on an odd column, an older check refuses the first colour as well, but not the second."""
    for name in NAMES:
        kept = np.flatnonzero(Font.load("names").draw(name[:-1], 128, start=4).any(axis=0))[-1]
        pieces = [covered(name, slice(None), slice(int(kept) + 2, int(kept) + 12), colour) for colour in ((61, 58, 53), (62, 58, 52))]
        assert [read(area) for area in sent(pieces, start, size)] == [None, None]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_a_name_in_plain_view_is_read(size, start):
    for name in PLAIN:
        assert read(sent([drawn(name)], start, size)[0]) == name


@pytest.mark.parametrize("font_set", ["crossover", "windows"])
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_a_name_on_a_bar_of_two_mixed_colours_is_read(start, size, font_set):
    """As Windows draws the bar. One step between its colours must not count as a picture darker as a whole. Such names use up to 1.7
    of the 2.0 in brightness and 2.9 of the 3 in tint, so a small change to either limit or to the bar's colours fails here."""
    for mixed in MIXES.values():
        areas = sent([drawn(name, "name", font_set, mixed) for name in PLAIN], start, size)
        assert [read(area, font_set=font_set) for area in areas] == list(PLAIN)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_a_covered_name_on_a_mixed_bar_is_never_read_as_another(start, size):
    for name in NAMES:
        pieces = []
        for count in range(1, 10):
            for rows in (slice(0, count), slice(-count, None)):
                for colour in [*GREYS, *WINDOWS_BAR, (62, 58, 52), (60, 58, 54)]:
                    piece = drawn(name, "name", "windows", MIXES["random"])
                    piece[ABOVE:ABOVE + 11, LEFT:LEFT + 30][rows] = colour
                    pieces.append(piece)
        assert {read(area, font_set="windows") for area in sent(pieces, start, size)} <= {None, name}


@pytest.mark.parametrize("darker", [0.98, 0.95, 0.9, 0.87])
def test_a_name_in_a_picture_darker_as_a_whole_is_read(darker):
    """Some captures are darker; the edge and the bar are then darker alike."""
    piece = drawn("hana")
    piece = np.where(piece == 255, 252, np.round(piece * darker)).astype(np.uint8)
    assert read(sent([piece], (0, 0), 1)[0]) == "hana"


@pytest.mark.parametrize("name, start, size", [("hana", (0, 0), 1), ("hero", (1, 0), 1), ("Roxy", (0, 1), 1), ("hana", (1, 1), 1),
                                               ("Roxy", (0, 0), 2), ("hero", (1, 1), 2)])
def test_a_name_under_the_pointer_s_hand_is_never_read_as_another(name, start, size):
    _, solid, colours, *_ = pointer._forms()[0][0]
    rows, columns = np.nonzero(solid)
    pieces = []
    for top in range(-31, 11):
        for left in range(-28, 34):
            piece = drawn(name)
            y, x = rows + top + ABOVE, columns + left + LEFT
            inside = (y >= 0) & (y < ROWS) & (x >= 0) & (x < piece.shape[1])
            piece[y[inside], x[inside]] = colours[rows[inside], columns[inside]]
            pieces.append(piece)
    assert {read(area) for area in sent(pieces, start, size)} <= {None, name}


def job(area: np.ndarray) -> str | None:
    with extend._reading_as(True):
        return Job().read(area)["job"].value


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("start", STARTS)
def test_every_job_in_plain_view_is_read(start, size):
    """Where a block takes its colour from the dark column beside the bar, the area's first column loses part of the bar's tint."""
    assert [job(area) for area in sent([drawn(name, "job") for name in JOBS], start, size)] == list(JOBS)


@pytest.mark.parametrize("down, across", STARTS)
def test_the_job_is_read_in_a_whole_picture(down, across):
    """The area begins on an odd column in a window 1366 wide, so the blocks of `across` 0 begin one column before it."""
    picture = chrome_like(frame_with("level-41").pixels, down, across)
    assert analyse(picture, [EXTENSION], browser=True)["job"].value == "Bandit"


@pytest.mark.parametrize("start", STARTS)
def test_something_brighter_or_darker_over_the_first_column_still_counts_as_a_cover(start):
    for colour in ((78, 73, 65), (48, 43, 35), (200, 200, 200), (0, 0, 0)):
        piece = drawn("Bandit", "job")
        piece[ABOVE:ABOVE + 11, LEFT] = colour
        assert job(sent([piece], start, 1)[0]) is None


@pytest.mark.parametrize("start", STARTS)
def test_a_job_hidden_from_the_left_is_never_read_as_another(start):
    """With the bar's own colours, the cover that is hardest to see."""
    for name in JOBS:
        pieces = []
        for width in range(1, 40):
            for rows in (slice(None), slice(0, 2), slice(-2, None), slice(0, 5), slice(5, None)):
                piece = drawn(name, "job")
                piece[ABOVE:ABOVE + 11, LEFT:LEFT + width][rows] = np.array(BEHIND["job"], np.uint8)[rows, None]
                pieces.append(piece)
        assert {job(area) for area in sent(pieces, start, 1)} <= {None, name}


@pytest.mark.parametrize("start", STARTS)
def test_a_name_hidden_from_the_left_is_never_read_as_another(start):
    """With the bar's own colours, the cover that is hardest to see. Text starts at column 4."""
    for name in PLAIN:
        pieces = []
        for width in range(1, 40):
            for rows in (slice(None), slice(0, 2), slice(-2, None), slice(0, 5), slice(5, None)):
                piece = drawn(name)
                piece[ABOVE:ABOVE + 11, LEFT:LEFT + width][rows] = np.array(BEHIND["name"], np.uint8)[rows, None]
                pieces.append(piece)
        assert {read(area) for area in sent(pieces, start, 1)} <= {None, name}


@pytest.mark.owner_data
@pytest.mark.skipif(not all(SHARES.values()), reason="needs the owner's two Chrome shares of a normal-size interface")
def test_both_real_shares_give_the_same_job_and_name():
    """The blocks start on another column in each. Before, every picture of the first was refused."""
    found = [analyse(cv2.imread(str(path)), [EXTENSION], browser=True) for across in (0, 1) for path in SHARES[across]]
    values = {(one["job"].value, one["character_name"].value, one["character_name_folded"].value) for one in found}
    assert len(found) == 14 and len(values) == 1 and None not in values.pop()


@pytest.mark.owner_data
@pytest.mark.skipif(not all(SHARES.values()) or not RECORDED.exists(), reason="needs the owner's Chrome shares and a recording")
@pytest.mark.parametrize("across", [0, 1])
def test_the_helper_sends_what_chrome_sent(across):
    """`chrome_like`, given a recorded picture of the same job and name, against the real share."""
    real, exact = cv2.imread(str(SHARES[across][0])), cv2.imread(str(RECORDED))
    for which in ("job", "name"):
        pieces = []
        for picture in (real, chrome_like(exact, 0, across)):
            place, area = StatusBar().locate(picture), StatusBar.areas[which]
            pieces.append(picture[place.y + area.y:place.y + area.y + area.height, place.x + area.x:place.x + area.x + area.width].astype(int))
        assert np.abs(pieces[0] - pieces[1]).max() <= 2
