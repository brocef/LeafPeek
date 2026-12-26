"""The status bar readers on two small committed pictures (the character's name is painted over), and `leafpeek read`."""

from __future__ import annotations

import io
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from chrome_like import chrome_like, windows_like
from conftest import make_window
from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.builtin import status_bar
from leafpeek.builtin.status_bar import EXTENSION, INK, Level, StatusBar, brightness, level_tiles, number_ink
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.engine.glyphs import Font, columns
from leafpeek.extend import Extension, Reader, Reading
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform.base import CaptureResult, Frame
from leafpeek.tools import events, read
from test_extension import Brightness, Corner

PICTURES = Path(__file__).parent / "fixtures" / "status_bar"
EXPECTED = {
    "level-40": {"level": 40, "exp": 40848, "exp_percent": 13.88, "exp_format": "number_and_percent", "hp": 919, "hp_max": 1359,
                 "mp": 449, "mp_max": 1123, "job": "Bandit", "character_name": None,
                 "character_name_folded": None},
    "level-41": {"level": 41, "exp": 244913, "exp_percent": 75.53, "exp_format": "number_and_percent", "hp": 1381, "hp_max": 1381,
                 "mp": 985, "mp_max": 1140, "job": "Bandit", "character_name": None,
                 "character_name_folded": None},
    "level-42": {"level": 42, "exp": 574, "exp_percent": 0.16, "exp_format": "number_and_percent", "hp": 1403, "hp_max": 1403,
                 "mp": 1048, "mp_max": 1157, "job": "Bandit", "character_name": None,
                 "character_name_folded": None},
    "level-43": {"level": 43, "exp": 92, "exp_percent": 0.02, "exp_format": "number_and_percent", "hp": 1425, "hp_max": 1425,
                 "mp": 1174, "mp_max": 1174, "job": "Bandit", "character_name": None,
                 "character_name_folded": None},
    # The level digit 9, cut from auto-new-level-digit-20261216-130102 frame 000099 (the owner checked its label in chat on
    # 2026-12-16), the name's line painted out.
    "level-49": {"level": 49, "exp": 510569, "exp_percent": 77.93, "exp_format": "number_and_percent", "hp": 1228, "hp_max": 1557,
                 "mp": 546, "mp_max": 1276, "job": "Bandit", "character_name": None,
                 "character_name_folded": None},
}


def frame_with(name, width=1366, height=768, at=0.0):
    """The picture where the game draws it in a window of this size, on a plain background."""
    bar = cv2.imread(str(PICTURES / f"{name}.png"))
    pixels = np.full((height, width, 3), 90, np.uint8)
    x, y = (width - 1024) // 2 + 119, height - 34
    pixels[y:y + bar.shape[0], x:x + bar.shape[1]] = bar
    return Frame(pixels=pixels, time=at, window=make_window(width, height))


@pytest.mark.parametrize("name", EXPECTED)
@pytest.mark.parametrize("size", [(1366, 768), (1024, 768), (1280, 720), (800, 600)])
def test_the_status_bar_is_read(name, size):
    readings = analyse(frame_with(name, *size).pixels, [EXTENSION])
    assert {k: r.value for k, r in readings.items()} == EXPECTED[name]


# The level digits 7 and 8, cut from Windows recordings (2026-12-14; the owner checked their labels in chat), the name's
# line painted out. Windows draws its text with its own letters, so these are read with the windows set.
WINDOWS_EXPECTED = {
    "level-47": {"level": 47, "exp": 428089, "exp_percent": 77.04, "exp_format": "number_and_percent", "hp": 1204, "hp_max": 1513,
                 "mp": 527, "mp_max": 1242, "job": "Bandit", "character_name": None, "character_name_folded": None},
    "level-48": {"level": 48, "exp": 257321, "exp_percent": 42.57, "exp_format": "number_and_percent", "hp": 1535, "hp_max": 1535,
                 "mp": 757, "mp_max": 1259, "job": "Bandit", "character_name": None, "character_name_folded": None},
}


@pytest.mark.parametrize("name", WINDOWS_EXPECTED)
@pytest.mark.parametrize("size", [(1366, 768), (1280, 720)])
def test_the_level_digits_seen_on_windows_are_read(name, size):
    readings = analyse(frame_with(name, *size).pixels, [EXTENSION], font_set="windows")
    assert {k: r.value for k, r in readings.items()} == WINDOWS_EXPECTED[name]


def test_hidden_first_digits_never_give_a_smaller_number():
    pixels = frame_with("level-41").pixels.copy()
    place_x, place_y = 296, 744
    pixels[place_y - 10:place_y + 4, place_x + 451:place_x + 468] = 60  # over "24" of 244,913
    assert analyse(pixels, [EXTENSION])["exp"].value is None


def write(pixels, area, font, text, start):
    """Writes text in one of the status bar's areas. Names keep the bar behind them, which the pictures have without a name."""
    spec = StatusBar.areas[area]
    place = StatusBar().locate(pixels)
    ink = Font.load(font).draw(text, spec.width, start=start)
    part = pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width]
    if font == "numbers":
        part[:] = 60
    part[ink] = 255
    return part


FRAME = 102  # the EXP area's first column of the bar's frame; it reaches the area's top and bottom rows


