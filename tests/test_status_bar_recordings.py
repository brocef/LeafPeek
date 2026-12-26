"""The status bar readers on real recordings (private tests: they need the recordings, and are skipped without them).

BUILDING lists the frames the templates were built from. Every other labelled frame is checked.
"""

from __future__ import annotations

import time

import cv2
import numpy as np
import pytest

from leafpeek.builtin.status_bar import ANOTHER_SCALE, EXTENSION, StatusBar
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data, labels

SHARP, SMOKE = "m0-p2-1366-sharp-2026-12-03", "m0-smoke-2026-12-01"
BUILDING = {(SHARP, "000001"), (SHARP, "000325"), (SMOKE, "000001"), (SMOKE, "000013"), (SMOKE, "000020")}
RECORDINGS = (SHARP, SMOKE, "m0-p2-sizes-2026-12-03", "m0-p2-dell-2026-12-03", "m0-p2-dell-2-2026-12-03", "m0-p2-settings-2026-12-03")


def picture(recording, frame):
    return cv2.imread(str(data.recording_path(recording) / "frames" / f"{frame}.png"))


def checking():
    found = []
    for recording in RECORDINGS:
        path = data.recording_path(recording)
        for file, label in (labels.read(path) if path.exists() else {}).items():
            frame = file.removeprefix("frames/").removesuffix(".png")
            if (recording, frame) not in BUILDING and label["values"]:
                found.append((recording, frame, with_folded(label["values"])))
    return found


def with_folded(values):
    """The labels, with the name as `character_name_folded` gives it (every capital I written as a lowercase l)."""
    if "character_name" not in values:
        return values
    name = values["character_name"]
    return {**values, "character_name_folded": None if name is None else name.replace("I", "l")}


FRAMES = checking()
pytestmark = [pytest.mark.owner_data, pytest.mark.skipif(not FRAMES, reason="needs the project owner's recordings")]  # reads the owner's recordings


def test_no_value_is_wrong_and_95_percent_are_read():
    read, total = {}, {}
    for recording, frame, values in FRAMES:
        readings = analyse(picture(recording, frame), [EXTENSION])
        for name, expected in values.items():
            got = readings[name]
            assert got.value in (None, expected), f"{recording}:{frame} {name} is {expected}, read as {got.value}"
            total[name] = total.get(name, 0) + 1
            read[name] = read.get(name, 0) + (got.value is not None)
    short = {name: f"{read[name]} of {total[name]}" for name in total if read[name] < 0.95 * total[name]}
    assert not short


def test_nothing_is_read_wrongly_when_part_of_the_status_bar_is_covered():
    for recording, frame, values in (FRAMES[0], FRAMES[-1]):
        pixels = picture(recording, frame)
        place = StatusBar().locate(pixels)
        for colour in ((224, 224, 224), (60, 50, 45), (255, 255, 255)):
            for x in range(place.x, place.x + 560, 3):
                for width in (4, 9, 30, 120):
                    covered = pixels.copy()
                    covered[place.y - 10:place.y + 24, x:x + width] = colour
                    for name, got in analyse(covered, [EXTENSION]).items():
                        assert got.value in (None, values[name]), f"{name} read as {got.value} with {width} pixels covered at {x - place.x}"


@pytest.mark.parametrize("recording, frame", [("m0-p2-sizes-2026-12-03", "000147"), ("m0-p2-sizes-2026-12-03", "000190"),
                                              ("m0-p2-dell-2-2026-12-03", "000690"), ("m0-p2-dell-2-2026-12-03", "000720")])
def test_an_enlarged_interface_is_found_at_another_scale(recording, frame):
    """One picture says only that the bar is drawn at another scale; `DisplayModeCount` calls the setting unsupported after 20."""
    readings = analyse(picture(recording, frame), [EXTENSION])
    assert {(r.value, r.reason) for r in readings.values()} == {(None, ANOTHER_SCALE)}


@pytest.mark.timing
def test_one_frame_takes_less_than_50_ms():
    pixels = picture(*FRAMES[0][:2])
    times = []
    for _ in range(20):
        start = time.perf_counter()
        analyse(pixels, [EXTENSION])
        times.append(time.perf_counter() - start)
    assert np.median(times) < 0.05


@pytest.mark.parametrize("recording,frame", sorted(BUILDING))
def test_the_frames_the_templates_were_built_from_are_inked_as_before(recording, frame):
    """The templates were made from these frames with the colour rules; the brightness rules must find the same ink in them."""
    from test_status_bar import same_ink
    assert same_ink(picture(recording, frame))


LEVEL_45 = "auto-new-level-digit-20261206-003202"  # the level-up from 44 to 45; frame 000073 gave the "5" (build-templates --levels-only)


@pytest.mark.skipif(not data.recording_path(LEVEL_45).exists(), reason=f"needs the recording {LEVEL_45}")
def test_the_level_reads_44_then_45_through_the_level_up():
    levels, away = [], []
    for path in sorted((data.recording_path(LEVEL_45) / "frames").glob("*.png")):
        reading = analyse(cv2.imread(str(path)), [EXTENSION])["level"]
        if reading.reason:
            away.append((path.stem, reading.reason))
        else:
            levels.append(reading.value)
    assert away == [(f"0000{n}", "display_mode_unknown") for n in (63, 64, 65)]  # 3 frames during the level-up where the bar is not found
    assert levels == sorted(levels) and set(levels) == {44, 45} and levels.count(45) >= 50


LEVEL_46 = "auto-new-level-digit-20261207-101548"  # the level-up from 45 to 46; frame 000073 gave the "6" (build-templates --levels-only)


@pytest.mark.skipif(not data.recording_path(LEVEL_46).exists(), reason=f"needs the recording {LEVEL_46}")
def test_the_level_reads_45_then_46_through_the_level_up():
    levels = [analyse(cv2.imread(str(path)), [EXTENSION])["level"].value for path in sorted((data.recording_path(LEVEL_46) / "frames").glob("*.png"))]
    assert levels == sorted(levels) and set(levels) == {45, 46} and levels.count(46) >= 60


LEVEL_49 = ("auto-new-level-digit-20261216-130102", "auto-new-level-digit-20261216-130519")  # level 49; frames 000099 and 000081 gave the "9"


@pytest.mark.skipif(not all(data.recording_path(name).exists() for name in LEVEL_49), reason=f"needs the recordings {LEVEL_49}")
def test_the_level_reads_49_in_every_frame_that_shows_the_bar():
    def read_all(name):
        found = {}
        for path in sorted((data.recording_path(name) / "frames").glob("*.png")):
            reading = analyse(cv2.imread(str(path)), [EXTENSION])["level"]
            found[path.stem] = (reading.value, reading.reason)
        return found

    first, second = (read_all(name) for name in LEVEL_49)
    away = [f"{n:06d}" for n in range(1, 21)]  # the first 20 frames of the first recording, where the bar is not found
    assert first == {f"{n:06d}": (None, "display_mode_unknown") if f"{n:06d}" in away else (49, "") for n in range(1, 100)}
    assert second == {f"{n:06d}": (49, "") for n in range(1, 82)}
