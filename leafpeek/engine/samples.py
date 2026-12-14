"""Samples of the bold name letters, kept in development mode for `leafpeek description-font` (docs/recordings.md, "Samples").

When a description's name cannot be read with the windows set's letters, but the shop row or inventory slot under the mouse
says which item it is (`leafpeek.builtin.descriptions.name_line`), the name line is kept: only its exact-white ink, as a
black-and-white picture at the interface's size, with the row's text and the names it can be. The box is see-through, so a
colour crop could carry other players' words; the white ink of the name's own line holds only the item's name.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from leafpeek.builtin import descriptions
from leafpeek.frames import pictures

MOST = 500  # samples kept at most; they stay until a person deletes them
FONT_SET = "windows"  # the only set whose letters are learned from samples


class Samples:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder) / "bold14"
        self._keys: set[str] | None = None  # those of the samples kept, read from the folder at the first sample

    def keep(self, pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any], font_set: str) -> Path | None:
        """Keeps this frame's name line when its description was not read and the row under the mouse names it; the picture
        written, or None."""
        reading = readings.get("descriptions")
        if font_set != FONT_SET or reading is None or reading.reason != "unreadable":
            return None
        found = descriptions.name_line(pixels, readings, areas, font_set)
        if found is None:
            return None
        ink, text = found
        names = descriptions.candidates(text)
        if not names:
            return None
        key = hashlib.sha256(json.dumps([list(ink.shape), names]).encode() + np.packbits(ink).tobytes()).hexdigest()
        keys = self._kept()
        if key in keys or len(keys) >= MOST:
            return None
        number = 1 + max((int(p.stem) for p in self.folder.glob("*.json") if p.stem.isdigit()), default=0)
        picture = self.folder / f"{number}.png"
        pictures.write(picture, np.where(ink[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
        about = {"text": text, "candidates": names, "time": datetime.now().astimezone().isoformat(timespec="seconds"), "key": key}
        picture.with_suffix(".json").write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8", newline="\n")
        keys.add(key)
        return picture

    def _kept(self) -> set[str]:
        if self._keys is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._keys = {json.loads(p.read_text(encoding="utf-8")).get("key", "") for p in self.folder.glob("*.json")}
        return self._keys
