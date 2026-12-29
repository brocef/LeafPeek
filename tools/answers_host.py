"""The answer books of the host: what Python's host says about its settings files, its plugins' messages and `host-process`. LeafPeek in another language is
compared with them. All of it is made up.

    python tools/answers_host.py check     does Python still answer as the books say?
    python tools/answers_host.py write     write the books anew, from the cases in tools/answers_host_made.py

The books are `rust/books/settings.jsonl.gz`, `plugin-protocol.jsonl.gz` and `host-process.jsonl.gz`: JSON, a line for each case, packed with gzip. The first line of
each is {"book": its name, "format": 1}. Every other line is {"case": a name, "do": what is done, "given": with what, "answer": what Python says}. Numbers are to be
compared as they are written: 2 is another answer than 2.0.

Words that stand for something else:
    {version} LeafPeek's version    {folder} the folder of this case    {python} the Python that runs    {time} a date and time in a file's name
    {panel page} the page `panel.html` with the look inside it    {page of NAME} the file `web/index.html` of the plugin NAME, as it is
Bytes are given as {"text": ...} in UTF-8, or as {"hex": ...}; {"start", "fill", "times", "end"} is a long text: start, then fill so many times, then end. What
JSON in UTF-8 cannot hold (half a letter, NaN) stands as {"json_text": the JSON as Python writes it, in ASCII}.

1. settings
A value read from YAML is written so that nothing is lost: text, true, false, null and lists as in JSON, and otherwise {"int": digits} (always as text), {"float": as Python
writes it}, {"date": ...}, {"time": ...}, {"bytes": hex}, {"set": [...]}, and {"map": [[name, value], ...]} for every mapping, in its order.

  parse         given: bytes. answer: `values`, or null and `why`.
  declarations  given: `yaml` (the text of a `settings:` block), `owner`, `core`, and `tries`, values that a display or a file may give. answer: `settings` as the view
                shows them, `local` ones named, `comments` (the lines above them in a file), `problems`, and for each setting whether each of `tries` fits, and as what.
  groups        given: `yaml`, `owner`. answer: `groups`, `problems`.
  file          (The files that 0.1.0, 0.2.0 and 0.3.0 wrote at their first start are also in rust/books/old-settings/, made by running each version's own code.)
                one settings file, from its opening on. given: whose it is (`core` with `usual_rate`, or `plugin`, or `yaml` with `on`), the file's `label` and `title`,
                `file` (what it holds at first, or null), and `steps`. answer: `declared`, then for every step what is new.
      The steps: {"do": "open"}; {"do": "check", "at": seconds}; {"do": "set", "name", "value"}; {"do": "finish"}; what others do: {"do": "write", "file"},
      {"do": "delete"}, {"do": "hold"} and {"do": "let go"} (another program has the file open, so it can be neither read nor replaced), {"do": "refuse"} and
      {"do": "allow"} (it can be read, but replacing it fails with the error `[Errno 13] refused`). A `set` with `meanwhile`: another program writes this after LeafPeek's
      look at the file and before it replaces it.
      The answers: `changed` (the values that the step gives as new), `problems`, `values` (all, when any is another than before), `unsaved`, `held_back`,
      `file` (when it is another than before; null when it is gone), `beside` (the other files in the folder, with what they hold, when that changed).

{"raises": the kind of error} is a fault of Python's: a value such as `!!int` with nothing behind it ends the reading with an error that nothing catches, and with it LeafPeek's
start. No step after it is answered. LeafPeek in another language takes such a file for one that cannot be read, or reads the value; its words are its own.

What PyYAML says of a file that is no YAML stands in the book in its words. What Python itself says (of the 30th of February, or of JSON that is none) does not, since it
differs between versions of Python: {Python's words} stands there, in all three books.

What Rust does otherwise on purpose with an empty or damaged settings file stands in the book as Rust does it (tools/answers_host_wanted.py).

2. plugin-protocol
  draw      given: `message`, a plugin's `draw`, and `groups`, the names that its plugin.yaml declares. answer: `view` (what the view holds), `told` (what its `explains` says,
            by the number of the part) and `items`, where there are any; or `refused`, the reason.
  changed   the same for a message that differs from the one of the case `of` in this book: at the place `at` (names, and numbers from 0) stands `put`, or nothing where there is
            no `put`. Where it is taken, `view` has only the lists of the drawing that hold something else than the view of `of`.
  lines     given: `lines`, what a plugin wrote to its standard output, and between them {"step": seconds} for the host's steps, which allow two drawings to be checked each. After each
            line and step the newest drawing is checked, if one is allowed. answer, for each: `refused` (the plugin's problem) and `panel`, when it is another than before, and `collect`.
  manifest  given: `file`, a plugin.yaml, in the folder `tester`. answer: what is read of it, or null; and `log`, what the log says.
  sent      given: `settings`, `events` (that it asks for), `collects`, and `steps`. answer: for each step the messages that the plugin is sent, in order. The host asks for one state
            at a time: one that was not sent yet gives way to the next, and goes after all other messages. A step with `wait` gives nothing: what it sends waits until the next step without. The last answer is what comes when LeafPeek ends.

3. host-process
  session   a player's host, driven by hand: nothing runs by itself, and the time is given. given: `options`, `settings` (files that are there before, by name) and `steps`, each `at` a
            second. A step `in` is a message to standard input: `kind`, and its content as `json`, as bytes, or as `picture`, a file of this repository (with
            `head`: 4 bytes with the length of this JSON, the JSON, and then the file). `raw` instead is the whole message with
            its length. The other steps: {"do": "step"}, in which the engine reads the picture that waits and then the host goes one step on; {"do": "line", "plugin", "line"}, a line that the
            plugin wrote, which is checked at once. Its plugins are no programs: they run when they are on, and write only what these steps say.
            answer, for each step: `out`, the messages written, [kind, content]; `view`, the parts of the view that are others than after the step before (at the first, all);
            `sent`, what each plugin was sent, with the state only once, as `state`; and `ends`, the exit code, where the message ends the program.
  program   the program itself, with `arguments` and with `input`, a list as above, after which the input closes. answer: the exit code and every message but `V` and `W`.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import datetime
import gzip
import io
import itertools
import json
import logging
import math
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [one for one in (str(ROOT), str(ROOT / "tools")) if one not in sys.path]

import leafpeek  # noqa: E402
from leafpeek import held  # noqa: E402
from leafpeek.engine.asking import Asking  # noqa: E402
from leafpeek.engine.state import Event  # noqa: E402
from leafpeek.engine.inputs import PushInput  # noqa: E402
from leafpeek.engine.subscriptions import Subscriptions  # noqa: E402
from leafpeek.host import host as host_module  # noqa: E402
from leafpeek.host import plugins as bridge  # noqa: E402
from leafpeek.host import process as host_process  # noqa: E402
from leafpeek.host import settings as declared  # noqa: E402

from answers_host_wanted import as_in_rust  # noqa: E402

FORMAT = 1
BOOKS = {name: ROOT / "rust/books" / f"{name}.jsonl.gz" for name in ("settings", "plugin-protocol", "host-process")}
LARGEST = 2_000_000  # bytes of a book
AT_ONCE = 8
Case = dict[str, Any]


# --- Bytes, values and what must not stand in a book ---

def content(given: Mapping[str, Any]) -> bytes:
    if "hex" in given:
        return bytes.fromhex(given["hex"])
    if "fill" in given:
        return (given["start"] + given["fill"] * given["times"] + given["end"]).encode()
    return given["text"].encode()


def as_bytes(data: bytes | None) -> dict[str, str] | None:
    if data is None:
        return None
    try:
        return {"text": data.decode()}
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def typed(value: Any) -> Any:
    """A value from YAML as the book writes it."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return {"int": str(value)}
    if isinstance(value, float):
        return {"float": repr(value)}
    if isinstance(value, datetime.datetime):
        return {"time": value.isoformat()}
    if isinstance(value, datetime.date):
        return {"date": value.isoformat()}
    if isinstance(value, bytes):
        return {"bytes": value.hex()}
    if isinstance(value, set):
        return {"set": sorted((typed(one) for one in value), key=_line)}
    if isinstance(value, Mapping):
        return {"map": [[typed(name), typed(one)] for name, one in value.items()]}
    return [typed(one) for one in value]


