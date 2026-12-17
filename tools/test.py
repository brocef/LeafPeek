"""Runs LeafPeek's tests in two passes: first with workers in parallel, then the timing tests on their own, in one process.

    .venv/bin/python tools/test.py [pytest arguments]        (on Windows: .venv\\Scripts\\python tools\\test.py)

The parallel pass gets every argument as given. The timing pass gets `-m timing -n 0` and the path arguments only, and is
left out when the arguments already ask for one process (`-n 0`), since that pass then ran the timing tests itself. Both passes
run from the tree that holds this file, with the Python that runs it, so a worktree's copy tests that worktree. The exit code
is the first failing pass's, or 0; "no tests collected" (5) counts as passing for a pass when the other one ran something.

An argument is a path when it names a file or folder that exists. Give an option's value that is a path in one piece
(`--basetemp=C:\\x`), or it is taken for a path of tests too.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parent.parent
NOTHING_COLLECTED = 5  # pytest's exit code when no test was selected


def is_path(argument: str, where: Path) -> bool:
    """Whether `argument`, up to any `::`, names a file or folder that exists, seen from `where`."""
    if argument.startswith("-") or not argument:
        return False
    return (where / argument.split("::", 1)[0]).exists()


def absolute(arguments: list[str], where: Path) -> list[str]:
    """The arguments, with every path argument made absolute from `where`, so that it keeps its meaning in another folder."""
    made = []
    for argument in arguments:
        if is_path(argument, where):
            path, colons, rest = argument.partition("::")
            argument = str((where / path).resolve()) + colons + rest
        made.append(argument)
    return made


def one_process(arguments: list[str]) -> bool:
    """Whether the arguments ask for no workers: `-n 0`, `-n0`, `--numprocesses 0` or `--numprocesses=0`, the last one given."""
    asked = None
    for number, argument in enumerate(arguments):
        if argument in ("-n", "--numprocesses") and number + 1 < len(arguments):
            asked = arguments[number + 1]
        elif argument.startswith("--numprocesses="):
            asked = argument.split("=", 1)[1]
        elif argument.startswith("-n") and len(argument) > 2 and not argument.startswith("--"):
            asked = argument[2:]
    return asked == "0"


def passes(arguments: list[str], where: Path) -> tuple[list[str], list[str] | None]:
    """The parallel pass's arguments and the timing pass's (None when it is left out), with the paths made absolute."""
    given = absolute(arguments, where)
    if one_process(given):
        return given, None
    return given, ["-m", "timing", "-n", "0"] + [a for a in given if is_path(a, where)]


def exit_code(parallel: int, timing: int | None) -> int:
    """The script's exit code from the two passes' (None: the timing pass was left out)."""
    if timing is None:
        return parallel
    if parallel == timing == NOTHING_COLLECTED:
        return NOTHING_COLLECTED
    codes = [0 if code == NOTHING_COLLECTED else code for code in (parallel, timing)]
    return next((code for code in codes if code != 0), 0)


def main(arguments: list[str] | None = None, where: Path | None = None) -> int:
    parallel, timing = passes(sys.argv[1:] if arguments is None else arguments, where or Path.cwd())
    command = [sys.executable, "-m", "pytest"]
    first = subprocess.run(command + parallel, cwd=TREE).returncode
    if timing is None:
        return exit_code(first, None)
    print("\nThe timing tests, in one process:", flush=True)
    second = subprocess.run(command + timing, cwd=TREE).returncode
    return exit_code(first, second)


if __name__ == "__main__":
    sys.exit(main())
