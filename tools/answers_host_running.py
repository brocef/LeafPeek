"""The part of `answers_host_plugins.py` that is about plugins: what a plugin.yaml says, a drawing checked as a whole, and plugins that run, crash and are turned off.

In `plugins` no program runs: each run is made up (`Made`), writes down what it is told, and does what the case says: fails to start, stops, hangs, or has many
messages waiting. What reads its lines and checks its drawings is LeafPeek's own code."""

from __future__ import annotations

import contextlib
import copy
import json
import logging
import random
import tempfile
import threading
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import leafpeek
from leafpeek.host import plugins as bridge
from leafpeek.host import settings

ROOT = Path(__file__).resolve().parents[1]
VERSION = "<version>"
Case = tuple[str, str, dict[str, Any]]


@contextlib.contextmanager
def put_in(where: Any, name: str, value: Any) -> Iterator[None]:
    before = getattr(where, name)
    setattr(where, name, value)
    try:
        yield
    finally:
        setattr(where, name, before)


class Told(logging.Handler):
    """The lines of the core's log, as `[level, text]`."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[list[str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append([record.levelname, record.getMessage()])


@contextlib.contextmanager
def core_log() -> Iterator[Told]:
    log, told = logging.getLogger("leafpeek"), Told()
    level, passes = log.level, log.propagate
    log.addHandler(told)
    log.setLevel(logging.DEBUG)
    log.propagate = False
    try:
        yield told
    finally:
        log.removeHandler(told)
        log.setLevel(level)
        log.propagate = passes


def manifests(arguments: dict[str, Any], of_content: Callable[[Any], bytes]) -> Any:
    """What `find` makes of a folder with these plugins. A content of null is a folder without a plugin.yaml; a name that ends in `.txt` is a file."""
    with tempfile.TemporaryDirectory() as folder, core_log() as told, put_in(bridge.sys, "executable", "/python"):
        root = Path(folder).resolve() / "plugins"
        for name, given in arguments["plugins"].items():
            if name.endswith(".txt"):
                root.mkdir(exist_ok=True)
                (root / name).write_text("no plugin")
                continue
            (root / name).mkdir(parents=True)
            if given is not None:
                (root / name / "plugin.yaml").write_bytes(of_content(given))
        found = bridge.find([root, root.parent / "missing"])
        answer = [{"name": one.name, "title": one.title, "command": list(one.command), "events": list(one.events), "on": one.on, "short_title": one.short_title,
                   "groups": [[group.name, group.description, group.shown] for group in one.groups], "group_problems": list(one.group_problems),
                   "reads": None if one.reads is None else sorted(one.reads), "says_reads": one.says_reads, "settings": [[setting.name for setting in declared], problems]}
                  for one in found for declared, problems in [settings.declarations(one.settings, one.name)]]
        return json.loads(json.dumps({"found": answer, "log": told.lines}).replace(str(root.parent), "<folder>"))


def explained(drawing: bridge.Drawing) -> list[Any]:
    """What the parts tell, in an order of its own: Python keeps it in sets."""
    told = lambda one: [*one[:3], *([[list(fact) for fact in one[3]]] if len(one) == 4 else [])]  # noqa: E731
    return [[at, sorted(map(told, all_told), key=json.dumps)] for at, all_told in sorted(drawing.explains.items())]


def drawing(arguments: dict[str, Any]) -> Any:
    """A drawing checked as a whole. `times` repeats a part of it, so that a drawing at a limit stays short in the book: `[list, entry, how often]`; `letters` is so
    many times this text as its data."""
    message = copy.deepcopy(arguments["message"])
    for name, entry, times in arguments.get("times", ()):
        message[name] = [*message[name], *([entry] * times)]
    if "letters" in arguments:
        message["data"] = arguments["letters"][0] * arguments["letters"][1]
    try:
        found = bridge.Drawing.of(message, [settings.Group(name, name) for name in arguments.get("groups", ())])
    except bridge.Wrong as error:
        return str(error)
    if "times" in arguments or "letters" in arguments:
        return "accepted"
    return {"checked": found.to_json(), "items": sorted(found.items), "explains": explained(found)}


class Made(bridge._Process):
    """A run of a plugin that does what the case says. `state` is shared by all runs of the case, `did` is what they were told."""

    def __init__(self, state: dict[str, Any], did: list[Any], manifest: bridge.Manifest, data_folder: Path, own: Mapping[str, Any], log_file: Any, started: Callable[[], object],
                 tasks_folder: Path | None, on_collect: Callable[[dict[str, Any]], object], pictures_from: str | None = None, hide: Any = None) -> None:
        if state["fails"]:
            raise OSError(state["fails"])
        self._now, self._did = state, did
        self._fresh_state()
        self._hide, self._on_collect = hide, on_collect
        self._name, self._title, self._groups = manifest.name, manifest.title, manifest.groups
        self.output_ended = threading.Event()
        self.output_ended.set()
        state["stuck"], state["stopped"] = False, None
        did.append([self._name, "start", dict(own), None if tasks_folder is None else str(tasks_folder), pictures_from])
        started()
        state["runs"][self._name] = self

    @property
    def running(self) -> bool:
        return self._now["stopped"] is None

    @property
    def stuck(self) -> bool:
        return self._now["stuck"]

    @property
    def waiting(self) -> int:
        return self._now["waiting"]

    def _tell(self, *what: Any) -> None:
        self._did.append([self._name, *what])

    def send(self, message: Mapping[str, Any]) -> None:
        self._tell("send", json.loads(json.dumps(message)))

    def send_state(self, message: bytes) -> None:
        self._tell("state", message.decode())

    def silence(self) -> None:
        self._tell("silence")

    def how_it_ended(self) -> str:
        return f"stopped with exit code {self._now['stopped']}"

    def ask_to_end(self) -> None:
        self._tell("ask to end")

    def end(self, until: float) -> bool:
        self._tell("end", until)
        return self._now["forced"]

    def aside(self, work: Callable[[], object], name: str | None, daemon: bool) -> None:
        work()


class Log:
    """One plugin's log."""

    def __init__(self, did: list[Any], path: Path) -> None:
        self._did, self.path = did, path

    def handle(self, record: Any) -> None:
        self._did.append([self.path.stem, "log", record.getMessage(), record.theirs, record.cut])

    def close(self) -> None:
        self._did.append([self.path.stem, "log closed"])


