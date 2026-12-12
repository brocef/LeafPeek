"""Opening a place on a Mac: every kind with `open`, which answers with an exit code and a line saying what went wrong. Needs no
Mac package, so it is tested on any computer."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from leafpeek.platform.base import Opener, Started

COMMANDS = {"show": ["open", "-R"], "folder": ["open"], "edit": ["open", "-t"], "web": ["open"]}


class MacOpener(Opener):
    def open(self, kind: str, where: str, start: Callable[[Sequence[str] | str], Any]) -> Started | None:
        return Started(start([*COMMANDS[kind], where]), checked=True)
