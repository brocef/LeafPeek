"""The items that were seen and that the tables do not have: each one once, in a folder of the player's own (docs/items.md).
`SeenItems` writes that folder; `LearnedPictures` reads the one another program writes, and changes nothing there."""

from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Iterator, Mapping
from datetime import datetime
from pathlib import Path

import numpy as np

from leafpeek import extend, held
from leafpeek.builtin import slots
from leafpeek.engine.colours import as_sent
from leafpeek.frames import pictures
from leafpeek.plugin import set_aside
from leafpeek.tables import icons, items, straight

log = logging.getLogger("leafpeek")
FINGERPRINT = re.compile("[0-9a-f]+")  # leafpeek/builtin/slots.py's fingerprint makes 16 of these; the length is not fixed here


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _same(one: str, other: str) -> bool:
    """Whether two names can be one item. The game shortens long names, to different lengths."""
    short, long = sorted((one, other), key=lambda n: (not n.endswith("..."), len(n)))
    return one == other or short.endswith("...") and long.removesuffix("...").startswith(short[:-3])


def _in_table(name: str, category: str | None) -> bool:
    return items.known(name) if not name.endswith("...") else items.known(name, category)


def _text(value: object, empty: bool = False) -> bool:
    return isinstance(value, str) or empty and value is None


def _check(kept: object) -> None:
    """Raises ValueError unless the file holds only entries of the right kind, so that a wrong one is refused when the file
    is read rather than failing later. Other names in an entry are allowed. A picture's key is used as a file name, so it
    must be a fingerprint, never a path."""
    if not isinstance(kept, dict) or not isinstance(kept.get("names"), dict) or not isinstance(kept.get("pictures"), dict):
        raise ValueError("it is not a list of names and a list of pictures")
    for name, entry in kept["names"].items():
        if not isinstance(entry, dict) or not (_text(entry.get("category"), empty=True) and _text(entry.get("seen_in"))
                                               and _text(entry.get("first_seen"))):
            raise ValueError(f"the entry of the name {name[:100]!r} is not of the right kind")
    for fingerprint, entry in kept["pictures"].items():
        if not FINGERPRINT.fullmatch(fingerprint):
            raise ValueError(f"the picture {fingerprint[:100]!r} is not named by a fingerprint")
        if not isinstance(entry, dict) or not (_text(entry.get("name"), empty=True) and type(entry.get("shared")) is bool
                                               and _text(entry.get("first_seen")) and _text(entry.get("other"), empty=True)):
            raise ValueError(f"the entry of the picture {fingerprint} is not of the right kind")


def _contradicts(fingerprint: str, other: str | None) -> bool:
    """Whether this name, seen beside a picture that comes with LeafPeek, says that another item has the picture too. Only a whole name that the
    tables have does: a letter can be misread. Not when the list of shared pictures knows both, since that already tells them apart by the
    inventory's tab (`icons.name_in_tab`)."""
    own = items.pictured(fingerprint)
    return (own is not None and other is not None and not other.endswith("...") and items.known(other) and straight(other) != straight(own)
            and not icons.same_picture(own, other))


def _taken(entries: Mapping[str, dict]) -> set[str]:
    """The pictures of this list that come with LeafPeek and give no name now (`SeenItems.picture`). Asked anew each time, so that a name comes back
    when the tables of a later LeafPeek settle it."""
    return {f for f, entry in entries.items() if entry["shared"] and _contradicts(f, entry.get("other"))}