def as_json(value: Any) -> Any:
    """The value itself, or its JSON as text where a book cannot hold it."""
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
    except ValueError:  # a UnicodeEncodeError is one
        return {"json_text": json.dumps(value)}
    return json.loads(json.dumps(value))


MADE_UP = re.compile(r"(Seller|Shop|Hero|Party) [A-Z0-9]\d*|Abcdefgh|Made-up wares|")
HOME_NETWORK = re.compile(r"(?<![\d.])(10\.\d+|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d+\.\d+(?![\d.])")
NAMED = ("seller", "character_name", "character_name_folded", "player", "players", "members")


def names(value: Any) -> Iterator[str]:
    """Every name of a character, a seller or a shop that the value holds where LeafPeek writes one."""
    if isinstance(value, Mapping):
        for name, one in value.items():
            if name in NAMED or name == "title" and "seller" in value:
                while isinstance(one, Mapping) and "value" in one:
                    one = one["value"]
                yield from (each for each in (one if isinstance(one, list) else [one]) if isinstance(each, str))
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        for one in value:
            yield from names(one)


def _of_this_computer() -> list[str]:
    folders = [str(place) for place in (ROOT, Path.home(), Path(tempfile.gettempdir()), Path(sys.prefix))]
    return [one.lower() for folder in folders for one in (folder, folder.replace("\\", "/"), folder.replace("\\", "\\\\"))]


