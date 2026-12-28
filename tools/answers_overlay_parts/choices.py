"""The overlay's own settings (leafpeek/host/overlay_settings.py): what is read, taken over, written, and said when a file gives trouble."""

from __future__ import annotations

import json
import logging
import os
import random
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

from leafpeek import plugin
from leafpeek.host import overlay_settings
from leafpeek.host.overlay_settings import OverlaySettings

from .hiding import Case


class _Told(logging.Handler):
    def __init__(self, notes: list[list[str]]) -> None:
        super().__init__()
        self.notes = notes

    def emit(self, record: logging.LogRecord) -> None:
        self.notes.append(["log", record.getMessage()])


def _refused(which: str) -> Any:
    """Something of the system that refuses. In a browser this error has the number 2, and so it has in Rust's files in memory."""
    def refuse(first: Any, second: Any = None, *_: Any, **__: Any) -> None:
        both = (None, str(second)) if which == "replace" else ()
        raise PermissionError(2, "Permission denied", str(first), *both)
    return refuse


def _failing(which: list[str]) -> Any:
    """What the system refuses while a step runs."""
    places = {"read": (Path, "read_bytes"), "write": (Path, "write_text"), "make": (Path, "mkdir"), "replace": (os, "replace"), "move": (plugin, "_move")}
    stack = []
    for one in which:
        patch = mock.patch.object(*places[one], _refused(one))
        patch.start()
        stack.append(patch)
    return stack


def _overlay_settings(content: str | None, beside: list[str], steps: list[dict[str, Any]]) -> list[Any]:
    """The settings through several steps, on a folder of their own whose name is written `/lp`."""
    found: list[Any] = []
    notes: list[list[str]] = []
    handler, log = _Told(notes), logging.getLogger("leafpeek")
    log.addHandler(handler)
    try:
        with tempfile.TemporaryDirectory() as made, mock.patch.object(overlay_settings.secrets, "token_hex", lambda _: "mark"):
            folder = Path(made).resolve() / "x"
            folder.mkdir()
            file = folder / "overlay.json"
            if content is not None:
                file.write_bytes(bytes.fromhex(content))
            for name in beside:
                (folder / name).write_text("there", encoding="utf-8")
            settings: Any = None
            for step in steps:
                patches = _failing(step["refused"])
                answer = None
                try:
                    match step["do"]:
                        case ["read"]:
                            settings = OverlaySettings(file, lambda text: notes.append(["tell", text]))
                        case ["unkept"]:
                            settings = OverlaySettings(None, lambda text: notes.append(["tell", text]))
                        case ["take_over", view]:
                            answer = settings.take_over(view)
                        case ["put", size, what, x, y]:
                            settings.places.setdefault(size, {})[what] = (float(x), float(y))
                        case ["fold", name]:
                            settings.folded ^= {name}
                        case ["resize", factor]:
                            settings.text_size = answer = settings.resized(factor)
                        case ["delay", seconds]:
                            settings.delay = seconds
                        case ["show", name, group, shown]:
                            if group is None:
                                settings.shown[name] = shown
                            else:
                                settings.groups.setdefault(name, {})[group] = shown
                        case ["is_shown", name]:
                            answer = settings.is_shown(name)
                        case ["save", now]:
                            settings.save(now)
                        case ["keep_trying", now]:
                            settings.keep_trying(now)
                finally:
                    for patch in patches:
                        patch.stop()
                told = [[kind, text.replace(str(folder), "/lp").replace("\\\\", "/").replace("\\", "/")] for kind, text in notes]
                notes.clear()
                found.append({"answer": answer, "notes": told, "files": {one.name: one.read_bytes().decode("latin-1") for one in sorted(folder.iterdir())},
                              "places": json.dumps(settings.places), "folded": sorted(settings.folded), "text_size": settings.text_size, "delay": settings.delay,
                              "shown": settings.shown.copy(), "groups": {name: groups.copy() for name, groups in settings.groups.items()}})
    finally:
        log.removeHandler(handler)
    return found


ASKED = {"overlay_settings": _overlay_settings}

# ---------------------------------------------------------------------------------------------------------------------------- the cases

GOOD = {"places": {"1280x720": {"toolbar": [5, 6.5], "alpha": [1, 2]}, "800x600": {}}, "folded": ["beta", "alpha", "gone"], "settings": {"text_size": 1.15, "capture_delay": 5, "shown": {"alpha": False}, "groups": {"alpha": {"boxes": False, "x": True}}}}


