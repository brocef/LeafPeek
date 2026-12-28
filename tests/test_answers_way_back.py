"""The way back: version 0.3 opens a data folder that the version in Rust used, and nothing in it is lost, moved aside or begun anew (the epic's criterion 6). One folder is
used by Python, then by the program `leafpeek` in Rust, and then by Python again, each as `leafpeek host-process` with its plugins.

That both read and write one database of prices, also at the same time, is played in rust/books/market-together.jsonl.gz."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import cv2
import pytest

import test_host_process
from test_host_process import Running, buttons, end, tracker
from test_status_bar import frame_with

from leafpeek import platform

ROOT = Path(__file__).parents[1]
RUST = ROOT / "rust" / "target" / "debug" / ("leafpeek.exe" if sys.platform == "win32" else "leafpeek")


class Used:
    """The process on one folder. It ends in order, as when the player shuts LeafPeek down."""

    def __init__(self, folder, monkeypatch, rust):
        def started(folder, stderr, more):
            return platform.processes().start([str(RUST), "host-process", str(folder / "player"), *more], stdin=-1, stdout=-1, stderr=stderr,
                                              env={**os.environ, "LEAFPEEK_DATA": str(folder / "data")}, stoppable=True)

        with monkeypatch.context() as patched:
            if rust:
                patched.setattr(test_host_process, "start", started)
            self.running = Running(folder)

    def __enter__(self):
        return self

    def __exit__(self, wrong, *_):
        if wrong is None:
            self.running.program.stdin.close()
            assert self.running.program.wait(20) == 0
        end(self.running.program)

    def reads(self, name, true):
        """Hands in this picture until the view is as wanted, and gives the view."""
        picture = cv2.imencode(".png", frame_with(name).pixels)[1].tobytes()

        def wanted(view):
            self.running.send(b"P", picture)
            return true(view)

        self.running.send(b"P", picture)
        return self.running.wait_for(b"V", wanted, 30)

    def click(self, name):
        self.running.send(b"M", {"type": "click", "plugin": "progression_tracker", "id": name})

    def sets(self, owner, name, value):
        self.running.send(b"M", {"type": "setting", "owner": owner, "name": name, "value": value})
        self.running.wait_for(b"V", lambda view: settings(view, owner)[name] == value)


def settings(view, owner):
    return view["settings"] if owner == "core" else next(one for one in view["plugins"] if one["name"] == owner)["settings"]


def sessions(player):
    return [json.loads(line) for line in (player / "plugin-data/progression_tracker/sessions.jsonl").read_text(encoding="utf-8").splitlines()]


def play(used):
    """One whole session."""
    used.reads("level-41", lambda view: "Start session" in buttons(view))
    used.click("Start session")
    used.reads("level-41", lambda view: buttons(view)[:2] == ["Pause", "End"])
    used.click("End")
    used.reads("level-41", lambda view: "Start session" in buttons(view))


@pytest.mark.skipif(not RUST.exists(), reason="the Rust program is not built: cargo build -p leafpeek")
def test_a_folder_that_rust_used_opens_in_python_with_all_that_is_in_it(tmp_path, monkeypatch):
    player = tmp_path / "player"
    with Used(tmp_path, monkeypatch, rust=False) as first:
        play(first)
        first.sets("progression_tracker", "away_after_minutes", 9)
        first.sets("market_analyzer", "good_deal_percent", -25)
    before = sessions(player)
    assert len(before) == 1

    with Used(tmp_path, monkeypatch, rust=True) as rust:
        view = rust.reads("level-41", lambda view: "Start session" in buttons(view))
        assert settings(view, "progression_tracker")["away_after_minutes"] == 9 and settings(view, "market_analyzer")["good_deal_percent"] == -25
        play(rust)
        rust.sets("core", "font_set", "crossover")
        rust.sets("market_analyzer", "good_deal_percent", -30)
        rust.click("Start session")  # still under way when it is shut down
        rust.reads("level-41", lambda view: buttons(view)[:2] == ["Pause", "End"])
        rust.click("Pause")
        rust.reads("level-41", lambda view: buttons(view)[:2] == ["Resume", "End"])
    kept = sessions(player)
    assert kept[0] == before[0] and len(kept) == 2 and list(kept[1]) == list(kept[0]), "the same fields in the same order"
    under_way = json.loads((player / "plugin-data/progression_tracker/current.json").read_text(encoding="utf-8"))
    log = player / "logs" / "core.log"
    read_before = len(log.read_text(encoding="utf-8").splitlines())

    with Used(tmp_path, monkeypatch, rust=False) as again:
        view = again.reads("level-41", lambda view: buttons(view)[:2] == ["Resume", "End"])
        core, own, market = (settings(view, owner) for owner in ("core", "progression_tracker", "market_analyzer"))
        assert (core["font_set"], own["away_after_minutes"], market["good_deal_percent"]) == ("crossover", 9, -30)
        assert not any(plugin["problem"] for plugin in view["plugins"]) and not view["notices"] and not view["unsaved"], tracker(view)
        again.click("End")
        again.reads("level-41", lambda view: "Start session" in buttons(view))
    assert sessions(player)[:2] == kept and [one["started"] for one in sessions(player)[2:]] == [under_way["started"]]
    said = log.read_text(encoding="utf-8").splitlines()[read_before:]
    assert said and not [line for line in said if " WARNING " in line or " ERROR " in line or " CRITICAL " in line]
    aside = [path.name for path in player.rglob("*") if any(word in path.name for word in ("broken", "damaged", ".new", ".tmp", "unreadable"))]
    assert aside == []
    database = player / "plugin-data/market_analyzer/scans.sqlite3"
    with closing(sqlite3.connect(database)) as opened:
        assert opened.execute("pragma integrity_check").fetchall() == [("ok",)]
