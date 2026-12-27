"""Collects cases for `answers_host_plugins.py` from Python's own tests: a plugin of pytest that notes what the tests ask of the settings and the plugins.

    HARVEST=<file.jsonl> PYTHONPATH=.:tools .venv/bin/python -m pytest -p answers_host_harvest -n 0 tests/test_settings.py tests/test_plugins.py tests/test_held_files.py

It writes the arguments alone, with the test's name as the case; `answers_host_plugins.py add <file.jsonl>` answers them and puts them into the book. A settings file is noted
as the steps of its life, with what stood on the disk before each. What a test plays by replacing functions (a file that is held, a disk that is full) is not noted."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
import yaml

from leafpeek.host import plugins, settings

LONGEST = 6000  # letters of a case's arguments; what is longer is at a limit, for which the book has cases that say how often a part is repeated
found: dict[str, dict[str, Any]] = {}
real_declarations = settings.declarations
inside = 0  # what the settings ask of each other is no case


def note(function: str, arguments: dict[str, Any]) -> None:
    try:
        text = json.dumps([function, arguments], ensure_ascii=False, allow_nan=False)
        text.encode("utf-8")
    except (TypeError, ValueError):
        return
    if len(text) <= LONGEST and text not in found:
        test = os.environ.get("PYTEST_CURRENT_TEST", "").split("::")[-1].split(" ")[0]
        found[text] = {"function": function, "case": test[:100], "arguments": arguments}


def as_text(value: Any) -> str | None:
    """The value as YAML, when that says the same."""
    try:
        text = yaml.safe_dump(value, allow_unicode=True, sort_keys=False)
        return text if repr(yaml.safe_load(text)) == repr(value) else None
    except (yaml.YAMLError, ValueError, RecursionError):
        return None


def content(data: bytes) -> Any:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def watch(owner: Any, name: str, noted: Any, patch: Any) -> None:
    real = getattr(owner, name)

    def called(*arguments: Any, **more: Any) -> Any:
        global inside
        if inside == 0:
            noted(*arguments, **more)
        inside += 1
        try:
            return real(*arguments, **more)
        finally:
            inside -= 1

    patch.setattr(owner, name, called)


class Life:
    """The steps of one settings file."""

    def __init__(self, file: settings.File, declared: list[settings.Setting], turned_off_once: bool) -> None:
        self.path, self.steps, self.before = file.path, [], None
        block = as_text({one.name: settings.declaration(one) for one in declared if one.name != "started"})
        on = next((one.default for one in declared if one.name == "started"), None)
        if block is not None and [one.name for one in real_declarations(yaml.safe_load(block), "tester", True)[0]] != [one.name for one in declared if one.name != "started"]:
            block = None  # a test made a setting that no declaration can say
        self.arguments = None if block is None else {"settings": block, "automatic": [one.name for one in declared if one.automatic], "on": on, "turned_off_once": turned_off_once, "steps": self.steps}

    def step(self, *what: Any) -> None:
        try:
            now = content(self.path.read_bytes()) if self.path.exists() else None
        except OSError:
            self.arguments = None
            return
        if now != self.before:
            self.steps.append(["file", now])
        self.steps.append(list(what))

    def seen(self) -> None:
        try:
            self.before = content(self.path.read_bytes()) if self.path.exists() else None
        except OSError:
            self.arguments = None


@pytest.fixture(autouse=True)
def harvested(monkeypatch):
    def block(function: str, value: Any, core: Any = None) -> None:
        if (text := as_text(value)) is not None:
            note(function, {"text": text} | ({} if core is None else {"core": core}))

    watch(settings, "declarations", lambda value, owner, core=False: block("declarations", value, core), monkeypatch)
    watch(settings, "groups", lambda value, owner: block("groups", value), monkeypatch)
    watch(settings, "excerpt", lambda value: block("excerpt", value), monkeypatch)
    watch(settings, "parse", lambda data: b"<<:" in data or note("parse", {"content": content(data)}), monkeypatch)  # the name << is a wanted difference
    drawing = plugins.Drawing.of

    def of(message: Any, groups: Any = ()) -> Any:
        groups = list(groups)
        note("drawing", {"message": message, "groups": [one.name for one in groups]})
        return drawing(message, groups)

    monkeypatch.setattr(plugins.Drawing, "of", of)
    find = plugins.find

    def searched(folders: Any) -> Any:
        folders = [Path(one) for one in folders]
        for folder in folders:
            if folder.is_dir() and "leafpeek/plugins" not in folder.as_posix():
                inside = {one.name: content((one / "plugin.yaml").read_bytes()) if (one / "plugin.yaml").is_file() else None for one in sorted(folder.iterdir()) if one.is_dir()}
                note("manifests", {"plugins": inside})
        return find(folders)

    monkeypatch.setattr(plugins, "find", searched)
    lives: list[Life] = []
    make = settings.File.__init__

    def made(self: settings.File, path: Path, label: str, title: str, declared: Any, *more: Any, **named: Any) -> None:
        declared = list(declared)
        make(self, path, label, title, declared, *more, **named)
        self.life = Life(self, declared, bool(named.get("turned_off_once")))
        lives.append(self.life)

    monkeypatch.setattr(settings.File, "__init__", made)

    def lived(name: str, step: Any) -> None:
        real = getattr(settings.File, name)

        def called(self: settings.File, *arguments: Any, **more: Any) -> Any:
            self.life.step(*step(self, *arguments, **more))
            try:
                return real(self, *arguments, **more)
            finally:
                self.life.seen()

        monkeypatch.setattr(settings.File, name, called)

    lived("open", lambda self, tries=6, sleep=None: ("open", tries))
    lived("check", lambda self, now: ("check", now))
    lived("set", lambda self, name, value: ("set", name, as_text(value)))
    lived("finish", lambda self, *_, **__: ("finish",))
    yield
    for life in lives:
        if life.arguments is not None and all(None not in step or step[0] == "file" for step in life.steps):
            note("file", life.arguments)


def pytest_sessionfinish():
    if found and "HARVEST" in os.environ:
        Path(os.environ["HARVEST"]).write_text("".join(json.dumps(one, ensure_ascii=False) + "\n" for one in found.values()), "utf-8")
