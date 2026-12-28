"""The host's evenings in its book (`tools/answers_host_loop.py`): a host that is driven step by step (`leafpeek.host.driven.DrivenHost`), with a stand-in for what the engine
shows and a plugin that says what it is told to. After each step: the new view, what was refused, what the plugin was sent, and what was logged and written."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import os
import random
import re
import shutil
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any

import cv2
import numpy as np

import leafpeek
import leafpeek.plugin as library
from leafpeek.builtin.minimap import MapTitle
from leafpeek.engine.analysis import ReadArea, UnreadPart
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.loop import Looked
from leafpeek.platform.base import CaptureReason
from leafpeek.engine.reading_status import WAITING, ReadingStatus
from leafpeek.engine.state import Accepted, Event
from leafpeek.host import early, in_browser
from leafpeek.host.driven import DrivenHost
from leafpeek.host.host import PANEL, Host

ROOT = "/data"
STAMP = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} [+-]\d{4} (.*)$")
HEARD: list[Any] = []


class Echo:
    """In place of a plugin written with the library: it keeps what it is sent, and says what somebody hands it to say. `each` is said after every state."""

    def __init__(self, name: str) -> None:
        self.name, self.each, self._out = name, [], io.StringIO()

    def receive(self, message: dict[str, Any]) -> None:
        HEARD.append([self.name, message])
        said = self.each if message["type"] == "state" else []
        if message["type"] == "handed":
            told = message["data"] if isinstance(message["data"], dict) else {}
            self.each = told.get("each", self.each)
            said = told.get("say", [])
            if "print" in told:
                print(told["print"] * told.get("times", 1))
            if "die" in told:
                raise SystemExit(told["die"])
        for one in said:
            self._out.write(json.dumps(one) + "\n")

    def finish(self) -> None:
        HEARD.append([self.name, "goodbye"])


def echo(file: str) -> None:
    library._take(Echo(Path(file).parent.name))


def value(kind: str, content: Any) -> Any:
    return MapTitle(**{**content, "ids": tuple(content["ids"])}) if kind == "title" else content


def show(state: Any, shown: dict[str, Any]) -> None:
    looked = shown.get("looked", {})
    areas = {name: ReadArea(*place, reason, scale) for name, place, reason, scale in looked.get("areas", [])}
    unread = tuple(UnreadPart(reader, part, code, tuple((name, fact) for name, fact in facts), tuple(place) if place else None) for reader, part, code, facts, place in looked.get("unread", []))
    state._values = MappingProxyType({name: Accepted(value(kind, content), at, visible) for name, kind, content, at, visible in shown.get("values", [])})
    state._looked = Looked(areas=MappingProxyType(areas), picture=tuple(looked["picture"]) if looked.get("picture") else None, surface=looked.get("surface"), unread=unread,
                           time=looked.get("time"), before_play=looked.get("before_play", False), taken=looked.get("taken", True), over=looked.get("over", False))
    kind, reason, a_second = shown.get("reading", ["waiting", None, None])
    state.reading = WAITING if kind == "waiting" else ReadingStatus(kind, CaptureReason(reason) if reason else None, a_second)
    state.picture_time, state.new_picture_time = shown.get("picture_time"), shown.get("new_picture_time")


class Log:
    """The new lines of a log file, without their times and without tracebacks, which Rust has none of."""

    def __init__(self, path: Path) -> None:
        self.path, self.read = path, 0

    def new(self) -> list[str]:
        lines = self.path.read_text(encoding="utf-8").splitlines() if self.path.is_file() else []
        found, self.read = lines[self.read:], len(lines)
        return told(found)


def told(lines: list[str]) -> list[str]:
    """Python's version is no longer in the first line, and Rust knows no places in Python's files."""
    found = [re.sub(r"(LeafPeek \S+ started).*", r"\1", match[1]) for line in lines if (match := STAMP.match(line.split("\n")[0]))]
    return [line for line in found if " broke at " not in line]


def with_its_reason(record: str) -> str:
    """A record's first line, and after it the error's own words, which end Python's list of the places it came through. Rust has no such list and writes the words in the line, with the error's name alone."""
    first, *rest = record.splitlines()
    return first + ": " + re.sub(r"^(\w+\.)+(?=\w+: )", "", rest[-1]) if rest and rest[0].startswith("Traceback") else record


def without_the_changing(outcome: Any, top: Path) -> Any:
    """Without what differs from run to run or from system to system: the folder, the version, the time in a name, and the numbers of errors."""
    text = json.dumps(outcome).replace(json.dumps(str(top))[1:-1], ROOT).replace(leafpeek.__version__, "VERSION")
    return json.loads(re.sub(r"broken-\d{8}-\d{6}", "broken-20261208-140312", re.sub(r"\[Errno \d+\]", "[Errno]", text)))


def put(top: Path, files: dict[str, str | None]) -> None:
    for name, content in files.items():
        path = top / name
        if content is None:
            shutil.rmtree(path) if path.is_dir() else path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")


class Whole(DrivenHost):
    """Driven, and yet with icons, a collector and development mode, since the stand-ins here start no threads."""

    def __init__(self, frames: PushInput, folder: Path, plugins: list[Path], browser: bool = False, **more: Any) -> None:
        self._pictures, self._stage = frames, "made"
        Host.__init__(self, frames, folder, plugins, browser, **more)


class Icons:
    """Has the icons of these items, and notes what it is asked."""

    def __init__(self, there: list[int], noted: list[Any]) -> None:
        self._there, self._noted, self._on = there, noted, False

    def turn(self, on: bool) -> None:
        self._on = on
        self._noted.append(["turn", on])

    def want(self, ids: Any) -> None:
        self._noted.append(["want", list(ids)])

    def versions(self, ids: Any) -> dict[str, str] | None:
        return {str(one): "v" for one in sorted(ids) if one in self._there} if self._on else None

    def close(self) -> None:
        self._noted.append(["close"])


class Collector:
    """Answers at once, and notes what it is asked."""

    pictures_from = None

    def __init__(self, folder: Path, noted: list[Any]) -> None:
        self.folder, self._noted = folder, noted

    def ask(self, message: Any, answer: Any) -> None:
        self._noted.append(["ask", message])
        answer({"type": "collected", "task": message.get("task", ""), "kind": message.get("kind", ""), "status": "saved", "name": "", "text": "done"})

    def end(self) -> None:
        self._noted.append(["end"])

    def close(self) -> None:
        self._noted.append(["closing"])

    def join(self, seconds: float) -> None:
        self._noted.append(["join", seconds])


def run(files: dict[str, str | None], options: dict[str, Any], steps: list[dict[str, Any]]) -> Any:
    top = Path(tempfile.mkdtemp(prefix="", dir="/tmp" if os.name == "posix" else None)).resolve()
    clock = [1000.0]

    def slept(seconds: float) -> None:
        clock[0] += seconds

    before = {name: getattr(time, name) for name in ("monotonic", "perf_counter", "sleep")}
    home = os.environ.get("HOME", "")
    own, errors, host, outcome = leafpeek.plugins.__file__, io.StringIO(), None, []
    HEARD.clear()
    logger = logging.getLogger("leafpeek")
    propagates, logger.propagate = logger.propagate, False
    try:
        leafpeek.plugins.__file__ = str(top / "none" / "__init__.py")
        put(top, files)
        os.environ["HOME"] = str(top / "home")  # a setting with "~" makes its folder
        time.monotonic, time.perf_counter, time.sleep = lambda: clock[0], lambda: clock[0], slept
        with contextlib.redirect_stderr(errors):
            try:
                early.hold(echo=False)
                noted: list[Any] = []
                more = dict(options)
                if "icons" in more:
                    more["icons"] = Icons(more["icons"], noted)
                if more.pop("collects", False):
                    more["collector"] = Collector(top / "tasks", noted)
                if "development" in more:
                    more["development"] = top / more["development"]
                whole = more.keys() & {"icons", "collector", "development"}
                host = (Whole if whole else DrivenHost)(PushInput(clock=lambda: clock[0]), top / "host", [top / "plugins"], **more)
                need, asked = host.engine._need, []
                host.engine._need = lambda panels: (asked.append(None if panels is None else sorted(panels)), need(panels))
                rates, host._frames = [], SimpleNamespace(set_rate=lambda rate: rates.append(rate))
                host.start()
            except ValueError as error:
                early.release(None)
                return json.loads(json.dumps({"refused": str(error)}).replace(json.dumps(str(top))[1:-1], ROOT))
            core, others = Log(host.logs / "core.log"), {name: Log(host.logs / "plugins" / f"{name}.log") for name in sorted(host._by_name)}
            seen = kept = None
            for step in steps:
                clock[0] += step.get("later", 0.25)
                put(top, step.get("files", {}))
                if "shown" in step:
                    show(host.engine.state, step["shown"])
                host.engine._subscriptions.publish([Event(kind, 1, clock[0], number, MappingProxyType(data)) for number, (kind, data) in enumerate(step.get("events", []))])
                answers = []
                for call, given in step.get("do", []):
                    try:
                        if call == "send":
                            answers.append(host.send(given))
                        elif call == "hand":
                            answers.append(host.hand(given[0], given[1] if isinstance(given[1], str) else json.dumps(given[1])))
                        elif call == "begin":
                            answers.append(host.begin())
                        else:
                            page = host.page(given) if host.knows(given) else None
                            answers.append("the panel" if page == PANEL else str(page))
                    except (ValueError, OSError) as error:
                        answers.append(f"{type(error).__name__}: {error}")
                host.stop() if step.get("stop") else host.step(look=False)
                view = json.dumps(host.view())
                settings = {str(path.relative_to(top)): path.read_text(encoding="utf-8", errors="replace") for path in sorted((top / "host" / "settings").rglob("*")) if path.is_file()}
                outcome.append({"answers": answers, "view": json.loads(view) if view != seen else None, "heard": list(HEARD), "log": core.new(), "logs": {name: log.new() for name, log in others.items()},
                                "asked": list(asked), "rates": list(rates), "settings": settings if settings != kept else None, **({"noted": list(noted)} if noted else {})})
                seen, kept = view, settings
                for one in (HEARD, asked, rates, noted):
                    one.clear()
    finally:
        os.environ["HOME"] = home
        with contextlib.redirect_stderr(errors):
            if host is not None and host._stage != "made":
                host.stop()
        for name, real in before.items():
            setattr(time, name, real)
        leafpeek.plugins.__file__, logger.propagate = own, propagates
        shutil.rmtree(top, ignore_errors=True)
    return without_the_changing(outcome, top)


MAIN = "import answers_host_evenings\nanswers_host_evenings.echo(__file__)\n"


def plugin(name: str, **more: Any) -> dict[str, str]:
    """A plugin's folder; `more` are the fields of its plugin.yaml, which JSON is too."""
    return {f"plugins/{name}/plugin.yaml": json.dumps({"title": name.title(), "command": ["python", "main.py"], **more}), f"plugins/{name}/main.py": MAIN}


