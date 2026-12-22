"""Texts for a player who is not at the computer that LeafPeek runs on (design section 12.5; docs/displays.md, "What a player's logs hide").

`leafpeek host-process` runs on a server. What a player can see of it, the logs and the texts in the views, must not say where the
operator keeps things. `Hide` turns a text into what a player may see, in two steps:

1. The folders it was given are written by name (`<folder>/logs/core.log`), in whatever form they stand there. This is the promise.
2. In LeafPeek's own lines, any other absolute path keeps only its last part (`…/prog`). This is a second net: a path with a space
   and no quotes around it, or right after a letter, cannot be told from ordinary words.

A player's words can be quoted in a line, so the time must stay in proportion to the text, whatever it is. Every search here ends
within a fixed number of letters, or the reading goes on after what was searched.
"""

from __future__ import annotations

import contextlib
import json
import re
import sys
import sysconfig
import unicodedata
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import quote

import leafpeek

PACKAGE = Path(leafpeek.__file__).parent
SHARED = {("usr",), ("usr", "local")}  # Python may be installed here, and so is much else: not called Python's
SLASHES = r"(?:[\\/]{1,4}|%2F|%5C)"  # between two parts: of either kind, doubled once or twice by quoting, or as in an address
WEB = r"(?:https?|wss?)"
# Not right after a letter (`HP/MP`, a longer path) or a sign that a path before it goes on, but after a program's option (`-I/opt`).
BEFORE = r"(?:(?<![\w.~…])|(?<=[\s'\"=(\[,]-[A-Za-z]))"
NOT_AN_ADDRESS = "".join(rf"(?<!{scheme}:)(?<!{scheme}:/)" for scheme in ("http", "https", "ws", "wss"))
MAC = rf"(?:{SLASHES}(?:private|System{SLASHES}Volumes{SLASHES}Data))?"  # what a Mac can put before a path without changing its meaning
LONG = r"(?:[\\/]{2,8}\?[\\/]{1,4}"  # Windows' own form of a long path, `\\?\C:\…`; closed where it is used

_NEXT = re.compile(
    rf"(?P<kept>(?<![\w+.-]){WEB}://[^\s'\"<>`|\\,;]*+|<(?:folder|python|plugins(?:\ \d+)?)>[\\/]*+)"  # an address, or a name written by step 1
    rf"|(?P<path>(?:(?<![\w.~…\\/])|(?<=[\s'\"=(\[,]-[A-Za-z]))(?:~(?!\d)\w*+(?=[\\/])|[A-Za-z]:(?=[\\/])|(?=[\\/]++\S)))", re.IGNORECASE)
_CLOSING = {"'": "'", '"': '"', "`": "`", "“": "”", "‘": "’", "«": "»"}
_OPENED = re.compile(r"(['\"`“‘«])[^\s'\"`“‘«]*\Z")
_CLOSED = {opening: re.compile(rf"{closing}(?![\w\\/])|\n") for opening, closing in _CLOSING.items()}  # `o'neil/x` goes on after its quote
_BARE = re.compile(r"(?:[^\s<>|'\"`”’»,;()\[\]{}]|['\"`”’»,;()\[\]{}](?=[\w\\/]))*+")  # a path without quotes: a sign ends it unless a letter or slash follows
LOOK_BACK = 40  # letters before a path in which its opening quote is looked for: '--config=/opt/x'
_OPENCV = re.compile(r"OpenCV\(\d[^)\s]{0,40}\)")
_PYTHON = re.compile(r"(python)[@-]?\d[\w.-]*+", re.IGNORECASE)  # python3.14, Python314, cpython-314-darwin.so


def _parts(path: str) -> list[str]:
    """`/` divides every path; `\\` only a Windows one, since it can be a letter of a name elsewhere."""
    return [part for part in re.split(r"[\\/]+" if _windows(path) else "/+", path) if part]


def _windows(path: str) -> bool:
    return path.startswith("\\\\") or path[1:2] == ":"


def _written(part: str) -> str:
    """A pattern for one part of a path in the ways it can be written: as it is, with its accents apart or together (a Mac gives
    either), and as Python, JSON and a `file://` address escape it."""
    ways: dict[str, None] = {}
    for form in (part, unicodedata.normalize("NFC", part), unicodedata.normalize("NFD", part)):
        for way in (form, repr(form)[1:-1], ascii(form)[1:-1], json.dumps(form)[1:-1], quote(form, errors="surrogatepass")):
            ways[way] = None
    return f"(?:{'|'.join(re.escape(way) for way in ways)})"


def _places(folder: str | Path) -> list[str]:
    """The folder as given and with its links resolved, both also without the `/private` a Mac puts before some."""
    found = [str(folder)]
    if not _windows(found[0]) or isinstance(folder, Path):
        with contextlib.suppress(OSError, RuntimeError):  # a link that leads to itself
            found.append(str(Path(folder).resolve()))
    found += [place.removeprefix("/private") for place in found if place.startswith("/private/")]
    return list(dict.fromkeys(found))