def refuse(case: Case) -> None:
    """ValueError for a name that is not known as made up, a folder of this computer or an address of a home network. What it was is not told, since a message may be
    copied to where it must not stand."""
    if any(not MADE_UP.fullmatch(name) for name in names(case)):
        raise ValueError(f"{case['case']}: it has a name that is not among the made-up ones (MADE_UP). Nothing was written")
    text = json.dumps(case, ensure_ascii=False).lower()
    if any(place in text or json.dumps(place)[1:-1] in text for place in _of_this_computer()):
        raise ValueError(f"{case['case']}: it has a folder of this computer. Nothing was written")
    if HOME_NETWORK.search(text):
        raise ValueError(f"{case['case']}: it has an address of a home network. Nothing was written")


def _placed(value: Any, folder: Path | None = None) -> Any:
    """The value with the words that stand for this LeafPeek, its folder and its Python."""
    found = {leafpeek.__version__: "{version}"}
    for place, word in ((folder, "{folder}"), (Path(sys.executable), "{python}")):
        if place is not None:
            found |= {str(place): word, place.as_posix(): word}

    def change(one: Any) -> Any:
        if isinstance(one, str):
            for old, new in sorted(found.items(), key=lambda pair: -len(pair[0])):
                one = one.replace(old, new)
            return re.sub(r"\{folder\}[^\s:,\"]*", lambda path: path[0].replace("\\", "/"), one)
        if isinstance(one, Mapping):
            return {change(name): change(each) for name, each in one.items()}
        return [change(each) for each in one] if isinstance(one, (list, tuple)) else one

    return change(value)


# --- 1. Settings ---

PYTHON_S = re.compile(r"(?<=it has a value that cannot be read \()(?!lists or mappings|a list or mapping|a whole number of)[^;]*?(?=\)(;|$))|(?<=failed to decode base64 data: )[^;]*(?=\)(;|$))")


def _words(text: str) -> str:
    return PYTHON_S.sub("{Python's words}", text)


def _parse(given: Mapping[str, Any]) -> Any:
    try:
        values, why = declared.parse(content(given))
    except Exception as error:
        return {"raises": type(error).__name__}
    return {"values": None if values is None else typed(values), "why": _words(why)}


def _untyped(value: Any) -> Any:
    if isinstance(value, Mapping):
        (kind, one), = value.items()
        return int(one) if kind == "int" else float(one)
    return value


def _declarations(given: Mapping[str, Any]) -> Any:
    found, problems = declared.declarations(yaml.safe_load(given["yaml"]), given["owner"], given["core"])
    return {"settings": [_declared(one) for one in found], "local": [one.name for one in found if one.local], "comments": [one.comment() for one in found], "problems": problems,
            "tries": {one.name: [None if not fits else [typed(value)] for fits, value in map(one.fit, map(_untyped, given["tries"]))] for one in found}}