def panel(*texts: str, **more: Any) -> dict[str, Any]:
    return {"type": "draw", "shapes": [], "panel": [{"parts": [{"text": text}], "colour": "#ffffff"} for text in texts], **more}


def send(**message: Any) -> list[Any]:
    return ["send", message]


def setting(name: str, value: Any, owner: str = "core") -> list[Any]:
    return send(type="setting", owner=owner, name=name, value=value)


def hand(to: str = "echo", **told: Any) -> list[Any]:
    return ["hand", [to, told]]


ECHO = plugin("echo", events=["level_up", "game_window_found"], settings={
    "sound": {"type": "boolean", "default": True, "description": "Whether it sounds"}, "count": {"type": "integer", "default": 3, "minimum": 1, "maximum": 9, "description": "How many"},
    "part": {"type": "number", "default": 0.5, "minimum": 0, "maximum": 1, "description": "How much"}, "word": {"type": "text", "default": "a", "description": "Which"},
    "kind": {"type": "text", "default": "x", "choices": ["x", "y"], "description": "Of which kind"}})
AREAS = [["exp_text", [100, 700, 80, 10], "", 1], ["level_badge", [10, 690, 40, 20], "", 1], ["minimap", [0, 20, 200, 150], "", 1]]
PLAYS = {"values": [["level", "plain", 41, 1000.5, True], ["exp", "plain", 1234, 1000.5, True], ["map", "title", {"street": "Victoria Road", "name": "Henesys", "ids": [1, 2]}, 1000.0, True],
                    ["minimap_edge", "plain", 150.5, 1000.5, True], ["minimap_bottom", "plain", 90, 1000.5, True], ["channel", "plain", 7, 990.0, False]],
         "looked": {"areas": AREAS, "picture": [1366, 768], "surface": "window", "time": 1000.5}, "reading": ["reading", None, 4], "picture_time": 1000.5, "new_picture_time": 1000.5}
