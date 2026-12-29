"""The Rust host's settings, plugins and their processes: its answer book, and Python's plugins under it (tools/answers_host_plugins.py; rust/books/tests-host-plugins.md)."""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import leafpeek
from both_ways import Way
from leafpeek.host import plugins as bridge
from test_same_drawings import MESSAGES, STEPS, WALL, clock, events_at, seeded, state_at  # noqa: F401  (`clock` is a fixture)

ROOT = Path(__file__).parents[1]
RUST = ROOT / "rust" / "target" / "debug" / ("leafpeek-dev.exe" if sys.platform == "win32" else "leafpeek-dev")
# Not the Market Analyzer: Python's host refuses its drawings, whose labels have the field `follows` since version 0.4. Nobody gets the two together, and Python leaves with 0.4.1.
IN_RUST = ("debugger", "party_quester", "progression_tracker")


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_still_gives_the_book_s_answers():
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "answers_host_plugins.py"), "check"], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    assert done.returncode == 0, done.stdout + done.stderr


class RustWay:
    """The plugins as programs under the Rust host, given what a `Way` is given. Its files are read as those of one."""

    files, journals = Way.files, Way.journals

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self._program = subprocess.Popen([str(RUST), "drive", sys.executable, str(Path(leafpeek.__file__).parent / "plugins"), str(folder)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def _write(self, line: dict) -> None:
        self._program.stdin.write(json.dumps(line) + "\n")
        self._program.stdin.flush()

    def send(self, message: dict) -> None:
        self._write(message)

    def step(self, state: dict, events=()) -> list[tuple]:
        self._write({"state": state, "events": [{name: getattr(event, name) for name in ("kind", "stint", "time", "sequence", "data")} for event in events]})
        return [tuple(one) for one in json.loads(self._program.stdout.readline())]

    def close(self) -> None:
        self._program.stdin.close()
        assert self._program.wait(30) == 0
        self._program.stdout.close()


@pytest.mark.skipif(not RUST.exists(), reason="the Rust program is not built: cargo build -p leafpeek-dev")
def test_python_s_plugins_show_and_keep_the_same_under_the_rust_host(tmp_path, clock):  # noqa: F811
    python, rust = Way(seeded(tmp_path / "python"), None), RustWay(seeded(tmp_path / "rust"))
    drawings = 0
    try:
        for step in range(STEPS):
            clock(WALL + step)
            for way in (python, rust):
                if step in MESSAGES:
                    way.send(MESSAGES[step])
            wanted, found = (way.step(state_at(step), events_at(step)) for way in (python, rust))
            assert [list(one) for one in found] == json.loads(json.dumps(wanted)), f"at step {step}"
            drawings += sum(bool(drawing["panel"]) for _, _, _, drawing in found)
    finally:
        python.plugins.close()
        rust.close()
    assert drawings > 2 * STEPS
    kept = [json.loads(json.dumps(way.files()).replace(f"LeafPeek {version}", "LeafPeek")) for way, version in ((python, leafpeek.__version__), (rust, "0.4.0"))]
    assert kept[1] == kept[0]


@pytest.mark.skipif(not RUST.exists(), reason="the Rust program is not built: cargo build -p leafpeek-dev")
def test_rust_s_plugins_show_and_keep_the_same_under_python_s_host(tmp_path, clock, monkeypatch):  # noqa: F811
    monkeypatch.setenv("TZ", "UTC")  # for the programs: the Rust plugins write their dates in it here
    python = Way(seeded(tmp_path / "python"), None)
    find = bridge.find
    monkeypatch.setattr(bridge, "find", lambda folders: [dataclasses.replace(one, command=(str(RUST), "plugin", one.name)) if one.name in IN_RUST else one for one in find(folders)])
    rust = Way(seeded(tmp_path / "rust"), None)
    assert sorted(name for name, one in rust.by_name.items() if one.manifest.command[0] == str(RUST)) == sorted(IN_RUST)
    drawings = 0
    try:
        for step in range(STEPS):
            clock(WALL + step)
            for way in (python, rust):
                if step in MESSAGES:
                    way.send(MESSAGES[step])
            wanted, found = (way.step(state_at(step), events_at(step)) for way in (python, rust))
            assert found == wanted, f"at step {step}"
            drawings += sum(bool(drawing["panel"]) for name, _, _, drawing in found if name in IN_RUST)
    finally:
        python.plugins.close()
        rust.plugins.close()
    assert drawings > STEPS
    assert rust.files() == python.files()
