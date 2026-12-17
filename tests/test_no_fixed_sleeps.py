"""No test pauses for a fixed time (spec D4 of the test speed-up item).

A fixed pause makes the suite slow when it is long enough to be safe, and flaky when it is short enough to be quick. A test
waits instead on what the code under test signals: an Event, a queue, a line from a program, `Thread.join`, `Popen.wait`.
Where nothing can signal, it polls through `tests/waiting.py`'s `until`, the only place allowed to pause. A wait that is a
safety net has its result checked: `assert event.wait(10), "what did not happen"` on the test's own thread, and
`tests/waiting.py`'s `held` on any other.

This file reads every `.py` file under `tests/` and refuses four forms:

1. `sleep` from `time` or `asyncio`, under any name, called or passed on;
2. `threading.Timer(<number>, ...)`;
3. a statement that is only `<x>.wait(<number>)` or `<x>.join(<number>)` (or `timeout=<number>`): its result is thrown away,
   so it is either a pause or a safety net that fails nothing. Allowed just after `<x>.end_all()`, `.kill()` or `.terminate()`:
   a cleanup reap;
4. `while not <x>.wait(<number>)`: a loop that paces itself.

Code held in strings (programs a test writes, inner pytest runs) is read the same way. A wait that must stay is an entry in
EXCEPTIONS, with the reason beside it.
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

# (file under the repository, text in the offending line, or None for the whole file; why the wait stays). An entry matches a
# finding in that file whose line holds the text. Add one only with its reason; prefer an event, then `waiting.until`.
EXCEPTIONS: list[tuple[str, str | None, str]] = [
    ("tests/waiting.py", None, "the one polling helper (spec D4): every other poll goes through it"),
    ("tests/platform_contract/", None, "live tests with the game and the owner at the screen (kind G, a non-goal for now)"),
    # Kind D: time passing is the behaviour, and nothing signals that it did not happen.
    ("tests/test_host_process.py", "time.sleep(delay)", "a sweep of moments at which a stop request meets a stop under way; nothing outside the program signals each stage"),
    ("tests/test_processes.py", "time.sleep(0.1)", "a detached program must keep running a while after its parent's group ended; on Windows it once died with the hidden console some time after, and nothing signals that it did not"),
    # Kind F: programs that outlive their group on purpose keep a bounded life, and stop handlers may take no lock.
    ("tests/test_processes.py", "while not os.path.exists(r'{release}') and time.monotonic() < end: time.sleep(0.05)", "a program that outlives its group on purpose ends when the test releases it, or after 60 seconds"),
    ("tests/test_processes.py", "time.sleep(0.1)", "a stand-in program waits for its stop handler, which may take no lock (StopRequests.handle), so it polls a list"),
    ("tests/test_processes.py", "time.sleep(0.05)", "a stand-in program waits for its stop handler, which may take no lock (StopRequests.handle), so it polls a list"),
    ("tests/plugins/escapes/main.py", None, "a plugin whose program leaves its group on purpose: bounded lives (30 s, 5 s), a pace of 0.1 s between lines"),
    ("tests/plugins/orphans/main.py", None, "a plugin whose programs stay in its group: bounded lives of 30 s, so nothing outlives a failed test long"),
    ("tests/plugins/stubborn/main.py", None, "a plugin that does not end when asked: what the tests of PATIENCE and ENDED_WAIT need"),
    ("tests/plugins/deaf/main.py", None, "a plugin that reads nothing: what the test of STUCK needs"),
    ("tests/plugins/forks/main.py", None, "a plugin whose program keeps its standard error open for a while after it crashed"),
    ("tests/test_collecting.py", "asking.join(0.3)", "a refusal is seen blocked on the lock the result's lines hold; nothing signals that a thread is blocked"),
    ("tests/test_win_overlay_logic.py", "made.wait(", "the overlay's own wait, the code under test, which handles the window's messages for up to that long against a fake system; each call is at the shortest limit that does its job"),
    ("tests/test_win_capture.py", "time.sleep(0.2)  # long enough for the other grab to arrive", "two grabs at once: the second must arrive while the first starts the session, and nothing signals that a thread is waiting on a lock"),
    ("tests/test_win_wgc.py", "time.sleep(0.01)", "a real window's message loop, turned for a real Windows capture session: the pace is how often Windows sees the window change"),
    ("tests/test_win_wgc.py", "time.sleep(0.2)", "a real capture session's grab must be waiting when the source is closed; the real session says nothing about it"),
    ("tests/test_win_wgc_logic.py", "threading.Timer(0.05", "a picture must arrive while the keeper, the code under test, waits; nothing outside it says that it is waiting"),
    # Timing tests whose pace is part of what they measure.
    ("tests/test_plugins.py", "time.sleep(0.02)", "timing tests: events published, and a crash looked for, at the pace of the host's steps"),
    ("tests/test_plugins.py", "time.sleep(0.1)", "timing test: the loud plugin's 20 MB read between steps 0.1 s apart"),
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
        test = node.test
        if (isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not) and isinstance(test.operand, ast.Call)
                and isinstance(test.operand.func, ast.Attribute) and test.operand.func.attr == "wait" and _limit(test.operand)):
            self._add(node, "a loop that paces itself with wait(<number>)")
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


def _excepted(name: str, found: Found) -> bool:
    for file, text, _ in EXCEPTIONS:
        if (name == file or (file.endswith("/") and name.startswith(file))) and (text is None or text in found.text):
            return True
    return False


def findings(root: Path = TESTS) -> list[str]:
    """Every fixed pause under `root` that no exception names, as "file:line: form: text"."""
    out = []
    for path in sorted(root.rglob("*.py")):
        if path.resolve() == Path(__file__).resolve():
            continue
        name = path.relative_to(ROOT if root == TESTS else root).as_posix()
        for found in read(path.read_text(encoding="utf-8")):
            if not _excepted(name, found):
                out.append(f"{name}:{found.line}: {found.form}: {found.text}")
    return out


def test_no_test_pauses_for_a_fixed_time():
    found = findings()
    assert not found, (
        "Fixed waits in the tests (tests/test_no_fixed_sleeps.py says why they are refused). Wait on what the code signals: an "
        "Event, a queue, a line from a program, Thread.join, Popen.wait; check a safety net's result (assert event.wait(10), "
        "or tests/waiting.py's held on another thread); poll through tests/waiting.py's until only where nothing can signal. "
        "A wait that must stay goes in EXCEPTIONS with its reason.\n" + "\n".join(found))


def test_every_exception_says_why_and_is_still_needed():
    for file, _, reason in EXCEPTIONS:
        assert reason.strip() and (ROOT / file).exists(), file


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
    assert findings(tmp_path) == ["test_one.py:2: a sleep: time.sleep(1)"]