TWICE = {**PLAYS, "looked": {**PLAYS["looked"], "areas": [[name, [2 * n for n in place], reason, 2] for name, place, reason, _ in AREAS], "picture": [2732, 1536]}}
UNREAD = {**PLAYS, "looked": {**PLAYS["looked"], "areas": [*AREAS[1:], ["exp_text", [100, 700, 80, 10], "covered", 1]], "unread": [["exp_text", "exp", "covered", [], [100, 700, 80, 10]]]}}



def unread(at: float, **more: Any) -> dict[str, Any]:
    return {**UNREAD, "looked": {**UNREAD["looked"], "time": 1000 + at, **more}}


GONE = {"reading": ["no_picture", "minimized", None], "looked": {"picture": [1366, 768], "surface": "window", "time": 1000.5}}
EXPLAINS = panel("w", explains=[{"at": 0, "of": [["exp_text", "exp", "covered"]]}])
STOP = {"stop": True}


def shares() -> list[dict[str, Any]]:
    kinds = ("window", "monitor", "browser", "unknown", None, "a tab", "it's", "x" * 50, *(f"kind {n}" for n in range(12)))
    return [{"shown": {}}, *({"shown": {**PLAYS, "looked": {**PLAYS["looked"], "surface": kind}}} for kind in kinds)]


