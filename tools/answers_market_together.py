"""Several LeafPeeks on one database: what each draws, and what stands in the file after every step.

    python tools/answers_market_together.py write                 rust/books/market-together.jsonl.gz: of the tests below as few as take every branch, without the long `every_order`
    python tools/answers_market_together.py made                  only the evenings by chance (tools/answers_market_chance.py) are written into the book anew
    python tools/answers_market_together.py check                 the Python in this folder still answers as the book says
    python tools/answers_market_together.py all <file> [<pytest's words>]     every one of these tests
    python tools/answers_market_together.py mixed <book> <leafpeek-dev>       the book once more, where every second LeafPeek of an evening is the one in Rust

The evenings are those of `TESTS`; `write` keeps all of `KEPT`. The book is gzip, UTF-8, an object in each line, the head first. An
evening is a line `{"together": name}`, followed by a line for each step. Each has `at`, what the clock says, and one of these:

- `{"store": number, "file": number, "opened": true or false, "wait": milliseconds, "waits": [the usual one, the short one], "bytes": ...}`: a store is opened, by
  `Store.opened` or by `Store`. `bytes` (zlib, base64): what a test put in the file's place before. The answer is `notice`, or `error`.
- `{"game": number, "store": number, "notice": text}`: an analyzer begins with this store.
- `{"game": number, "message": ...}`: what the host sends it, as in the book of evenings, with `draw` in the answer as there.
- `{"game": number, "stop": true}`: the plugin ends. `{"store": number, "close": true}`: the program is killed.
- `{"other": number, "file": number, "sql": text, "given": [...]}` and `{"other": number, "close": true}`: another program, such as one that holds the file locked.

`error` is true where Python raises. `database` says which rows of the step's file are gone and new, or "refused" while they cannot be read."""

from __future__ import annotations

import argparse
import base64
import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import os
import pickle
import sqlite3
import subprocess
import sys
import tempfile
import zlib
from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers_market as evenings  # noqa: E402

BOOK = ROOT / "rust/books/market-together.jsonl.gz"
FORMAT = 1
KEPT = "tests/test_market_two_beside.py"  # each of these is there for a rule, whichever branches it takes
TESTS = ("tests/test_market_two_writers.py", "tests/test_market_locked_start.py", KEPT)
RECORDING = "LEAFPEEK_TOGETHER"
Step = dict[str, Any]
Evening = tuple[dict[str, Any], list[Step]]


# --- What the tests do. This file is also a plugin of pytest. ---

class Heard:
    """What the LeafPeeks and the other programs of one test did, in its order."""

    def __init__(self) -> None:
        self.steps: list[Step] = []
        self.files: list[Path] = []
        self.known: dict[int, str | None] = {}  # a checksum of each file as the steps so far left it
        self.stores: list[Any] = []
        self.games: list[Any] = []
        self.others: list[Any] = []
        self.deep = 0
        self.now = 0.0

    def add(self, **step: Any) -> None:
        self.steps.append({"at": self.now, **step})

    def file(self, path: Any) -> int:
        path = Path(path)
        if path not in self.files:
            self.files.append(path)
        return self.files.index(path)

    def checksum(self, file: int) -> str | None:
        path = self.files[file]
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None

    def put(self, file: int) -> dict[str, Any]:
        """What a test wrote in the file's place itself."""
        now = self.checksum(file)
        return {} if now is None or now == self.known.get(file) else {"bytes": base64.b64encode(zlib.compress(self.files[file].read_bytes(), 9)).decode()}

    def done(self) -> None:
        self.known = {file: self.checksum(file) for file in range(len(self.files))}


HEARD = Heard()


@contextlib.contextmanager
def one() -> Iterator[bool]:
    """One step: whether it is the test's own, and not a part of another step."""
    HEARD.deep += 1
    try:
        yield HEARD.deep == 1
    finally:
        HEARD.deep -= 1
        if not HEARD.deep:
            HEARD.done()


class Other(sqlite3.Connection):
    """A connection of a test's own."""
    number: int | None = None

    def execute(self, sql: str, given: Any = ()) -> Any:  # type: ignore[override]
        with one() as own:
            if own and self.number is not None:
                HEARD.add(other=self.number, file=self.file, sql=sql, given=list(given))
            return super().execute(sql, given)

    def close(self) -> None:
        with one() as own:
            if own and self.number is not None:
                HEARD.add(other=self.number, close=True)
                self.number = None
            super().close()


