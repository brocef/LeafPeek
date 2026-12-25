"""The tool that measures how the scroll bar is read says the truth, tells nothing else of a picture, and writes nothing into a repository."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from parts_pictures import SHOP_AT, WITH_A_PLAYER_SHOP, paste, scene
from shop_bar import bar, under

from leafpeek.builtin import player_shop

TOOL = Path(__file__).resolve().parents[1] / "tools/measure_shop_bar.py"
AT = (SHOP_AT[0] + player_shop.TRACK[0], SHOP_AT[1] + player_shop.ARROWS[0])


def run(*arguments):
    done = subprocess.run([sys.executable, str(TOOL), *map(str, arguments), "--at-once", "2"], capture_output=True, encoding="utf-8", timeout=120)
    return done.returncode, done.stdout, done.stderr


@pytest.fixture
def folder(tmp_path):
    """A plain bar, two pictures of the same bar under a box, one with a solid cover, one without a shop, and a damaged one, at different depths."""
    shop = scene(WITH_A_PLAYER_SHOP)
    solid = bar(93)
    solid[90:140] = (30, 60, 90)
    for name, drawn in (("plain", bar(62)), ("deep/er/boxed", under(bar(62), 91)), ("deep/boxed again", under(bar(62), 91)), ("deep/solid", solid)):
        pixels = shop.copy()
        paste(pixels, drawn, AT)
        path = tmp_path / "piece 1" / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(cv2.imencode(".png", pixels)[1].tobytes())
    (tmp_path / "piece 1/none.png").write_bytes(cv2.imencode(".png", np.full((200, 300, 3), 90, np.uint8))[1].tobytes())
    (tmp_path / "piece 1/damaged.png").write_bytes(b"\x89PNG and nothing more")
    return tmp_path / "piece 1"


def test_it_counts_what_each_rule_reads_and_names_what_differs(folder, tmp_path):
    truth = tmp_path / "truth.json"
    truth.write_text(json.dumps({"plain.png": 62, "boxed.png": 62, "solid.png": 93}), encoding="utf-8")
    code, said, _ = run(folder, "--font-set", "crossover", "--list", "--truth", truth)
    assert "6 pictures, 1 damaged, 1 without a shop, 0 with a shop cut off at an edge. Bars 4: read by the quick rule 1, by both 3, stay unread 1, read by the quick rule and changed 0" in said
    assert [line.split(maxsplit=1)[1] for line in said.splitlines() if " -> " in line] == ["deep/boxed again.png: None -> 62", "deep/er/boxed.png: None -> 62"]
    assert "of 3 known places 0 are read otherwise" in said and code == 0
    truth.write_text(json.dumps({"boxed.png": 93}), encoding="utf-8")
    code, said, _ = run(folder, "--font-set", "crossover", "--truth", truth)
    assert code == 1 and "boxed.png: 62, truly 93" in said


def test_same_bars_once_folders_left_out_and_crops_of_the_bar_alone(folder, tmp_path):
    code, said, _ = run(folder, folder / "deep", "--font-set", "crossover", "--once", "--list", "--crops", tmp_path / "look")
    assert code == 0 and "Bars 3: read by the quick rule 1, by both 2" in said
    crop, = (tmp_path / "look").iterdir()
    assert crop.name == "0001-boxed again-None-to-62.png" and cv2.imread(str(crop)).shape == (3 * 239, 2 * 3 * 37, 3)
    code, said, _ = run(folder, "--font-set", "crossover", "--leave-out", folder / "deep")
    assert code == 0 and "3 pictures" in said and "Bars 1:" in said


def test_it_writes_no_crop_into_a_repository(folder, tmp_path):
    (tmp_path / "repository/.git").mkdir(parents=True)
    code, _, said = run(folder, "--crops", tmp_path / "repository/look")
    assert code == 1 and "inside a repository" in said and not (tmp_path / "repository/look").exists()


def test_made_up_bars_have_no_wrong_place():
    code, said, _ = run("--made", 240)
    assert code == 0 and len(said.splitlines()) == 4 and all(line.endswith("wrong 0") for line in said.splitlines())
