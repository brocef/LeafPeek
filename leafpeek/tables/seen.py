"""The items that were seen and that the tables do not have: each one once, in a folder of the player's own (docs/items.md)."""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from leafpeek.tables import items

log = logging.getLogger("leafpeek")


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _same(one: str, other: str) -> bool:
    """Whether two names can be one item. The game shortens long names, to different lengths."""
    short, long = sorted((one, other), key=lambda n: (not n.endswith("..."), len(n)))
    return one == other or short.endswith("...") and long.removesuffix("...").startswith(short[:-3])


def _in_table(name: str, category: str | None) -> bool:
    return items.known(name) if not name.endswith("...") else items.known(name, category)


class SeenItems:
    """Names, and pictures with or without a name."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._names: dict[str, dict] = {}
        self._pictures: dict[str, dict] = {}
        self._art: dict[str, np.ndarray] = {}
        self._unsaved: set[str] = set()  # pictures
        self._changed = False
        try:
            kept = json.loads((folder / "seen.json").read_text(encoding="utf-8"))
            self._names, self._pictures = dict(kept["names"]), dict(kept["pictures"])
        except (FileNotFoundError, NotADirectoryError):
            pass
        except (ValueError, KeyError, TypeError, RecursionError):  # kept for a person to look at; RecursionError: nested too deep to read
            log.exception("%s is damaged, so a new one is begun", folder / "seen.json")
            os.replace(folder / "seen.json", folder / "seen-damaged.json")
        for fingerprint in self._pictures:
            if (art := cv2.imread(str(folder / f"{fingerprint}.png"))) is not None:
                self._art[fingerprint] = art

    def add(self, name: str, category: str | None, where: str) -> bool:
        """Records a name. Whether it was new."""
        if _in_table(name, category):
            return False
        known = [n for n in self._names if n == name or _same(name, n) and (category is None or self._names[n]["category"] in (None, category))]
        if known:
            longest = min(known, key=lambda n: (n.endswith("..."), -len(n)))
            entry = self._names[longest]
            better = longest.endswith("...") and (not name.endswith("...") or len(name) > len(longest))
            if better or entry["category"] is None and category:
                del self._names[longest]
                self._names[name if better else longest] = entry | {"category": entry["category"] or category}
                self._changed = True
            return False
        self._names[name] = {"category": category, "seen_in": where, "first_seen": _now()}
        self._changed = True
        return True

    def named(self, fingerprint: str) -> str | None:
        return self._pictures.get(fingerprint, {}).get("name")

    def pictures(self) -> Iterator[tuple[str, np.ndarray]]:
        yield from self._art.items()

    def picture(self, fingerprint: str, art: np.ndarray | None, name: str | None) -> bool:
        """Records a picture, or its name. A picture that two items have gets no name. Whether the picture was new."""
        entry = self._pictures.get(fingerprint)
        if entry is None:
            if art is None or items.has_picture(fingerprint):
                return False
            self._pictures[fingerprint] = {"name": name, "shared": False, "first_seen": _now()}
            self._art[fingerprint] = art.copy()
            self._unsaved.add(fingerprint)
            self._changed = True
            return True
        if name and name != entry["name"] and not entry["shared"]:
            entry.update({"name": name} if entry["name"] is None else {"name": None, "shared": True})
            self._changed = True
        return False

    def waiting(self) -> list[tuple[str, str, str]]:
        """Name, category ("" when not known) and when it was first seen, for names that are not in the table; shortened names first."""
        left = [(name, e["category"] or "", e["first_seen"]) for name, e in self._names.items() if not _in_table(name, e["category"])]
        return sorted(left, key=lambda entry: (not entry[0].endswith("..."), entry))

    def unnamed(self) -> list[Path]:
        """The pictures of items that have no name yet."""
        return [self._folder / f"{fingerprint}.png" for fingerprint, e in self._pictures.items() if not e["name"] and not items.has_picture(fingerprint)]

    def save(self) -> None:
        """Writes what is new. After an error, the next call tries again."""
        if not self._changed:
            return
        self._folder.mkdir(parents=True, exist_ok=True)
        for fingerprint in list(self._unsaved):
            if not cv2.imwrite(str(self._folder / f"{fingerprint}.png"), self._art[fingerprint]):
                raise OSError(f"could not write a picture in {self._folder}")
            self._unsaved.remove(fingerprint)
        new = self._folder / "seen.json.new"
        new.write_text(json.dumps({"names": self._names, "pictures": self._pictures}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(new, self._folder / "seen.json")
        self._changed = False