def exp_area(pixels):
    spec = StatusBar.areas["exp"]
    place = StatusBar().locate(pixels)
    return pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width]


def exp_on_the_bar(text, font_set, width=1366, height=768):
    """An EXP text on the real bar with the bar's frame kept (unlike `write`, which paints the whole area and so removes it):
    the old text's rows are set to the bar's own colour up to the frame, then the text is drawn in the font set under test."""
    pixels = frame_with("level-41", width, height).pixels.copy()
    part = exp_area(pixels)
    for row in range(1, part.shape[0] - 1):
        part[row, :FRAME] = part[row, FRAME - 1]
    ink = Font.load("numbers", font_set).draw(text, 200, start=3)[:, :part.shape[1]]
    part[ink] = 255
    return pixels


def ink_end(text, font_set):
    """The last column of the EXP area that the text's ink reaches."""
    return int(np.flatnonzero(Font.load("numbers", font_set).draw(text, 300, start=3).any(axis=0))[-1])


def test_the_exp_pictures_keep_the_bar_s_frame():
    ink = brightness(exp_area(exp_on_the_bar("1,234,567[88.88%]", "crossover"))) > INK
    assert ink[:, FRAME:FRAME + 3].all()
    assert ink[0, FRAME:FRAME + 4].all()
    assert not ink[0, :FRAME].any() and not ink[-1, :FRAME].any()


@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_an_exp_text_is_read_when_it_ends_before_the_frame_and_refused_when_it_does_not(font_set):
    """Spec of 2026-12-05-read-exp-texts-of-ten-or-more-digits: ink ending by column 98 is read exactly, ink from column 104 on
    loses its closing bracket to the frame (or past the area) and is refused, and no text ends in between."""
    texts = [(int(first + rest * (count - 1)), percentage) for count in range(1, 11) for first in "123456789" for rest in "018"
             for percentage in ("9.99", "10.00", "99.99")]
    texts += [(977_470, "99.99"), (99_999_999, "9.99")]  # the largest number the game shows, and the longest text that fits
    read, refused, wrong = set(), set(), []
    for number, percentage in texts:
        text = f"{number:,}[{percentage}%]"
        end = ink_end(text, font_set)
        found = analyse(exp_on_the_bar(text, font_set), [EXTENSION], font_set=font_set)
        got = tuple(found[name].value for name in ("exp", "exp_percent", "exp_format"))
        reasons = {found[name].reason for name in ("exp", "exp_percent", "exp_format")}
        if end <= 98 and got == (number, float(percentage), "number_and_percent"):
            read.add(text)
        elif end >= 104 and got == (None, None, None) and reasons == {"unreadable"}:
            refused.add(text)
        else:
            wrong.append((text, end, got, reasons))
    assert wrong == []
    assert {"977,470[99.99%]", "99,999,999[9.99%]"} <= read and "10,000,000[10.00%]" in refused


EXP_READ = ["977,470[99.99%]", "1,234,567[88.88%]", "9,999,999[99.99%]", "18,888,888[8.88%]", "99,999,999[9.99%]"]
EXP_REFUSED = ["10,000,000[10.00%]", "18,888,888[88.88%]", "88,888,888[88.88%]", "100,000,000[1.00%]", "100,000,000[10.00%]",
               "999,999,999[99.99%]"]


def _doubled(text, font_set):
    return exp_on_the_bar(text, font_set, 1280, 720).repeat(2, 0).repeat(2, 1)


# At width 1366 the area's columns 101 and 102 share one 2 x 2 block, so the frame's colour reaches column 101; one column in,
# column 101 shares its block with 100 and 102 with 103. Chrome blends colour between blocks, so it spreads past its own block too.
BROWSER_PICTURES = {"normal": lambda text, font_set: chrome_like(exp_on_the_bar(text, font_set), noise=1.0),
                    "normal, one column in": lambda text, font_set: chrome_like(exp_on_the_bar(text, font_set), across=1, noise=1.0),
                    "doubled": lambda text, font_set: chrome_like(_doubled(text, font_set), noise=1.0),
                    "doubled, a row off": lambda text, font_set: chrome_like(_doubled(text, font_set), down=1, noise=1.0),
                    "doubled, a column off": lambda text, font_set: chrome_like(_doubled(text, font_set), across=1, noise=1.0),
                    "doubled, both off": lambda text, font_set: chrome_like(_doubled(text, font_set), 1, 1, noise=1.0)}


@pytest.mark.parametrize("kind", BROWSER_PICTURES)
@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_long_exp_texts_in_a_browser_s_pictures(font_set, kind):
    got = {}
    for text in EXP_READ + EXP_REFUSED:
        found = analyse(BROWSER_PICTURES[kind](text, font_set), [EXTENSION], browser=True, font_set=font_set)
        got[text] = (found["exp"].value, found["exp_percent"].value, found["exp_format"].value is None,
                     found["exp"].reason)
    expected = {text: (int(text.split("[")[0].replace(",", "")), float(text.split("[")[1][:-2]), False, "") for text in EXP_READ}
    expected.update({text: (None, None, True, "unreadable") for text in EXP_REFUSED})
    assert got == expected