class Events:
    def __init__(self, did: list[Any], news: list[Any], kinds: Any) -> None:
        self._did, self._news, self._kinds = did, news, list(kinds)
        did.append(["events", "subscribed", self._kinds])

    def poll(self) -> list[Any]:
        found = [SimpleNamespace(**one) for one in self._news]
        self._news.clear()
        return found

    def end(self) -> None:
        self._did.append(["events", "ended", self._kinds])


class Collector:
    folder, pictures_from = Path("/tasks"), "mac"

    def __init__(self, did: list[Any]) -> None:
        self._did = did

    def ask(self, message: dict[str, Any], answer: Callable[[dict[str, Any]], None]) -> None:
        self._did.append(["collector", "ask", message])
        answer({"type": "collected"})

    def end(self) -> None:
        self._did.append(["collector", "end"])


def running(arguments: dict[str, Any]) -> Any:
    """Plugins that run, step by step. The steps are in `random_running`."""
    did: list[Any] = []
    news: list[Any] = []
    state: dict[str, Any] = {"fails": "", "stuck": False, "stopped": None, "waiting": 0, "forced": False, "runs": {}}
    own = {one["name"]: dict(one["settings"]) for one in arguments["plugins"]}
    made = [bridge.Manifest(one["name"], one["title"], ("x",), Path("/own" if one["own"] else "/others") / one["name"], tuple(one["events"]), one["on"], collects=one["collects"],
                            reads=None if one["reads"] is None else frozenset(one["reads"])) for one in arguments["plugins"]]
    hide = (lambda text, theirs=False: text.replace("secret", "theirs" if theirs else "ours")) if arguments["hide"] else None
    answers, before = [], None
    with core_log() as told, put_in(bridge, "LogFile", lambda path, *rest, **more: Log(did, path)), put_in(bridge, "OWN", Path("/own")), put_in(leafpeek, "__version__", VERSION), \
            put_in(bridge.time, "perf_counter", lambda: 0.0), put_in(bridge.time, "monotonic", lambda: 50.0):
        plugins = bridge.Plugins(made, Path("/data"), lambda kinds: Events(did, news, kinds), lambda name: own[name], logs=Path("/logs") if arguments["logs"] else None, sizes=(1, 1),
                                 collector=Collector(did) if arguments["collector"] else None, hide=hide, held=arguments["held"], run=lambda *a, **k: Made(state, did, *a, **k))
        by_name = {one.manifest.name: one for one in plugins.all}
        for step in arguments["steps"]:
            what, *given = step
            gave: Any = None
            if what == "step":
                plugins.step(given[0], given[1])
            elif what == "state":
                state[given[0]] = given[1]
            elif what == "news":
                news.append(copy.deepcopy(given[0]))
            elif what == "setting":
                own[given[0]][given[1]] = given[2]
            elif what == "line":
                run = state["runs"].get(given[0])
                if run is not None:
                    run._read_line(given[1].encode())
                    gave = run._check_once()
            elif what == "release":
                plugins.release()
            elif what == "close":
                plugins.close()
            else:
                gave = getattr(by_name[given[0]], what)(*given[1:])
            needed = plugins.needed()
            shown = {"needed": None if needed is None else sorted(needed), "silent": plugins.silent(), "reports": plugins.reports(),
                     "plugins": [[one.on, one.shown_problem, one.drawing.to_json()] for one in plugins.all]}
            answers.append({"gave": gave, "did": copy.deepcopy(did), "log": list(told.lines), "shown": "as before" if shown == before else shown})
            before = shown
            did.clear()
            told.lines.clear()
    return answers


