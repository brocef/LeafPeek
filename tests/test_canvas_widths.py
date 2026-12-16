"""The same text measures about the same width on the Mac and on Windows (overlay canvases item, criterion 8), and the sample
sheet runs on the system at hand. On Windows the fixed-width face is held to the Mac's within 10%, and the system face, which
is narrower there, to a band that catches a wrong unit or scale. The Mac's widths are kept in tests/data/canvas-widths.json,
written on the Mac by
`python -m leafpeek.devtools.canvas_sample <sheet.png> --widths tests/data/canvas-widths.json`; Windows checks its own against them."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from leafpeek.devtools import canvas_sample

KEPT = Path(__file__).parent / "data" / "canvas-widths.json"
AGAIN = "python -m leafpeek.devtools.canvas_sample sheet.png --widths tests/data/canvas-widths.json"


def kept() -> dict:
    return json.loads(KEPT.read_text(encoding="utf-8"))


def test_the_kept_file_holds_the_mac_s_widths_of_every_text_in_every_step():
    found = kept()
    assert found["measured on"] == "mac"
    assert set(found["steps"]) == set(canvas_sample.WIDTH_STEPS) == {"body", "label", "chip", "title", "mono"}
    for step in found["steps"].values():
        assert set(step["widths"]) == set(canvas_sample.WIDTH_TEXTS) and all(width > 0 for width in step["widths"].values())


def compare(bound: float) -> list[str]:
    now, before = canvas_sample.widths()["steps"], kept()["steps"]
    return [f"{name} {words!r}: {now[name]['widths'][words]} here, {width} on the Mac" for name, step in before.items()
            for words, width in step["widths"].items() if abs(now[name]["widths"][words] / width - 1) > bound]


@pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")
def test_the_mac_s_widths_are_still_those_kept():
    """Within 3%: a macOS update can change its fonts. If it did, write the file again on the Mac with the command below."""
    wrong = compare(0.03)
    assert not wrong, f"the Mac's widths changed; if macOS's fonts changed, run `{AGAIN}` on the Mac: {wrong}"


SYSTEM_BAND = (0.77, 1.05)  # each system-face sample's width over the Mac's, on Windows
SYSTEM_MEAN = (0.83, 0.95)  # all of them together


def ratios(face: str) -> dict[str, float]:
    """Each sample of the steps in `face`: this system's width over the Mac's."""
    now, before = canvas_sample.widths()["steps"], kept()["steps"]
    return {f"{name} {words!r}": now[name]["widths"][words] / width for name, step in before.items() if step["face"] == face
            for words, width in step["widths"].items()}


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_windows_fixed_width_text_is_within_a_tenth_of_the_mac_s():
    wrong = {sample: round(r, 3) for sample, r in ratios("mono").items() if abs(r - 1) > 0.10}
    assert not wrong, f"more than 10% from the Mac's widths: {wrong}"


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_windows_system_face_text_is_as_much_narrower_than_the_mac_s_as_segoe_ui_is():
    """Segoe UI is narrower than the Mac's system font (SF Pro) at the same size: measured on Windows, its samples are 0.79 to
    0.95 of the Mac's, 0.88 on average, digits the narrowest (the Mac's are monospaced and wide). That is how Windows looks, and
    text cannot spill, since chips, buttons and cards are sized from the measured width. What this catches is a wrong unit or
    scale, which would move every sample together (to about 0.75 or 1.33): each must lie in SYSTEM_BAND, their mean in
    SYSTEM_MEAN."""
    found = ratios("system")
    assert set(name.split()[0] for name in found) == {"body", "label", "chip", "title"}
    wrong = {sample: round(r, 3) for sample, r in found.items() if not SYSTEM_BAND[0] <= r <= SYSTEM_BAND[1]}
    assert not wrong, f"outside {SYSTEM_BAND} of the Mac's widths: {wrong}"
    mean = sum(found.values()) / len(found)
    assert SYSTEM_MEAN[0] <= mean <= SYSTEM_MEAN[1], f"on average {mean:.3f} of the Mac's widths, outside {SYSTEM_MEAN}"


@pytest.mark.skipif(sys.platform not in ("darwin", "win32"), reason="needs the Mac's or Windows' canvas")
def test_the_sample_sheet_is_drawn_over_a_dark_and_a_light_ground(tmp_path):
    import cv2

    assert canvas_sample.main([str(tmp_path / "sheet.png"), "--scale", "1.5", "--widths", str(tmp_path / "widths.json")]) == 0
    sheet = cv2.imread(str(tmp_path / "sheet.png"), cv2.IMREAD_UNCHANGED)
    assert sheet.shape[:2] == (round(canvas_sample.HEIGHT * 1.5), round(2 * canvas_sample.COLUMN * 1.5))
    left, right = sheet[:, : sheet.shape[1] // 2, :3], sheet[:, sheet.shape[1] // 2:, :3]
    assert left.mean() < 80 < 160 < right.mean()  # dark, then light
    assert len({tuple(p) for p in left.reshape(-1, 3)[::7]}) > 20  # something is drawn on it
    from leafpeek.platform import system_name
    assert json.loads((tmp_path / "widths.json").read_text(encoding="utf-8"))["measured on"] == system_name()