def _listen() -> None:
    from leafpeek.host.plugins import plain
    from leafpeek.plugins.market_analyzer import main, page
    from leafpeek.plugins.market_analyzer import store as storing
    connect, start, opened = sqlite3.connect, storing.Store.__init__, storing.Store.opened.__func__

    def connected(path: Any, *given: Any, **named: Any) -> Any:
        if not Path(sys._getframe(1).f_code.co_filename).name.startswith("test_") or str(path) == ":memory:":
            return connect(path, *given, **named)
        found = connect(path, *given, **named, factory=Other)
        found.file, found.number = HEARD.file(path), len(HEARD.others)
        HEARD.others.append(found)
        return found

    def store(path: Any, by: bool, wait: float, make: Any) -> Any:
        with one() as own:
            own = own and str(path) != ":memory:"
            number, file = len(HEARD.stores), HEARD.file(path) if own else 0
            if own:
                HEARD.stores.append(None)
                HEARD.add(store=number, file=file, opened=by, wait=wait, waits=[storing.USUAL_WAIT, storing.SHORT_WAIT], **HEARD.put(file))
            found = make()
            if own:
                HEARD.stores[number] = found[0] if by else found
            return found

    def init(self: Any, path: Any, wait: float = storing.USUAL_WAIT) -> None:
        store(path, False, wait, lambda: start(self, path, wait) or self)

    def by_opened(cls: Any, path: Any, wait: float = storing.USUAL_WAIT) -> Any:
        return store(path, True, wait, lambda: opened(cls, path, wait))

    def number(among: list[Any], its: Any) -> int | None:
        return next((n for n, known in enumerate(among) if known is its), None)

    def before(cls: type, name: str, hear: Any) -> None:
        old = getattr(cls, name)

        def new(self: Any, *given: Any, **named: Any) -> Any:
            with one() as own:
                if own:
                    hear(self, *given, **named)
                return old(self, *given, **named)
        setattr(cls, name, new)

    def of(analyzer: Any) -> int | None:
        found = number(HEARD.games, analyzer)
        if found is not None:
            HEARD.now = analyzer.clock()
        return found

    def begun(analyzer: Any, its: Any, notice: str = "") -> None:
        if (found := number(HEARD.stores, its)) is not None:
            HEARD.games.append(analyzer)
            analyzer.settings_heard = {}
            HEARD.now = analyzer.clock()
            HEARD.add(game=len(HEARD.games) - 1, store=found, notice=notice)

    def drawn(analyzer: Any, state: Any, settings: Mapping[str, Any]) -> None:
        if (game := of(analyzer)) is None:
            return
        if dict(settings) != analyzer.settings_heard:
            analyzer.settings_heard = dict(settings)
            HEARD.add(game=game, message={"type": "settings", "settings": dict(settings)})
        said = plain(state)
        said["areas"] = {name: area for name, area in said["areas"].items() if area is not None}
        HEARD.add(game=game, message=json.loads(json.dumps({"type": "state", **said})))

    def ended(analyzer: Any) -> None:
        if (game := of(analyzer)) is not None:
            HEARD.add(game=game, stop=True)

    def killed(its: Any) -> None:
        if (found := number(HEARD.stores, its)) is not None:
            HEARD.add(store=found, close=True)

    sqlite3.connect, storing.Store.__init__, storing.Store.opened = connected, init, classmethod(by_opened)
    before(main.Analyzer, "open", begun)
    before(main.Analyzer, "rows", drawn)
    before(main.Analyzer, "close", ended)
    before(storing.Store, "close", killed)


def pytest_configure() -> None:
    if RECORDING in os.environ:
        _listen()


def pytest_runtest_setup() -> None:
    global HEARD
    HEARD = Heard()


def pytest_runtest_teardown(item: Any) -> None:
    if RECORDING in os.environ and any("message" in step for step in HEARD.steps):
        with open(Path(os.environ[RECORDING]) / f"{os.getpid()}.pickle", "ab") as file:
            pickle.dump(({"together": f"{item.path.name}::{item.name}"}, HEARD.steps), file)