def _declared(setting: declared.Setting) -> Any:
    found = declared.declaration(setting)
    return found | {name: typed(found[name]) for name in ("default", "minimum", "maximum")}


def _groups(given: Mapping[str, Any]) -> Any:
    found, problems = declared.groups(yaml.safe_load(given["yaml"]), given["owner"])
    return {"groups": [vars(one) for one in found], "problems": list(problems)}


def _owner(given: Mapping[str, Any]) -> tuple[list[declared.Setting], bool]:
    """The settings of a file as the host of `leafpeek run` declares them, and whether its plugin was turned off once."""
    if "usual_rate" in given:
        found = declared.core_declarations()[0]
        return [declared.replace(one, default=given["usual_rate"], automatic=True) if one.name == host_module.RATE_SETTING else one for one in found], False
    if "plugin" in given:
        manifest = bridge.Manifest.read(bridge.OWN / given["plugin"])
        return declared.for_plugin(manifest.on, declared.declarations(manifest.settings, manifest.name)[0]), manifest.name in declared.TURNED_OFF_ONCE
    return declared.for_plugin(given["on"], declared.declarations(yaml.safe_load(given["yaml"]), "tester")[0]), given.get("turned_off_once", False)


STAMP = re.compile(r"\.broken-\d{8}-\d{6}")


def _file(given: Mapping[str, Any]) -> Any:
    settings, turned_off_once = _owner(given)
    holding = refusing = False
    meanwhile: bytes | None = None
    looks = 0

    def read(path: Path, tries: int = 1, sleep: Any = None) -> bytes:
        nonlocal looks, meanwhile
        looks += 1
        if holding:
            raise held.StillHeld(path)
        if meanwhile is not None and looks == 2:  # the look just before the file is replaced
            path.write_bytes(meanwhile)
            meanwhile = None
        return path.read_bytes()

    def move(old: Path, new: Path) -> None:
        if refusing:
            raise PermissionError(13, "refused")
        os.replace(old, new)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, mock.patch.object(held, "read", read), as_in_rust():
        path = Path(place) / "tester.yaml"
        file = declared.File(path, given["label"], given["title"], settings, move, lambda seconds: None, turned_off_once=turned_off_once)
        if given["file"] is not None:
            path.write_bytes(content(given["file"]))

        def now() -> dict[str, Any]:
            beside = {STAMP.sub(".broken-{time}", one.name): as_bytes(one.read_bytes()) for one in sorted(Path(place).iterdir()) if one != path}
            return {"values": {name: typed(value) for name, value in file.values.items()}, "unsaved": sorted(file.unsaved), "held_back": file.held_back,
                    "file": as_bytes(path.read_bytes()) if path.exists() else None, "beside": beside}

        before, answers = {"values": None, "unsaved": [], "held_back": False, "file": given["file"], "beside": {}}, []
        for step in given["steps"]:
            do, looks = step["do"], 0
            changed: Mapping[str, Any] = {}
            problems: list[str] = []
            if do in ("open", "check"):
                try:
                    changed, problems = ({}, file.open()) if do == "open" else file.check(step["at"])
                except Exception as error:
                    answers.append({"raises": type(error).__name__})
                    break
            elif do == "set":
                meanwhile = content(step["meanwhile"]) if "meanwhile" in step else None
                changed, problems = file.set(step["name"], file.by_name[step["name"]].fit(_untyped(step["value"]))[1])
            elif do == "finish":
                problems = file.finish()
            elif do == "write":
                path.write_bytes(content(step["file"]))
            elif do == "delete":
                path.unlink()
            elif do in ("hold", "let go"):
                holding = do == "hold"
            elif do in ("refuse", "allow"):
                refusing = do == "refuse"
            else:
                raise ValueError(do)
            after = now()
            answers.append(({"changed": {name: typed(value) for name, value in changed.items()}} if changed else {}) | ({"problems": [STAMP.sub(".broken-{time}", _words(one)) for one in problems]} if problems else {})
                           | {name: value for name, value in after.items() if value != before[name]})
            before = after
    return {"declared": [_declared(one) | {"comment": one.comment()} for one in settings], "steps": answers}


