"""Samples of the bold name letters, kept in development mode for `leafpeek description-font` (docs/recordings.md, "Samples").

When a description's name cannot be read with the windows set's letters, but the shop row or inventory slot under the mouse
says which item it is (`leafpeek.builtin.descriptions.name_line`), the name line is kept: only its exact-white ink, as a
black-and-white picture at the interface's size, with the row's text and the names it can be. The box is see-through, so a
colour crop could carry other players' words; the white ink of the name's own line holds only the item's name.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from leafpeek.builtin import descriptions
from leafpeek.frames import pictures

log = logging.getLogger(__name__)

MOST = 500  # samples kept at most; they stay until a person deletes them
FONT_SET = "windows"  # the only set whose letters are learned from samples


class Samples:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder) / "bold14"
        self._keys: set[str] | None = None  # those of the samples kept, read from the folder at the first sample
        self._writing: threading.Thread | None = None  # the one sample being written; another one meanwhile is dropped
        self._failed = False

    def keep(self, pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any], font_set: str) -> bool:
        """Keeps this frame's name line when its description was not read and the row under the mouse names it: whether it is
        being written. The writing is done on a thread of its own, one sample at a time, so that a slow disk never holds up the
        reading."""
        reading = readings.get("descriptions")
        if font_set != FONT_SET or reading is None or reading.reason != "unreadable":
            return False
        found = descriptions.name_line(pixels, readings, areas, font_set)
        if found is None:
            return False
        ink, text = found
        names = descriptions.candidates(text)
        if not names:
            return False
        key = hashlib.sha256(json.dumps([list(ink.shape), names]).encode() + np.packbits(ink).tobytes()).hexdigest()
        if self._keys is not None and (key in self._keys or len(self._keys) >= MOST):
            return False
        if self._writing is not None and self._writing.is_alive():  # the disk is slow: this one is dropped, never waited for
            return False
        self._writing = threading.Thread(target=self._write, args=(ink, text, names, key), name="leafpeek-sample", daemon=True)
        self._writing.start()
        return True

    def wait(self, timeout: float = 5.0) -> None:
        """Waits for the sample being written, if any (for tests, and before LeafPeek ends)."""
        if self._writing is not None:
            self._writing.join(timeout)

    def _write(self, ink: np.ndarray, text: str, names: list[str], key: str) -> None:
        """On the writing thread: the folder is read once, then the picture and what it shows are written. An error, such as a
        full disk, is logged once and never reaches the reading."""
        try:
            keys = self._kept()
            if key in keys or len(keys) >= MOST:
                return
            number = 1 + max((int(p.stem) for p in self.folder.glob("*.json") if p.stem.isdigit()), default=0)
            picture = self.folder / f"{number}.png"
            pictures.write(picture, np.where(ink[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
            about = {"text": text, "candidates": names, "time": datetime.now().astimezone().isoformat(timespec="seconds"), "key": key}
            picture.with_suffix(".json").write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8", newline="\n")
            keys.add(key)
        except Exception:
            if not self._failed:
                log.exception("a sample of the bold letters could not be kept in %s", self.folder)
            self._failed = True

    def _kept(self) -> set[str]:
        if self._keys is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._keys = {json.loads(p.read_text(encoding="utf-8")).get("key", "") for p in self.folder.glob("*.json")}
        return self._keys