@pytest.mark.parametrize("text, expected", [("[919/1359]", (919, 1359)), ("[1359/919]", (None, None))])
def test_hp_above_its_maximum_is_refused(text, expected):
    pixels = frame_with("level-41").pixels.copy()
    write(pixels, "hp", "numbers", text, start=-1)  # the bracket keeps one empty column on its left
    readings = analyse(pixels, [EXTENSION])
    assert (readings["hp"].value, readings["hp_max"].value) == expected


@pytest.mark.parametrize("digit", "123456789")
def test_exp_may_begin_with_any_digit(digit):
    """A 1 is narrower than the other digits, so its ink begins a column later."""
    pixels = frame_with("level-41").pixels.copy()
    write(pixels, "exp", "numbers", f"{digit}0,563[2.96%]", start=3)
    assert analyse(pixels, [EXTENSION])["exp"].value == int(digit) * 10_000 + 563


@pytest.mark.parametrize("text, value, reason, folded", [("Maple", None, "ambiguous", "Maple"), ("Ivy", None, "ambiguous", "lvy"),
                                                         ("IlIa", None, "ambiguous", "llla"), ("Snow", "Snow", "", "Snow")])
def test_a_name_with_letters_that_look_the_same_is_not_guessed(text, value, reason, folded):
    """`character_name` is never guessed; `character_name_folded` is the name with every capital I written as a lowercase l,
    which is the same whichever of the two letters the name has."""
    pixels = frame_with("level-41").pixels.copy()
    write(pixels, "name", "names", text, start=4)
    readings = analyse(pixels, [EXTENSION])
    assert (readings["character_name"].value, readings["character_name"].reason) == (value, reason)
    assert readings["character_name_folded"].value == folded


def test_a_status_bar_above_the_black_bar_of_full_screen_is_found():
    pixels = np.zeros((1168, 1800, 3), np.uint8)
    pixels[:1012] = frame_with("level-41", 1800, 1012).pixels  # the game's picture, with a black bar below it
    readings = analyse(pixels, [EXTENSION])
    assert {k: r.value for k, r in readings.items()} == EXPECTED["level-41"]


def test_a_frame_without_a_status_bar_has_no_values():
    readings = analyse(np.zeros((768, 1366, 3), np.uint8), [EXTENSION])
    assert {r.reason for r in readings.values()} == {"display_mode_unknown"}


def test_read_prints_a_recordings_readings_when_they_change(tmp_path):
    writer = RecordingWriter(tmp_path / "rec", start=0.0)
    for at, name in ((1.0, "level-40"), (2.0, "level-40"), (3.0, "level-41")):
        writer.frame(frame_with(name, at=at))
    writer.close()
    out = io.StringIO()
    assert read.read_recording(tmp_path / "rec", out) == 0
    lines = out.getvalue().splitlines()
    assert len(lines) == 2
    assert "level 40" in lines[0] and "EXP 40,848 (13.88%)" in lines[0] and "HP 919/1359" in lines[0] and "name unknown" in lines[0]
    assert "level 41" in lines[1] and "EXP 244,913 (75.53%)" in lines[1]


@pytest.mark.parametrize("kind", ["covered", "another scale"])
def test_read_says_whether_the_bar_is_missing_or_drawn_at_a_size_it_cannot_read(tmp_path, kind):
    """Work item 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting: `leafpeek read` counts as the engine does."""
    pixels = _painted_over(frame_with("level-41").pixels) if kind == "covered" else _default_window()
    writer = RecordingWriter(tmp_path / "rec", start=0.0)
    for n in range(25):
        writer.frame(Frame(pixels=pixels, time=n / 4, window=make_window(pixels.shape[1], pixels.shape[0])))
    writer.close()
    out = io.StringIO()
    assert read.read_recording(tmp_path / "rec", out) == 0
    said = [line.split(" s  ", 1)[1] for line in out.getvalue().splitlines()]
    unknown = "no status bar found: it may be covered, or the game is not showing it"
    if kind == "covered":
        assert said == [unknown]
    else:
        assert said == [unknown, "the status bar is drawn at a size LeafPeek cannot read: try setting UI Size to Ideal in the game's options"]


def test_read_follows_the_running_game_and_says_why_there_is_nothing():
    clock, out = FakeClock(), io.StringIO()
    game = FakeGame(clock=clock)
    pictures = iter([frame_with("level-40"), frame_with("level-41")])
    game.grab = lambda window, timeout: CaptureResult.of(next(pictures, frame_with("level-41")))
    assert read.read_game(fake_platform(game), out, duration=2, clock=clock, sleep=clock.sleep) == 0
    assert "level 40" in out.getvalue() and "level 41" in out.getvalue()
    out = io.StringIO()
    read.read_game(fake_platform(FakeGame(present=False, clock=clock)), out, duration=1, clock=clock, sleep=clock.sleep)
    assert out.getvalue().splitlines().count("waiting for the game window") == 1


@pytest.mark.parametrize("name", ["hana", "hero", "Roxy"])
@pytest.mark.parametrize("colour", [(224, 224, 224), (60, 50, 45), (255, 255, 255), (0, 0, 0)])
def test_a_name_covered_from_above_or_below_is_never_read_as_another(name, colour):
    for rows in range(1, 10):
        for part_of in (slice(0, rows), slice(-rows, None)):
            pixels = frame_with("level-41").pixels.copy()
            write(pixels, "name", "names", name, start=4)[part_of] = colour
            readings = analyse(pixels, [EXTENSION])
            assert readings["character_name"].value is None and readings["character_name_folded"].value is None


