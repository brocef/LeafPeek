"""LeafPeek's three plugins as programs or in the host's own Python, given one step at a time, so that the two can be compared.

Used by tests/test_same_drawings.py with a made-up sequence, and by hand with the states read from kept pictures. The caller moves the
wall clock (tests/moved_clock) before each step, and both ways see the same."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import leafpeek
from leafpeek.engine.subscriptions import Subscriptions
from leafpeek.host import plugins as bridge
from leafpeek.host import settings as declared

ANSWER_WAIT = 30  # seconds for a program to answer one step: a safety net, which fails the test


class Way:
    def __init__(self, folder: Path, run: type[bridge._Process] | None) -> None:
        self.folder, self._now = Path(folder), 0.0
        manifests = bridge.find([Path(leafpeek.__file__).parent / "plugins"])
        self.settings = {m.name: {"started": True, **{s.name: s.default for s in declared.declarations(m.settings, m.name)[0]}} for m in manifests}  # all three, also the one that is off at first
        self._events = Subscriptions()
        self.plugins = bridge.Plugins(manifests, self.folder, self._events.subscribe, self.settings.__getitem__, logs=self.folder / "logs" / "plugins", run=run)
        self.by_name = {p.manifest.name: p for p in self.plugins.all}
        self._due: dict[int, int] = {}  # for each run of a program, by its id, how many drawings it owes since it started
        self._runs: list[bridge._Process] = []  # kept, so that no id is used twice
        self._programs = run is None

    def send(self, message: dict) -> None:
        """What a player did: a click, a typed text, a page, a plugin turned on or off, or a changed setting."""
        plugin, kind = self.by_name[message["plugin"]], message["type"]
        if kind == "turn":
            plugin.turn(message["on"])
        elif kind == "setting":
            self.settings[message["plugin"]] = {**self.settings[message["plugin"]], message["name"]: message["value"]}
            plugin.configure()
        else:
            if id(plugin._process) in self._due:  # it draws again after each of these, once it was given a state
                self._due[id(plugin._process)] += 1
            getattr(plugin, kind)(*[message[name] for name in ("id", "text", "offset") if name in message])

    def step(self, state: dict, events=()) -> list[tuple]:
        """Gives every plugin the events and the state. What each shows once all have answered."""
        self._now += 100.0  # far more than any work, so that every step renews the limits on reading and checking
        self._events.publish(events)
        self.plugins.step(self._now, state)
        if self._programs:
            for plugin in self.plugins.all:
                if plugin._process is not None:
                    self._answered(plugin._process)
        return [(p.manifest.name, p.on, p.shown_problem, p.drawing.to_json()) for p in self.plugins.all]

    def _answered(self, run: bridge._Process) -> None:
        """Waits until the program has drawn once for everything that asks for a drawing, and the newest drawing is checked. A line is
        counted as read before it is checked, so the count alone does not say it."""
        if id(run) not in self._due:
            self._runs.append(run)
        self._due[id(run)] = due = self._due.get(id(run), 0) + 1
        with run._changed:
            answered = run._changed.wait_for(lambda: run.lines_read >= due and run._box is None and not run._checking, ANSWER_WAIT)
        assert answered, f"{run._name} gave {run.lines_read} of {due} drawings in {ANSWER_WAIT} seconds"

    def journals(self) -> list[str]:
        return [p.name for p in self.folder.rglob("*") if p.name.endswith(("-journal", "-wal"))]

    def database(self, question: str) -> list[tuple]:
        """Asked between two steps, on a connection of its own."""
        database = sqlite3.connect(self.folder / "market_analyzer" / "scans.sqlite3")
        try:
            return database.execute(question).fetchall()
        finally:
            database.close()

    def files(self) -> dict[str, object]:
        """Everything kept, once the plugins are closed: a database as SQL text, a log without its times."""
        found: dict[str, object] = {}
        for path in sorted(p for p in self.folder.rglob("*") if p.is_file()):
            name = path.relative_to(self.folder).as_posix()
            if path.suffix == ".sqlite3":
                database = sqlite3.connect(path)
                found[name] = list(database.iterdump())
                database.close()
            elif path.suffix == ".log":
                found[name] = [line[len("2026-12-08 14:03:12.345 -0500 "):] for line in path.read_text(encoding="utf-8").splitlines()]
            else:
                found[name] = json.loads(path.read_text(encoding="utf-8"))
        return found