EVENINGS: dict[str, tuple[dict[str, str | None], dict[str, Any], list[dict[str, Any]]]] = {
    "nothing at all": ({}, {}, [{}, {"later": 11}, STOP]),
    "a plugin plays": (ECHO, {}, [{}, {"shown": PLAYS, "events": [["game_window_found", {"size": (1366, 768)}]]}, {"do": [hand(say=[panel("hello")])]}, {"later": 3},
                                  {"do": [hand(each=[panel("each", "time")])], "events": [["level_up", {"level": 42}]]}, {"shown": TWICE}, {"shown": UNREAD}, {"shown": GONE}, {}, STOP]),
    "clicks": (ECHO, {}, [{"do": [hand(say=[panel("a")])]}, {"do": [send(type="click", plugin="echo", id="go"), send(type="input", plugin="echo", id="name", text="Henesys – ü"), send(type="page", plugin="echo", id="t", offset=20)]},
                          {"do": [send(type="click", plugin=name, id="go") for name in ("other", None, 7, ["echo"])] + [send(type="click", plugin="echo", id=id) for id in ("", None, 7, "x" * 200, "x" * 2000)]},
                          {"do": [send(type="input", plugin="echo", id="n", text=text) for text in ("", None, "y" * 200, "y" * 201, "y" * 5000)] + [send(type="page", plugin="echo", id="t", offset=n) for n in (0, -1, True, 1.0, None, 2**53, 2**53 + 1)]},
                          {"do": [send(), send(type="fly"), ["send", 7], ["send", None], ["send", []], send(type="text_size"), *(send(type="text_size", size=n) for n in (None, 0, 1, 1.2, 0.1, 999, 1000, True, "1"))]},
                          {"do": [send(type="icons", ids=ids) for ids in ([1], [], [0], [True], None, [1] * 500, [1] * 501, [2**53])]}, STOP]),
    "at the limits": (ECHO, {}, [{}, {"do": [send(type="click", plugin="echo", id="x" * 500), send(type="click", plugin="echo", id="x" * 501), *(send(type="page", plugin="echo", id="p", offset=offset) for offset in (0, -1, 2 ** 53 - 1, 2 ** 53)),
                                                  *(send(type="icons", ids=[one]) for one in (0, 1, 2 ** 53 - 1, 2 ** 53)), send(type="text_size", size=0.04), send(type="text_size", size=0)]}, {}, STOP]),
    "half a letter for a number": (ECHO, {}, [{}, {"do": [setting("count", "\ud800", "echo"), setting("word", "after", "echo")]}, {}, STOP]),
    "notices end": ({**ECHO, "plugins/bad/plugin.yaml": "title: 7\n"}, {}, [{}, {"later": 9.5}, {"later": 0.125}, {"later": 0.125}, {"later": 0.25}, {"later": 3, "files": {"host/settings/core.yaml": "pictures_per_second: 9\n"}}, {"later": 9.75}, {"later": 0.25}, {"later": 0.25}]),
    **{f"chosen earlier: {size}": ({**ECHO, "host/settings/core.yaml": f"text_size: {size}\ncapture_delay: 1\n"}, {}, [{}]) for size in ("0", "-0.02", "1000", "1000.5", "true", "a")},
    "what does not read now": (ECHO, {}, [{}, {"shown": unread(1)}, {"later": 1, "shown": unread(2.5)}, {"later": 1, "do": [hand(say=[EXPLAINS])], "shown": unread(3.5)}, {"later": 1, "do": [hand(say=[{"type": "draw", "shapes": [], "panel": 7}])]},
                                          {"later": 1, "do": [hand(say=[EXPLAINS])]}, {"shown": {**unread(4, taken=False), "reading": ["reading", None, 4]}}, {"shown": {**unread(4, taken=False), "reading": ["no_picture", "minimized", None]}}, {"shown": unread(4.5)}, {"shown": unread(5)},
                                          {"shown": {**unread(5), "reading": ["no_picture", "minimized", None]}}, {"shown": unread(6)}, {"later": 1, "do": [send(type="turn", plugin="echo", on=False)]}, STOP]),
    "what the host itself reads": (plugin("one", reads=["status_bar"]), {"reads": ["inventory"]}, [{}, STOP]),
    "a setting of the core's name": (plugin("echo", settings={"font_set": {"type": "text", "default": "a", "description": "Its own"}}), {}, [{}, {"do": [setting("font_set", "b", "echo")]}, STOP]),
    "text sizes": (ECHO, {}, [{"do": [send(type="text_size", size=size)]} for size in (1, 1.25, 0.01, 50, None, True)]),
    "turned off and on": (ECHO, {}, [{}, {"do": [send(type="turn", plugin="echo", on=False)]}, {"do": [send(type="click", plugin="echo", id="go"), hand(say=[])]}, {"do": [send(type="turn", plugin="echo", on=True), send(type="turn", plugin="echo", on=1)]}, {},
                                     {"do": [setting("started", False, "echo")]}, {}, STOP]),
    "settings": (ECHO, {}, [{}, {"do": [setting("count", 5, "echo"), setting("part", 1, "echo"), setting("sound", False, "echo"), setting("word", "b: c # d", "echo")]},
                            {"do": [setting("count", n, "echo") for n in (0, 10, True, 5.0, "5", None)] + [setting("part", n, "echo") for n in (-0.1, 1.1, True, "x", 0)]},
                            {"do": [setting("word", text, "echo") for text in ("", 7, None, "x" * 5000)] + [setting("none", 1, "echo"), setting(7, 1, "echo"), setting("count", 1, "none"), setting("count", 1, None), send(type="setting", owner="echo", name="count")]},
                            {"do": [setting("font_set", kind) for kind in ("windows", "auto", "greek", 7)]}, {"later": 11}, STOP]),
    "the pace": (ECHO, {}, [{}, *({"do": [setting("pictures_per_second", n)]} for n in (2, 10, 0, 11, 4, 1.5)), STOP]),
    "settings by hand": (ECHO, {}, [{}, {"files": {"host/settings/plugins/echo.yaml": "count: 7\n"}, "later": 2}, {"later": 2}, {"files": {"host/settings/plugins/echo.yaml": "count: 70\nother: 1\n"}, "later": 2}, {"later": 2},
                                    {"files": {"host/settings/plugins/echo.yaml": "count: [\n"}, "later": 2}, {"later": 2}, {"do": [setting("count", 2, "echo")], "later": 2}, {"files": {"host/settings/core.yaml": "font_set: greek\npictures_per_second: 3\n"}, "later": 2},
                                    {"later": 2}, {"files": {"host/settings/plugins/echo.yaml": None}, "later": 2}, {"later": 2}, STOP]),
    "settings of before": ({**ECHO, "host/settings/core.yaml": "text_size: 1.25\ncapture_delay: .nan\nfont_set: 7\n", "host/settings/plugins/echo.yaml": "shown: true\ncount: 4\nstarted: false\n"}, {}, [{}, {"do": [send(type="turn", plugin="echo", on=True)]}, STOP]),
    "it crashes": (ECHO, {}, [{"do": [hand(say=[panel("a")])]}, {"do": [hand(die="it is broken")]}, {}, {"later": 2}, {"later": 5}, {"do": [hand(die="again")]}, {"later": 1}, {"later": 6}, {"do": [hand(die="third")]}, {"later": 10}, {"later": 60},
                              {"do": [send(type="turn", plugin="echo", on=True)]}, {"later": 5}, {}, STOP]),
    "it prints": (ECHO, {}, [{}, {"do": [hand(print="one\ntwo"), hand(print=""), *(hand(print=letter, times=times) for letter, times in (("x", 7999), ("x", 8000), ("x", 8001), ("é", 4000), ("aé", 2667), ("x", 9000)))]}, STOP]),
    "it draws nonsense": (ECHO, {}, [{"do": [hand(say=[say])]} for say in ({}, panel("a"), {"type": "draw"}, {"type": "draw", "shapes": [], "panel": 7}, {"type": "collect", "kind": "capture"}, panel("w", web_panel=[{"parts": [{"text": "web"}], "colour": "#ffffff"}], explains=[{"at": 0, "of": [["exp_text", "exp", "covered"]]}]), panel("i", shapes=[{"type": "text", "x": 1, "y": 2, "text": "s"}]), {"type": "fly"}, {}, 7, None, [], panel("b", extra=1), {"type": "notice", "text": "n"}, panel(*["c"] * 300))]),
    "handed": (ECHO, {}, [{}, {"do": [["hand", ["echo", text]] for text in ("1", "{", "", '"' + "x" * 3998 + '"', '"' + "x" * 3999 + '"', '"' + "é" * 1999 + '"', '"' + "é" * 2000 + '"', "NaN", "[" * 2000)] + [["hand", ["none", "1"]]]}, STOP]),
    "checking": (ECHO, {"checking": True}, [{}, {"do": [send(type="turn", plugin="echo", on=True)]}, {"do": [["begin", None], ["begin", None]]}, {}, STOP]),
    "not checking": (ECHO, {}, [{"do": [["begin", None]]}]),
    "in a browser": (ECHO, {"browser": True}, shares()),
    "what is read": ({**plugin("one", reads=["status_bar"]), **plugin("two", reads=["minimap", "shop_window"], on=False)}, {"reads": []}, [{}, {"do": [send(type="turn", plugin="two", on=True)]}, {"do": [send(type="turn", plugin="one", on=False)]},
                     {"do": [send(type="turn", plugin="two", on=False)]}, STOP]),
    "what is read is not said": ({**ECHO, **plugin("one", reads=["status_bar"])}, {"reads": []}, [{}, {"do": [send(type="turn", plugin="echo", on=False)]}, STOP]),
    "own pages": ({**ECHO, **plugin("page"), "plugins/page/web/index.html": "<p>"}, {}, [{"do": [["page", "page"], ["page", "echo"], ["page", "none"]]}, {"files": {"plugins/page/web": None}, "do": [["page", "page"]]}]),
    "notices": (ECHO, {}, [{"events": [["problem", {"text": "The game's window is too small"}]]}, {"events": [["problem", {"text": "The game's window is too small"}]]}, {"events": [["problem", {"text": "p", "panel": "minimap"}]]},
                           {"events": [["capture_resumed", {"text": ""}]]}, {"events": [["game_window_lost", {"reason": "gone"}]]}, {}]),
    "wrong plugins": ({**ECHO, "plugins/no/plugin.yaml": "title: [", "plugins/bad/plugin.yaml": "title: 7\n", "plugins/empty/plugin.yaml": "", "plugins/file": "x"}, {}, [{}, STOP]),
    "before play": (ECHO, {}, [{"shown": {**PLAYS, "looked": {**PLAYS["looked"], "before_play": True}}}, {"shown": PLAYS}, {"shown": {"looked": {"areas": [], "picture": [1024, 768], "before_play": True, "time": 1.0}, "reading": ["reading", None, None]}}]),
    "ages": (ECHO, {}, [{"shown": {**PLAYS, "values": [["level", "plain", 41, at, visible], ["exp", "plain", 7, 1000.5, False], ["exp_percent", "plain", 1.5, 1000.4, True], ["job", "plain", "Bandit", 1200.0, True]], "picture_time": time}, "later": 7.5}
                        for at, visible, time in ((1000.5, True, 1000.5), (1000.25, True, 1000.5), (990.0, False, None), (2000.0, True, 1000.5))]),
    "a minimap without edges": (ECHO, {}, [{"shown": {**PLAYS, "values": values}} for values in ([], [["minimap_edge", "plain", 150, 1000.5, True]], [["minimap_edge", "plain", "x", 1000.5, True], ["minimap_bottom", "plain", 20.25, 1.0, False]])]),
    "no plugin needs all": ({**plugin("one", reads=[]), **plugin("two", reads=["none"]), **plugin("three", reads="shop")}, {"reads": ["inventory"]}, [{}, STOP]),
    "after the stop": (ECHO, {}, [{}, STOP, {**STOP, "do": [send(type="click", plugin="echo", id="go"), send(type="turn", plugin="echo", on=False), hand(say=[]), send(type="fly")]}]),
    "sizes and letters given": ({**ECHO, "host/settings/core.yaml": "log_file_kb: 1\nlog_files_kept: 0\nfont_set: windows\n"}, {}, [{"do": [hand(print="y" * 600)]}, *({"do": [hand(print="y" * 600)]} for _ in range(4)), STOP]),
    "icons": (ECHO, {"icons": [2, 5, 1000]}, [{}, {"do": [hand(say=[{"type": "draw", "shapes": [], "panel": [{"type": "table", "columns": ["a"], "rows": [{"cells": [{"text": "x", "item": n}]} for n in (1000, 2, 5, 7)]}]}])]}, {"do": [send(type="icons", ids=[7, 8])]}, {"do": [setting("item_icons", False)]}, {"do": [send(type="icons", ids=[7])]},
                                              {"do": [setting("item_icons", True)]}, STOP]),
    "icons that are off": ({**ECHO, "host/settings/core.yaml": "item_icons: false\n"}, {"icons": [2]}, [{"do": [hand(say=[{"type": "draw", "shapes": [], "panel": [{"type": "table", "columns": ["a"], "rows": [{"cells": [{"text": "x", "item": 2}]}]}]}])]}, STOP]),
    "no icons": (ECHO, {}, [{"do": [send(type="icons", ids=[7])]}, STOP]),
    "development": ({**ECHO, **{name.replace("plugins/echo", "dev/collects"): text for name, text in plugin("echo").items()}}, {"development": "dev", "collects": True},
                    [{}, {"do": [hand("collects", say=[{"type": "collect", "kind": "capture", "task": "t"}]), hand(say=[{"type": "collect", "kind": "capture"}])]}, {"do": [send(type="turn", plugin="collects", on=False)]}, {"do": [send(type="turn", plugin="collects", on=True)]}, {"do": [hand("collects", die="broken")]}, STOP]),
    "development without a collector": ({name.replace("plugins/echo", "dev/collects"): text for name, text in ECHO.items()}, {"development": "dev"}, [{}, {"do": [hand("collects", say=[{"type": "collect", "kind": "capture"}])]}, STOP]),
    "development with a plugin found first": ({**ECHO, **{name.replace("plugins/", "dev/"): text for name, text in ECHO.items()}}, {"development": "dev", "collects": True}, [{}, {"do": [hand(say=[{"type": "collect", "kind": "capture"}])]}, STOP]),
    "development without a plugin": ({**ECHO, "dev/note.txt": ""}, {"development": "dev", "collects": True}, [{}, STOP]),
    "development without a folder": (ECHO, {"development": "dev"}, [{}, STOP]),
    "settings that cannot be written": ({**ECHO, "host/settings/plugins": "a file where the folder should be"}, {"local": True}, [{}, {"do": [setting("count", 7, "echo"), setting("screenshots_kept", 15)]}, {"do": [send(type="turn", plugin="echo", on=False)]}, {"later": 2, "files": {"host/settings/plugins": None}},
                                                                                                                                {"later": 2, "do": [setting("word", "b", "echo")]}, STOP]),
    "local": (ECHO, {"local": True}, [{}, {"do": [setting("data_folder", "~/x"), setting("data_folder", "relative")]}, {"later": 11}, STOP]),
}


