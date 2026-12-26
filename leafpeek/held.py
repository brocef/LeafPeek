"""Reading a small file of LeafPeek's own that another program may have open for a moment: an editor that saves, a virus scanner, a backup.

Windows refuses to open a file that is just being replaced, or that another program has open for itself alone. Such a refusal says
nothing about what the file holds, so it is never a reason to take the file for damaged. It is mostly over in a moment.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path

PAUSES = (0.02, 0.05, 0.13, 0.3, 0.5)  # seconds between the tries: one second in all, as long as replacing a settings file is tried
TRIES = len(PAUSES) + 1


class StillHeld(PermissionError):
    """The file is there, and another program still has it open after the last try. What it holds is not known."""

    def __init__(self, path: Path, wanted: str = "") -> None:
        super().__init__(f"{path} is open in another program, so LeafPeek cannot read {wanted or 'it'}. Try again in a moment.")


def _never(path: Path) -> bool:
    """Whether a refused file is refused for good: a folder, or a file that the player may not read, as the system tells it. (Windows does not
    tell: a file that may not be read counts as held there.) One that is gone just now is not, since another program may be replacing it."""
    if os.access(path, os.R_OK):
        return path.is_dir()
    try:
        os.stat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return not os.access(path, os.R_OK)  # asked again, as it may just have come back


def read(path: Path, tries: int = TRIES, sleep: Callable[[float], object] | None = None) -> bytes:
    """What the file holds. A refusal is tried again, `tries` times in all, and then is `StillHeld`. Every other error comes at once, and
    so does the refusal of a folder, or of a file that the player may not read."""
    path = Path(path)
    for number in range(tries):
        try:
            return path.read_bytes()
        except PermissionError as error:
            if _never(path):
                raise
            if number == tries - 1:
                raise StillHeld(path) from error
        (sleep or time.sleep)(PAUSES[min(number, len(PAUSES) - 1)])
    raise ValueError("a file is read at least once")