class SeenItems:
    """Names, and pictures with or without a name."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._names: dict[str, dict] = {}
        self._pictures: dict[str, dict] = {}
        self._art: dict[str, np.ndarray] = {}
        self._unsaved: set[str] = set()  # pictures
        self._changed = False
        self._writes = True  # False when a damaged seen.json could not be moved aside, so it must not be written over
        try:
            kept = json.loads(held.read(folder / "seen.json").decode("utf-8"))  # `StillHeld` comes through: the list is good, and must not be begun anew
            _check(kept)
            self._names, self._pictures = dict(kept["names"]), dict(kept["pictures"])
        except (FileNotFoundError, NotADirectoryError):
            pass
        except (ValueError, KeyError, TypeError, RecursionError):  # kept for a person to look at; RecursionError: nested too deep to read
            log.exception("%s is damaged, so a new one is begun", folder / "seen.json")
            try:
                moved = set_aside(folder / "seen.json")
            except OSError as error:
                log.error("%s is damaged and could not be moved aside (%s); it is not written over", folder / "seen.json", error)
                self._writes = False
            else:
                log.error("the damaged %s is kept as %s", folder / "seen.json", moved.name)
        for fingerprint in self._pictures:
            if (art := pictures.read(str(folder / f"{fingerprint}.png"))) is not None:
                self._art[fingerprint] = art
                self._share_scroll(fingerprint, art)

    def _share_scroll(self, fingerprint: str, art: np.ndarray) -> None:
        """Marks a kept picture that every equipment scroll of one tier shares, so that it has no name, also when one was kept: the
        learner leaves scrolls' names out, so the first other item with the picture would name every scroll of the tier."""
        entry = self._pictures[fingerprint]
        if (entry["name"] is not None or not entry["shared"]) and items.scroll_picture(art):
            entry.update({"name": None, "shared": True})
            self._changed = True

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

    def picture(self, fingerprint: str, art: np.ndarray | None, name: str | None, spilled: bool = False) -> bool:
        """Records a picture, or its name. A picture that two items have gets no name, and neither does one that
        equipment scrolls share. Whether the picture was new.

        `spilled` says the picture was kept while its slot's frame was not wholly seen (learning's `_spilled`): something may cover
        a corner of it outside the part the fingerprint covers, so the fingerprint is the clean picture's. The entry says so
        (`"spilled": true`), and the first picture of the same fingerprint kept with its whole frame seen takes its place.

        Of a picture that comes with LeafPeek only one thing is recorded: that it was seen with another item's name (`doubted`)."""
        entry = self._pictures.get(fingerprint)
        if items.has_picture(fingerprint):
            self._contradict(fingerprint, name)
            return False
        if entry is None:
            if art is None:
                return False
            self._pictures[fingerprint] = {"name": name, "shared": False, "first_seen": _now()} | ({"spilled": True} if spilled else {})
            self._art[fingerprint] = art.copy()
            self._unsaved.add(fingerprint)
            self._changed = True
            self._share_scroll(fingerprint, art)
            return True
        if art is not None:
            self._share_scroll(fingerprint, art)
        if art is not None and not spilled and entry.get("spilled") is True:
            del entry["spilled"]
            self._art[fingerprint] = art.copy()
            self._unsaved.add(fingerprint)
            self._changed = True
        # A name kept from before the table had the item has the straight apostrophe, as it was read; the table's may have the curly one
        known = entry["name"] is not None and name and icons.same_picture(entry["name"], name)  # the inventory's tab tells which it is (`icons.name_in_tab`)
        if name and (entry["name"] is None or straight(name) != straight(entry["name"])) and not entry["shared"] and not known:
            entry.update({"name": name} if entry["name"] is None else {"name": None, "shared": True})
            self._changed = True
        return False

    def _contradict(self, fingerprint: str, name: str | None) -> None:
        """Marks a picture that comes with LeafPeek under another item's name than this one: two items have it, so it names neither, as long as
        that holds (`_contradicts`)."""
        if not _contradicts(fingerprint, name) or fingerprint in _taken(self._pictures):
            return
        self._pictures[fingerprint] = {"name": None, "shared": True, "first_seen": _now(), "other": name}
        self._changed = True
        log.info("the picture of %s was seen with the name %s, so it names neither from now on", items.pictured(fingerprint), name)

    @property
    def doubted(self) -> frozenset[str]:
        """The names of the pictures that come with LeafPeek and that another item was seen to have."""
        return frozenset(name for f in _taken(self._pictures) if (name := items.pictured(f)) is not None)

    def waiting(self) -> list[tuple[str, str, str]]:
        """Name, category ("" when not known) and when it was first seen, for names that are not in the table; shortened names first."""
        left = [(name, e["category"] or "", e["first_seen"]) for name, e in self._names.items() if not _in_table(name, e["category"])]
        return sorted(left, key=lambda entry: (not entry[0].endswith("..."), entry))

    def unnamed(self) -> list[Path]:
        """The pictures of items that have no name yet."""
        return [self._folder / f"{fingerprint}.png" for fingerprint, e in self._pictures.items() if not e["name"] and not items.has_picture(fingerprint)]

    def save(self) -> None:
        """Writes what is new. After an error, the next call tries again."""
        if not self._changed or not self._writes:
            return
        self._folder.mkdir(parents=True, exist_ok=True)
        for fingerprint in list(self._unsaved):
            pictures.write(self._folder / f"{fingerprint}.png", self._art[fingerprint])
            self._unsaved.remove(fingerprint)
        new = self._folder / "seen.json.new"
        new.write_text(json.dumps({"names": self._names, "pictures": self._pictures}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(new, self._folder / "seen.json")
        self._changed = False


class LearnedPictures:
    """The item pictures learned in a folder that another program writes (`SeenItems`, in `leafpeek run`), to compare a browser's
    pictures with (`leafpeek.tables.items.nearest`). It only reads: it has no way to write, move or rename anything there, also when
    the list is damaged.

    Left out are the pictures that come with LeafPeek, those that cannot be read or are not the picture their name says, and those
    kept under a cooldown's dark band, which show an item in a passing state: one without a name could otherwise take the name of the
    item itself away."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._read: tuple[int, int, int] | None = None  # the list as it was when all of it was read: its time, size and file number
        self._art: dict[str, np.ndarray | None] = {}  # each picture read; None for one that is left out for good
        self._names: dict[str, str | None] = {}
        self._sent: dict[items.Start, dict[str, np.ndarray]] = {}  # each picture as a browser sends it, for each start asked for
        self._told = False  # whether the log says that the list cannot be read, until it can be again
        self._hold({})

    def named(self, fingerprint: str) -> str | None:
        """The name of a picture held, or None when it has none (nobody named it yet, or two items share it)."""
        return self._names.get(fingerprint)

    def refresh(self) -> None:
        """Reads what is new since the last time; nothing but the list's status when it has not changed. A list that cannot be read is
        left as it is, and the pictures read before stay in use; it is tried again the next time, and so is a picture that cannot be
        read, since another program may just be writing it."""
        path = self._folder / "seen.json"
        try:
            status = path.stat()  # before reading: a change made meanwhile is then seen the next time
            now = (status.st_mtime_ns, status.st_size, status.st_ino)
            if now == self._read:
                return
            kept = json.loads(path.read_text(encoding="utf-8"))
            _check(kept)
        except (FileNotFoundError, NotADirectoryError):  # nothing was learned on this computer
            self._read, self._told = None, False
            self._hold({})
            return
        except (OSError, ValueError, RecursionError) as error:  # ValueError: damaged, or not UTF-8; RecursionError: nested too deep
            if not self._told:
                log.warning("the items learned in %s cannot be read (%s: %s); the file is left as it is, and those read before are used",
                            path, type(error).__name__, error)
            self._told = True
            return
        self._told = False
        for fingerprint in kept["pictures"]:
            if fingerprint not in self._art:
                self._look(fingerprint)
        self._hold(kept["pictures"])
        self._read = now if all(fingerprint in self._art for fingerprint in kept["pictures"]) else None

    def _look(self, fingerprint: str) -> None:
        """Reads one picture. Nothing is noted for one that cannot be read whole, so that it is tried again."""
        if items.shipped(fingerprint):
            self._art[fingerprint] = None
            return
        file = self._folder / f"{fingerprint}.png"
        if items.has_picture(fingerprint) and not file.exists():  # only its name was contradicted, so no picture will come
            self._art[fingerprint] = None
            return
        art = pictures.read(file)
        if art is None or art.shape != (slots.SIZE, slots.SIZE, 3) or slots.fingerprint(art) != fingerprint:
            return
        with extend._reading_as(browser=False):  # the pictures have the game's exact colours; in a browser's no band is looked for
            self._art[fingerprint] = art if slots.cooldown_top(art) is None else None

    def sent(self, start: items.Start) -> tuple[np.ndarray, np.ndarray]:
        """The pictures held as Chrome sends them where the interface begins at this start, and the same darkened by a cooldown's band, in the
        order of `fingerprints`. Each picture is made once for each start, so a newly learned item costs only its own."""
        if start not in self._sent_now:
            made = self._sent.setdefault(start, {})
            if new := [n for n, fingerprint in enumerate(self.fingerprints) if fingerprint not in made]:
                made.update(zip([self.fingerprints[n] for n in new], as_sent(self.pictures[new], *start)))
            held = np.array([made[f] for f in self.fingerprints], np.uint8).reshape(self.pictures.shape)
            self._sent_now[start] = held, slots.cooled(held).astype(np.uint8)
        return self._sent_now[start]

    def _hold(self, entries: Mapping[str, dict]) -> None:
        held = {f: art for f in entries if (art := self._art.get(f)) is not None}
        self.fingerprints = tuple(held)
        self.pictures = np.array(list(held.values()), np.uint8).reshape(len(held), slots.SIZE, slots.SIZE, 3)
        self.cooled = slots.cooled(self.pictures).astype(np.uint8)  # as a cooldown's band darkens them, worked out once for every slot
        self._sent_now: dict[items.Start, tuple[np.ndarray, np.ndarray]] = {}  # what `sent` gives for the pictures held now
        taken = _taken(entries)
        self.doubted = frozenset(name for f in taken if (name := items.pictured(f)) is not None)  # as `SeenItems.doubted`
        self._names = {f: None if f in taken else items.pictured(f) if items.has_picture(f)
                       else None if entries[f]["shared"] or items.scroll_picture(art) else entries[f]["name"]
                       for f, art in held.items()}  # a scroll's: a file that `SeenItems` has not corrected yet