class Hide:
    """Called with a text, gives what a player may see of it. `theirs` says that a plugin wrote it: then only step 1 is done."""

    def __init__(self, folders: Iterable[tuple[str | Path, str]]) -> None:
        """`folders`: each folder with the name written in its place. Of two names for one folder, the first counts. The one named `~` is the
        home folder: every other is also looked for as it is written from there. A folder that is a whole disk is left out."""
        folders = list(folders)
        self._given = [(str(folder), name) for folder, name in folders]
        known: dict[tuple[str, ...], tuple[str, str]] = {}  # its parts -> the place itself, and its name
        for folder, name in folders:
            for place in _places(folder):
                parts = tuple(_parts(place))
                if parts and not (len(parts) == 1 and parts[0].endswith(":")) and not (name == "<python>" and parts in SHARED):
                    known.setdefault(parts, (place, name))
        homes = [parts for parts, (_, name) in known.items() if name == "~"]
        patterns, self._names = [], []
        self._above: set[tuple[str, ...]] = set()  # the folders that hold a known one: their last part is a name too
        for parts in sorted(known, key=lambda parts: (len(parts), sum(map(len, parts))), reverse=True):  # the longest first
            place, name = known[parts]
            inside = SLASHES.join(map(_written, parts))
            if place[1:2] == ":":
                forms = [rf"{LONG})?{inside}"]
            elif _windows(place):
                forms = [rf"{LONG}UNC)?{SLASHES}{inside}"]
            else:
                forms = [MAC + SLASHES + inside]
            self._above.update(tuple(p.casefold() for p in parts[:n]) for n in range(1, len(parts)))
            for home in homes:
                if len(parts) > len(home) and parts[:len(home)] == home:
                    rest = parts[len(home):]
                    forms.append(f"~(?:{re.escape(home[-1])})?{SLASHES}{SLASHES.join(map(_written, rest))}")
                    self._above.update(("~", *(p.casefold() for p in rest[:n])) for n in range(1, len(rest)))
            patterns.append(f"({'|'.join(forms)})")
            self._names.append(name)
        # A folder ends where its last name does: `/data/17` is not found in `/data/170`, `/data/17-old` or `/data/17.old`.
        self._known = re.compile(rf"(?=[\\/~%]|[A-Za-z]:){BEFORE}{NOT_AN_ADDRESS}(?:{'|'.join(patterns)})(?![\w-]|\.\w)", re.IGNORECASE) if patterns else None

    @classmethod
    def for_host(cls, folder: Path, plugins: Iterable[Path] = ()) -> Hide:
        """For the host whose files are in `folder`, with the operator's folders of plugins."""
        named: list[tuple[str | Path, str]] = [(folder, "<folder>")]
        named += [(place, "<plugins>" if number == 1 else f"<plugins {number}>") for number, place in enumerate(plugins, 1)]
        named.append((PACKAGE, "leafpeek"))
        python = [sys.prefix, sys.base_prefix, sys.exec_prefix, sys.executable, *(sysconfig.get_path(name) for name in ("stdlib", "platstdlib", "purelib", "platlib"))]
        if PACKAGE.parent.name.endswith("-packages"):  # where LeafPeek is installed, so are the packages it uses
            python.append(str(PACKAGE.parent))
        named += [(Path(place), "<python>") for place in dict.fromkeys(python) if place]
        with contextlib.suppress(RuntimeError):  # no home folder can be told
            named.append((Path.home(), "~"))
        return cls(named)

    def legend(self) -> str:
        """Which folder each name stands for, for the operator."""
        return "in the player's logs, " + ", ".join(f"{name} is {folder}" for folder, name in self._given)

    def __call__(self, text: str, theirs: bool = False) -> str:
        if self._known is not None and any(sign in text for sign in "/\\%~"):
            text = self._known.sub(lambda found: self._names[found.lastindex - 1], text)
        if theirs:
            return text
        return self._shortened(_OPENCV.sub("OpenCV", text))

    def _shortened(self, text: str) -> str:
        """Step 2, in one reading from left to right."""
        done, at = [], 0
        while (found := _NEXT.search(text, at)) is not None:
            start = found.start()
            done.append(_PYTHON.sub(r"\1", text[at:start]))
            if found["kept"] is not None:
                at = found.end()
                done.append(found["kept"])
            else:
                at = self._end(text, start, at)
                done.append(_PYTHON.sub(r"\1", self._last(text[start:at])))
        return "".join(done) + _PYTHON.sub(r"\1", text[at:])

    @staticmethod
    def _end(text: str, start: int, after: int) -> int:
        """Where the path that starts at `start` ends. With a quote before it (at most LOOK_BACK letters, and no space between), it ends at
        the next one that closes it, or with the line; quotes further back say nothing, since an apostrophe is one too."""
        opened = _OPENED.search(text[max(after, start - LOOK_BACK):start])
        if opened is None:
            return _BARE.match(text, start).end()
        closed = _CLOSED[opened[1]].search(text, start)
        return len(text) if closed is None else closed.start()

    def _last(self, path: str) -> str:
        """`…/` and the last part, with whatever follows it (`:98:`). One part alone (`/10`) stays. Only `…` for a folder that holds a
        known one, and for a person's own folder."""
        parts = [part for part in re.split(r"[\\/]+", path) if part]
        if len(parts) < 2:
            return path
        last = parts[-1].rstrip(".,:;")
        *before, _ = key = tuple(part.casefold() for part in (*parts[:-1], last))
        if key in self._above or before[-1] in ("users", "home") and (len(before) == 1 or len(before) == 2 and before[0].endswith(":")):
            return "…" + parts[-1][len(last):]
        return "…/" + parts[-1]
