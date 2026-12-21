"""No test pauses for a fixed time (spec D4 of the test speed-up item).

A fixed pause makes the suite slow when it is long enough to be safe, and flaky when it is short enough to be quick. A test
waits instead on what the code under test signals: an Event, a queue, a line from a program, `Thread.join`, `Popen.wait`.
Where nothing can signal, it polls through `tests/waiting.py`'s `until`, the only place allowed to pause. A wait that is a
safety net has its result checked: `assert event.wait(10), "what did not happen"` on the test's own thread, and
`tests/waiting.py`'s `held` on any other.

This file reads every `.py` file under `tests/` and refuses five forms:

1. `sleep` from `time` or `asyncio`, under any name, called or passed on;
2. `threading.Timer(<number>, ...)`;
3. a statement that is only `<x>.wait(<number>)` or `<x>.join(<number>)` (or `timeout=<number>`): its result is thrown away,
   so it is either a pause or a safety net that fails nothing. Allowed just after `<x>.end_all()`, `.kill()` or `.terminate()`:
   a cleanup reap;
4. `while not <x>.wait(<number>)`: a loop that paces itself;
5. `assert not <x>.wait(<number>)`: "nothing happens" for a set time. Cause one more, different thing and wait for that instead
   (spec D4, kind B). For a program that must end with 0, write `assert child.wait(10) == 0`.

Code held in strings (programs a test writes, inner pytest runs) is read the same way. A wait that must stay is an entry in
EXCEPTIONS, with how many it covers and the reason beside it. Spec D4 lists the forms this check does not see.
"""

from __future__ import annotations

import ast
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

import pytest

TESTS = Path(__file__).parent
ROOT = TESTS.parent

# (file under the repository, or a folder ending in "/"; text in the offending line, or None for the whole file; how many
# waits it covers; why they stay). An entry covers the findings in that file whose line holds the text, and no more than its
# number: one more is refused, and one fewer asks for a lower number. The check reads source, so the numbers are the same on
# every system. Add an entry, or raise a number, only with its reason; prefer an event, then `waiting.until`.
EXCEPTIONS: list[tuple[str, str | None, int, str]] = [
    ("tests/waiting.py", None, 1, "the one polling helper (spec D4): every other poll goes through it"),
    ("tests/platform_contract/", None, 18, "live tests with the game and the owner at the screen (kind G, a non-goal for now)"),
    # Kind D: time passing is the behaviour, and nothing signals that it did not happen.
    ("tests/test_host_process.py", "time.sleep(delay)", 1, "a sweep of moments at which a stop request meets a stop under way; nothing outside the program signals each stage"),
    # Kinds D and F. Programs that outlive their group on purpose keep a bounded life, and stop handlers may take no lock.
    ("tests/test_processes.py", "time.sleep(0.1)", 2, "a stand-in program waits for its stop handler, which may take no lock (StopRequests.handle), so it polls a list; and a detached program must keep running a while after its parent's group ended: on Windows it once died with the hidden console some time after, and nothing signals that it did not"),
    ("tests/test_processes.py", "time.sleep(0.05)", 2, "a stand-in program waits for its stop handler, as above; and a program that outlives its group on purpose ends when the test releases it, or after 60 seconds (`released`)"),
    ("tests/plugins/escapes/main.py", None, 3, "a plugin whose program leaves its group on purpose: bounded lives of 30 s, a pace of 0.1 s between lines"),
    ("tests/plugins/orphans/main.py", None, 4, "a plugin whose programs stay in its group: bounded lives of 30 s, so nothing outlives a failed test long"),
    ("tests/plugins/stubborn/main.py", None, 1, "a plugin that does not end when asked: what the tests of PATIENCE and ENDED_WAIT need"),
    ("tests/plugins/deaf/main.py", None, 1, "a plugin that reads nothing: what the test of STUCK needs"),
    ("tests/plugins/forks/main.py", None, 1, "a plugin whose program keeps its standard error open for a while after it crashed"),
    ("tests/test_collecting.py", "asking.join(0.3)", 1, "a refusal is seen blocked on the lock the result's lines hold; nothing signals that a thread is blocked"),
    ("tests/test_win_overlay_logic.py", "made.wait(", 7, "the overlay's own wait, the code under test, which handles the window's messages for up to that long against a fake system; a call that waits its time out is at the shortest limit that does its job, and one that ends early has a long one"),
    ("tests/test_win_capture.py", "time.sleep(0.2)  # long enough for the other grab to arrive", 1, "two grabs at once: the second must arrive while the first starts the session, and nothing signals that a thread is waiting on a lock"),
    ("tests/test_win_wgc.py", "time.sleep(0.01)", 1, "a real window's message loop, turned for a real Windows capture session: the pace is how often Windows sees the window change"),
    ("tests/test_win_wgc.py", "time.sleep(0.2)", 1, "a real capture session's grab must be waiting when the source is closed; the real session says nothing about it"),
    ("tests/test_win_wgc_logic.py", "threading.Timer(0.05", 1, "a picture must arrive while the keeper, the code under test, waits; nothing outside it says that it is waiting"),
    # Timing tests whose pace is part of what they measure.
    ("tests/test_plugins.py", "time.sleep(0.02)", 2, "timing tests: events published, and a crash looked for, at the pace of the host's steps"),
    ("tests/test_plugins.py", "time.sleep(0.1)", 1, "timing test: the loud plugin's 20 MB read between steps 0.1 s apart"),
]


