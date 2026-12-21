"""Runs LeafPeek's tests in two passes: first with workers in parallel, then the timing tests on their own, in one process.

    .venv/bin/python tools/test.py [pytest arguments]        (on Windows: .venv\\Scripts\\python tools\\test.py)

- **The parallel pass** gets every argument.
- **The timing pass** gets `-m timing -n 0` and the arguments that choose tests: the paths, `-k`, `-m` (joined to its own, as
  `timing and (<yours>)`), `--ignore`, `--ignore-glob` and `--deselect`. Every other option goes to the parallel pass only:
  `--basetemp` or `--junitxml` in both would overwrite the first pass's files. The timing pass is left out when the arguments
  ask for one process (`-n 0`), since the parallel pass then ran the timing tests itself, and when they hold an option with
  which pytest only prints and runs no test (`--help`, `--version`, `--markers`, `--fixtures`, `--co`, ...: `ONLY_PRINT`).

Both passes run from the tree that holds this file, with the Python that runs it, so a worktree's copy tests that worktree.
Paths, and options' values that are paths, are made absolute first, so they mean what they meant in the caller's folder.
Which options take a value is learned from the installed pytest itself, with the plugins the run will load (`read_options`).

The exit code is the first failing pass's, or 0. "No tests collected" (5) counts as passing for a pass when the other one ran
something. Both passes choose by the same arguments, so when these match no test at all, both give 5, and so does this script.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

TREE = Path(__file__).resolve().parent.parent
NOTHING_COLLECTED = 5  # pytest's exit code when no test was selected

# How many values each option takes, by its name, as argparse says (`nargs`): None for one, 0 for none, "?" for one unless the
# next argument is an option, a number for that many, "*" or "+" for every argument up to the next option.
Nargs = Mapping[str, "int | str | None"]

# Run in a process of its own with the Python and folder of the run, so that it loads what the run loads: the installed plugins,
# `-p name` and `-p no:name` among the arguments, PYTEST_ADDOPTS, the ini file's `addopts` and the tree's first conftests. It
# prints each option's `nargs` after a marker, since a plugin may print too.
READ = """
import json, sys
from _pytest.config import UsageError, _prepareconfig
try:
    config = _prepareconfig(sys.argv[1:])
except UsageError as error:  # pytest's own reason, the line argparse wrote, without the usage line before it
    lines = str(error).splitlines()
    print("leafpeek-options-unknown:" + next((line for line in lines if ": error: " in line), lines[-1] if lines else "a usage error"))
    sys.exit(4)
try:
    actions = config._parser.optparser._actions
    found = {name: action.nargs for action in actions for name in action.option_strings}
finally:
    config._ensure_unconfigure()
print("leafpeek-options:" + json.dumps(found))
"""
MARK, UNKNOWN = "leafpeek-options:", "leafpeek-options-unknown:"


class OptionsUnknown(Exception):
    """pytest's options could not be read; the message says why."""


def read_options(arguments: list[str]) -> dict[str, int | str | None]:
    """Each option of the installed pytest and of the plugins this command line loads, with how many values it takes. Read
    in the tree's folder, as the run is started there; a path the caller gave relative to another folder only decides which
    conftests below the tree's first ones pytest would read first, and pytest reads options only from the first ones."""
    ran = subprocess.run([sys.executable, "-c", READ, *arguments], cwd=TREE, capture_output=True, text=True, encoding="utf-8",
                         env=os.environ.copy())
    lines = [line for line in ran.stdout.splitlines() if line.startswith(MARK)]
    if ran.returncode != 0 or len(lines) != 1:
        reasons = [line[len(UNKNOWN):] for line in ran.stdout.splitlines() if line.startswith(UNKNOWN)]
        said = reasons[0] if reasons else ((ran.stderr.strip() or ran.stdout.strip() or "nothing").splitlines()[-1].strip())
        raise OptionsUnknown(f"tools/test.py could not learn pytest's options (exit code {ran.returncode}): {said}")
    found = json.loads(lines[0][len(MARK):])
    if not {"-k", "-m", "--deselect"} <= found.keys():
        raise OptionsUnknown("tools/test.py could not learn pytest's options: -k, -m or --deselect is missing")
    return found


def _takes_one(nargs: int | str | None) -> bool:
    """Whether a short option given with other letters (`-xk web`) takes what follows it as its value."""
    return nargs is None or isinstance(nargs, int) and nargs > 0