# --- 2. The plugin protocol ---

def _draw(given: Mapping[str, Any]) -> Any:
    try:
        message = given["message"]
        drawing = bridge.Drawing.of(json.loads(message["json_text"]) if isinstance(message, dict) and message.keys() == {"json_text"} else message, [declared.Group(name, "made up") for name in given.get("groups", ())])
    except bridge.Wrong as error:
        return {"refused": str(error)}
    told = {str(part): sorted(([*one[:3], *(dict(facts) for facts in one[3:])] for one in found), key=json.dumps) for part, found in sorted(drawing.explains.items())}
    return {"view": drawing.to_json()} | ({"told": told} if told else {}) | ({"items": sorted(drawing.items)} if drawing.items else {})


def altered(message: Any, at: list[Any], put: Mapping[str, Any]) -> Any:
    message = copy.deepcopy(message)
    place = message
    for one in at[:-1]:
        place = place[one]
    if "put" in put:
        place[at[-1]] = put["put"]
    else:
        del place[at[-1]]
    return message


def _changed(given: Mapping[str, Any], base: Mapping[str, Any]) -> Any:
    first = json.loads(json.dumps(_draw(base)))
    found = json.loads(json.dumps(_draw(base | {"message": altered(base["message"], given["at"], given)})))
    if "view" in found:
        found["view"] = {name: value for name, value in found["view"].items() if json.dumps(value) != json.dumps(first["view"][name])}
    return found


def _lines(given: Mapping[str, Any]) -> Any:
    run = object.__new__(bridge._Process)
    collected: list[Any] = []
    run._name, run._title, run._on_collect = "tester", "Tester", collected.append
    run._fresh_state()
    refused, panel, answers = "", (), []
    with _log():
        for one in given["lines"]:
            collected.clear()
            if "step" in one:
                run.stepped(one["step"])
            else:
                run._read_line((content(one) + b"\n")[:bridge.LONGEST])
            run._check_once()
            answers.append(({"refused": run.refused} if run.refused != refused else {}) | ({"panel": list(run.drawing.panel)} if run.drawing.panel != panel else {})
                           | ({"collect": as_json(list(collected))} if collected else {}))
            refused, panel = run.refused, run.drawing.panel
    return _placed(answers)


@contextlib.contextmanager
def _log() -> Iterator[list[str]]:
    """What LeafPeek logs from warnings up, and nothing of it on the screen."""
    lines: list[str] = []
    handler = logging.Handler(logging.WARNING)
    handler.emit = lambda record: lines.append(f"{record.levelname}: {record.getMessage()}")  # type: ignore[method-assign]
    logger = logging.getLogger("leafpeek")
    passed_on, logger.propagate = logger.propagate, False
    logger.addHandler(handler)
    try:
        yield lines
    finally:
        logger.removeHandler(handler)
        logger.propagate = passed_on


def _manifest(given: Mapping[str, Any]) -> Any:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, _log() as lines:
        folder = Path(place) / "tester"
        folder.mkdir()
        (folder / "plugin.yaml").write_bytes(content(given["file"]))
        found = bridge.find([Path(place)])
        answer = None
        if found:
            one, = found
            own, problems = declared.declarations(one.settings, one.name)
            answer = {"title": one.title, "short_title": one.short_title, "command": list(one.command), "events": list(one.events), "on": one.on,
                      "reads": None if one.reads is None else sorted(one.reads), "says_reads": one.says_reads, "groups": [vars(group) for group in one.groups],
                      "group_problems": list(one.group_problems), "settings": [_declared(setting) for setting in own], "setting_problems": problems}
        return _placed({"manifest": answer, "log": lines}, Path(place))


class _Program:
    """What stands for a plugin's program. It ends when it is asked to."""

    returncode = 0

    def __init__(self) -> None:
        self.stdin, self.stdout, self.stderr = io.BytesIO(), io.BytesIO(), io.BytesIO()
        self.run: Silent | None = None

    def running(self) -> bool:
        return self.run is None or not self.run._ending

    def end_all(self) -> bool:
        return True

    def wait(self, seconds: float) -> int:
        return 0


