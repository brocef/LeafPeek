"""The README's pictures (docs/screenshots/README.md), and the made window that `tools/readme_pictures.py` makes them from."""

from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import readme_game  # noqa: E402
import readme_pictures as made  # noqa: E402

ON_GITHUB = "https://raw.githubusercontent.com/brocef/LeafPeek/main/"


def test_each_picture_in_the_readme_is_there_and_says_what_it_shows():
    shown = re.findall(r"<img\b[^>]*>", (ROOT / "README.md").read_text(encoding="utf-8"))
    assert shown
    for one in shown:
        given = dict(re.findall(r'(\w+)="([^"]*)"', one))
        assert given.get("alt"), one
        assert (ROOT / given["src"].removeprefix(ON_GITHUB)).is_file(), one


def test_the_folder_holds_the_readme_s_pictures_alone_and_none_is_too_large():
    pictures = {file.stem: file.stat().st_size for file in made.TO.glob("*.png")}
    shown = re.findall(rf'src="{re.escape(ON_GITHUB)}docs/screenshots/(.+?)\.png"', (ROOT / "README.md").read_text(encoding="utf-8"))
    assert set(pictures) == set(shown) == set(made.IN_README) <= set(made.PICTURES)
    assert all(size <= made.largest(name) for name, size in pictures.items()), pictures


def test_the_made_window_is_read_whole_and_only_invented_names_are_kept(tmp_path):
    shown = made.Made(tmp_path)
    try:
        view = shown.view
    finally:
        shown.close()
    assert {name: one["value"] for name, one in view["values"].items()} == {
        "level": 41, "exp": 108_300, "exp_percent": 33.4, "hp": 1200, "hp_max": 1500, "mp": 640, "mp_max": 800, "job": made.JOB, "map": "Kerning City",
        "character_name": made.CHARACTER, "character_name_folded": made.CHARACTER}
    plugins = {plugin["name"]: plugin for plugin in view["plugins"]}
    assert not any(plugin["problem"] for plugin in plugins.values())
    texts = str(plugins["market_analyzer"]["panel"])
    assert f"{made.SELLER}'s shop: 2 good and 2 bad deals" in texts
    assert re.search(r"EXP gained +6,900'.*mesos +2,760'.*15 × Leather", str(plugins["progression_tracker"]["panel"]))
    with sqlite3.connect(tmp_path / "plugin-data" / "market_analyzer" / "scans.sqlite3") as kept:
        found = {row[0] for row in kept.execute("select seller from visits")}
    kept.close()
    assert found == {*made.SELLERS, made.SELLER}


@pytest.mark.parametrize("name", readme_game.SCENES)
def test_what_a_picture_of_the_game_covers_is_full_black_and_the_rest_is_kept(name, monkeypatch):
    scene = readme_game.SCENES[name]
    frame = np.full((768, 1366, 3), 200, np.uint8)
    monkeypatch.setattr(readme_game, "_picture", lambda scene, number: frame.copy())  # in the place of the stored one
    done = readme_game.covered(scene)
    kept = np.ones(frame.shape[:2], bool)
    assert scene.cover
    for left, top, right, bottom in scene.cover:
        assert 0 <= left < right <= 1366 and 0 <= top < bottom <= 768
        kept[top:bottom, left:right] = False
    assert not done[~kept].any()
    assert (done[kept] == 200).all()


def test_a_picture_of_the_game_says_which_recording_is_missing(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    monkeypatch.setenv("TZ", "UTC")  # as the tool sets it, so that it is taken back after the test
    monkeypatch.setattr(sys, "argv", ["readme_pictures.py", "overlay", "--to", str(tmp_path / "to")])
    with pytest.raises(SystemExit) as end:
        made.main()
    assert readme_game.SCENES["overlay"].recording in str(end.value)
    assert not (tmp_path / "to").exists()


def test_a_saved_picture_holds_nothing_but_the_picture(tmp_path):
    file = tmp_path / "overview.png"
    made.save(file, np.zeros((4, 4, 3), np.uint8))
    data, at, parts = file.read_bytes(), 8, []
    while at < len(data):
        parts.append(data[at + 4:at + 8])
        at += 12 + int.from_bytes(data[at:at + 4])
    assert set(parts) == {b"IHDR", b"IDAT", b"IEND"}