def recorded(words: list[str]) -> list[Evening]:
    found = []
    with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
        path = os.pathsep.join([str(ROOT / "tools"), str(ROOT)])
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "answers_market_together", *(words or TESTS)], cwd=ROOT, env=os.environ | {RECORDING: folder, "PYTHONPATH": path}, check=True)
        for file in Path(folder).glob("*.pickle"):
            with file.open("rb") as opened, contextlib.suppress(EOFError):
                while True:
                    found.append(pickle.load(opened))
    return sorted(found, key=lambda evening: evening[0]["together"])


# --- Python's answers ---

class _Game:
    """A plugin of its own, loaded anew."""

    def __init__(self, clock: Any) -> None:
        spec = importlib.util.spec_from_file_location("_market_analyzer_of_an_evening", evenings.MAIN)
        assert spec and spec.loader
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.out = self.module.plugin._out = io.StringIO()
        self.module.analyzer.clock = clock
        self.drawn = dict.fromkeys(evenings.DRAWN)

    def receive(self, message: Mapping[str, Any]) -> dict[str, Any]:
        self.out.seek(0)
        self.out.truncate()
        self.module.plugin.receive(message)
        if not (sent := self.out.getvalue()):
            return {}
        message = json.loads(sent)
        shown = {name: message.get(name) for name in evenings.DRAWN}
        found = {"draw": {name: shown[name] for name in evenings.DRAWN if shown[name] != self.drawn[name]}}
        self.drawn = shown
        return found


class _Rust:
    """The other LeafPeek: a program that is told each step on a line, and answers on one."""

    def __init__(self, program: str, folder: Path) -> None:
        self.child = subprocess.Popen([program, "together-one", str(folder)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def tell(self, step: Step) -> dict[str, Any]:
        assert self.child.stdin and self.child.stdout
        self.child.stdin.write(json.dumps(step) + "\n")
        self.child.stdin.flush()
        return json.loads(self.child.stdout.readline())

    def end(self) -> None:
        self.child.communicate()


def answered(steps: Iterable[Step], program: str | None = None) -> Iterator[Step]:
    """The steps with their answers. `program`: Rust's, which then takes every second LeafPeek; what it draws is not told."""
    from leafpeek.plugins.market_analyzer import store as storing
    steps, now = list(steps), 0.0
    in_rust = {step["store"] for step in steps if "game" in step and "store" in step and step["game"] % 2} if program else set()
    games_in_rust = {step["game"] for step in steps if step.get("store") in in_rust and "game" in step}
    usual = storing.USUAL_WAIT, storing.SHORT_WAIT
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        folder, rust = Path(temporary), None
        stores, games, others, known, of_store, of_game = {}, {}, {}, {}, {}, {}
        if program:
            rust = _Rust(program, folder)
        try:
            for step in steps:
                now, answer = step["at"], {name: its for name, its in step.items() if name not in ("draw", "database", "notice_said", "error")}
                file = step.get("file", of_store.get(step.get("store"), of_game.get(step.get("game"))))
                path = folder / f"{file}.sqlite3"
                if "sql" not in step and "store" in step and "file" in step:
                    of_store[step["store"]] = file
                    if "bytes" in step:
                        path.write_bytes(zlib.decompress(base64.b64decode(step["bytes"])))
                        known[file] = _rows(path) or {}
                if "game" in step and "store" in step:
                    of_game[step["game"]] = file
                try:
                    if step.get("store") in in_rust or step.get("game") in games_in_rust:
                        rust.tell({name: its for name, its in step.items() if name != "bytes"})
                    elif "other" in step:
                        if "close" in step:
                            others.pop(step["other"]).close()
                        else:
                            if step["other"] not in others:
                                others[step["other"]] = sqlite3.connect(path, isolation_level=None, timeout=0)
                            others[step["other"]].execute(step["sql"], step["given"]).fetchall()
                    elif "file" in step:
                        storing.USUAL_WAIT, storing.SHORT_WAIT = step["waits"]
                        if step["opened"]:
                            stores[step["store"]], answer["notice_said"] = storing.Store.opened(path, step["wait"])
                        else:
                            stores[step["store"]] = storing.Store(path, step["wait"])
                    elif "close" in step:
                        stores[step["store"]].close()
                    elif "store" in step:
                        games[step["game"]] = _Game(lambda: now)
                        games[step["game"]].module.analyzer.open(stores[step["store"]], step["notice"])
                    elif "stop" in step:
                        games[step["game"]].module.analyzer.close()
                    else:
                        answer |= games[step["game"]].receive(step["message"])
                except Exception:  # which one, the plugin's log says, and Rust has other words for it
                    answer["error"] = True
                if file is not None:
                    after = _rows(folder / f"{file}.sqlite3")
                    answer["database"] = "refused" if after is None else evenings.changes(known.get(file, {}), after)
                    known[file] = known.get(file, {}) if after is None else after
                yield answer
        finally:
            storing.USUAL_WAIT, storing.SHORT_WAIT = usual
            if rust:
                rust.end()
            for its in (*stores.values(), *others.values()):
                its.close()


def _rows(path: Path) -> evenings.Rows | None:
    """None while another program holds the file, or when it is damaged."""
    if not path.exists():
        return {}
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=0)
    try:
        return evenings.contents(db)
    except sqlite3.Error:
        return None
    finally:
        db.close()


# --- The book ---

def read(path: Path) -> list[Evening]:
    found: list[Evening] = []
    with gzip.open(path, "rt", encoding="utf-8") as file:
        next(file)
        for line in file:
            its = json.loads(line)
            if "together" in its:
                found.append((its, []))
            else:
                found[-1][1].append(its)
    return found


def _written(evening: Evening) -> str:
    return "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n" for line in (evening[0], *answered(evening[1])))


