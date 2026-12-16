"""Samples of the bold name letters (bold14), and of equipment stat values' letters (bold12, `ValueSamples` below), kept in
development mode for `leafpeek description-font` (docs/recordings.md, "Samples").

When a description's name cannot be read with the windows set's letters, but the shop row or inventory slot under the mouse
says which item it is (`leafpeek.builtin.descriptions.name_line`), the name line is kept: only its exact-white ink, as a
black-and-white picture at the interface's size, with the row's text and the names it can be. The box is see-through, so a
colour crop could carry other players' words; the white ink of the name's own line holds only the item's name.

The description follows the pointer one frame late, so a frame can show the last row's description with the pointer already
on the next row: a line is kept only when the frame before showed the same line over the same row's text.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from leafpeek.builtin import descriptions
from leafpeek.frames import pictures

log = logging.getLogger(__name__)

MOST = 500  # samples kept at most, of each size of letters; they stay until a person deletes them
FONT_SET = "windows"  # the only set whose letters are learned from samples


class Samples:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder) / "bold14"
        self._keys: set[str] | None = None  # those of the samples kept, read from the folder at the first sample
        self._writing: threading.Thread | None = None  # the one sample being written; another one meanwhile is dropped
        self._failed = False
        self._last: tuple | None = None  # the line and row text of the frame before, when it had them

    def keep(self, pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any], font_set: str) -> bool:
        """Keeps this frame's name line when its description was not read, the row under the mouse names it, and the frame
        before showed the same line over the same text: whether it is being written. The writing is done on a thread of its
        own, one sample at a time, so that a slow disk never holds up the reading."""
        found = self._line(pixels, readings, areas, font_set)
        seen = None if found is None else (found[0].shape, found[0].tobytes(), found[1])
        before, self._last = self._last, seen
        if found is None or seen != before:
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

    def no_picture(self) -> None:
        """A frame without a picture: the next line is not compared with the one before it."""
        self._last = None

    @staticmethod
    def _line(pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any], font_set: str) -> tuple[np.ndarray, str] | None:
        """The name line and its row's text, when this frame could give a sample. Pictures from a browser's screen sharing give
        none: their colours are near the game's, never exact (as `Learner.complete` leaves them alone)."""
        reading = readings.get("descriptions")
        if font_set != FONT_SET or reading is None or reading.reason != "unreadable":
            return None
        if any(getattr(area, "browser", False) for area in areas.values()):
            return None
        return descriptions.name_line(pixels, readings, areas, font_set)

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
            written = picture.with_suffix(".json")
            part = written.with_name(written.name + ".part")  # renamed once whole, so that a crash never leaves half of one
            part.write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8", newline="\n")
            os.replace(part, written)
            keys.add(key)
        except Exception:
            if not self._failed:
                log.exception("a sample of the bold letters could not be kept in %s", self.folder)
            self._failed = True

    def _kept(self) -> set[str]:
        """The keys of the samples kept. A description that cannot be read (cut short, say) is skipped and said once."""
        if self._keys is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._keys = set()
            for path in self.folder.glob("*.json"):
                try:
                    self._keys.add(json.loads(path.read_text(encoding="utf-8")).get("key", ""))
                except (OSError, ValueError, AttributeError):
                    log.warning("the sample %s cannot be read and is skipped; delete it, or its picture with it", path)
        return self._keys


class ValueSamples:
    """Samples of the small bold letters of equipment stat values (bold12), kept in development mode for `leafpeek
    description-font --letters bold12` (docs/recordings.md, "Samples").

    When an equipment description's stats cannot be read in full with the windows set's letters, each of its stat lines that
    labels itself (`leafpeek.builtin.descriptions.value_boxes`: from its own line and, when the name reads, from the tables) is
    kept: only the value's exact-white ink, as a black-and-white picture, with the texts it can show, whether they came from
    the tables, the item's IDs and the stat's label. A value's white ink holds only the value, never a player's name. The
    labels come from the description itself, not from the row under the mouse, so a line needs no frame before it."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder) / "bold12"
        self._keys: set[str] | None = None
        self._writing: threading.Thread | None = None
        self._failed = False

    def keep(self, pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any], font_set: str) -> bool:
        """Starts writing this frame's new value lines, on a thread of its own: whether it did. A frame whose lines arrive while
        the one before is still being written is dropped, never waited for."""
        found = self._lines(pixels, readings, areas, font_set)
        if not found:
            return False
        new = [(key, *one) for one in found if (key := self._key(*one)) and (self._keys is None or key not in self._keys)]
        if not new or (self._keys is not None and len(self._keys) >= MOST):
            return False
        if self._writing is not None and self._writing.is_alive():
            return False
        self._writing = threading.Thread(target=self._write, args=(new,), name="leafpeek-sample", daemon=True)
        self._writing.start()
        return True

    def no_picture(self) -> None:
        """Nothing to forget: a value line needs no frame before it."""

    @staticmethod
    def _key(ink: np.ndarray, label: str, texts: tuple[str, ...], table: bool, item: tuple[int, ...]) -> str:
        return hashlib.sha256(json.dumps([list(ink.shape), list(texts), table, list(item)]).encode() + np.packbits(ink).tobytes()).hexdigest()

    @staticmethod
    def _lines(pixels: np.ndarray, readings: Mapping[str, Any], areas: Mapping[str, Any],
               font_set: str) -> list[tuple[np.ndarray, str, tuple[str, ...], bool, tuple[int, ...]]]:
        """The labelled value lines of the frame's equipment descriptions whose stats were not read in full. None from pictures
        of a browser's screen sharing: their colours are never exact."""
        if font_set != FONT_SET or readings.get("descriptions") is None:
            return []
        if any(getattr(area, "browser", False) for area in areas.values()):
            return []
        return [(one.line.ink, one.line.label, one.texts, one.table, one.item)
                for box in descriptions.value_boxes(pixels, areas, font_set) if not box.read for one in box.lines if one.texts]

    def wait(self, timeout: float = 5.0) -> None:
        if self._writing is not None:
            self._writing.join(timeout)

    def _write(self, new: list[tuple[str, np.ndarray, str, tuple[str, ...], bool, tuple[int, ...]]]) -> None:
        """On the writing thread: each line not kept yet is written, its picture first and what it shows last. An error, such
        as a full disk, is logged once and never reaches the reading."""
        try:
            keys = self._kept()
            number = max((int(p.stem) for p in self.folder.glob("*.json") if p.stem.isdigit()), default=0)
            for key, ink, label, texts, table, item in new:
                if key in keys or len(keys) >= MOST:
                    continue
                number += 1
                picture = self.folder / f"{number}.png"
                pictures.write(picture, np.where(ink[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
                about = {"label": label, "texts": list(texts), "table": table, "item": list(item),
                         "time": datetime.now().astimezone().isoformat(timespec="seconds"), "key": key}
                written = picture.with_suffix(".json")
                part = written.with_name(written.name + ".part")
                part.write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8", newline="\n")
                os.replace(part, written)
                keys.add(key)
        except Exception:
            if not self._failed:
                log.exception("a sample of the stat values' letters could not be kept in %s", self.folder)
            self._failed = True

    def _kept(self) -> set[str]:
        if self._keys is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._keys = set()
            for path in self.folder.glob("*.json"):
                try:
                    self._keys.add(json.loads(path.read_text(encoding="utf-8")).get("key", ""))
                except (OSError, ValueError, AttributeError):
                    log.warning("the sample %s cannot be read and is skipped; delete it, or its picture with it", path)
        return self._keys