def _file(chance: random.Random) -> bytes | None:
    """A file as it was written, with something wrong in it, or none."""
    if (roll := chance.random()) < 0.15:
        return None
    if roll < 0.3:
        return chance.choice([b"", b"{", b"\xff\xfe{}", b"[]", b"null", b"\xef\xbb\xbf{}", b'{"places": []}', b'{"places": null}', b'{"places": {"a": []}}', b'{"places": {"a": {"b": [1]}}}', b'{"places": {"a": {"b": [1, 2, 3]}}}',
                              b'{"places": {"a": {"b": [1, null]}}}', b'{"places": {"a": {"b": [true, 2]}}}', b'{"places": {"a": {"b": 5}}}', b'{"folded": []}', b'{"places": {"a": {"b": [1' + b"0" * 400 + b", 2]}}}",
                              b'{"places": {"a": {"b": [NaN, 2]}}}', b'{"places": 5}', b'"places"', b'{"places": {}} x'])
    found = json.loads(json.dumps(GOOD))
    for _ in range(chance.randrange(4)):
        odd = chance.choice([None, 5, "x", [], {}, True, 2.5, [1], {"a": 1}, {"a": True, "b": "no"}, 30, 31, -1, 0.6, 2.51, 1])
        where = chance.randrange(5)
        if where == 0:
            found[chance.choice(["folded", "settings", "text_size", "capture_delay", "later"])] = odd
        elif isinstance(found["settings"], dict):
            settings = found["settings"]
            name = chance.choice(["text_size", "capture_delay", "shown", "groups", "a later one"])
            if where == 1 and name in settings:
                del settings[name]
            elif where == 2 and isinstance(settings.get("groups"), dict):
                settings["groups"][chance.choice(["alpha", "b" * 120])] = odd
            else:
                settings[name] = odd
    return json.dumps(found, ensure_ascii=chance.random() < 0.5).encode()


def _view(chance: random.Random) -> dict[str, Any]:
    names = chance.sample(["alpha", "beta", "gamma", "n" * 200, "n" * 201], chance.randrange(4))
    view: dict[str, Any] = {"plugins": [{"name": name, **({"shown": chance.choice([True, False, 1])} if chance.random() < 0.8 else {})} for name in names]}
    odd = lambda: chance.choice([True, False, False, 1.5, 7, 0.5, "x", None])  # noqa: E731
    core = {"text_size": odd(), "capture_delay": odd()}
    if chance.random() < 0.7:
        view["earlier"] = {name: {key: odd() for key in chance.sample(["shown", "show_boxes", "show_x", "show_", "other", "show_" + "g" * 200], 3)} for name in ["alpha", "beta", "nobody", "n" * 201]}
        view["earlier"]["core"] = chance.choice([core, core, None, 5])
        if chance.random() < 0.1:
            view["earlier"]["beta"] = {f"show_{number}": number % 3 == 0 for number in range(1010)}
        if chance.random() < 0.1:
            view["earlier"] = chance.choice([None, 5])
    if chance.random() < 0.6:
        view["settings"] = chance.choice([core, None])
    return view


def _random_case(chance: random.Random) -> Case:
    content, now = _file(chance), 10.0
    refused = lambda choices, share: chance.sample(choices, 1) if chance.random() < share else []  # noqa: E731
    steps: list[dict[str, Any]] = [{"do": ["read"] if chance.random() < 0.95 else ["unkept"], "refused": refused(["read", "move"], 0.25)}]
    for _ in range(chance.randrange(1, 9)):
        now += chance.choice([0.1, 0.5, 1, 1.5])
        name = chance.choice(["alpha", "beta", "é", "🍁"])
        do = chance.choice([["take_over", _view(chance)], ["put", chance.choice(["1280x720", "9x9"]), chance.choice(["toolbar", name]), chance.choice([1, 2.25, -7]), 0.1], ["fold", name], ["resize", chance.choice([1.15, 1 / 1.15, 100, 0.01])],
                            ["delay", chance.randrange(31)], ["show", name, chance.choice([None, "boxes", "x"]), chance.random() < 0.5], ["is_shown", name], ["save", now], ["save", now], ["save", now], ["keep_trying", now], ["keep_trying", now]])
        steps.append({"do": do, "refused": refused(["write", "make", "replace"], 0.4) if do[0] in ("save", "keep_trying") else []})
    beside = chance.choice([[], [], ["overlay-damaged.json"], ["overlay-damaged.json", "overlay-damaged-2.json"]])
    return "overlay_settings", "", {"content": None if content is None else content.hex(), "beside": beside, "steps": steps}


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    for number in range(count):
        function, _, arguments = _random_case(chance)
        yield function, f"random {number}", arguments


def cases() -> Iterator[Case]:
    yield from (case for case in random_cases(random.Random(6), 130) if len(json.dumps(case[2])) < 6000)
