"""The Market Analyzer's answer book: evenings, each a list of the messages that the plugin gets, and Python's answer after every one of them.

    python tools/answers_market.py check                       the Python in this folder still answers as the book says
    python tools/answers_market.py write                       every answer of the book anew, from its own evenings
    python tools/answers_market.py record <pytest's words>     runs these tests, and puts the evenings that they play into the book
    python tools/answers_market.py fewest <pytest's words>     the same, and then keeps only as few evenings as take every branch that all of them take

The book is `rust/books/market.jsonl.gz`: gzip, UTF-8, an object in each line. The first line is the head. An evening is then a line
`{"evening": name, "database": ..., "notice": text}`, followed by a line for each step:

- `at`: what the clock says during the step, in seconds. Nothing else tells the plugin the time.
- `message`: as the host sends it on standard input: `state`, `settings`, `event`, `input`, `page` or `click`.
- `draw`: the plugin's message after it, as on standard output, but only those of `shapes`, `panel`, `explains`, `web_panel`, `overview` and `data` that differ
  from the last ones of this evening. One that is missing from the message is null, and before the first message all are. `settings` and `event` are
  answered by no message, so they have no `draw`.
- `database`: the rows that are gone and new since the step before, `{table: {"gone": [...], "new": [...]}}`. A row is a list with its rowid first.

`database` of an evening is null for a new, empty file. Else it is `{"schema": [SQL statements], "rows": {table: rows}}`, for a file made before LeafPeek
opens it, whose first step then also tells what opening it changed. Bytes are written as `{"bytes": hexadecimal}`.

Numbers are compared as numbers: 1 and 1.0 are equal.

The repository is public, so no name of a real player may get into the book. `record` leaves out the tests that read the owner's recordings, and nothing is
written that has a seller, a shop's title or a player who is not among the made-up ones (`MADE_UP`). A new made-up name is added there by hand."""

from __future__ import annotations

import argparse
import contextlib
import gzip
import importlib.util
import io
import json
import os
import pickle
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "rust/books/market.jsonl.gz"
MAIN = ROOT / "leafpeek/plugins/market_analyzer/main.py"
FORMAT = 1
DRAWN = ("shapes", "panel", "explains", "web_panel", "overview", "data")
RECORDING = "LEAFPEEK_EVENINGS"  # the folder where the tests' processes leave what they recorded

NAMED = {"seller", "title"}  # columns of the database, and fields of a shop's value
PLAYERS = ("character_name", "character_name_folded")
MADE_UP = re.compile(r"""(Seller|Shop|Hero|HerI|Herl|Both|Clean|Dear|Few)\ [A-Z0-9]\d* | t+ | S+ | W+ | Ivy | IvoIl | lvoll | Madeup | Wwillowbarkmm | Mine | <i>y</i>
    | <img\ src=z> | Another(\ title)? | (First|Other|Made-up|Other\ made-up)\ wares | Made-up\ wores | Made\ wares\ 4\ Sale | Ores\ and\ more
    | Cheap\ ores,\ scrolls\ and\ more\ besides""", re.VERBOSE)

Rows = dict[str, list[list[Any]]]


def _value(value: Any) -> Any:
    return {"bytes": value.hex()} if isinstance(value, bytes) else value


def _given(value: Any) -> Any:
    return bytes.fromhex(value["bytes"]) if isinstance(value, dict) else value


def contents(db: sqlite3.Connection) -> Rows:
    """Every table's rows in the order of their rowids."""
    tables = [name for name, in db.execute("select name from sqlite_master where type = 'table' and name not like 'sqlite_%' order by name")]
    return {table: [[_value(one) for one in row] for row in db.execute(f'select rowid, * from "{table}" order by rowid')] for table in tables}


def before_opening(db: sqlite3.Connection) -> dict[str, Any] | None:
    """A database as an evening begins with it, None for one without rows."""
    rows = contents(db)
    if not any(rows.values()):
        return None
    schema = [sql for sql, in db.execute("select sql from sqlite_master where sql is not null and name not like 'sqlite_%' order by type = 'table' desc, name")]
    return {"schema": schema, "rows": {table: its for table, its in rows.items() if its}}