def write(them: list[Evening], path: Path) -> None:
    """In several processes, since each step waits for the disk."""
    for evening, steps in them:
        evenings.refuse_real_names({"evening": evening["together"], "database": None}, [step for step in steps if "message" in step])
    with ProcessPoolExecutor(max_workers=4) as pool:
        text = json.dumps({"book": "market-together", "format": FORMAT}, separators=(",", ":")) + "\n" + "".join(pool.map(_written, them))
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def branches(evening: Evening) -> set:
    """Which ways this evening takes at the branches of the plugin's own files."""
    old, evenings.answered = evenings.answered, lambda _, steps: answered(steps)
    try:
        return evenings.branches(evening)
    finally:
        evenings.answered = old


def differences(them: list[Evening], program: str | None = None) -> Iterator[str]:
    """With `program`, only what stands in the database: two programs, one of them in Rust, must leave what two in Python leave."""
    for evening, steps in them:
        for number, (said, now) in enumerate(zip(steps, answered(steps, program), strict=True), 1):
            now = json.loads(json.dumps(now))
            if other := [name for name in (("database",) if program else ("draw", "database", "notice_said", "error")) if said.get(name) != now.get(name)]:
                yield f"{evening['together']}, step {number}: {', '.join(other)}"
                break


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("write", "made", "check", "all", "mixed"))
    given, words = parser.parse_known_args()
    if given.do in ("check", "mixed"):
        them = read(Path(words[0]) if words else BOOK)
        found = list(differences(them, words[1] if given.do == "mixed" else None))
        print(*found, f"{len(them)} evenings, {sum(len(steps) for _, steps in them)} steps, {len(found)} evenings differ", sep="\n")
        return bool(found)
    import answers_market_chance

    if given.do == "made":
        kept = [one for one in read(BOOK) if not one[0]["together"].startswith(answers_market_chance.NAME)]
        write([*kept, *answers_market_chance.needed_together()], BOOK)
        print(f"{len(kept)} evenings of tests, {BOOK.stat().st_size / 1000:.0f} kB")
        return 0
    them, path = (recorded(words[1:]), Path(words[0])) if given.do == "all" else (recorded(words or [*TESTS, "-k", "not every_order"]), BOOK)
    if given.do == "write":
        with ProcessPoolExecutor(max_workers=4) as pool:
            few = {*evenings.fewest(list(pool.map(branches, them, chunksize=4)))}
        them = [one for number, one in enumerate(them) if number in few or one[0]["together"].startswith(Path(KEPT).name)]
        them += answers_market_chance.needed_together()
    write(them, path)
    print(f"{len(them)} evenings, {sum(len(steps) for _, steps in them)} steps, {path.stat().st_size / 1000:.0f} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
