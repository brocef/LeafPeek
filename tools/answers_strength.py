"""How sharp the answer book rust/books/made.jsonl is: which small changes of a number in the readers it would not notice.

    python tools/answers_strength.py                  every number of the status bar, the NPC shop and what they are made of
    python tools/answers_strength.py shop:NEAR        only those whose place begins so (module:name, or module:line for a number inside a function)

    python tools/answers_strength.py --search        then looks for pictures that notice what the book does not, and adds them to rust/books/limits.json
                                                     (after it: `tools/answers.py draw` and `made`)

    python tools/answers_strength.py --steps         changes named numbers by a single step too

    python tools/answers_strength.py --inside        only the other numbers inside functions: in slices, arguments and sums

What is tried, each alone:
- a number that has a name, by a lot: that the readers use it. That it is right to the last digit is asked directly (`constant` in functions.jsonl), and since
  that says nothing of its use, those cases are left out here.
- a number written inside a function, by a step up and a step down.
- a comparison in a function, with its limit on the other side: `>` for `>=`, `<` for `<=`, and the other way round.

Each change is made in a process of its own that loads the changed source, so that whatever is worked out from it while loading changes too. That process
asks the cases of functions.jsonl, and then reads the book's pictures until one answer differs.

It prints what is not noticed, and ends with 0 however much that is. It writes nothing but the list of `--search`."""

from __future__ import annotations

import argparse
import ast
import importlib.machinery
import importlib.util
import json
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from itertools import repeat
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("leafpeek.engine.analysis", "leafpeek.engine.colours", "leafpeek.engine.find", "leafpeek.engine.glyphs", "leafpeek.engine.spacing", "leafpeek.builtin.status_bar",
           "leafpeek.builtin.shop", "leafpeek.builtin.shop_rows", "leafpeek.builtin.slots", "leafpeek.builtin.pointer", "leafpeek.builtin.gain_messages", "leafpeek.tables.items")
OF_THE_SHOP = {"leafpeek.builtin." + name for name in ("shop", "shop_rows", "slots", "pointer", "gain_messages")} | {"leafpeek.tables.items"}  # only its reader asks them
WORKERS = 8


TURNED: dict[type[ast.cmpop], type[ast.cmpop]] = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt}
SIGNS = {ast.Gt: ">", ast.GtE: ">=", ast.Lt: "<", ast.LtE: "<="}


class Number(NamedTuple):
    """A number in a module's source: where it stands, the name it is given (or the function it is compared in), and itself. Or a comparison: its value is
    then which of the comparison's signs it is, and that sign, as "0 >="."""

    module: str
    line: int
    column: int
    name: str
    value: float | str

    def named(self) -> bool:
        return " in " not in self.name

    def place(self) -> str:
        return f"{self.module.rsplit('.', 1)[1]}:{self.name}"


def _is_number(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) in (int, float)