# The reader in a web page (leafpeek/host/in_browser.py)

BARS = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "status_bar"


def made_picture(size: list[int], grey: int, bar: str | None, times: int = 1) -> bytes:
    """A plain picture with a status bar where the game draws it, as the page gives it: red, green, blue and alpha."""
    width, height = size
    pixels = np.full((height, width, 3), grey, np.uint8)
    if bar is not None:
        cut = cv2.imread(str(BARS / f"{bar}.png"))
        x, y = (width - 1024) // 2 + 119, height - 34
        pixels[y:y + cut.shape[0], x:x + cut.shape[1]] = cut
    return cv2.cvtColor(pixels.repeat(times, 0).repeat(times, 1), cv2.COLOR_BGR2RGBA).tobytes()


def page(files: dict[str, str | None], checking: bool, steps: list[list[Any]]) -> Any:
    """What `BrowserReader` answers to each call, what reached the console, and which files lie there then."""
    top = Path(tempfile.mkdtemp(prefix="", dir="/tmp" if os.name == "posix" else None)).resolve()
    clock, console, outcome, reader = [1000.0], [], [], None
    before = {name: getattr(time, name) for name in ("monotonic", "perf_counter", "sleep")}
    own, errors, logger = leafpeek.plugins.__file__, io.StringIO(), logging.getLogger("leafpeek")
    level = logger.level
    HEARD.clear()
    try:
        leafpeek.plugins.__file__ = str(top / "plugins" / "__init__.py")
        put(top, files)
        time.monotonic, time.perf_counter, time.sleep = lambda: clock[0], lambda: clock[0], lambda seconds: None
        with contextlib.redirect_stderr(errors):
            reader = in_browser.BrowserReader(str(top / "host"), lambda how, line: console.append([how, *told([with_its_reason(line)])]), checking)
            reader._frames._clock = lambda: clock[0]
            for call, *given in steps:
                clock[0] += 0.25
                if call == "later":
                    clock[0] += given[0]
                    answer = None
                elif call == "picture":
                    size, grey, bar, times = given
                    answer = reader.picture(made_picture(size, grey, bar, times), size[0] * times, size[1] * times)
                elif call == "bytes":
                    answer = reader.picture(b"\x07" * given[0], *given[1:])
                else:
                    try:
                        answer = getattr(reader, call)(*given)
                    except ValueError as error:
                        answer = f"ValueError: {error}"
                if isinstance(answer, str) and answer.startswith("{"):
                    answer = json.loads(answer)
                    if "view" in answer:
                        answer["view"] = answer["view"] and json.loads(answer["view"])
                files_now = sorted([str(path.relative_to(top / "host")), path.stat().st_size if path.suffix == ".yaml" else 0] for path in (top / "host").rglob("*") if path.is_file())
                outcome.append({"answer": answer, "console": list(console), "heard": list(HEARD), "files": files_now})
                console.clear()
                HEARD.clear()
    finally:
        with contextlib.redirect_stderr(errors):
            if reader is not None:
                reader.close()
        for name, real in before.items():
            setattr(time, name, real)
        leafpeek.plugins.__file__ = own
        logger.setLevel(level)
        shutil.rmtree(top, ignore_errors=True)
    return without_the_changing(outcome, top)


