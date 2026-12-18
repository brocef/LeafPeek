"""Runs LeafPeek's tests in two passes: first with workers in parallel, then the timing tests on their own, in one process.

    .venv/bin/python tools/test.py [pytest arguments]        (on Windows: .venv\\Scripts\\python tools\\test.py)

- **The parallel pass** gets every argument.
- **The timing pass** gets `-m timing -n 0` and the arguments that choose tests: the paths, `-k`, `-m` (joined to its own, as
  `timing and (<yours>)`), `--ignore`, `--ignore-glob` and `--deselect`. Every other option goes to the parallel pass only:
  `--basetemp` or `--junitxml` in both would overwrite the first pass's files. The timing pass is left out when the arguments
  ask for one process (`-n 0`), since the parallel pass then ran the timing tests itself.

Both passes run from the tree that holds this file, with the Python that runs it, so a worktree's copy tests that worktree.
Paths, and options' values that are paths, are made absolute first, so they mean what they meant in the caller's folder.

The exit code is the first failing pass's, or 0. "No tests collected" (5) counts as passing for a pass when the other one ran
something. Both passes choose by the same arguments, so when these match no test at all, both give 5, and so does this script.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

TREE = Path(__file__).resolve().parent.parent
NOTHING_COLLECTED = 5  # pytest's exit code when no test was selected

# The options of pytest, its plugins in use here and pytest-xdist that take a value, so that the value is never taken for a path of tests.
# `tests/test_tools_test.py` fails when the installed ones have an option that is not here.
TAKES_A_VALUE = frozenset("""
    -k -m -W -c -p -o -r -n --pythonwarnings --maxfail --max-warnings --ignore --ignore-glob --deselect --confcutdir
    --import-mode --config-file --rootdir --basetemp --durations --durations-min --override-ini --verbosity --report-chars --tb
    --show-capture --color --code-highlight --pdbcls --capture --pastebin --assert --junitxml --junit-xml --junitprefix
    --junit-prefix --doctest-report --doctest-glob --lfnf --last-failed-no-failures --log-level --log-format --log-date-format
    --log-cli-level --log-cli-format --log-cli-date-format --log-file --log-file-mode --log-file-level --log-file-format
    --log-file-date-format --log-auto-indent --log-disable --numprocesses --maxprocesses --max-worker-restart --ramp --dist
    --tx --px --rsyncdir --rsyncignore --testrunuid --maxschedchunk --runpytest
""".split())
MAY_TAKE_A_VALUE = frozenset(["--debug", "--cache-show"])  # they take the next argument unless it is an option

# The options whose value is a path, seen from the folder pytest is started in.
VALUE_IS_A_PATH = frozenset("""
    --ignore --ignore-glob --confcutdir -c --config-file --rootdir --basetemp --junitxml --junit-xml --log-file --rsyncdir
    --debug
""".split())


class Part(NamedTuple):
    """One path, or one option with its value, as the command line gave it."""

    option: str  # `-k`, `--ignore`, ...; empty for a path of tests
    value: str | None = None  # the path, or the option's value; None for an option without one
    written: tuple[str, ...] = ()  # the arguments before a value that stands on its own
    joined: str = ""  # what stands before the value in the same argument: `--ignore=`, `-k`, `-xk`

    def arguments(self) -> list[str]:
        return [*self.written] + ([] if self.value is None else [self.joined + self.value])


def parts(arguments: list[str]) -> list[Part]:
    """The command line, split as pytest splits it."""
    made, left = [], list(arguments)
    while left:
        argument = left.pop(0)
        if argument == "--":  # everything after it is a path
            made += [Part("", written=("--",))] + [Part("", path) for path in left]
            break
        if not argument.startswith("-") or argument == "-":
            made.append(Part("", argument))
            continue
        option, equals, value = argument.partition("=")
        if argument.startswith("--"):
            before = option + equals
        else:  # letters given together: `-xk web` is `-x -k web`, and `-kweb` is `-k web`
            at = next((n for n in range(1, len(argument)) if "-" + argument[n] in TAKES_A_VALUE), None)
            if at is None:
                made.append(Part(argument, written=(argument,)))
                continue
            option, before, value = "-" + argument[at], argument[:at + 1], argument[at + 1:]
            if value.startswith("="):
                before, value = before + "=", value[1:]
        if before != argument or equals:
            made.append(Part(option, value, joined=before))
        elif left and (option in TAKES_A_VALUE or option in MAY_TAKE_A_VALUE and not left[0].startswith("-")):
            made.append(Part(option, left.pop(0), written=(argument,)))
        else:
            made.append(Part(option, written=(argument,)))
    return made


def seen_from_the_tree(part: Part, where: Path) -> Part:
    """The part with its path, if it holds one, written so that it means in the tree's folder what it meant in `where`."""
    value = part.value
    if not value:
        return part
    path, colons, rest = value.partition("::")
    if part.option == "":
        if (where / path).exists():  # otherwise pytest says what is wrong with it
            value = str((where / path).resolve()) + colons + rest
    elif part.option == "--deselect":  # the start of a test's name, which pytest writes from the tree's folder, with `/`
        found = (where / path).resolve()
        if path and found.exists() and found.is_relative_to(TREE):
            value = found.relative_to(TREE).as_posix() + ("/" if path.endswith(("/", "\\")) else "") + colons + rest
    elif part.option in VALUE_IS_A_PATH and not value.startswith(("~", "$", "%")):  # these, pytest fills in itself
        value = str((where / value).resolve())
    return part._replace(value=value)


def last(given: list[Part], *options: str) -> str | None:
    """The value that counts for an option pytest reads once: the last one given, or None."""
    return next((part.value for part in reversed(given) if part.option in options and part.value is not None), None)


def passes(arguments: list[str], where: Path) -> tuple[list[str], list[str] | None]:
    """The parallel pass's arguments and the timing pass's (None when it is left out)."""
    given = [seen_from_the_tree(part, where) for part in parts(arguments)]
    parallel = [argument for part in given for argument in part.arguments()]
    if last(given, "-n", "--numprocesses") == "0":
        return parallel, None
    marks, names = last(given, "-m"), last(given, "-k")
    timing = ["-m", f"timing and ({marks})" if marks and marks.strip() else "timing", "-n", "0"]
    if names:
        timing.append(f"-k={names}")  # in one piece, so that a value starting with `-` is not taken for an option
    timing += [f"{part.option}={part.value}" for part in given
               if part.option in ("--ignore", "--ignore-glob", "--deselect") and part.value is not None]
    return parallel, timing + [part.value for part in given if part.option == "" and part.value is not None]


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
