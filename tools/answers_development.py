"""Writes what the Development plugin answers the host, message by message. The Rust plugin then has to answer the same.

    python tools/answers_development.py write   plays made-up sessions and writes rust/books/development.jsonl.gz
    python tools/answers_development.py check   says whether Python still answers so, and writes nothing

The book is JSON, a line for each step, packed with gzip; the first line is {"book": "development", "format": 1}. A step is one of

- {"session": a number}: a new, empty folder and a new plugin. Its task files are in `tasks`, and its results in `results`;
- {"files": {path: text, or null for a folder}, "gone": [path]}: what is written there, and what is deleted;
- {"given": a message of the host, "answer": [what the plugin sends]}.

{folder} in a text stands for the session's folder. The sessions come from a generator with a fixed beginning, which presses the buttons that the last
drawing had, lets time pass, and answers as the host does, sometimes late, twice or for another task. Every name in them is made up."""

from __future__ import annotations

import gzip
import io
import json
import random
import shutil
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from leafpeek.devtools.development import main as development  # noqa: E402

BOOK = ROOT / "rust" / "books" / "development.jsonl.gz"
SESSIONS, STEPS = 160, 60
WORK = "leafpeek.work/2026-12-01-made-up"
STEP_TEXTS = ("Scroll the list.", "1. Open the shop.\n2. Rest the pointer\n   on an item.\n\n 3. Close it.", "Do this:\n- one\n- two -three\n-four\n10. ten.\n11.no",
              "  Größe \t messen\u00a0hier \n", "1.\n2. two\n-\n", "word " * 150)
GOOD = ({"kind": "recording"}, {"kind": "recording", "seconds": 1}, {"kind": "recording", "seconds": 90, "platform": "mac"}, {"kind": "recording", "seconds": 600, "amount": 50},
        {"kind": "capture"}, {"kind": "capture", "delay": 0, "amount": 3}, {"kind": "capture", "delay": 5}, {"kind": "capture", "delay": 30, "platform": "windows", "amount": 2},
        {"kind": "capture", "platform": "any"}, {"kind": "capture", "platform": "mac"}, {"kind": "recording", "platform": "windows"})
WRONG = ("", "- a list\n", "just text", "title: [", "a: b: c", "title: \x01", "? [1, 2]\n: 3\n", "kind: capture\n", "{}", "title: 5\n", "title: '   '\n", f"title: {'x' * 61}\n", "1: 2\n", "true: 2\n", "null: 2\n",
         "1.50: 2\n", "2026-12-01: 2\n", "zebra: 1\napple: 2\n", "title: a\ntitle: b\n", "title: One\nwork: here\n", "title: One\nwork: leafpeek.work/\n", "title: One\nwork: 5\n",
         f"title: One\nwork: {WORK}\nkind: film\n", f"title: One\nwork: {WORK}\nkind: capture\nseconds: 5\n", f"title: One\nwork: {WORK}\nkind: recording\ndelay: 5\n",
         *(f"title: One\nwork: {WORK}\nkind: capture\ninstructions: Go.\n{more}\n" for more in (
             "amount: 0", "amount: 51", "amount: true", "amount: 2.0", "amount: '3'", "amount: null", "amount: 0x10", "amount: 99999999999999999999999", "delay: 31", "delay: -1", "platform: Mac", "platform: ''",
             "platform: true", "platform: [mac]", "colour: red")),
         *(f"title: One\nwork: {WORK}\nkind: recording\ninstructions: Go.\n{more}\n" for more in ("seconds: 0", "seconds: 601", "seconds: 1.5")),
         f"title: One\nwork: {WORK}\nkind: capture\n", f"title: One\nwork: {WORK}\nkind: capture\ninstructions: {'x' * 1001}\n", f"title: One\nwork: {WORK}\nkind: capture\ninstructions: [a]\n")


def recording(notes: str, times: list[Any], broken: str = "") -> str:
    lines: list[dict[str, Any]] = [{"type": "header", "format": 1, "notes": notes}, *({"type": "frame", "t": time} for time in times)]
    return "".join(json.dumps(line) + "\n" for line in lines) + broken


def state(time: float) -> dict[str, Any]:
    return {"type": "state", "time": time, "scale": 1, "text_size": 13, "picture_time": time, "new_picture_time": time, "values": {}, "areas": {}, "unread": []}