class Silent(bridge._Process):
    """A run of a plugin without a program and without threads of its own: what it is sent waits until it is taken, and what it writes is given by hand."""

    def __init__(self, *given: Any, **named: Any) -> None:
        super().__init__(*given, **named)
        self._program.run = self

    def _write(self) -> None:
        pass

    _read = _check = _write

    def _read_errors(self) -> None:
        self.output_ended.set()

    def taken(self) -> list[Any]:
        """What it was sent, in the order in which a program gets it."""
        with self._changed:
            lines = [*self._waiting, *([self._state] if self._state and not self._ending else [])]
            self._waiting.clear()
            self._state = None
        assert all(line.endswith(b"\n") and line.count(b"\n") == 1 for line in lines)
        return [as_json(json.loads(line)) for line in lines]


def _no_programs() -> Any:
    return mock.patch.object(bridge.platform, "processes", lambda: SimpleNamespace(start=lambda *given, **named: _Program()))


def _sent(given: Mapping[str, Any]) -> Any:
    settings, answers = dict(given["settings"]), []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, _no_programs(), _log():
        events = Subscriptions()
        manifest = bridge.Manifest("tester", "Tester", (sys.executable, "main.py"), Path(place), tuple(given["events"]), collects=given["collects"])
        collector = SimpleNamespace(folder=Path(place) / "tasks", pictures_from=given.get("pictures_from"), ask=lambda message, answer: answer({"type": "collected", "asked": message}),
                                    end=lambda: None) if given["collects"] else None
        plugins = bridge.Plugins([manifest], Path(place) / "data", events.subscribe, lambda name: settings, collector=collector, run=Silent)
        one, = plugins.all
        runs: list[Silent] = []
        try:
            for step in given["steps"]:
                do = step["do"]
                if do == "state":
                    plugins.step(step["at"], {"time": step["at"], **step["state"]})
                elif do == "event":
                    event = step["event"]
                    events.publish([Event(event["kind"], event["stint"], event["time"], event["sequence"], event["data"], **({"frequent": True} if event.get("frequent") else {}))])
                elif do == "settings":
                    settings |= step["settings"]
                    one.configure()
                elif do in ("click", "input", "page", "hand"):
                    for _ in range(step.get("times", 1)):
                        getattr(one, do)(*step["with"])
                elif do == "line":
                    one._process._read_line(content(step["line"]) + b"\n")
                elif do == "turn":
                    one.turn(step["on"])
                else:
                    raise ValueError(do)
                if one._process is not None and one._process not in runs:
                    runs.append(one._process)
                if step.get("wait"):
                    answers.append([])
                else:
                    answers.append([message for run in runs for message in run.taken()])
        finally:
            plugins.close()
        answers.append([message for run in runs for message in run.taken()])
        return _placed(answers, Path(place))


# --- 3. host-process ---

JSON_S = re.compile(r"[A-Z][^:]*: line \d+ column \d+ \(char \d+\)$|'utf-[\w-]+' codec can't decode .*$|'\w+' object is not subscriptable$|(list|string) indices must be .*$|Exceeds the limit \(4300 digits\).*$")


def _message(step: Mapping[str, Any]) -> bytes:
    if "raw" in step:
        return content(step["raw"])
    if "json" in step:
        data = json.dumps(step["json"]).encode()
    elif "picture" in step:
        head = json.dumps(step["head"]).encode() if "head" in step else b""
        data = (len(head).to_bytes(4, "big") + head if head else b"") + (ROOT / step["picture"]).read_bytes()
    else:
        data = content(step["content"]) if "content" in step else b""
    return host_process.message(step["kind"].encode(), data)


class _Host(host_module.Host):
    _runs_as = Silent
    _pause = _opening_pause = staticmethod(lambda seconds: None)


def _pages() -> dict[str, str]:
    """Each page as it is sent, with the word that stands for it."""
    found = {host_process.standalone(page): f"{{page of {page.parent.parent.name}}}" for page in sorted(bridge.OWN.glob("*/web/index.html"))}
    return found | {host_process.standalone(host_process.PANEL): "{panel page}"}


