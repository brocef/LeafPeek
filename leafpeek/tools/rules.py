"""The rules scan (design section 2).

Looks through Python source for the names of system functions LeafPeek must never use: functions that read or
write another process's memory, and functions that send keystrokes or mouse input. It is an early warning, not
proof: a name built while the program runs would slip past it.

This file holds the list itself, so the scan skips this one file and nothing else.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

FORBIDDEN_NAMES: tuple[str, ...] = (
    # reading or writing another process's memory, or attaching to it
    "task_for_pid",
    "mach_vm_read",
    "mach_vm_write",
    "vm_read",
    "vm_write",
    "ReadProcessMemory",
    "WriteProcessMemory",
    "OpenProcess",
    "ptrace",
    # sending input to other programs
    "CGEventPost",
    "CGEventPostToPid",
    "CGEventPostToPSN",
    "CGEventCreateKeyboardEvent",
    "CGEventCreateMouseEvent",
    "CGEventCreateScrollWheelEvent",
    "SendInput",
    "keybd_event",
    "mouse_event",
    "PostMessage",
    "SendMessage",
)

_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(map(re.escape, FORBIDDEN_NAMES)) + r")(?![A-Za-z0-9_])")
_THIS_FILE = Path(__file__).resolve()


@dataclass(frozen=True)
class Match:
    path: Path
    line: int
    name: str


def find_names(text: str) -> list[str]:
    """The forbidden names in one line of text, as whole words."""
    return _PATTERN.findall(text)


def scan(folder: Path) -> list[Match]:
    """Every forbidden name in every Python file under `folder`, in file and line order."""
    matches = []
    for path in sorted(Path(folder).rglob("*.py")):
        if path.resolve() == _THIS_FILE:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            matches.extend(Match(path, number, name) for name in find_names(line))
    return matches


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", type=Path, help="the folder to scan")


def _run(args: argparse.Namespace) -> int:
    matches = scan(args.folder)
    for match in matches:
        print(f"{match.path}:{match.line}: names {match.name}, which LeafPeek's rules forbid")
    if matches:
        print(f"{len(matches)} forbidden name(s) found; see docs/design.md section 2.")
        return 1
    print("No forbidden names found.")
    return 0


COMMAND = ("check-rules", "scan Python files for system functions LeafPeek's rules forbid", _add_arguments, _run)