def numbers(module: str) -> Iterator[Number]:
    """The numbers in the values that the module gives its names, and those that a function compares something with (but 0 and 1, which count or ask for nothing)."""
    tree = ast.parse((ROOT / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8"))
    for one in tree.body:
        if isinstance(one, (ast.Assign, ast.AnnAssign)) and one.value is not None:
            target = one.targets[0] if isinstance(one, ast.Assign) else one.target
            for node in ast.walk(one.value):
                if _is_number(node):
                    yield Number(module, node.lineno, node.col_offset, ast.unparse(target), node.value)
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            for compared in ast.walk(function):
                if isinstance(compared, ast.Compare):
                    for node in ast.walk(compared):
                        if _is_number(node) and node.value not in (0, 1):
                            yield Number(module, node.lineno, node.col_offset, f"{node.lineno} in {function.name}", node.value)


def comparisons(module: str) -> Iterator[Number]:
    """The comparisons in the module's functions that have a limit which counts or does not."""
    tree = ast.parse((ROOT / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8"))
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            for node in ast.walk(function):
                if isinstance(node, ast.Compare):
                    for n, sign in enumerate(node.ops):
                        if type(sign) in TURNED:
                            yield Number(module, node.lineno, node.col_offset, f"{node.lineno} in {function.name}", f"{n} {SIGNS[type(sign)]}")


def inside(module: str) -> Iterator[Number]:
    """All other numbers in the module's functions: in slices, arguments and sums, 0 and 1 too. Not those of a decorator, such as how much is kept."""
    tree = ast.parse((ROOT / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8"))
    known = {(one.line, one.column) for one in numbers(module)}
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            for part in (function.args, *function.body):
                for node in ast.walk(part):
                    if _is_number(node) and (node.lineno, node.col_offset) not in known:
                        known.add((node.lineno, node.col_offset))
                        yield Number(module, node.lineno, node.col_offset, f"{node.lineno} in {function.name}", node.value)


def shown(value: float | str) -> str:
    return value if isinstance(value, str) else f"{value:.5g}"


def steps(value: float | str) -> tuple[float | str, ...]:
    """The number a step down and a step up: 1 for a whole number, about a twenty-fifth for others. For a comparison the other sign."""
    if isinstance(value, str):
        n, sign = value.split()
        return (f"{n} {next(SIGNS[other] for one, other in TURNED.items() if SIGNS[one] == sign)}",)
    if isinstance(value, int):
        return value - 1, value + 1
    if 0.9 < value < 1:  # a share or score that cannot pass 1
        return value - (1 - value) / 2, value + (1 - value) / 2
    return value * 0.96, value * 1.04


def big(value: float | str) -> tuple[float, ...]:
    if isinstance(value, str):
        return ()
    return (value // 3, value * 3 + 5) if isinstance(value, int) else (value / 3, value * 3)


class _Changed(importlib.machinery.SourceFileLoader):
    """Loads a module with one number changed."""

    number: Number
    to: float

    def get_code(self, fullname: str):
        tree = ast.parse(self.get_data(self.path))
        for node in ast.walk(tree):
            if isinstance(self.to, str):
                if isinstance(node, ast.Compare) and (node.lineno, node.col_offset) == (self.number.line, self.number.column) and len(node.ops) > (n := int(self.to[0])) \
                        and SIGNS.get(type(node.ops[n])) == str(self.number.value).split()[1]:
                    node.ops[n] = next(one for one, sign in SIGNS.items() if sign == self.to.split()[1])()
            elif _is_number(node) and (node.lineno, node.col_offset) == (self.number.line, self.number.column):
                node.value = self.to
        return compile(tree, self.path, "exec")


class _Finder:
    def __init__(self, number: Number, to: float) -> None:
        self._number, self._to = number, to

    def find_spec(self, name: str, path=None, target=None):
        if name != self._number.module:
            return None
        loader = _Changed(name, str(ROOT / (name.replace(".", "/") + ".py")))
        loader.number, loader.to = self._number, self._to
        return importlib.util.spec_from_file_location(name, loader.path, loader=loader)  # it has a `__file__`, by which a module finds its pictures


class Asked(NamedTuple):
    """A picture with Python's answer. `file` holds its pixels."""

    name: str
    file: str
    browser: bool
    letters: str
    said: dict[str, Any]


def _matters(module: str, book: list[Asked]) -> list[Asked]:
    """Those whose answers a number of this module can change: for the shop's own modules the pictures with a shop, and for the status bar's all, but of the
    bar alone. In an order spread over the kinds of pictures, so that most changes are noticed soon."""
    if module.endswith(".status_bar"):
        for one in book:
            one.said["readings"].pop("shop")
            one.said["areas"].pop("shop", None)
    some = [one for one in book if module not in OF_THE_SHOP or "shop" in one.said["areas"]]
    return [some[n] for n in sorted(range(len(some)), key=lambda n: (n * 0.6180339887) % 1)]


def _loaded(module: str):
    """The books' program with the readers that a number of this module needs."""
    sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
    import logging

    logging.disable()
    import cv2

    import answers

    cv2.setNumThreads(1)
    if module.endswith(".status_bar"):
        answers.EXTENSIONS = answers.EXTENSIONS[:1]
    return answers


def _child(number: Number, to: float, folder: Path, most: int) -> None:
    """In a process of its own: prints the names of the first pictures whose answers differ, `most` of them, or "crashed", or nothing when all are equal."""
    sys.meta_path.insert(0, _Finder(number, to))
    found: list[str] = []
    try:
        answers = _loaded(number.module)

        if folder.joinpath("functions").exists() and (apart := answers.functions_apart({"constant"})):  # first, since all of them take a second
            print(json.dumps([f"functions.jsonl: {case}" for case in apart[:most]]))
            return
        finding = number.module == "leafpeek.builtin.shop" and "COIN" in number.name and "PLACE" not in number.name  # what finds the shop is asked of every picture
        book = [Asked(*one) for one in json.loads((folder / "asked.json").read_text(encoding="utf-8"))]
        for one in _matters("" if finding else number.module, book):
            if json.loads(json.dumps(answers.said(_stored(folder / one.file), one.browser, one.letters))) != one.said:
                found.append(one.name)
                if len(found) == most:
                    break
    except Exception as error:  # a change that breaks the program is noticed; `judge` counts them, since a defect here would look the same
        print(f"{number.place()} -> {to}: {error!r}", file=sys.stderr)
        found.append("crashed")
    print(json.dumps(found))


def _run_functions(part: int) -> None:
    """In a process of its own: prints where each function of MODULES begins that ran for this part of the books, one of `WORKERS`."""
    ran: set[tuple[str, int]] = set()
    files = {str(ROOT / (module.replace(".", "/") + ".py")).lower(): module for module in MODULES}

    def started(code, _offset):
        if (module := files.get(code.co_filename.lower())) is not None:
            ran.add((module, code.co_firstlineno))
        return sys.monitoring.DISABLE

    sys.monitoring.use_tool_id(sys.monitoring.COVERAGE_ID, "answers_strength")
    sys.monitoring.register_callback(sys.monitoring.COVERAGE_ID, sys.monitoring.events.PY_START, started)
    sys.monitoring.set_events(sys.monitoring.COVERAGE_ID, sys.monitoring.events.PY_START)
    answers = _loaded("")
    for line in answers.lines_of("made.jsonl")[part::WORKERS]:
        said = json.loads(line)
        answers.answer((str(ROOT), said["picture"], said["browser"], said["letters"]))
    if part == 0:
        answers.functions_apart({"constant"})
    print(json.dumps(sorted(ran)))


def in_play() -> set[Number]:
    """The numbers that something which runs for the book can ask for: those in a function that ran, and those whose name stands in one, or in the value
    of a name that does."""
    with ThreadPoolExecutor(WORKERS) as workers:
        parts = list(workers.map(lambda part: subprocess.run([sys.executable, str(Path(__file__)), "--ran", str(part)], capture_output=True, text=True, encoding="utf-8", check=True).stdout,
                                 range(WORKERS)))
    ran = {tuple(one) for part in parts for one in json.loads(part)}
    names, given, functions = set(), {}, {}
    for module in MODULES:
        tree = ast.parse((ROOT / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.Lambda)):
                first = min([node.lineno, *(one.lineno for one in getattr(node, "decorator_list", []))])
                if (module, first) in ran:
                    names |= _names(node)
                    functions[module] = functions.get(module, []) + [range(node.lineno, node.end_lineno + 1)]
        for one in tree.body:
            if isinstance(one, (ast.Assign, ast.AnnAssign, ast.ClassDef)):
                targets = [one.name] if isinstance(one, ast.ClassDef) else _names(one.targets[0] if isinstance(one, ast.Assign) else one.target)
                for target in targets:
                    given.setdefault(target, set()).update(_names(one))
    while more := set().union(*(given.get(name, set()) for name in names)) - names:
        names |= more
    return {number for module in MODULES for number in (*numbers(module), *comparisons(module), *inside(module))
            if (any(number.line in lines for lines in functions.get(module, [])) if not number.named() else names & _names(ast.parse(number.name)))}


def _names(tree: ast.AST) -> set[str]:
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} | {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}


def _unpack(folder: Path) -> None:
    """The book's pictures as plain pixels, since each process would else unpack them all again, with the book's answers."""
    import numpy as np

    answers = _loaded("")
    book = [json.loads(line) for line in answers.lines_of("made.jsonl")]
    files = {name: f"{n}.npy" for n, name in enumerate(sorted({said["picture"] for said in book}))}
    with ThreadPoolExecutor(WORKERS) as workers:
        list(workers.map(lambda name: np.save(folder / files[name], answers.pictures.read(ROOT / name)), files))
    asked = [Asked(said["picture"], files[said["picture"]], said["browser"], said["letters"], {key: said[key] for key in ("scale", "readings", "areas", "unread")}) for said in book]
    (folder / "asked.json").write_text(json.dumps(asked), encoding="utf-8")
    (folder / "functions").touch()


def _store(pixels, folder: Path, name: str) -> str:
    """Keeps a picture and gives its file's name: as plain pixels, or a large one packed, since hundreds of those would fill the disk."""
    import cv2
    import numpy as np

    if pixels.nbytes < 6_000_000:
        np.save(folder / f"{name}.npy", pixels)
        return f"{name}.npy"
    cv2.imwrite(str(folder / f"{name}.png"), pixels, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return f"{name}.png"


def _stored(path: Path):
    import cv2
    import numpy as np

    return np.load(path, mmap_mode="c") if path.suffix == ".npy" else cv2.imread(str(path))


def _try(one: tuple[str, int, str]) -> Asked:
    """Makes a picture at a limit, and reads it."""
    kind, number, folder = one
    answers = _loaded("")
    import answer_limits

    pixels, browser, letters = answer_limits.picture(kind, number)
    file = _store(pixels, Path(folder), f"{kind}-{number}")
    return Asked(f"{kind} {number}", file, browser, letters, answers.said(pixels, browser, letters))


def _candidates(folder: Path, tries: int, first: int, kinds: list[str]) -> None:
    """Many pictures at limits, with Python's answers."""
    _loaded("")
    import answer_limits

    wanted = [(kind, first + n, str(folder)) for kind, (often, _) in answer_limits.KINDS.items() if not kinds or kind in kinds for n in range(often * tries)]
    with ProcessPoolExecutor(WORKERS) as workers:
        (folder / "asked.json").write_text(json.dumps(list(workers.map(_try, wanted, chunksize=16))), encoding="utf-8")


def noticed(number: Number, to: float, folder: str, most: int = 1) -> list[str]:
    asked = [sys.executable, str(ROOT / "tools" / "answers_strength.py"), "--child", json.dumps([list(number), to, folder, most])]
    done = subprocess.run(asked, capture_output=True, text=True, encoding="utf-8")
    return ["crashed"] if done.returncode else json.loads(done.stdout.strip().splitlines()[-1])


def judge(number: Number, folder: str, by_steps: bool, greatly_too: bool = True) -> tuple[Number, list[float | str], bool, list[float | str]]:
    """The steps that nobody notices, whether a big change is noticed, and the changes that broke the program. A named number is changed by a step only
    when that is asked for. Without `greatly_too` no big change is tried."""
    by_step = {to: noticed(number, to, folder) for to in steps(number.value)} if by_steps or not number.named() else {}
    missed = [to for to, names in by_step.items() if not names]
    if len(missed) < len(by_step) or isinstance(number.value, str) or not greatly_too:
        return number, missed, True, [to for to, names in by_step.items() if names == ["crashed"]]
    greatly: dict[float, list[str]] = {}
    for to in big(number.value):
        greatly[to] = noticed(number, to, folder)
        if greatly[to] and greatly[to] != ["crashed"]:
            break
    return number, missed, any(greatly.values()), [to for to, names in greatly.items() if names == ["crashed"]]


def _fewest(found: dict[str, list[str]]) -> dict[str, list[str]]:
    """Few pictures that together notice every change of `found` (the pictures by change), each with the changes it is there for."""
    chosen, left = {}, {change: set(names) for change, names in found.items() if names}
    while left:
        count: dict[str, int] = {}
        for names in left.values():
            for name in names:
                count[name] = count.get(name, 0) + 1
        best = max(sorted(count), key=count.__getitem__)
        chosen[best] = [change for change, names in left.items() if best in names]
        left = {change: names for change, names in left.items() if best not in names}
    return chosen


def search(missed: list[tuple[Number, float]], tries: int, first: int, kinds: list[str]) -> list[tuple[Number, float]]:
    """Looks for pictures that notice these changes, adds them to limits.json, and gives the changes that none noticed."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, ThreadPoolExecutor(WORKERS) as workers:
        _candidates(Path(folder), tries, first, kinds)
        got = list(workers.map(lambda one: noticed(*one, folder, 12), missed))
    found = {f"{number.place()} (line {number.line}, column {number.column}) {shown(number.value)} -> {shown(to)}": [name for name in names if name != "crashed"] for (number, to), names in zip(missed, got)}
    path = ROOT / "rust" / "books" / "limits.json"
    listed = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    for name, changes in _fewest(found).items():
        kind, number = name.split()
        listed.append({"kind": kind, "number": int(number), "notices": changes})
    path.write_text("[\n" + ",\n".join(json.dumps(one) for one in listed) + "\n]\n", encoding="utf-8", newline="\n")
    print(f"{len(listed)} pictures at limits are listed now", flush=True)
    return [one for one, names in zip(missed, got) if not names]


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("places", nargs="*")
    asked.add_argument("--steps", action="store_true", help="change named numbers by a single step too")
    asked.add_argument("--inside", action="store_true", help="only the other numbers inside functions")
    asked.add_argument("--search", action="store_true", help="look for pictures that notice what the book does not")
    asked.add_argument("--tries", type=int, default=60, help="how many pictures to try, times about fifty")
    asked.add_argument("--first", type=int, default=0, help="the number of the first picture to try, to try others than before")
    asked.add_argument("--kinds", nargs="*", default=[], help="the kinds of pictures to try (tools/answer_limits.py); all without it")
    asked.add_argument("--child", help=argparse.SUPPRESS)
    asked.add_argument("--ran", type=int, help=argparse.SUPPRESS)
    given = asked.parse_args()
    if given.child:
        number, to, folder, most = json.loads(given.child)
        _child(Number(*number), to, Path(folder), most)
        return 0
    if given.ran is not None:
        _run_functions(given.ran)
        return 0
    start, found = time.monotonic(), dict.fromkeys(number for module in MODULES for number in (inside(module) if given.inside else (*numbers(module), *comparisons(module))))
    chosen = [one for one in found if not given.places or one.place().startswith(tuple(given.places))]
    played = in_play()
    chosen, idle = [one for one in chosen if one in played], [one for one in chosen if one not in played]
    print(f"{len(chosen)} numbers and comparisons; {len(idle)} more stand in what does not run for the book: {', '.join(dict.fromkeys(one.place() for one in idle))}", flush=True)
    never: list[Number] = []
    unnoticed: list[tuple[Number, float]] = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as unpacked, ThreadPoolExecutor(WORKERS) as workers:
        _unpack(Path(unpacked))
        for number, missed, asked_for, broke in workers.map(judge, chosen, repeat(unpacked), repeat(given.steps), repeat(not given.inside)):
            if broke:
                print(f"broke the program: {number.place()} (column {number.column}) {number.value} -> {', '.join(map(shown, broke))}", flush=True)
            if not asked_for:
                never.append(number)
            elif missed:
                unnoticed += [(number, to) for to in missed]
                print(f"not noticed: {number.place()} (column {number.column}) {number.value} -> {', '.join(map(shown, missed))}", flush=True)
    print(f"{len(unnoticed)} steps are not noticed; {len(never)} numbers are never asked for:")
    for number in never:
        print(f"never: {number.place()} (line {number.line}) {number.value}")
    if given.search:
        for number, to in search([*unnoticed, *((number, to) for number in never for to in big(number.value))], given.tries, given.first, given.kinds):
            print(f"still not noticed: {number.place()} (column {number.column}) {number.value} -> {shown(to)}")
    print(f"{time.monotonic() - start:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