# Made-up cases

ENTRIES = ("title: One", "title: 5", "title: off", "title: 1.50", "title: [a]", "title: 2026-12-27", "title:", "command: [python, main.py]", "command: [a, 1, true, 2.5]", "command: []", "command: python", "command: [[a]]",
           "command: [~]", "events: [level_up]", "events: [new_item, 5]", "events: exp_received", "events: [session_ended, session_started]", "events: [exp_received, item_gained]", "events: [~]", "events:", "events: []",
           "on: false", "on: true", "'on': false", "on: 5", "on: [a, {b: 1}]", "1: false", "'on': 'no'", "settings: {a: {type: text, default: '', description: A.}, b: 1}", "settings: 5", "settings: []",
           "short_title: Short", "short_title: 1", "short_title: abcdefghijklmnop", "short_title: abcdefghijklmnopq", "short_title:", "short_title: ''", "groups: {a: {description: A.}, on: 1}", "groups: [a]",
           "reads: all", "reads: [shop]", "reads: []", "reads: [shop, nothing, 5]", "reads: shop", "reads:", "reads: [minimap, minimap]", "extra: 1", "title: 0x" + "f" * 4000)
WHOLE = ("", "[a]", "a", "title: [", "null", "title: 'x'\r\ncommand: [a]\r\n", "a: *b", "\ufefftitle: x\ncommand: [a]", "d: 2026-02-30", "title: a\rcommand: [b]\r")


def random_manifests(chance: random.Random) -> Case:
    found: dict[str, Any] = {}
    for name in chance.sample(["one", "two", "core", "Three", "four", "a file.txt", "é"], chance.randrange(1, 4)):
        entries = chance.sample(ENTRIES, chance.randrange(0, 4))
        base = [one for one in ("title: Good", "command: [python, main.py]") if chance.random() < 0.9 and not any(other.startswith(one[:5]) for other in entries)]
        kind = chance.random()
        found[name] = None if kind < 0.05 else {"hex": chance.choice(("ff", "7469c3", "e28228", "e282", "61f09f98"))} if kind < 0.1 else chance.choice(WHOLE) if kind < 0.2 else "\n".join(base + entries)
    return "manifests", "random", {"plugins": found}


EXAMPLES = [case["message"] for name in ("valid", "refused") for case in json.loads((ROOT / "tests" / "ui_parts" / f"{name}.json").read_text("utf-8"))["cases"]]