def test_names_are_read_when_nothing_covers_them():
    for name in ("hana", "hero", "Roxy"):
        pixels = frame_with("level-41").pixels.copy()
        write(pixels, "name", "names", name, start=4)
        readings = analyse(pixels, [EXTENSION])
        assert readings["character_name"].value == readings["character_name_folded"].value == name


def test_a_third_level_tile_is_not_ignored():
    pixels = frame_with("level-41").pixels.copy()
    place = StatusBar().locate(pixels)
    tile = pixels[place.y:place.y + 13, place.x + 45:place.x + 56].copy()
    pixels[place.y:place.y + 13, place.x + 57:place.x + 68] = tile
    assert analyse(pixels, [EXTENSION])["level"].value is None


def _fastest(read, times=5):
    """The fastest of `times` runs of `read`, in seconds."""
    fastest = float("inf")
    for _ in range(times):
        start = time.perf_counter()
        read()
        fastest = min(fastest, time.perf_counter() - start)
    return fastest


@pytest.mark.timing
def test_a_name_of_identical_letters_is_refused_quickly():
    """Each reading is timed on its own, as the fastest of five, after one unmeasured reading of another name (which loads
    the letters), so that a busy machine does not fail it by chance."""
    warm = frame_with("level-41").pixels.copy()
    write(warm, "name", "names", "lIlIlIlIlIlI", start=4)
    analyse(warm, [EXTENSION])
    pixels = frame_with("level-41").pixels.copy()
    write(pixels, "name", "names", "IlIlIlIlIlIl", start=4)
    assert analyse(pixels, [EXTENSION])["character_name"].reason == "ambiguous"
    assert _fastest(lambda: analyse(pixels, [EXTENSION])) < 0.05
    write(pixels, "name", "names", "IlIlIlIlIlIl", start=4)[5, 100] = 255  # a stray mark after the name
    assert analyse(pixels, [EXTENSION])["character_name"].value is None
    assert _fastest(lambda: analyse(pixels, [EXTENSION])) < 0.05


def test_another_extension_is_read_alongside_the_status_bar():
    readings = analyse(frame_with("level-41").pixels, [EXTENSION, Extension("test", panels=[Corner()], readers=[Brightness()])])
    assert readings["test.limit"].value == 1 and readings["level"].value == 41