def _written(data: bytes, pages: Mapping[str, str]) -> list[list[Any]]:
    source, found = io.BytesIO(data), []
    while (one := host_process.read_message(source)) is not None:
        said = json.loads(one[1])
        if one[0] == b"G" and "html" in said:
            said["html"] = pages[said["html"]]
        if "problem" in said:
            said["problem"] = JSON_S.sub("{Python's words}", said["problem"])
        found.append([one[0].decode(), as_json(said)])
    return found


def _session(given: Mapping[str, Any]) -> Any:
    now, options, pages, answers = 0.0, given["options"], _pages(), []
    clock = SimpleNamespace(monotonic=lambda: now, sleep=lambda seconds: None)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, _no_programs(), _log(), as_in_rust(), mock.patch.object(host_module, "time", clock), \
            mock.patch.object(declared, "datetime", SimpleNamespace(now=lambda: datetime.datetime(2026, 1, 2, 3, 4, 5))):
        folder = Path(place) / "player"
        for name, file in given.get("settings", {}).items():
            path = folder / "settings" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content(file))
        frames, asking, out = PushInput(clock=lambda: now), Asking() if options.get("less") else None, io.BytesIO()
        host = _Host(frames, folder, browser=options.get("browser", False), checking=options.get("checking", False), hide_computer=True, asking=asking, reads=())
        process = host_process.Process(host, frames, out, asking)
        before: dict[str, Any] = {}
        try:
            for step in given["steps"]:
                now = step["at"]
                out.seek(0)
                out.truncate()
                if "do" not in step:
                    process.read(io.BytesIO(_message(step)))
                    if process._failure is not None:
                        raise process._failure
                elif step["do"] == "line":
                    run = host._by_name[step["plugin"]]._process
                    run._read_line(content(step["line"]) + b"\n")
                    run._check_once()
                elif step["do"] == "step":
                    if (seen := frames.poll()) is not None:
                        host.engine.process(seen)
                    host._step(now)
                else:
                    raise ValueError(step["do"])
                process.ask()
                view = json.loads(json.dumps(host.view(), allow_nan=False))
                answer: dict[str, Any] = {}
                if written := _written(out.getvalue(), pages):
                    answer["out"] = written
                if other := {name: value for name, value in view.items() if name not in before or json.dumps(value) != json.dumps(before[name])}:
                    answer["view"] = other
                sent: dict[str, Any] = {}
                for plugin in host._plugins.all:
                    if plugin._process is not None and (messages := plugin._process.taken()):
                        states, others = [[one for one in messages if (one.get("type") == "state") is wanted] for wanted in (True, False)]
                        if others:
                            sent[plugin.manifest.name] = others
                        if states:
                            sent["state"], = states
                if sent:
                    answer["sent"] = sent
                if process.code:
                    answer["ends"] = process.code
                before = view
                answers.append(answer)
        finally:
            host._plugins.close()
            host.engine.stop()
        return _placed(answers, folder)


def _program(given: Mapping[str, Any]) -> Any:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        path = os.pathsep.join([str(ROOT), *filter(None, [os.environ.get("PYTHONPATH")])])
        ended = subprocess.run([sys.executable, "-m", "leafpeek", "host-process", str(Path(place) / "player"), *given["arguments"]], input=b"".join(map(_message, given["input"])),
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=os.environ | {"LEAFPEEK_DATA": str(Path(place) / "data"), "PYTHONPATH": path}, timeout=120)
        return _placed({"code": ended.returncode, "out": [one for one in _written(ended.stdout, _pages()) if one[0] not in "VW"]}, Path(place))


# --- The books ---

DOES: dict[str, Callable[[Any], Any]] = {"parse": _parse, "declarations": _declarations, "groups": _groups, "file": _file, "draw": _draw, "lines": _lines, "manifest": _manifest,
                                         "sent": _sent, "session": _session, "program": _program}


def answered(case: Mapping[str, Any], drawings: Mapping[str, Any]) -> Case:
    """The case with Python's answer. `drawings` are those of the book, by name."""
    given = case["given"]
    answer = _changed(given, drawings[given["of"]]) if case["do"] == "changed" else DOES[case["do"]](given)
    return {"case": case["case"], "do": case["do"], "given": given, "answer": json.loads(json.dumps(answer, allow_nan=False))}