@dataclass(frozen=True)
class Found:
    line: int
    text: str
    form: str


def _number(node: ast.AST | None) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        node = node.operand
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool)


def _limit(call: ast.Call) -> bool:
    """Whether a call's limit is written as a number: its first argument, or `timeout=`."""
    return (bool(call.args) and _number(call.args[0])) or any(k.arg == "timeout" and _number(k.value) for k in call.keywords)


def _not_a_wait(test: ast.AST) -> bool:
    """Whether a condition is `not <x>.wait(<number>)`."""
    return (isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not) and isinstance(test.operand, ast.Call)
            and isinstance(test.operand.func, ast.Attribute) and test.operand.func.attr == "wait" and _limit(test.operand))


class _Reader(ast.NodeVisitor):
    def __init__(self, lines: list[str]) -> None:
        self.lines, self.found = lines, []
        self.modules: dict[str, str] = {}  # a name in the file -> the module it stands for (time, asyncio, threading)
        self.names: dict[str, str] = {}  # a name in the file -> what it was imported as (time.sleep, threading.Timer)

    def _add(self, node: ast.AST, form: str) -> None:
        number = getattr(node, "lineno", 1)
        text = self.lines[number - 1].strip() if 0 < number <= len(self.lines) else ""
        self.found.append(Found(number, text, form))

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if alias.name in ("time", "asyncio", "threading"):
                self.modules[alias.asname or alias.name] = alias.name

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module in ("time", "asyncio", "threading"):
            for alias in node.names:
                self.names[alias.asname or alias.name] = f"{node.module}.{alias.name}"

    def _is_module(self, node: ast.AST, *modules: str) -> bool:
        if isinstance(node, ast.Name):
            return self.modules.get(node.id) in modules
        return isinstance(node, ast.Attribute) and node.attr in modules  # a module's own `time`, as in collecting.time.sleep

    def _sleep(self, node: ast.AST) -> bool:
        if isinstance(node, ast.Name):
            return self.names.get(node.id) in ("time.sleep", "asyncio.sleep")
        return isinstance(node, ast.Attribute) and node.attr == "sleep" and self._is_module(node.value, "time", "asyncio")

    def _timer(self, node: ast.AST) -> bool:
        if isinstance(node, ast.Name):
            return self.names.get(node.id) == "threading.Timer"
        return isinstance(node, ast.Attribute) and node.attr == "Timer" and self._is_module(node.value, "threading")

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load) and self._sleep(node):
            self._add(node, "a sleep")

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.ctx, ast.Load) and self._sleep(node):
            self._add(node, "a sleep")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if self._timer(node.func) and node.args and _number(node.args[0]):
            self._add(node, "a Timer with a number")
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        if _not_a_wait(node.test):
            self._add(node, "a loop that paces itself with wait(<number>)")
        self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert) -> None:
        if _not_a_wait(node.test):
            self._add(node, "a wait that must see nothing happen")
        self.generic_visit(node)

    def generic_visit(self, node: ast.AST) -> None:
        for field in ("body", "orelse", "finalbody", "handlers"):
            block = getattr(node, field, None)
            if isinstance(block, list) and block and all(isinstance(s, ast.stmt) for s in block):
                self._thrown_away(block)
        super().generic_visit(node)

    def _thrown_away(self, block: list[ast.stmt]) -> None:
        for before, statement in zip([None, *block], block):
            call = statement.value if isinstance(statement, ast.Expr) else None
            if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr in ("wait", "join")
                    and _limit(call)):
                continue
            earlier = before.value if isinstance(before, ast.Expr) else None
            if (isinstance(earlier, ast.Call) and isinstance(earlier.func, ast.Attribute)
                    and earlier.func.attr in ("end_all", "kill", "terminate")
                    and ast.dump(earlier.func.value) == ast.dump(call.func.value)):
                continue  # a cleanup reap
            self._add(statement, f"a {call.func.attr} whose result is thrown away")

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self._in_string(node.value, node.lineno)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        text = "".join(part.value if isinstance(part, ast.Constant) else "x" for part in node.values)
        self._in_string(text, node.lineno)
        for part in node.values:  # a string inside a {...} part is read on its own
            if isinstance(part, ast.FormattedValue):
                self.visit(part.value)

    def _in_string(self, text: str, line: int) -> None:
        if not any(word in text for word in ("sleep", "Timer", "wait", "join")):
            return
        try:
            tree = ast.parse(textwrap.dedent(text))  # a program a test writes is often indented with the test
        except (SyntaxError, ValueError):
            for match in re.finditer(r"(sleep|Timer|\.wait)\(\s*-?[\d.]", text):
                self.found.append(Found(line, match.group(0), "in a string that is not Python: " + match.group(1)))
            return
        for inner in read(textwrap.dedent(text), tree):
            self.found.append(Found(line, inner.text, inner.form))