def changes(before: Rows, after: Rows) -> dict[str, dict[str, list]]:
    found = {}
    for table in sorted(before.keys() | after.keys()):
        old, new = ({json.dumps(row): row for row in rows.get(table, ())} for rows in (before, after))
        gone, added = [row for key, row in old.items() if key not in new], [row for key, row in new.items() if key not in old]
        if gone or added:
            found[table] = {"gone": gone, "new": added}
    return found


def names(evening: Mapping[str, Any], steps: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    """Every seller, title and player that an evening is given. Its answers can only name the same ones."""
    if (database := evening["database"]) is not None:
        db = sqlite3.connect(":memory:")
        for sql in database["schema"]:
            db.execute(sql)
        for table, rows in database["rows"].items():
            for place, one in enumerate(db.execute(f'pragma table_info("{table}")'), 1):  # the rowid stands before the columns
                if one[1] in NAMED:
                    yield from (str(row[place]) for row in rows if row[place])
        db.close()
    for step in steps:
        values = step["message"].get("values") or {}
        yield from (str(values[name]["value"]) for name in PLAYERS if name in values and values[name]["value"])
        shop = (values.get("player_shop") or {}).get("value") or {}
        yield from (str(shop[name]) for name in NAMED if shop.get(name))


def refuse_real_names(evening: Mapping[str, Any], steps: Iterable[Mapping[str, Any]]) -> None:
    """The name itself is not told, since a message may be copied to where a real one must not stand."""
    if strange := sum(not MADE_UP.fullmatch(name) for name in names(evening, steps)):
        raise ValueError(f"{evening['evening']}: {strange} names of sellers, titles or players are not among the made-up ones (MADE_UP). Nothing was written")


def _made(path: Path, database: Mapping[str, Any]) -> None:
    db = sqlite3.connect(path)
    with db:
        for sql in database["schema"]:
            db.execute(sql)
        for table, rows in database["rows"].items():
            names = [f'"{one[1]}"' for one in db.execute(f'pragma table_info("{table}")')]
            db.executemany(f'insert into "{table}" (rowid, {", ".join(names)}) values ({", ".join("?" * (len(names) + 1))})', [[_given(one) for one in row] for row in rows])
    db.close()


def answered(evening: Mapping[str, Any], steps: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
    """The steps with Python's answers. The plugin is loaded anew, so that nothing of another evening is left in it."""
    from leafpeek.plugins.market_analyzer.store import Store

    spec = importlib.util.spec_from_file_location("_market_analyzer_of_an_evening", MAIN)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plugin, analyzer, out = module.plugin, module.analyzer, io.StringIO()
    plugin._out = out
    now = 0.0
    analyzer.clock = lambda: now
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        store, known = Store(":memory:"), {}
        if evening["database"] is not None:
            store.close()
            _made(Path(folder) / "scans.sqlite3", evening["database"])
            store = Store(Path(folder) / "scans.sqlite3")
            known = {table: [list(row) for row in rows] for table, rows in evening["database"]["rows"].items()}
        analyzer.open(store, evening["notice"])
        drawn = dict.fromkeys(DRAWN)
        try:
            for step in steps:
                now, answer = step["at"], {"at": step["at"], "message": step["message"]}
                out.seek(0)
                out.truncate()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):  # the plugin's log
                    plugin.receive(step["message"])
                if sent := out.getvalue():
                    message = json.loads(sent)
                    shown = {name: message.get(name) for name in DRAWN}
                    answer["draw"] = {name: shown[name] for name in DRAWN if shown[name] != drawn[name]}
                    drawn = shown
                after = contents(store._db)
                answer["database"] = changes(known, after)
                known = after
                yield answer
        finally:
            store.close()


def read(path: Path = BOOK) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    found: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    with gzip.open(path, "rt", encoding="utf-8") as file:
        next(file)
        for line in file:
            one = json.loads(line)
            if "evening" in one:
                found.append((one, []))
            else:
                found[-1][1].append(one)
    return found


def write(evenings: Iterable[tuple[Mapping[str, Any], Iterable[Mapping[str, Any]]]], path: Path = BOOK) -> None:
    """The same evenings always give the same file: gzip's own time is left out."""
    lines: list[Any] = [{"book": "market", "format": FORMAT}]
    for evening, steps in evenings:
        steps = list(steps)
        refuse_real_names(evening, steps)
        lines += [evening, *answered(evening, steps)]
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n" for line in lines)
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def differences(evenings: Iterable[tuple[Mapping[str, Any], list[Mapping[str, Any]]]]) -> Iterator[str]:
    """Where Python's answers are others than the book's: the first step of each evening, and what differs there."""
    for evening, steps in evenings:
        for number, (said, now) in enumerate(zip(steps, answered(evening, steps), strict=True), 1):
            now = json.loads(json.dumps(now))
            if other := [name for name in ("draw", "database") if said.get(name) != now.get(name)]:
                parts = [part for name in other for part in sorted({*(said.get(name) or {}), *(now.get(name) or {})})
                         if (said.get(name) or {}).get(part) != (now.get(name) or {}).get(part)]
                yield f"{evening['evening']}, step {number}: {', '.join(parts)}"
                break


# --- Which evenings are needed ---

def branches(one: tuple[Mapping[str, Any], list[Mapping[str, Any]]]) -> set[tuple[str, int, int, int]]:
    """Which ways this evening takes at the branches of the plugin's own files: the file, the function's line, and from where to where."""
    watch, events, found = sys.monitoring, sys.monitoring.events, set()
    folder = str(MAIN.parent)

    def taken(code: Any, at: int, to: int) -> Any:
        if code.co_filename.startswith(folder):
            found.add((Path(code.co_filename).name, code.co_firstlineno, at, to))
        return watch.DISABLE  # each way is told once

    watch.use_tool_id(watch.COVERAGE_ID, "answers_market")
    try:
        for kind in (events.BRANCH_LEFT, events.BRANCH_RIGHT):
            watch.register_callback(watch.COVERAGE_ID, kind, taken)
        watch.restart_events()
        watch.set_events(watch.COVERAGE_ID, events.BRANCH_LEFT | events.BRANCH_RIGHT)
        for _ in answered(*one):
            pass
    finally:
        watch.set_events(watch.COVERAGE_ID, 0)
        watch.free_tool_id(watch.COVERAGE_ID)
    return found


def fewest(taken: list[set]) -> list[int]:
    """The places of a few that together have all: always the one with the most that are still missing, the first of equal ones."""
    left, chosen = set().union(*taken), []
    while left:
        best = max(range(len(taken)), key=lambda one: len(taken[one] & left))
        chosen.append(best)
        left -= taken[best]
    return sorted(chosen)


# --- What the tests play. This file is also a plugin of pytest, which `record` starts. ---

class _Heard:
    """What one Analyzer of a test was given."""

    def __init__(self, database: Mapping[str, Any] | None, notice: str) -> None:
        self.database, self.notice, self.steps, self.settings = database, notice, [], {}

    def hear(self, at: float, message: Mapping[str, Any]) -> None:
        self.steps.append({"at": at, "message": json.loads(json.dumps(message, allow_nan=False))})


_heard: list[tuple[Any, _Heard]] = []  # with each Analyzer itself, so that no second one gets its place in memory


def _listen() -> None:
    from leafpeek.host.plugins import plain
    from leafpeek.plugins.market_analyzer import main, page

    def of(analyzer: Any) -> _Heard | None:
        return next((heard for one, heard in _heard if one is analyzer), None)

    def before(cls: type, name: str, hear: Any) -> None:
        old = getattr(cls, name)

        def new(self: Any, *given: Any, **named: Any) -> Any:
            hear(self, *given, **named)
            return old(self, *given, **named)

        setattr(cls, name, new)

    def opened(analyzer: Any, store: Any, notice: str = "") -> None:
        if store._db is None:  # another program holds the file: such evenings are written by hand
            return
        with contextlib.suppress(sqlite3.Error):  # a test's locked or damaged file, the same
            _heard.append((analyzer, _Heard(before_opening(store._db), notice)))

    def drawn(analyzer: Any, state: Any, settings: Mapping[str, Any]) -> None:
        if (heard := of(analyzer)) is None:
            return
        at = analyzer.clock()
        if dict(settings) != heard.settings:
            heard.settings = dict(settings)
            heard.hear(at, {"type": "settings", "settings": heard.settings})
        said = plain(state)
        said["areas"] = {name: area for name, area in said["areas"].items() if area is not None}  # a host leaves out what is nowhere
        heard.hear(at, {"type": "state", **said})

    def moved(analyzer: Any, data: Mapping[str, Any]) -> None:
        if (heard := of(analyzer)) is not None:
            heard.hear(analyzer.clock(), {"type": "event", "event": {"kind": "whereabouts_changed", "time": analyzer.clock(), "stint": 1,
                                                                            "sequence": len(heard.steps) + 1, "data": plain(data)}})

    def searched(its: Any, text: str) -> None:
        for analyzer, heard in _heard:
            if analyzer.page is its:
                heard.hear(analyzer.clock(), {"type": "input", "id": "search", "text": text})

    before(main.Analyzer, "open", opened)
    before(main.Analyzer, "rows", drawn)
    before(main.Analyzer, "moved", moved)
    before(page.Page, "search", searched)


def pytest_configure() -> None:
    if RECORDING in os.environ:
        _listen()


def pytest_runtest_setup() -> None:
    _heard.clear()


def pytest_runtest_teardown(item: Any) -> None:
    if RECORDING not in os.environ:
        return
    name = f"{item.path.name}::{item.name}"
    found = [({"evening": name if len(_heard) == 1 else f"{name} ({number})", "database": heard.database, "notice": heard.notice}, heard.steps)
             for number, (_, heard) in enumerate(_heard, 1) if heard.steps]
    _heard.clear()
    with open(Path(os.environ[RECORDING]) / f"{os.getpid()}.pickle", "ab") as file:
        for one in found:
            pickle.dump(one, file)


def recorded(words: list[str]) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """The evenings that these tests play, by name."""
    found = []
    with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
        path = os.pathsep.join([str(ROOT / "tools"), str(ROOT)])
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "answers_market", "-m", "not owner_data", *words], cwd=ROOT, env=os.environ | {RECORDING: folder, "PYTHONPATH": path}, check=True)
        for file in Path(folder).glob("*.pickle"):
            with file.open("rb") as opened, contextlib.suppress(EOFError):
                while True:
                    found.append(pickle.load(opened))
    return sorted(found, key=lambda one: one[0]["evening"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "write", "record", "fewest"))
    given, words = parser.parse_known_args()
    if given.do == "check":
        evenings = read()
        found = list(differences(evenings))
        print(*found, f"{len(evenings)} evenings, {sum(len(steps) for _, steps in evenings)} steps, {len(found)} evenings differ", sep="\n")
        return bool(found)
    evenings = read() if BOOK.exists() else []
    if given.do in ("record", "fewest"):
        new = recorded(words)
        names = {evening["evening"] for evening, _ in new}
        evenings = sorted([one for one in evenings if one[0]["evening"] not in names] + new, key=lambda one: one[0]["evening"])
    if given.do == "fewest":
        with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
            taken = list(pool.map(branches, evenings, chunksize=16))
        print(f"{len(evenings)} evenings take {len(set().union(*taken))} ways")
        evenings = [evenings[one] for one in fewest(taken)]
    write(evenings)
    print(f"{len(evenings)} evenings, {sum(len(steps) for _, steps in evenings)} steps, {BOOK.stat().st_size / 1000:.0f} kB")
    return 0


sys.path[:0] = [str(ROOT)]  # also in the processes that `fewest` starts

if __name__ == "__main__":
    sys.exit(main())