def drawings_of(cases: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    return {case["case"]: case["given"] for case in cases if case["do"] == "draw"}


def read(name: str, path: Path | None = None) -> list[Case]:
    with gzip.open(path or BOOKS[name], "rt", encoding="utf-8") as file:
        head = json.loads(next(file))
        if head != {"book": name, "format": FORMAT}:
            raise ValueError(f"this is not the book {name} in the form {FORMAT}")
        return [json.loads(line) for line in file]


def _line(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"


def write(name: str, cases: Iterable[Mapping[str, Any]], path: Path | None = None) -> None:
    """The same cases always give the same file: gzip's own time is left out."""
    cases = list(cases)
    if len({case["case"] for case in cases}) < len(cases):
        raise ValueError("two cases have one name")
    drawings = drawings_of(cases)
    found = [answered(case, drawings) for case in cases]
    for case in found:
        refuse(case)
    data = gzip.compress("".join(map(_line, [{"book": name, "format": FORMAT}, *found])).encode(), 9, mtime=0)
    if len(data) > LARGEST:
        raise ValueError(f"the book {name} is too large: {len(data):,} bytes")
    (path or BOOKS[name]).write_bytes(data)


def _where(said: Any, now: Any, place: str = "") -> str:
    """The first place at which two answers differ."""
    if isinstance(said, dict) and isinstance(now, dict):
        for name in [*said, *(name for name in now if name not in said)]:
            if name not in said or name not in now or _line(said[name]) != _line(now[name]):
                return _where(said.get(name), now.get(name), f"{place}.{name}")
    if isinstance(said, list) and isinstance(now, list) and len(said) == len(now):
        for number, (one, other) in enumerate(zip(said, now)):
            if _line(one) != _line(other):
                return _where(one, other, f"{place}[{number}]")
    return place.lstrip(".") or "the whole answer"


# What two groups of the Market Analyzer's plugin.yaml say of themselves since version 0.4, and what they said when Python wrote the book.
SAID_NOW = {
    "Each row's price and what the item sold for; in your shop also what others ask and an NPC shop pays, and at \"To sell\".": "Each row's price and what the item sold for; in your own shop also what shops ask for it.",
    "In others' shops and beside the window \"To sell\", the last price you listed that item for, and how long ago.": "In others' shops, the last price you listed that item for in your own shop, and how long ago."}


def _as_then(answer: Any) -> Any:
    line = _line(answer)
    for now, then in SAID_NOW.items():
        line = line.replace(_line(now)[:-1], _line(then)[:-1])
    return json.loads(line)


def differences(cases: Iterable[Mapping[str, Any]], drawings: Mapping[str, Any]) -> Iterator[str]:
    """The cases that Python answers otherwise than the book, each with the first place that differs."""
    for case in cases:
        now = _as_then(answered(case, drawings)["answer"])
        if _line(now) != _line(case["answer"]):
            yield f"{case['case']}: {_where(case['answer'], now)}"


def _part(name: str, part: int) -> tuple[int, list[str]]:
    cases = read(name)
    return len(cases[part::AT_ONCE]), list(differences(cases[part::AT_ONCE], drawings_of(cases)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "write"))
    parser.add_argument("books", nargs="*", help=f"only these: {', '.join(BOOKS)}")
    given = parser.parse_args()
    chosen = given.books or list(BOOKS)
    if given.do == "check":
        wrong = 0
        with ProcessPoolExecutor(AT_ONCE) as pool:
            for name in chosen:
                found = list(pool.map(_part, itertools.repeat(name), range(AT_ONCE)))
                told = [one for _, lines in found for one in lines]
                print(*told, f"{name}: {sum(count for count, _ in found)} cases, {len(told)} differ", sep="\n")
                wrong += len(told)
        return bool(wrong)
    import answers_host_made as made

    for name in chosen:
        cases = made.CASES[name]()
        write(name, cases)
        print(f"{name}: {len(cases)} cases, {BOOKS[name].stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