def random_drawing(chance: random.Random) -> Case:
    """Two of the shared examples mixed, so that several faults are in one drawing and the first is told."""
    one, other = copy.deepcopy(chance.choice(EXAMPLES)), copy.deepcopy(chance.choice(EXAMPLES))
    if not isinstance(one, dict) or not isinstance(other, dict):
        return "drawing", "random", {"message": one}
    for name in ("shapes", "panel", "web_panel", "overview", "data", "explains"):
        if name in other and chance.random() < 0.4:
            one[name] = one[name] + other[name] if isinstance(one.get(name), list) and isinstance(other[name], list) and chance.random() < 0.6 else other[name]
    if chance.random() < 0.3 and isinstance(one.get("panel"), list):
        one["explains"] = chance.choice(([], [{"at": 0, "of": [["r", "p", "c"]]}], [{"at": 0, "of": [["r", "p", "c", {"n": 1, "t": "x"}], ["r", "p", "c"]]}, {"at": 0, "of": [["a", "b", "c"]]}], [{"at": 99, "of": []}], {},
                                         [{"at": 0, "of": [["r", "p"]]}], [{"at": 0, "of": [["r", "p", "c", {"n": 1.5}]]}], [{"at": True, "of": []}], None))
    return "drawing", "random", {"message": one, "groups": chance.choice(([], ["prices"], ["prices", "a", "b"]))}


LINES = ('{"type": "draw", "shapes": [], "panel": [{"type": "row", "pieces": [{"text": "a secret"}, {"button": "secret", "id": "secret"}]}], "data": {"report": {"n": 1}}}', '{"type": "draw", "shapes": [], "panel": [], "data": null}', '{"type": "draw", "shapes": 1}', '{"type": "draw"}',
         '{"type": "draw", "shapes": [], "panel": [], "web_panel": [{"type": "row", "pieces": [{"text": "secret"}]}], "overview": [{"type": "row", "pieces": [{"text": "secret"}]}], "data": "secret"}', "{", "[]", '{"type": 5}', '{"type": "later"}', "",
         '{"type": "collect", "do": "start"}', '{"type": "draw", "shapes": [], "panel": [], "data": NaN}', '{"type": "draw", "shapes": [], "panel": [], "data": {"report": null}}', '{"type": "\\ud800"}')


def random_running(chance: random.Random) -> Case:
    """Steps: `step` the host's, with its state; `state` what runs do from now on; `news` an event that waits; `line` a plugin writes; the others are the calls of `Plugins` and `Running`."""
    names = chance.sample(["one", "two"], chance.choice((1, 1, 2)))
    plugins = [{"name": name, "title": f"Title {name}", "own": chance.random() < 0.7, "events": chance.choice(([], ["level_up"])), "on": chance.random() < 0.8, "collects": chance.random() < 0.4,
                "reads": chance.choice((None, [], ["shop"], ["minimap", "shop"])), "settings": chance.choice(({}, {"started": True, "a": 1}, {"started": True, "a": 2.5}, {"started": False}))} for name in names]
    steps: list[list[Any]] = []
    now = 100.0
    for _ in range(chance.randrange(3, 26)):
        kind, name = chance.random(), chance.choice(names)
        if kind < 0.45:
            now += chance.choice((0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 10.0, 10.5, 16.0, 600.0))
            steps.append(["step", now, {"time": now, "values": {"level": 5}}])
        elif kind < 0.62:
            steps.append(["state", *chance.choice((("stopped", 1), ("stopped", 0), ("stopped", -9), ("stuck", True), ("fails", "no such program"), ("fails", ""), ("waiting", 9), ("waiting", 10), ("waiting", 100), ("waiting", 101),
                                                   ("waiting", 0), ("forced", True), ("forced", False)))])
        elif kind < 0.7:
            event = chance.choice(("level_up", "problem", "problem_ended", "subscription_closed", "level_up"))
            steps.append(["news", {"kind": event, "stint": 1, "time": now, "sequence": 7, "data": {"text": "a secret", "n": [1, 2.5]}}])
        elif kind < 0.82:
            steps.append(["line", name, chance.choice(LINES)])
        elif kind < 0.88:
            steps.append(["turn", name, chance.random() < 0.5])
        elif kind < 0.9:
            steps.append(["setting", name, chance.choice(("a", "started")), chance.random() < 0.5])
        else:
            steps.append(chance.choice((["configure", name], ["click", name, "b"], ["input", name, "f", "text"], ["page", name, "t", 20], ["hand", name, {"x": 1}], ["release"], ["close"])))
    if chance.random() < 0.8:
        steps.append(["close"])
    return "plugins", "random", {"plugins": plugins, "hide": chance.random() < 0.5, "logs": chance.random() < 0.8, "collector": chance.random() < 0.6, "held": chance.random() < 0.2, "steps": steps}