# The options whose value is a path, seen from the folder pytest is started in.
VALUE_IS_A_PATH = frozenset("""
    --ignore --ignore-glob --confcutdir -c --config-file --rootdir --basetemp --junitxml --junit-xml --log-file --rsyncdir
    --debug
""".split())

# The options with which pytest prints something and runs no test, in every spelling it accepts (it takes no abbreviations).
# What the first pass prints is already whole: help, version, markers and cache do not depend on the tests chosen;
# `--collect-only` turns the workers off, so nothing leaves the timing tests out of its list; and the fixtures come from the
# same files in both passes. A timing pass would only run tests nobody asked for. Not `--setup-plan`: workers leave the
# timing tests out of its plan.
ONLY_PRINT = frozenset("""
    -h --help -V --version --markers --fixtures --funcargs --fixtures-per-test --co --collect-only --collectonly --cache-show
""".split())


class Part(NamedTuple):
    """One path, or one option with its value, as the command line gave it."""

    option: str  # `-k`, `--ignore`, ...; empty for a path of tests
    value: str | None = None  # the path, or the option's value; None for an option without one
    written: tuple[str, ...] = ()  # the arguments before a value that stands on its own
    joined: str = ""  # what stands before the value in the same argument: `--ignore=`, `-k`, `-xk`

    def arguments(self) -> list[str]:
        return [*self.written] + ([] if self.value is None else [self.joined + self.value])

    def options(self) -> set[str]:
        """The options this part gives: one, or one for each letter of short options written together (`-xh` is `-x -h`),
        up to the one whose value follows. A path, a value, and everything after `--`, give none."""
        first = self.joined or (self.written[0] if self.written else "")
        if not self.option or first == "--":
            return set()
        if first.startswith("--") or len(first.rstrip("=")) <= 2:
            return {self.option}
        return {"-" + letter for letter in first.rstrip("=")[1:]}


def parts(arguments: list[str], nargs: Nargs) -> list[Part]:
    """The command line, split as pytest splits it, with `nargs` from `read_options`."""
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
            at = next((n for n in range(1, len(argument)) if _takes_one(nargs.get("-" + argument[n], 0))), None)
            if at is None:
                made.append(Part(argument, written=(argument,)))
                continue
            option, before, value = "-" + argument[at], argument[:at + 1], argument[at + 1:]
            if value.startswith("="):
                before, value = before + "=", value[1:]
        takes = nargs.get(option, 0)
        if before != argument or equals:
            made.append(Part(option, value, joined=before))
        elif left and (takes is None or takes == "?" and not left[0].startswith("-")):
            made.append(Part(option, left.pop(0), written=(argument,)))
        elif isinstance(takes, int) and takes > 1:  # several values: none of them is a path of tests
            made.append(Part(option, written=(argument, *[left.pop(0) for _ in range(min(takes, len(left)))])))
        elif takes in ("*", "+"):
            values = []
            while left and not left[0].startswith("-"):
                values.append(left.pop(0))
            made.append(Part(option, written=(argument, *values)))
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


def passes(arguments: list[str], where: Path, nargs: Nargs | None = None) -> tuple[list[str], list[str] | None]:
    """The parallel pass's arguments and the timing pass's (None when it is left out). `nargs` is read when not given."""
    nargs = read_options(arguments) if nargs is None else nargs
    given = [seen_from_the_tree(part, where) for part in parts(arguments, nargs)]
    parallel = [argument for part in given for argument in part.arguments()]
    if last(given, "-n", "--numprocesses") == "0" or any(part.options() & ONLY_PRINT for part in given):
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
    try:
        parallel, timing = passes(sys.argv[1:] if arguments is None else arguments, where or Path.cwd())
    except OptionsUnknown as error:
        print(error, file=sys.stderr)
        return 4  # pytest's own exit code for a command line it cannot use
    command = [sys.executable, "-m", "pytest"]
    first = subprocess.run(command + parallel, cwd=TREE).returncode
    if timing is None:
        return exit_code(first, None)
    print("\nThe timing tests, in one process:", flush=True)
    second = subprocess.run(command + timing, cwd=TREE).returncode
    return exit_code(first, second)


if __name__ == "__main__":
    sys.exit(main())
