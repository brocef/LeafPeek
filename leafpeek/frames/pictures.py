"""Reading and writing picture files through Python's own file calls (spec decision 7, H, of "LeafPeek's tests pass on Windows").

`cv2.imread` and `cv2.imwrite` open files with the C library's narrow calls, which on Windows take the system's code page: a path
with a letter outside it (a Korean folder name on an English Windows) is not found, or not written, with no error. Here OpenCV only
turns pixels into bytes and back, and Python reads and writes the file, so any path works on every system, and the writes pass
the tests' guard as ordinary file writes. Every picture file in leafpeek/ is read and written here (a test holds that).
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def read(path: str | Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray | None:
    """The picture in the file, or None when the file is missing, empty or not a picture (as `cv2.imread` answers)."""
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
    except OSError:
        return None
    if data.size == 0:
        return None
    return cv2.imdecode(data, flags)


def write(path: str | Path, pixels: np.ndarray) -> None:
    """Writes the picture in the format the path's suffix names (PNG when it has none). Raises OSError when the picture cannot
    be turned into that format or the file cannot be written."""
    path = Path(path)
    suffix = path.suffix or ".png"
    try:
        done, encoded = cv2.imencode(suffix, pixels)
    except cv2.error as error:  # a suffix OpenCV has no format for, or pixels that are not a picture
        raise OSError(f"could not make a {suffix} picture for {path}: {error}") from error
    if not done:
        raise OSError(f"could not make a {suffix} picture for {path}")
    with open(path, "wb") as file:
        file.write(encoded.tobytes())
