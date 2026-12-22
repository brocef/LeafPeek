"""Paths as texts write them. A text that quotes a path (an error's own, `repr`, JSON) doubles each backslash of a Windows path, and one
that quotes such a text doubles them again; `/` is never doubled. A test that asks for the plain path misses those on Windows, also where it
asks that the path is *not* there."""

from __future__ import annotations

import re
from pathlib import Path


def undoubled(text: str) -> str:
    """The text with every run of backslashes as one."""
    return re.sub(r"\\+", lambda _: "\\", text)


def names(text: str, path: Path | str) -> bool:
    """Whether the text holds this path, however often it was quoted."""
    return undoubled(str(path)) in undoubled(text)