SHARED = ["shared_from", "Google Chrome 159 on MacIntel", "window"]
SEEN = ["picture", [1024, 768], 90, "level-40", 1]
NEXT = ["picture", [1024, 768], 90, "level-41", 1]
PAGES: dict[str, tuple[bool, list[list[Any]]]] = {
    "a share": (False, [["step"], SHARED, SEEN, ["again"], ["again"], ["step"], NEXT, ["later", 12], ["step"], ["later", 1], ["again"], ["share_over"], ["again"], ["later", 6], ["step"], ["step"], SHARED, SEEN, ["close"], ["close"]]),
    "what may be shown": (False, [["showable"], SHARED, SEEN, ["showable"], ["picture", [1024, 768], 90, "level-40", 2], ["showable"], ["picture", [1024, 768], 90, None, 1], ["showable"], ["picture", [64, 48], 0, None, 1], ["showable"], SEEN, ["bytes", 7, 1, 2], ["showable"], ["again"], ["showable"], SEEN, ["showable"],
                                  ["shared_from", "Edge 140 on Win32", "window"], ["showable"], SEEN, ["showable"], ["share_over"], ["showable"]]),
    "twice as large": (False, [SHARED, ["picture", [1024, 768], 90, "level-40", 2], ["again"], ["picture", [1024, 768], 90, "level-41", 1]]),
    "from Windows": (False, [["shared_from", "Edge 140 on Win32", "monitor"], SEEN, ["shared_from", "Firefox", None], ["again"], SEEN, ["shared_from", "", "a tab"], NEXT]),
    "nothing to read": (False, [SHARED, ["picture", [64, 48], 0, None, 1], ["picture", [1024, 768], 0, None, 1], ["again"]]),
    "refused": (False, [SHARED, ["bytes", 7, 1, 2], ["bytes", 16, 3, 2], SEEN, ["bytes", 8, 1, 1], ["again"], ["bytes", 6, 1, 1]]),
    "sent and handed": (False, [["send", "{"], ["send", '{"type": "fly"}'], ["send", '{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 3}'], ["handle"], ["handle"], ["hand", "echo", '{"say": [], "print": "a line"}'],
                                ["hand", "none", "1"], ["send", '{"type": "turn", "plugin": "echo", "on": false}'], ["step"], ["hand", "echo", "1"], ["begin"]]),
    "a message": (False, [["send", text] for text in ("", "null", "7", "[]", '"é"', '{"type": "click"}', "NaN")]),
    "checking": (True, [["step"], SHARED, SEEN, ["begin"], ["begin"], ["step"], ["close"]]),
    "it breaks": (False, [["step"], ["hand", "echo", '{"die": "it is broken"}'], ["step"], ["later", 3], ["step"], ["close"]]),
}


