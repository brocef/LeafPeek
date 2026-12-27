"""The EXP, meso and item messages read from a browser's pictures: the measuring tool on made pictures, and the owner's 240
pictures kept from the share on 2026-12-18 (skipped without them; the work item on gain messages from a browser's pictures)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from chrome_like import chrome_like
from conftest import owner_data_folder
from leafpeek import extend
from leafpeek.frames import data
from test_gain_messages import AREA, WHITE, YELLOW, write
from test_status_bar import frame_with

TOOL = Path(__file__).parents[1] / "tools" / "measure_browser_gains.py"
KEPT = owner_data_folder(data.leafpeek_folder()) / "debug/2026-12-18-browser-gain-frames"

# Every item line read on the 240 pictures (picture, place, name, count), each checked by eye against the crops (implement round 1).
CHECKED = {
    ("000965", 0, "Red Potion", 1), ("000967", 1, "Delicious Snow...", 1), ("000976", 2, "Green Mushroo...", 1),
    ("000979", 0, "Lupin's Banana", 1), ("000981", 0, "Orange Potion", 1), ("000982", 0, "Green Mushroo...", 1),
    ("000983", 0, "Lupin's Banana", 1), ("000990", 3, "Green Mushroo...", 1), ("001001", 0, "Green Mushroo...", 1),
    ("001017", 0, "Green Mushroo...", 1), ("001031", 5, "Green Mushroo...", 1), ("001035", 0, "Green Mushroo...", 1),
    ("001037", 1, "Green Mushroo...", 1), ("001038", 0, "Green Mushroo...", 1), ("001039", 0, "Green Mushroo...", 1),
    ("001045", 0, "Lupin's Banana", 1), ("001050", 0, "Green Mushroo...", 1), ("001054", 0, "Delicious Snow...", 1),
    ("001067", 3, "Lupin's Banana", 1), ("001069", 1, "Lupin's Banana", 1), ("001076", 2, "Lupin's Banana", 1),
    ("001077", 2, "Green Mushroo...", 1), ("001081", 2, "Lupin's Banana", 1), ("001085", 3, "Green Mushroo...", 1),
    ("001089", 3, "Green Mushroo...", 1), ("001090", 0, "Lupin's Banana", 1), ("001102", 0, "Red Potion", 1),
    ("001105", 2, "Lupin's Banana", 1), ("001108", 5, "Green Mushroo...", 1), ("001113", 2, "Lupin's Banana", 1),
    ("001128", 3, "Red Potion", 1), ("001134", 1, "Delicious Snow...", 1), ("001139", 0, "Lupin Doll", 1),
    ("001143", 0, "Lupin's Banana", 1), ("001146", 2, "Lupin's Banana", 1), ("001151", 1, "Green Mushroo...", 1),
    ("001164", 0, "Lupin's Banana", 1), ("001170", 0, "Lupin's Banana", 1), ("001171", 2, "Lupin's Banana", 1),
    ("001172", 2, "Green Mushroo...", 1), ("001185", 0, "Lupin's Banana", 1), ("001191", 1, "Green Mushroo...", 1),
    ("001192", 1, "Lupin's Banana", 1), ("001196", 2, "Green Mushroo...", 1), ("001197", 0, "Lupin's Banana", 1),
}
# The 44 item lines a person reads there at line brightness 160 or more (picture, place).
SEEN = {(p, n) for p, n, _, _ in CHECKED if (p, n) not in {("001076", 2), ("001085", 3), ("001105", 2), ("001108", 5), ("001172", 2)}} | {
    ("001011", 3), ("001013", 2), ("001038", 1), ("001038", 3)}


def tool():
    if "measure_browser_gains" not in sys.modules:  # its dataclasses need it to be known by name
        spec = importlib.util.spec_from_file_location("measure_browser_gains", TOOL)
        sys.modules[spec.name] = module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return sys.modules["measure_browser_gains"]


def shared_picture(text, colour, seed):
    """A 1366 x 768 game picture with one message, at the interface's double size, as a browser shares it."""
    pixels = frame_with("level-41").pixels.copy()
    x, y = 1366 - 6 - AREA.width, 768 - 24 + AREA.y
    token = extend._FONT_SET.set("windows")  # the tool reads with the windows letters, as Windows draws them
    try:
        pixels[y:y + AREA.height, x:x + AREA.width] = write(pixels[y:y + AREA.height, x:x + AREA.width], 0, text, colour, 0.95)
    finally:
        extend._FONT_SET.reset(token)
    return chrome_like(np.repeat(np.repeat(pixels, 2, 0), 2, 1), noise=1.0, seed=seed)


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_tool_reads_kept_pictures_and_writes_only_where_it_is_told(tmp_path):
    kept, out = tmp_path / "kept", tmp_path / "out"
    kept.mkdir()
    out.mkdir()
    texts = [("You received EXP (+18)", YELLOW), ("You have gained mesos (+79)", YELLOW), ("Orange Potion x2 earned. (Use)", WHITE)]
    for number, (text, colour) in enumerate(texts, 1):
        cv2.imwrite(str(kept / f"{number:06d}.png"), shared_picture(text, colour, number))
    (kept / "pictures.json").write_text(json.dumps([{"number": n, "at": 1.1 * n} for n in (1, 2, 3)]), encoding="utf-8")
    before = sorted(kept.iterdir())
    measured = tool().measure(kept, out)
    reads = {(r["picture"], r["place"]): r["read"] for r in measured.rows if r["read"]}
    assert reads == {("000001", 0): ["exp", 18, "", ""], ("000002", 0): ["mesos", 79, "", ""], ("000003", 0): ["item", 2, "Orange Potion", "Use"]}
    assert measured.told["items"] == 2 and measured.told["mesos"] == 79
    assert sorted(kept.iterdir()) == before and [p.name for p in out.iterdir()] == ["gain-reads.json"]


@pytest.fixture(scope="module")
def measured():
    if len(list(KEPT.glob("0*.png"))) != 240:
        pytest.skip("needs the owner's 240 pictures kept from the share on 2026-12-18")
    return tool().measure(KEPT)


@pytest.mark.owner_data  # reads the owner's recordings
def test_most_exp_and_meso_lines_are_read_and_the_pairs_agree(measured):
    """Criterion 1: 642 of the lines were read when the rule was measured."""
    kinds = [r["read"][0] for r in measured.rows if r["read"]]
    assert sum(kind in ("exp", "party_exp", "mesos") for kind in kinds) >= 600
    party = {}
    for exp, bonus in measured.exp_pairs():
        assert party.setdefault(exp, bonus) == bonus  # one monster's EXP always comes with the same party bonus


@pytest.mark.owner_data  # reads the owner's recordings
def test_item_lines_are_read_and_none_wrongly(measured):
    """Criterion 1: every item read is one checked by eye, and at least 34 of the 44 a person reads are read (40 are)."""
    items = set(measured.items())
    assert items <= CHECKED
    assert len({(p, n) for p, n, _, _ in items} & SEEN) >= 34


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_helper_tells_half_the_exp_and_the_items(measured):
    """Criterion 2."""
    assert 0.5 * measured.exp_rise <= measured.told["exp"] <= measured.exp_rise
    assert measured.told["items"] >= 30