def read(source: str, tree: ast.AST | None = None) -> list[Found]:
    """Every fixed pause in `source`, with the line it is on."""
    reader = _Reader(source.splitlines())
    reader.visit(tree if tree is not None else ast.parse(source))
    return reader.found


def findings(root: Path = TESTS, exceptions=EXCEPTIONS) -> tuple[list[str], list[str]]:
    """The fixed pauses under `root` that no exception covers, as "file:line: form: text", all of an entry's when there are more
    than its number; and the entries that cover fewer than their number, said in words."""
    refused: list[str] = []
    covered: list[list[str]] = [[] for _ in exceptions]
    for path in sorted(root.rglob("*.py")):
        if path.resolve() == Path(__file__).resolve():
            continue
        name = path.relative_to(ROOT if root == TESTS else root).as_posix()
        for found in read(path.read_text(encoding="utf-8")):
            entry = next((number for number, (file, text, _, _) in enumerate(exceptions)
                          if (name == file or file.endswith("/") and name.startswith(file)) and (text is None or text in found.text)), None)
            (refused if entry is None else covered[entry]).append(f"{name}:{found.line}: {found.form}: {found.text}")
    too_few = []
    for (file, text, number, _), lines in zip(exceptions, covered):
        if len(lines) > number:
            refused += [f"{line} (one of {len(lines)}; the exception covers {number})" for line in lines]
        elif len(lines) < number:
            too_few.append(f"{file}, {text or 'the whole file'}: the exception covers {number}, and {len(lines)} are there")
    return refused, too_few


def test_no_test_pauses_for_a_fixed_time():
    found, _ = findings()
    assert not found, (
        "Fixed waits in the tests (tests/test_no_fixed_sleeps.py says why they are refused). Wait on what the code signals: an "
        "Event, a queue, a line from a program, Thread.join, Popen.wait; check a safety net's result (assert event.wait(10), "
        "or tests/waiting.py's held on another thread); poll through tests/waiting.py's until only where nothing can signal. "
        "A wait that must stay goes in EXCEPTIONS with its reason.\n" + "\n".join(found))


def test_every_exception_says_why_and_is_still_needed():
    for file, _, number, reason in EXCEPTIONS:
        assert reason.strip() and number > 0, file
    _, too_few = findings()
    assert not too_few, "Lower these numbers in EXCEPTIONS, or remove the entries:\n" + "\n".join(too_few)


