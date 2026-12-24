"""The README's pictures (docs/screenshots/README.md), and the made window that `tools/readme_pictures.py` makes them from."""

from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import readme_pictures as made  # noqa: E402

ON_GITHUB = "https://raw.githubusercontent.com/brocef/LeafPeek/main/"


def test_each_picture_in_the_readme_is_there_and_says_what_it_shows():
    shown = re.findall(r"<img\b[^>]*>", (ROOT / "README.md").read_text(encoding="utf-8"))
    assert shown
    for one in shown:
        given = dict(re.findall(r'(\w+)="([^"]*)"', one))
        assert given.get("alt"), one
        assert (ROOT / given["src"].removeprefix(ON_GITHUB)).is_file(), one


def test_no_picture_is_too_large_or_forgotten():
    pictures = {file.stem: file.stat().st_size for file in made.TO.glob("*.png")}
    assert set(pictures) <= set(made.PICTURES)  # one that the script no longer makes would grow old
    assert all(size <= made.LARGEST for size in pictures.values()), pictures


def test_the_made_window_is_read_whole_and_only_invented_names_are_kept(tmp_path):
    shown = made.Shown(tmp_path)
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
    assert f"{made.SELLER}'s shop: 2 good deals, 2 bad deals" in texts
    assert re.search(r"EXP gained +6,900'.*mesos +2,760'.*15 × Leather", str(plugins["progression_tracker"]["panel"]))
    with sqlite3.connect(tmp_path / "plugin-data" / "market_analyzer" / "scans.sqlite3") as kept:
        found = {row[0] for row in kept.execute("select seller from visits")}
    kept.close()
    assert found == {*made.SELLERS, made.SELLER}