class Session:
    """A plugin with a folder of its own. Each step gives its line of the book."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        self.plugin = development.DevelopmentPlugin()
        self.drawn: dict[str, Any] = {}

    def files(self, files: dict[str, str | None], gone: tuple[str, ...] = ()) -> dict[str, Any]:
        for name in gone:
            shutil.rmtree(self.folder / name, ignore_errors=True)
        for name, text in files.items():
            path = self.folder / name
            if text is None:
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
        return {"files": files, "gone": list(gone)}

    def send(self, message: dict[str, Any]) -> dict[str, Any]:
        real, development.REPOSITORY = development.REPOSITORY, self.folder
        self.plugin._out = out = io.StringIO()
        development.plugin = self.plugin  # `draw` asks the module's
        self.plugin._draw = development.draw
        try:
            self.plugin.receive(json.loads(json.dumps(message).replace("{folder}", str(self.folder))))
        finally:
            development.REPOSITORY = real
        answer = [json.loads(line) for line in out.getvalue().replace(json.dumps(str(self.folder))[1:-1], "{folder}").splitlines()]
        self.drawn = next((one for one in answer if one["type"] == "draw"), self.drawn)
        return {"given": message, "answer": answer}

    def buttons(self) -> list[str]:
        found: list[str] = []

        def look(what: Any) -> None:
            if isinstance(what, dict):
                if isinstance(what.get("id"), str):
                    found.append(what["id"])
                what = list(what.values())
            if isinstance(what, list):
                for one in what:
                    look(one)
        look(self.drawn.get("panel"))
        return found


def played(session: Session, random_: random.Random) -> Iterator[dict[str, Any]]:
    """One made-up session."""
    tasks = [f"{random_.choice('abcde')}-{n}" for n in range(random_.choice((0, 1, 1, 2, 3, 4)))]
    files: dict[str, str | None] = {}
    for n, task in enumerate(tasks):
        fields = {"title": f"Task {n}", "work": WORK, "instructions": random_.choice(STEP_TEXTS), **random_.choice(GOOD)}
        files[f"tasks/{task}.yaml"] = "".join(f"{name}: {json.dumps(value)}\n" for name, value in fields.items())
    for n in range(random_.choice((0, 0, 0, 1, 3))):
        files[f"tasks/{random_.choice(('Upper', 'under_score', 'a.b', 'x' * 61, '-dash', f'wrong-{n}', f'wrong-{n}', f'wrong-{n}'))}.yaml"] = random_.choice(WRONG)
    if random_.random() < 0.05:
        files["tasks/folder.yaml"] = None
    if tasks or random_.random() < 0.7:
        files["tasks/notes.txt"] = "Not a task."
    others = [*tasks, "old-task"]

    def result(task: str) -> tuple[str, str]:
        times = [[], [0.0], [0.0, 0.25], [0.0, 61.9, 125.0], [5], [0.0, "x"], [0.0, None], [0.0, "7.5"]][random_.choice((0, 1, 1, 1, 2, 3, 3, 4, 5, 6))]
        notes = random_.choice((f"task {task}",) * 5 + ("something else",))
        return f"results/{task}/{task}-{random_.choice((1, 2, 3, 9, 10))}/recording.jsonl", recording(notes, times, random_.choice(("", "", "", "{half", "{broken}\n")))

    for _ in range(random_.choice((0, 0, 1, 2, 4))):
        name, text = result(random_.choice(others))
        files[name] = text
    yield session.files(files)
    hello: dict[str, Any] = {"type": "hello", "protocol": 1, "data_folder": "{folder}/own", "leafpeek": "0", "settings": {}}
    if random_.random() < 0.93:
        hello["tasks_folder"] = "{folder}/results"
    if random_.random() < 0.8:
        hello["pictures_from"] = random_.choice(("mac", "mac", "windows", "linux"))
    yield session.send(hello)
    time, asked, names = random_.choice((0.0, 1000.5)), [], [f"{task}-{n}" for task in others for n in (1, 2, 3, 10)]
    for _ in range(STEPS):
        what = random_.random()
        if what < 0.35:
            time += random_.choice((0.0, 0.1, 0.5, 1, 1, 2.25, 5, 5, 11, 30, 30, 61, 125, 240.5, 700))
            line = session.send(state(time))
        elif what < 0.72 and (buttons := session.buttons()):
            line = session.send({"type": "click", "id": random_.choice(buttons)})
        elif what < 0.76 and tasks:
            name, text = result(random_.choice(tasks))
            line = session.files({name: text}, (str(Path(result(random_.choice(tasks))[0]).parent),) if random_.random() < 0.3 else ())
        else:
            about = random_.choice(asked) if asked and random_.random() < 0.8 else {"kind": random_.choice(("capture", "record", "stop", "discard", "report", "other")), "task": random_.choice(others)}
            kind = about["kind"]
            message = {"type": "collected", "kind": kind, "task": about.get("task", ""), "status": random_.choice({"record": ("started", "started", "saved", "saved", "failed", "refused"), "discard": (
                "discarded", "discarded", "failed", "refused")}.get(kind, ("saved", "saved", "failed", "refused"))), "name": about.get("name") or random_.choice(names), "text": random_.choice((
                    "saved a-1", "It could not be written: no room", "", "größer"))}
            if random_.random() < 0.06:
                del message[random_.choice(("name", "text", "status", "task"))]
            line = session.send(message)
        asked = (asked + [one for one in line.get("answer", ()) if one["type"] == "collect"])[-4:]
        yield line


def made() -> Iterator[dict[str, Any]]:
    with tempfile.TemporaryDirectory() as folder:
        for number in range(SESSIONS):
            yield {"session": number}
            yield from played(Session(Path(folder).resolve() / "session"), random.Random(number))


def read(path: Path = BOOK) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file][1:]


def write(path: Path = BOOK) -> None:
    lines = [{"book": "development", "format": 1}, *made()]
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines)
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def main() -> int:
    if sys.argv[1:] == ["write"]:
        write()
        return 0
    if sys.argv[1:] == ["check"]:
        same = json.loads(json.dumps(list(made()))) == read()
        print("Python answers as the book says" if same else "Python answers otherwise than the book")
        return 0 if same else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