@pytest.mark.parametrize("source, form", [
    ("import time\ntime.sleep(1)\n", "a sleep"),
    ("import time as t\nt.sleep(0.1)\n", "a sleep"),
    ("from time import sleep as pause\npause(1)\n", "a sleep"),
    ("from time import sleep\nworkers = map(sleep, [1])\n", "a sleep"),  # passed on as a value
    ("import asyncio\nasync def f():\n    await asyncio.sleep(1)\n", "a sleep"),
    ("from leafpeek.host import collecting\ncollecting.time.sleep(1)\n", "a sleep"),
    ("import threading\nthreading.Timer(0.3, print).start()\n", "a Timer with a number"),
    ("from threading import Timer\nTimer(1, print).start()\n", "a Timer with a number"),
    ("done.wait(0.5)\n", "a wait whose result is thrown away"),
    ("done.wait(timeout=0.5)\n", "a wait whose result is thrown away"),
    ("thread.join(10)\n", "a join whose result is thrown away"),
    ("def f():\n    if x:\n        thread.join(timeout=2)\n", "a join whose result is thrown away"),
    ("while not keep.wait(0.5):\n    pass\n", "a loop that paces itself with wait(<number>)"),
    ("assert not told.wait(0.5)\n", "a wait that must see nothing happen"),
    ("assert not told.wait(timeout=0.5), 'told twice'\n", "a wait that must see nothing happen"),
    ('CODE = "import time\\ntime.sleep(2)"\n', "a sleep"),  # a program held in a string
    ('CODE = f"import time\\ntime.sleep({seconds})\\nprint({name})"\n', "a sleep"),  # an f-string, its {...} parts as names
    ('CODE = f"""\nimport time\ntime.sleep(1)\n"""\n', "a sleep"),
    ('CODE = "not python: then sleep(3) and"\n', "in a string that is not Python: sleep"),
])
def test_each_form_is_found(source, form):
    found = read(source)
    assert [f.form for f in found] == [form], found


@pytest.mark.parametrize("source", [
    "clock.sleep(5)\n",  # a fake clock's method, not reached through time
    "class Clock:\n    def sleep(self, seconds):\n        self.now += seconds\n",
    "import time\ntime.monotonic()\n",
    "child.end_all()\nchild.wait(5)\n",  # a cleanup reap
    "program.kill()\nprogram.wait(10)\n",
    "assert done.wait(10), 'it did not happen'\n",
    "code = child.wait(10)\n",
    "assert child.wait(10) == 0\n",
    "assert not done.is_set()\n",
    "thread.join()\n",  # no limit: it waits for the end
    "monkeypatch.setattr(collecting.time, 'sleep', fake)\n",  # naming sleep is not a use
    "import threading\nthreading.Timer(seconds, stopped.set)\n",  # a limit in a name is not caught (spec D4)
    "while not stopped.is_set():\n    step()\n",
])
def test_what_is_not_a_fixed_pause_passes(source):
    assert read(source) == []


def test_files_are_read_with_their_exceptions(tmp_path):
    (tmp_path / "test_one.py").write_text("import time\ntime.sleep(1)\n", encoding="utf-8")
    (tmp_path / "test_two.py").write_text("x = 1\n", encoding="utf-8")
    assert findings(tmp_path, []) == (["test_one.py:2: a sleep: time.sleep(1)"], [])


@pytest.mark.parametrize("file, text", [("live/test_one.py", "time.sleep(1)"), ("live/test_one.py", None), ("live/", None)])
def test_an_exception_covers_its_number_and_no_more(tmp_path, file, text):
    (tmp_path / "live").mkdir()
    (tmp_path / "live" / "test_one.py").write_text("import time\ntime.sleep(1)\ntime.sleep(1)\n", encoding="utf-8")
    assert findings(tmp_path, [(file, text, 2, "why")]) == ([], [])
    refused, too_few = findings(tmp_path, [(file, text, 1, "why")])
    assert [line.split(": ")[0] for line in refused] == ["live/test_one.py:2", "live/test_one.py:3"] and too_few == []
    assert "one of 2; the exception covers 1" in refused[0]
    refused, too_few = findings(tmp_path, [(file, text, 3, "why")])
    assert refused == [] and too_few == [f"{file}, {text or 'the whole file'}: the exception covers 3, and 2 are there"]


def test_an_exception_that_matches_nothing_is_named(tmp_path):
    (tmp_path / "test_one.py").write_text("x = 1\n", encoding="utf-8")
    assert findings(tmp_path, [("test_one.py", "time.sleep(1)", 1, "why"), ("test_gone.py", None, 1, "why")])[1] == [
        "test_one.py, time.sleep(1): the exception covers 1, and 0 are there",
        "test_gone.py, the whole file: the exception covers 1, and 0 are there"]
