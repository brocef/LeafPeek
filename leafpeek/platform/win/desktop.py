"""Opening a place on Windows: a file is shown with Explorer, and everything else is opened with the program Windows has set for
it (`os.startfile`), with Notepad for a file to edit that has none. Imports nothing Windows-only, so it is tested on any
computer; `os.startfile` is looked up only when called."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from typing import Any

from leafpeek.platform.base import Opener, Started


class WinOpener(Opener):
    def open(self, kind: str, where: str, start: Callable[[Sequence[str] | str], Any]) -> Started | None:
        if kind == "show":
            # Explorer does not read its arguments the standard way: one command line, with the path in quotes, which a Windows
            # path cannot contain. Its exit code is 1 even when it worked.
            return Started(start(f'explorer /select,"{where}"'), checked=False)
        try:
            os.startfile(where)  # the system opens it itself: nothing to wait for
            return None
        except OSError:
            if kind != "edit":
                raise
        return Started(start(["notepad.exe", where]), checked=False)  # no program is set for the file (.yaml)
