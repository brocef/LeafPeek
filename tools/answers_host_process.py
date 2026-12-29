"""Runs Python's own tests of `leafpeek host-process` against Rust's (rust/dev/src/process.rs): a plugin of pytest.

    PYTHONPATH=.:tools .venv/bin/python -m pytest -p answers_host_process tests/test_host_process.py tests/test_host_process_less.py tests/test_host_process_server.py

- **Message by message:** each message that a test hands to a `Process` whose host was never started, each question what is asked for, and each picture that its
  engine reads then, goes to a Rust process too. The answers, and what is known after the picture, must be the same.
- **As a program:** where a test starts `leafpeek host-process`, the Rust program is started in its place.

At the end it says how much was compared. `LEAFPEEK_SPOIL=1` changes one of Rust's answers, to see that this is noticed."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from leafpeek import platform
from leafpeek.engine.loop import Engine
from leafpeek.host import plugins as bridge
from leafpeek.host.host import Host
from leafpeek.host.process import Broken, Process

ROOT = Path(__file__).parents[1]
RUST = ROOT / "rust" / "target" / "debug" / ("leafpeek-dev.exe" if sys.platform == "win32" else "leafpeek-dev")
ENVIRONMENT = {"LEAFPEEK_PYTHON": sys.executable, "LEAFPEEK_PLUGINS": str(ROOT / "leafpeek" / "plugins")}
counts = {"messages": 0, "questions": 0, "pictures read": 0, "programs": 0}


class Mirror:
    """A Rust process beside one of Python's, for as long as that one's host is not started."""

    all: list[Mirror] = []

    def __init__(self, process: Process, more: list[str]) -> None:
        folder = process.host.folder.with_name(process.host.folder.name + " in Rust")
        self.now = process.frames.now
        self.program = subprocess.Popen([str(RUST), "host-process", str(folder), "--steps", *more], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                        env={**os.environ, **ENVIRONMENT})
        self.all.append(self)

    def ask(self, what: dict[str, Any]) -> dict[str, Any]:
        self.program.stdin.write(json.dumps({"now": float(self.now()), **what}) + "\n")
        self.program.stdin.flush()
        answer = self.program.stdout.readline()
        assert answer, "the Rust process ended"
        found = json.loads(answer)
        if os.environ.get("LEAFPEEK_SPOIL") and found["written"]:
            found["written"][0][0] = "?"
        return found

    def close(self) -> None:
        self.program.stdin.close()
        self.program.wait(30)
        self.program.stdout.close()


def same(rust: Any, python: Any, what: str) -> None:
    python = json.loads(json.dumps(python))
    assert rust == python, f"Rust answers {what} differently"


def only_known(rust: dict[str, Any], python: dict[str, Any]) -> dict[str, Any]:
    """Rust's question without the place of the dragged item, which Python does not read. It lies within the inventory's, so no more of the picture is sent for it."""
    for (_, asked), (_, known) in zip(rust["written"], python["written"]):
        places = known.get("places", [])
        within = lambda one, places=places: any(x <= one[0] and y <= one[1] and one[0] + one[2] <= x + w and one[1] + one[3] <= y + h for x, y, w, h in places)  # noqa: E731
        if "places" in asked:
            asked["places"] = [one for one in asked["places"] if one in places or not within(one)]
    return rust


def watched(process: Process, function: Any, *arguments: Any) -> tuple[dict[str, Any], BaseException | None]:
    """What Python writes meanwhile, and the error with which it ends."""
    written, write = [], process._write

    def noted(data: bytes) -> None:
        written.append([data[4:5].decode(), json.loads(data[5:])])
        write(data)

    process._write = noted
    failed = None
    try:
        function(process, *arguments)
    except Broken as error:
        failed = error
    finally:
        del process._write
    return {"written": written} | ({} if failed is None else {"over": str(failed)}), failed


@pytest.fixture(autouse=True)
def mirrored(monkeypatch):
    make, handle, ask, start, read, made = Process.__init__, Process.handle, Process.ask, Host.start, Engine.process, Host.__init__
    options: dict[int, list[str]] = {}

    def host_made(self, frames, folder, plugins=(), browser=False, **more):
        made(self, frames, folder, plugins, browser, **more)
        words = [word for one in plugins for word in ("--plugins", str(one))] + ["--browser"] * bool(browser) + ["--checking"] * bool(more.get("checking"))
        if not set(more) - {"checking", "asking"}:
            options[id(self)] = words

    def process_made(self, host, frames, out, asking=None):
        make(self, host, frames, out, asking)
        self.mirror = None
        if id(host) in options:
            self.mirror = host.mirror = Mirror(self, options[id(host)] + ["--less"] * (asking is not None))
            host.engine.mirror = self.mirror

    def handled(self, kind, content):
        if self.mirror is None:
            return handle(self, kind, content)
        python, failed = watched(self, handle, kind, content)
        same(self.mirror.ask({"kind": kind[0], "content": content.hex()}), python, f"a message {kind!r}")
        counts["messages"] += 1
        if failed is not None:
            raise failed

    def asked(self):
        if self.mirror is None:
            return ask(self)
        python, _ = watched(self, ask)
        same(only_known(self.mirror.ask({"ask": True}), json.loads(json.dumps(python))), python, "what is asked for")
        counts["questions"] += 1

    def started(self):
        if getattr(self, "mirror", None) is not None:
            raise AssertionError("a host with a mirror was started")
        return start(self)

    def was_read(self, seen):
        events = read(self, seen)
        if (mirror := getattr(self, "mirror", None)) is not None:
            areas = self.state.areas()
            now = {"values": {name: {"value": bridge.plain(one.value), "read_at": one.read_at, "visible": one.visible} for name, one in self.state.snapshot().items()},
                   "areas": {name: [area.x, area.y, area.width, area.height] for name, area in areas.items()}}
            rust = mirror.ask({"read": True})
            same({name: {key: one for key, one in rust[name].items() if key not in bridge.ONLY_IN_RUST} for name in now}, now, "a picture")
            counts["pictures read"] += 1
        return events

    monkeypatch.setattr(Host, "__init__", host_made)
    monkeypatch.setattr(Host, "start", started)
    monkeypatch.setattr(Process, "__init__", process_made)
    monkeypatch.setattr(Process, "handle", handled)
    monkeypatch.setattr(Process, "ask", asked)
    monkeypatch.setattr(Engine, "process", was_read)

    import test_host_process

    def program(folder, stderr=subprocess.DEVNULL, more=(), program=None):
        counts["programs"] += 1
        environment = {**os.environ, **ENVIRONMENT, "LEAFPEEK_DATA": str(folder / "data")}
        return platform.processes().start([str(RUST), "host-process", str(folder / "player"), *more], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, env=environment, stoppable=True)

    for module in [one for name, one in sys.modules.items() if name.startswith("test_host_process")]:
        if getattr(module, "start", None) is test_host_process.start and module is not test_host_process:
            monkeypatch.setattr(module, "start", program)
    monkeypatch.setattr(test_host_process, "start", program)
    yield
    while Mirror.all:
        Mirror.all.pop().close()


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line("compared with Rust: " + ", ".join(f"{number} {what}" for what, number in counts.items()))