def cases() -> Iterator[tuple[str, str, dict[str, Any]]]:
    for name, (files, options, steps) in EVENINGS.items():
        yield "evening", name, {"files": files, "options": options, "steps": steps}
    for name, (checking, calls) in PAGES.items():
        yield "page", name, {"files": ECHO, "checking": checking, "steps": calls}
    yield "page", "a damaged settings file", {"files": {**ECHO, "host/settings/plugins/echo.yaml": "count: ["}, "checking": False, "steps": [["step"], ["send", '{"type": "setting", "owner": "echo", "name": "count", "value": 4}'], ["handle"], ["close"]]}
    yield "page", "a damaged list of items", {"files": {**ECHO, "host/items/seen.json": "{"}, "checking": False, "steps": [["step"], ["close"]]}


def random_cases(count: int, seed: int = 3) -> Iterator[tuple[str, str, dict[str, Any]]]:
    """Two plugins, and anything in any order."""
    chance = random.Random(seed)
    files = {**ECHO, **plugin("two", reads=["minimap"], on=False, events=["level_up"])}
    asked = [ask for _, _, steps in EVENINGS.values() for step in steps for ask in step.get("do", []) if "page" != ask[0] and len(json.dumps(ask)) < 1000]
    shown = [step["shown"] for _, _, steps in EVENINGS.values() for step in steps if "shown" in step]
    for number in range(count):
        steps = []
        for _ in range(chance.randrange(4, 16)):
            step: dict[str, Any] = {"later": chance.choice([0.25, 0.25, 0.5, 1.5, 3, 11])}
            step["do"] = [ask if chance.random() < 0.8 else json.loads(json.dumps(ask).replace('"echo"', '"two"')) for ask in chance.sample(asked, chance.randrange(4))]
            if chance.random() < 0.3:
                step["shown"] = chance.choice(shown)
            if chance.random() < 0.1:
                step["files"] = {f"host/settings/{chance.choice(['plugins/echo', 'plugins/two', 'core'])}.yaml": chance.choice(["count: 8\n", "started: false\n", "count: x\n", "a: [", "", "pictures_per_second: 5\n"])}
            if chance.random() < 0.2:
                step["events"] = [["level_up", {"level": chance.randrange(200)}]]
            steps.append(step)
        yield "evening", f"random {number}", {"files": files, "options": {"browser": chance.random() < 0.3, "checking": chance.random() < 0.2, **({"reads": []} if chance.random() < 0.5 else {})}, "steps": [*steps, STOP]}
