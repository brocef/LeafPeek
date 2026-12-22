"""A folder that cannot be opened, as Python 3.13 meets it, on any Python and any system."""

from __future__ import annotations

import errno
import os
from pathlib import Path

ASKED = ("stat", "exists", "is_file", "is_dir", "read_text", "read_bytes")


def close_folder(monkeypatch, folder: Path) -> None:
    """From now on every question about what is in `folder`, and every read there, raises `PermissionError`. Python 3.14's `exists`,
    `is_file` and `is_dir` answer False instead; here they raise too, so that a test shows the fault with either. `os.path.exists`
    answers False with both."""

    def closed(method):
        def ask(self, *args, **more):
            if folder in self.parents:
                raise PermissionError(errno.EACCES, "Permission denied", str(self))
            return method(self, *args, **more)
        return ask

    for name in ASKED:
        monkeypatch.setattr(Path, name, closed(getattr(Path, name)))
    there = os.path.exists
    monkeypatch.setattr(os.path, "exists", lambda path: not (isinstance(path, (str, Path)) and folder in Path(path).parents) and there(path))