@pytest.mark.parametrize("command", [read.read_recording, events.events_of_recording])
def test_ctrl_c_while_reading_a_recording_stops_quietly(tmp_path, monkeypatch, command):
    with RecordingWriter(tmp_path / "rec", start=0.0) as writer:
        writer.frame(frame_with("level-41", at=1.0))

    def interrupt(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr("leafpeek.frames.replay.load_pixels", interrupt)
    out = io.StringIO()
    assert command(tmp_path / "rec", out) == 0
    assert "stopped" in out.getvalue()


def test_a_doubled_interface_is_read_over_any_map():
    """As in tall windows under UI Size Ideal, where the game's world beside the status bar is not doubled."""
    frame = frame_with("level-42", 1280, 720).pixels.repeat(2, 0).repeat(2, 1)
    bar = frame[:, 1280 - 798:1280 + 797].copy()
    frame[:] = np.random.default_rng(1).integers(0, 255, frame.shape, np.uint8)
    frame[-68:, 1280 - 798:1280 + 797] = bar[-68:]
    readings = analyse(frame, [EXTENSION])
    assert {k: r.value for k, r in readings.items()} == EXPECTED["level-42"]


def doubled_over_a_map(name, lower=0):
    """A doubled interface in a 2560 x 1440 picture over a noisy map, its content `lower` rows down."""
    frame = frame_with(name, 1280, 720).pixels.repeat(2, 0).repeat(2, 1)
    bar = frame[:, 1280 - 798:1280 + 797].copy()
    frame[:] = np.random.default_rng(1).integers(0, 255, frame.shape, np.uint8)
    frame[-68:, 1280 - 798:1280 + 797] = bar[-68:]
    return np.concatenate([frame[:lower], frame[:frame.shape[0] - lower]]) if lower else frame


@pytest.mark.parametrize("lower", [0, 1])
@pytest.mark.parametrize("name", EXPECTED)
def test_a_doubled_interface_is_read_from_a_browser_s_picture(name, lower):
    """A browser's pictures are near copies; one sent by Chrome during the owner's check was one row lower than the rest."""
    pixels = chrome_like(doubled_over_a_map(name, lower), noise=1.0)
    areas = {}
    readings = analyse(pixels, [EXTENSION], areas)
    assert {k: r.value for k, r in readings.items()} == EXPECTED[name]
    assert {a.scale for a in areas.values()} == {2}


def test_the_areas_of_a_lower_doubled_picture_are_where_it_shows_them():
    exact, lower = {}, {}
    analyse(doubled_over_a_map("level-42"), [EXTENSION], exact)
    analyse(chrome_like(doubled_over_a_map("level-42", 1), noise=1.0), [EXTENSION], lower)
    assert (lower["level_badge"].x, lower["level_badge"].y) == (exact["level_badge"].x, exact["level_badge"].y + 1)


@pytest.mark.parametrize("size", [(2560, 1440), (1920, 1440), (2560, 1600)])
def test_a_tall_picture_with_the_interface_at_normal_size_is_read_at_normal_size(size):
    areas = {}
    readings = analyse(frame_with("level-41", *size).pixels, [EXTENSION], areas)
    assert {k: r.value for k, r in readings.items()} == EXPECTED["level-41"]
    assert {a.scale for a in areas.values()} == {1}


def test_a_covered_status_bar_in_a_tall_picture_stays_covered():
    """The double size is tried, finds nothing, and the reason found at normal size is kept."""
    pixels = frame_with("level-41", 2560, 1440).pixels.copy()
    pixels[1440 - 34 - 4:1440 - 34 + 12, (2560 - 1024) // 2 + 119:(2560 - 1024) // 2 + 119 + 30] = 90  # over the LV badge
    assert analyse(pixels, [EXTENSION])["level"].reason == "covered"


@pytest.mark.parametrize("lower, right", [(0, 1), (1, 1)])
def test_a_doubled_browser_picture_one_column_to_the_right_is_read_where_it_shows(lower, right):
    exact, moved = {}, {}
    analyse(doubled_over_a_map("level-42"), [EXTENSION], exact)
    pixels = doubled_over_a_map("level-42", lower)
    pixels = chrome_like(np.concatenate([pixels[:, :right], pixels[:, :pixels.shape[1] - right]], axis=1), noise=1.0)
    readings = analyse(pixels, [EXTENSION], moved, browser=True)  # as the engine tells it; without, the job is called covered
    assert {k: r.value for k, r in readings.items()} == EXPECTED["level-42"]
    assert (moved["level_badge"].x, moved["level_badge"].y) == (exact["level_badge"].x + right, exact["level_badge"].y + lower)


@pytest.mark.parametrize("lower", [0, 1])
def test_a_doubled_browser_picture_with_black_bars_is_read(lower):
    """Full screen on a taller screen: the game with black bars above and below, so the picture's bottom rows tell nothing."""
    pixels = np.zeros((1600, 2560, 3), np.uint8)
    pixels[80:1520] = doubled_over_a_map("level-42", lower)
    readings = analyse(chrome_like(pixels, noise=1.0), [EXTENSION])
    assert {k: r.value for k, r in readings.items()} == EXPECTED["level-42"]


def test_another_extension_s_panel_does_not_stop_a_doubled_browser_picture_being_read():
    extensions = [EXTENSION, Extension("test", panels=[Corner()], readers=[Brightness()])]
    readings = analyse(chrome_like(doubled_over_a_map("level-42", 1), noise=1.0), extensions)
    assert readings["level"].value == 42 and readings["test.limit"].value is not None


def test_the_interface_is_given_as_the_readers_saw_it():
    """What learning cuts from a frame must be what the readers read, also when the blocks start a row lower."""
    pixels = chrome_like(doubled_over_a_map("level-42", 1), noise=1.0)
    areas = {}
    analyse(pixels, [EXTENSION], areas)
    badge = areas["level_badge"]
    seen = interface(pixels, badge)
    x, y = corner(badge)
    spec = StatusBar.areas["level"]
    assert badge.down == 1 and Level().read(seen[y:y + spec.height, x:x + spec.width])["level"].value == 42


class Kept(Reader):
    """Keeps the pixels it is given, to compare them with what `interface` gives for its area: their shape and bytes, as a reading's
    value cannot change."""
    name, panel, area, produces = "test.kept", "test.corner", "patch", ("test.kept",)

    def read(self, area):
        return {"test.kept": Reading.of((area.shape, area.tobytes()))}


def test_an_exact_double_gives_the_interface_as_the_readers_saw_it_where_the_map_is_not_doubled():
    """The status bar is an exact double, so the readers are given every other pixel. The map beside the panels is not doubled (as
    in tall windows under UI Size Ideal), so there averaging each 2 x 2 block would give other pixels than the readers saw."""
    pixels = doubled_over_a_map("level-42")
    areas = {}
    readings = analyse(pixels, [EXTENSION, Extension("test", panels=[Corner()], readers=[Kept()])], areas)
    patch, (shape, kept) = areas["test.kept"], readings["test.kept"].value
    kept = np.frombuffer(kept, np.uint8).reshape(shape)
    x, y = corner(patch)
    blocks = pixels[patch.y:patch.y + patch.height, patch.x:patch.x + patch.width]
    assert patch.scale == 2 and readings["level"].value == 42
    assert not (blocks[::2, ::2] == blocks[1::2, 1::2]).all()  # the patch's blocks are not exact copies
    assert (interface(pixels, patch)[y:y + kept.shape[0], x:x + kept.shape[1]] == kept).all()


@pytest.mark.parametrize("width", [1, 2, 3])
def test_a_very_narrow_tall_picture_does_not_stop_reading(width):
    assert analyse(np.full((1440, width, 3), 90, np.uint8), [EXTENSION])["level"].value is None


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("down,across", [(0, 0), (1, 0), (0, 1), (1, 1)])
@pytest.mark.parametrize("name", EXPECTED)
def test_a_normal_size_browser_picture_is_read_and_its_job_never_misread(name, down, across, seed):
    """A browser keeps brightness for every pixel but colour once per 2 x 2 block. At normal size nothing averages that away, so
    the numbers and the level are told from the bar by brightness. This noise is stronger than Chrome's, so the job may be reported
    covered; `test_browser_names.py` has pictures as Chrome sends them."""
    pixels = chrome_like(frame_with(name, 1280, 720).pixels, down=down, across=across, noise=1.0, seed=seed)
    readings = analyse(pixels, [EXTENSION])
    numbers = ("level", "exp", "exp_percent", "exp_format", "hp", "hp_max", "mp", "mp_max")
    assert {k: readings[k].value for k in numbers} == {k: EXPECTED[name][k] for k in numbers}
    # The job is right or reported covered, never wrong (the name is painted over in these pictures, so only the job shows this).
    assert readings["job"].value == EXPECTED[name]["job"] or readings["job"].reason == "covered"
    assert readings["character_name"].value is None


def colour_number_ink(area):
    """The colour rule for numbers before brightness replaced it: kept as the reference the game's own pixels must still meet."""
    area = area.astype(int)
    return (area.min(axis=2) > 235) | (area[..., 1] - area[..., 0] > 60)


def colour_level_tiles(area):
    """The colour rule for the level's tiles before brightness replaced it."""
    area = area.astype(int)
    white = area.min(axis=2) > 170
    if columns(white | (area[..., 2] - area[..., 0] > 90)) != [(0, 11), (12, 23)]:
        return []
    return [white[:, 0:11], white[:, 12:23]]


def same_ink(pixels):
    """Whether the rules find the same ink as the colour rules did, in every number area and the level of one picture."""
    areas = {}
    analyse(pixels, [EXTENSION], areas)
    for name in ("hp_text", "mp_text", "exp_text", "level_badge"):
        a = areas[name]
        area = pixels[a.y:a.y + a.height, a.x:a.x + a.width]
        if name == "level_badge":
            old, new = colour_level_tiles(area), level_tiles(area)
            if len(old) != len(new) or not all(np.array_equal(o, n) for o, n in zip(old, new)):
                return False
        elif not np.array_equal(colour_number_ink(area), number_ink(area)):
            return False
    return True


@pytest.mark.parametrize("size", [(1366, 768), (1280, 720), (1024, 768), (800, 600)])
@pytest.mark.parametrize("name", EXPECTED)
def test_the_game_s_own_pixels_are_inked_as_before(name, size):
    """The stored templates were made with these rules, so on the game's own pixels they must find exactly the same ink."""
    assert same_ink(frame_with(name, *size).pixels)


# The status bar drawn at a scale LeafPeek does not read (work item
# 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting).

def _default_window(width=1920, height=1080):
    """UI Size Default in a window: the 1× picture enlarged with smoothing to the window's size."""
    small = frame_with("level-41", round(width * 768 / height), 768).pixels
    return cv2.resize(small, (width, height), interpolation=cv2.INTER_LINEAR)


def _default_full_screen(resolution, screen=(1800, 1168), filtered=False):
    """UI Size Default in full screen: the game's picture at its resolution stretched to the screen and centred."""
    game = _default_window(*resolution) if resolution[1] > 768 else frame_with("level-41", *resolution).pixels
    stretch = min(screen[0] / resolution[0], screen[1] / resolution[1])
    size = (round(resolution[0] * stretch), round(resolution[1] * stretch))
    drawn = cv2.resize(game, size, interpolation=cv2.INTER_LINEAR)
    if filtered:  # the filter's sharpening, as design 6.2 gives it
        soft = drawn.astype(np.float32)
        drawn = np.clip(soft + 1.1 * (soft - cv2.GaussianBlur(soft, (0, 0), 0.55 * stretch)), 0, 255).astype(np.uint8)
    pixels = np.zeros((screen[1], screen[0], 3), np.uint8)
    left, top = (screen[0] - size[0]) // 2, (screen[1] - size[1]) // 2
    pixels[top:top + size[1], left:left + size[0]] = drawn
    return pixels


def _painted_over(pixels):
    """The bar gone, the world still there: the bottom rows replaced by the rows above them."""
    pixels, rows = pixels.copy(), max(60, pixels.shape[0] // 12)
    pixels[-rows:] = pixels[-2 * rows:-rows]
    return pixels


@pytest.mark.parametrize("pixels, scale", [
    (lambda: _default_window(), 1.4062),
    (lambda: _default_full_screen((1366, 768), filtered=True), 1.3177),
    (lambda: _default_full_screen((800, 600)), 1.9467),
], ids=["1920x1080 window", "1366x768 full screen, filtered", "800x600 full screen"])
def test_the_badge_at_a_scale_ui_size_default_gives_is_found_and_nothing_is_read(pixels, scale):
    """The bound, `OTHER_SCALE`, set from the measurements in the item's spec."""
    pixels = pixels()
    score, at = status_bar.other_scale(pixels)
    assert score >= status_bar.OTHER_SCALE and round(at.scale, 4) == scale
    readings = analyse(pixels, [EXTENSION])
    assert {(r.value, r.reason) for r in readings.values()} == {(None, status_bar.ANOTHER_SCALE)}


@pytest.mark.parametrize("pixels", [
    lambda: _painted_over(frame_with("level-41").pixels),
    lambda: _painted_over(frame_with("level-41", 1920, 1080).pixels),
    lambda: np.zeros((1080, 1920, 3), np.uint8),
    lambda: _painted_over(_default_window()),
], ids=["1366x768 painted over", "1920x1080 painted over", "black", "Default painted over"])
def test_a_picture_without_the_bar_is_not_taken_for_another_scale(pixels):
    pixels = pixels()
    assert status_bar.other_scale(pixels)[0] < status_bar.OTHER_SCALE
    assert {r.reason for r in analyse(pixels, [EXTENSION]).values()} == {"display_mode_unknown"}


def _ideal_window(width, height):
    """UI Size Ideal in a window: the interface at its normal size, or exactly doubled from 1440 pixels tall."""
    if height < 1440:
        return frame_with("level-41", width, height).pixels
    return _doubled_pixels(frame_with("level-41", width // 2, height // 2).pixels)


def _doubled_pixels(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


def _with_title_bar(pixels, rows):
    """A browser's picture of a window: the title bar lies above the game."""
    return np.vstack([np.full((rows, pixels.shape[1], 3), 225, np.uint8), pixels])


ENLARGED = [(w, h) for w, h in status_bar.GAME_SIZES if h > 768 and h != 1536]  # at 1536 Default gives exactly 2


@pytest.mark.parametrize("rows", [1, 22, 28, 31, 32, 40, 48])
@pytest.mark.parametrize("size", ENLARGED, ids=lambda size: f"{size[0]}x{size[1]}")
def test_default_is_found_in_a_browser_s_picture_of_a_window_with_its_title_bar(size, rows):
    """Under a bar of 1 row the game stretched to the whole picture, 1 row in 1200 larger, fits as well, and wins on Windows. The player is told the same."""
    score, at = status_bar.other_scale(_with_title_bar(_default_window(*size), rows))
    assert score > 0.95 and at.scale == pytest.approx(size[1] / 768, rel=0.001)


@pytest.mark.parametrize("size, rows, dots", [((1920, 1080), 28, 1), ((1920, 1080), 28, 2), ((1920, 1200), 31, 1), ((2560, 1440), 32, 1)])
@pytest.mark.parametrize("sent", [chrome_like, lambda pixels: chrome_like(pixels, 1, 0, noise=2.0), windows_like], ids=["Chrome on a Mac", "a row off, with noise", "Chrome on Windows"])
def test_default_is_told_in_the_colours_a_browser_sends_also_from_a_retina_screen(size, rows, dots, sent):
    pixels = _with_title_bar(_default_window(*size), rows)
    readings = analyse(sent(pixels if dots == 1 else _doubled_pixels(pixels)), [EXTENSION], browser=True)
    assert {(r.value, r.reason) for r in readings.values()} == {(None, status_bar.ANOTHER_SCALE)}


@pytest.mark.parametrize("rows", [0, 28, 32])
@pytest.mark.parametrize("size", status_bar.GAME_SIZES, ids=lambda size: f"{size[0]}x{size[1]}")
def test_ideal_is_never_taken_for_another_scale(size, rows):
    """With the bar in sight, with something over a part of its badge, and with nothing of it in sight."""
    pixels, dots = _ideal_window(*size), 2 if size[1] >= 1440 else 1
    x, y = (size[0] - 1024 * dots) // 2 + 125 * dots, size[1] - 24 * dots
    touched = pixels.copy()
    touched[y + 11 * dots:y + 14 * dots, x - 9 * dots:x + 40 * dots] = (200, 120, 60)
    for shown in (pixels, touched, _painted_over(pixels)):
        shown = _with_title_bar(shown, rows) if rows else shown
        assert status_bar.ANOTHER_SCALE not in {r.reason for r in analyse(shown, [EXTENSION], browser=True).values()}


@pytest.mark.parametrize("size", [(800, 600), (1024, 768), (1280, 720), (1366, 768)], ids=lambda size: f"{size[0]}x{size[1]}")
@pytest.mark.parametrize("dots", [1, 2])
def test_no_other_scale_is_tried_in_a_window_where_default_reads(size, dots):
    """At 768 tall or less both settings draw the same picture, so the sentence would be wrong whatever covers the bar. A Mac's title bar is 28 rows high.
    One below 25 on a Retina screen gives the same size as a window of 2560 x 1440, so there the scale of that is tried."""
    for rows in range(1 if dots == 1 else 25, status_bar.TITLE_BAR + 1):
        assert status_bar.default_scales(dots * size[0], dots * (size[1] + rows)) == []


@pytest.mark.parametrize("screen", [(1440, 900), (1280, 800), (1280, 832), (1470, 956), (1512, 982), (1680, 1050), (1728, 1117), (1800, 1168), (2560, 1600), (2560, 1664),
                                    (2880, 1800), (2880, 1864), (3024, 1964), (3456, 2234), (3840, 2400), *status_bar.GAME_SIZES], ids=lambda size: f"{size[0]}x{size[1]}")
def test_a_whole_screen_is_not_taken_for_a_window_with_a_title_bar(screen):
    assert status_bar.titled_windows(*screen) == []


@pytest.mark.parametrize("resolution", [(w, h) for w, h in status_bar.GAME_SIZES if w <= 1920 and h <= 1200], ids=lambda size: f"{size[0]}x{size[1]}")
@pytest.mark.parametrize("screen", [(1920, 1243), (3840, 2486)], ids=lambda size: f"{size[0]}x{size[1]}")
def test_a_whole_screen_of_the_size_of_a_window_with_a_title_bar_is_tried_as_both(screen, resolution):
    """A 15-inch MacBook Air's screen at "More Space", and its Retina picture: as tall as a window of 1920 x 1200 with a title bar of 43 rows."""
    assert status_bar.titled_windows(*screen)
    assert status_bar.other_scale(_default_full_screen(resolution, screen))[0] > 0.95
    height, dots = screen[1], screen[0] // 1920
    ideal = _with_title_bar(_ideal_window(1920 * dots, 1200 * dots), height - 1200 * dots)
    assert status_bar.other_scale(ideal)[0] < status_bar.OTHER_SCALE


def test_the_filtered_badge_is_drawn_as_the_filter_draws_it():
    """Drawn plain it would pass the bound too in this clean picture, with a little less to spare (0.976 for 0.979)."""
    pixels = _default_full_screen((1366, 768), filtered=True)
    at = status_bar.other_scale(pixels)[1]
    x, y = round(at.x), round(at.y)

    def score(filtered):
        drawn = status_bar.drawn_badge(round(at.scale, 4), filtered)
        part = pixels[y - 4:y + drawn.shape[0] + 4, x - 4:x + drawn.shape[1] + 4]
        return cv2.minMaxLoc(cv2.matchTemplate(part, drawn, cv2.TM_CCOEFF_NORMED))[1]

    assert status_bar.other_scale(pixels)[0] == pytest.approx(score(True)) and score(True) > score(False) + 0.002


@pytest.mark.parametrize("size", [(2560, 1440), (2732, 1536)], ids=lambda size: f"{size[0]}x{size[1]}")
def test_the_doubled_interface_is_no_other_scale(size):
    """The status bar looks at the picture before it is halved. There Ideal's doubled badge would fit the scale 2, which 1280 x 720 in full screen or a
    window 1536 tall gives under Default, and the player would be told to try the setting that is on."""
    pixels = _ideal_window(*size)
    assert StatusBar().locate(pixels).reason == "display_mode_unknown"
    assert not [one.scale for one in status_bar.default_scales(*size) if abs(one.scale - 2) < 0.01 or abs(one.scale - 1) < 0.01]


def _readings(reason="", value=None):
    return {"level": Reading(value, reason), "exp": Reading(None if reason else 5, reason)}


def test_the_setting_is_called_unsupported_from_the_20th_picture_at_another_scale():
    count, pixels = status_bar.DisplayModeCount(), np.zeros((1080, 1920, 3), np.uint8)
    seen = [count.seen(_readings(status_bar.ANOTHER_SCALE), pixels) for _ in range(19)]
    assert {r.reason for one in seen for r in one.readings.values()} == {"display_mode_unknown"} and not any(one.began for one in seen)
    nothing = count.seen(_readings("display_mode_unknown"), pixels)  # neither adds nor clears
    assert nothing.readings["level"].reason == "display_mode_unknown" and not nothing.began and not nothing.ended
    twentieth = count.seen(_readings(status_bar.ANOTHER_SCALE), pixels)
    assert {r.reason for r in twentieth.readings.values()} == {"unsupported_display_mode"}
    assert twentieth.began == "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options."
    assert 1.4062 in twentieth.scales
    after = count.seen(_readings(status_bar.ANOTHER_SCALE), pixels)
    assert after.readings["level"].reason == "unsupported_display_mode" and not after.began  # said once
    read_again = count.seen(_readings("", 41), pixels)
    assert read_again.ended == twentieth.began and read_again.readings["level"].value == 41
    assert count.seen(_readings(status_bar.ANOTHER_SCALE), pixels).readings["level"].reason == "display_mode_unknown"  # counted again


@pytest.mark.parametrize("clearing", ["bar read", "covered", "new size"])
def test_the_count_starts_again_when_the_bar_shows_at_its_normal_size_or_the_size_changes(clearing):
    count, pixels = status_bar.DisplayModeCount(), np.zeros((1080, 1920, 3), np.uint8)
    for _ in range(19):
        count.seen(_readings(status_bar.ANOTHER_SCALE), pixels)
    if clearing == "new size":
        pixels = np.zeros((1200, 1920, 3), np.uint8)
    else:
        count.seen(_readings("covered") if clearing == "covered" else _readings("", 41), pixels)
    assert count.seen(_readings(status_bar.ANOTHER_SCALE), pixels).readings["level"].reason == "display_mode_unknown"


def test_readings_without_a_status_bar_pass_unchanged():
    readings = {"inventory": Reading.none("not_open")}
    assert status_bar.DisplayModeCount().seen(readings, np.zeros((10, 10, 3), np.uint8)).readings == readings


def test_read_starts_counting_again_when_the_window_goes():
    from leafpeek.engine.inputs import Observation
    from leafpeek.platform.base import CaptureReason
    out = io.StringIO()
    show, pixels = read._show(out), _default_window()
    for n in range(20):
        show(Observation(n / 4, None, pixels, None), 0.0, "crossover")
    show(Observation(6.0, None, None, CaptureReason.WINDOW_GONE), 0.0, "crossover")
    show(Observation(7.0, None, pixels, None), 0.0, "crossover")
    assert out.getvalue().splitlines()[-1].endswith("no status bar found: it may be covered, or the game is not showing it")
