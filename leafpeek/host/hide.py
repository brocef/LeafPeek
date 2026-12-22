"""Texts for a player who is not at the computer that LeafPeek runs on (design section 12.5; docs/displays.md, "What a player's logs hide").

`leafpeek host-process` runs on a server. What a player can see of it, the logs and the texts in the views, must not say where the
operator keeps things. `Hide` turns a text into what a player may see, in two steps:

1. The folders it was given are written by name (`<folder>/logs/core.log`), in whatever form they stand there. This is the promise.
2. In LeafPeek's own lines, any other absolute path keeps only its last part (`…/prog`). This is a second net: a path with a space
   and no quotes around it, or right after a letter, cannot be told from ordinary words.

A player's words can be quoted in a line, and no other thread runs during a search. So only the start of a long text is read
(`Hide.start`), and the time stays in proportion to what is read: every search here ends within a fixed number of letters, or the
reading goes on after what was searched.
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
from urllib.parse import quote, quote_plus

import leafpeek

PACKAGE = Path(leafpeek.__file__).parent
LONGEST = 2000  # letters read of a text for a view, unless its caller says otherwise
CUT = " … (cut)"  # stands after a text of which only the start is left
SHARED = {("usr",), ("usr", "local")}  # Python may be installed here, and so is much else: not called Python's
SLASHES = r"(?:[\\/]{1,4}|(?:%2F|%5C){1,2})"  # between two parts: of either kind, doubled once or twice by quoting, or as in an address
WEB = r"(?:https?|wss?)"
# What can stand before a path. Not a letter (`HP/MP`, a longer path) or a sign that a path before it goes on, but a program's option (`-I/opt`),
# and what only looks like a letter or such a sign (AFTER_SIGN): a line break, a tab, a space or an emoji that quoting wrote out (`\n`, `\x1b`, `\u2028`, `%0A`),
# a colour code, as itself or written out, and a way up (`..`).
OPTION = r"(?<=[\s'\"=(\[,]-[A-Za-z])"
BEFORE = rf"(?:(?<![\w.~])|{OPTION})"
_ESCAPES = r"(?:0[0-3][0-7]|x[01][0-9a-f]|x(?:7f|85|a0)|u(?:00[01][0-9a-f]|00(?:7f|85|a0)|2[0-9ab][0-9a-f]{2}|3000|d[89a-f][0-9a-f]{2}|feff)|U0001f[0-9a-f]{3}|[abefnrtv0])"
_BACKSLASH = r"(?:\\|%5C)"
_BYTE = r"(?:\\{1,8}x|%)"  # the same letters as the bytes that Python and an address write
AFTER_SIGN = (rf"(?:(?:\x1b|%1b|{_BACKSLASH}(?:x1b|u001b|033|e))(?:(?:\[|%5B)(?:[0-?]|%3B)*+[a-z]|(?:[()]|%2[89])[0-9a-z])"
              rf"|{_BACKSLASH}{_ESCAPES}|%(?:[01][0-9a-f]|20|7f|c2%(?:85|a0))"
              rf"|{_BYTE}(?:e2{_BYTE}[89a][0-9a-f]{_BYTE}|e3{_BYTE}80{_BYTE}(?=80)|ef{_BYTE}bb{_BYTE}(?=bf)|f0{_BYTE}9f{_BYTE}[89ab][0-9a-f]{_BYTE})[89ab][0-9a-f]|\.\.)")
# A word after a written-out line break or quote (`\nHP/MP`, `\"HP/MP`) is not a Windows path. Within a fixed number of letters, so that no text takes long.
NOT_A_WORD = rf"(?!(?:\\{{1,8}}+(?:{_ESCAPES}|['\"])[^\n\\/]{{0,60}}+){{1,8}}+/)"
NOT_AN_ADDRESS = "".join(rf"(?<!{scheme}:)(?<!{scheme}:/)" for scheme in ("http", "https", "ws", "wss"))
# What a Mac can put before a path: the first two without changing its meaning, the third in the error of a library that cannot be loaded, which names
# each place it looked in. There a link is also followed first, to `/private/…`.
MAC = rf"(?:{SLASHES}(?:private|System{SLASHES}Volumes{SLASHES}(?:Data|Preboot{SLASHES}Cryptexes{SLASHES}OS(?:{SLASHES}private)?)))?"
MAC_LONGEST = 80  # letters that MAC finds at most, a little more: 38 of names, and 6 slashes of 6 letters (`%2F%2F`)
# A folder ends where its last name does: `/data/17` is not found in `/data/170`, `/data/17.old`, `/data/17-old` or `/data/17(1)`.
AFTER = r"(?=%2F|%5C|(?!\.?[-+@#$&!=^~%{(\[]*\w))"
LONG = r"(?:[\\/]{2,8}\?[\\/]{1,4}"  # Windows' own form of a long path, `\\?\C:\…`; closed where it is used

_NEXT = re.compile(
    rf"(?:{AFTER_SIGN}(?P<sign>))?(?:(?P<kept>(?(sign)|(?<![\w+.-])){WEB}://[^\s'\"<>`|\\,;]*+|<(?:folder|python|plugins(?:\ \d+)?)>[\\/]*+)"  # an address, or a name written by step 1
    rf"|(?P<path>(?(sign)|(?:(?<![\w.~\\/])|{OPTION}))(?:~(?!\d)\w*+(?=[\\/])|[A-Za-z]:(?=[\\/])|{NOT_A_WORD}(?=[\\/]++\S))))", re.IGNORECASE)
_CLOSING = {"'": "'", '"': '"', "`": "`", "“": "”", "‘": "’", "«": "»"}
_OPENED = re.compile(r"(['\"`“‘«])[^\s'\"`“‘«]*\Z")
# Not a quote inside a name, as in `o'neil/x`, nor one that Python escaped, `\'` (after `\\` it closes: a Windows folder's own last slash).
_CLOSED = {opening: re.compile(rf"(?<!(?<!\\)\\){closing}(?![\w\\/])|\n") for opening, closing in _CLOSING.items()}
_BARE = re.compile(r"(?:[^\s<>|'\"`”’»,;()\[\]{}]|['\"`”’»,;()\[\]{}](?=[\w\\/]))*+")  # a path without quotes: a sign ends it unless a letter or slash follows
_OPENCV = re.compile(r"OpenCV\(\d[^)\s]{0,40}\)")
_ESCAPED = re.compile(r"(?:\\\\)*(['\"])|(?:\\\\)+")  # in a pattern: backslashes, and a quote with those before it
_NAMED = re.compile(r"(?:<(?:folder|python|plugins(?: \d+)?)>|\bleafpeek|~)(?:[\\/]|%2F|%5C)[^\s'\"<>|,;()]*+", re.IGNORECASE)  # a path in a known folder, after step 1
# python3.14, Python314, cpython-314-darwin.so; and where only its number stands, cp314-win_amd64.pyd and config-3.14-darwin
_PYTHON = re.compile(r"(python)[@-]?\d[\w.-]*+|\b(cp(?=3\d)|config(?=-3\.))-?[\d.]++-[\w.-]*+", re.IGNORECASE)


def _without_version(text: str) -> str:
    """Without Python's version, and the system's name that stands after it in the name of a compiled file."""
    return _PYTHON.sub(r"\1\2", text)


def _parts(path: str) -> list[str]:
    """`/` divides every path; `\\` only a Windows one, since it can be a letter of a name elsewhere."""
    return [part for part in re.split(r"[\\/]+" if _windows(path) else "/+", path) if part]


def _windows(path: str) -> bool:
    return path.startswith("\\\\") or re.match("[A-Za-z]:", path) is not None


def _written(part: str) -> str:
    """A pattern for one part of a path in the ways it can be written: as it is, with its accents apart or together (a Mac gives
    either), and as Python, JSON and an address escape it. How many backslashes stand before a
    quote or an escaped letter depends on how many times the text around it was quoted."""
    ways: dict[str, None] = {}
    for form in (part, unicodedata.normalize("NFC", part), unicodedata.normalize("NFD", part)):
        raw = form.encode("utf-8", "surrogateescape" if all(not 0xD800 <= ord(c) < 0xDC80 for c in form) else "surrogatepass")
        for way in (form, repr(form)[1:-1], ascii(form)[1:-1], json.dumps(form)[1:-1], json.dumps(form, ensure_ascii=False)[1:-1], repr(raw)[2:-1], quote(raw), quote_plus(raw)):
            ways[_ESCAPED.sub(lambda found: r"\\{0,7}" + found[1] if found[1] else r"\\{1,8}", re.escape(way))] = None
    return f"(?:{'|'.join(ways)})"


def _longest(part: str) -> int:
    """At most how many letters `_written` finds for one part: `%20` for a plain letter, and `\\xe9` with 8 backslashes for each byte of any other."""
    return max(sum(3 if chr(byte).isalnum() and byte < 128 or byte in b" -_." else 11 for byte in unicodedata.normalize(form, part).encode("utf-8", "surrogatepass"))
               for form in ("NFC", "NFD"))


def _person(parts: tuple[str, ...]) -> tuple[str, ...] | None:
    """The person's own folder that this one is in: `/Users/x`, `/home/x`, `C:\\Users\\x`."""
    disk = 1 if parts[0].endswith(":") else 0
    return parts[:disk + 2] if len(parts) >= disk + 2 and parts[disk].casefold() in ("users", "home") else None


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
                if parts and not (len(parts) == 1 and _windows(place)) and not (name == "<python>" and parts in SHARED):
                    known.setdefault(parts, (place, name))
        for parts, (place, _) in list(known.items()):  # the operator's home, also when `HOME` says another
            if (person := _person(parts)) is not None:
                known.setdefault(person, (place, "~"))
        homes = [parts for parts, (_, name) in known.items() if name == "~"]
        patterns, self._names = [], []
        self.longest = 0  # letters a known folder may take in a text, in the longest of its forms
        self._above: set[tuple[str, ...]] = set()  # the folders that hold a known one: their last part is a name too
        for parts in sorted(known, key=lambda parts: (len(parts), sum(map(len, parts))), reverse=True):  # the longest first
            place, name = known[parts]
            inside = SLASHES.join(map(_written, parts))
            self.longest = max(self.longest, MAC_LONGEST + sum(12 + _longest(part) for part in parts))
            if parts[0].endswith(":") and _windows(place):
                forms = [rf"{LONG})?{parts[0][0]}(?::|%3A){SLASHES}{SLASHES.join(map(_written, parts[1:]))}"]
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
        self._known = re.compile(rf"(?:(?=[\\/~%]|[A-Za-z](?::|%3A)){BEFORE}|(?P<sign>{AFTER_SIGN})){NOT_AN_ADDRESS}(?:{'|'.join(patterns)}){AFTER}", re.IGNORECASE) if patterns else None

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

    def __call__(self, text: str, theirs: bool = False, longest: int = LONGEST) -> str:
        """The text, or the start of a long one with a mark that says so."""
        text, cut = self.start(text, theirs, longest)
        return text + CUT if cut else text

    def start(self, text: str, theirs: bool = False, longest: int = LONGEST, cut: bool = False) -> tuple[str, bool]:
        """What is left of the first `longest` letters, and whether there were more. `cut`: the text itself is the start of a longer one.

        Names are shorter than folders, so what stood at the end can come into view, where a folder may be cut in half. So a little more is
        read, enough to see a folder that begins before the end whole, and one that goes past the end is left out."""
        end = len(text)
        if end > longest + self.longest:
            text, end, cut = text[:longest + self.longest], longest, True
        elif cut:
            end = max(0, end - self.longest)
        text = self._by_name(text, end)
        return (text if theirs else self._shortened(_OPENCV.sub("OpenCV", text))), cut

    def _by_name(self, text: str, end: int) -> str:
        """Step 1, for the text up to `end`."""
        if self._known is None or not any(sign in text for sign in "/\\%~"):
            return text[:end]
        done, at = [], 0
        for found in self._known.finditer(text):
            if found.end() > end:
                end = min(end, found.start())
                break
            done += (text[at:found.start()], found["sign"] or "", self._names[found.lastindex - 2])
            at = found.end()
        return _NAMED.sub(lambda found: _without_version(found[0]), "".join(done) + text[at:end])

    def _shortened(self, text: str) -> str:
        """Step 2, in one reading from left to right."""
        done, at = [], 0
        while (found := _NEXT.search(text, at)) is not None:
            start = found.start("path" if found["kept"] is None else "kept")
            done.append(_without_version(text[at:start]))
            if found["kept"] is not None:
                at = found.end()
                done.append(found["kept"])
            else:
                at = self._end(text, start, at)
                done.append(_without_version(self._last(text[start:at])))
        return "".join(done) + _without_version(text[at:])

    @staticmethod
    def _end(text: str, start: int, after: int) -> int:
        """Where the path that starts at `start` ends. With a quote before it (since `after`, where the last path ended, and with no space between:
        '--config=/opt/x'), it ends at the next one that closes it, or with the line. A quote before a space says nothing: an apostrophe is one too."""
        opened = _OPENED.search(text[after:start])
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
        key = tuple(part.casefold() for part in (*parts[:-1], last))
        if key in self._above or _person(key) == key:
            return "…" + parts[-1][len(last):]
        return "…/" + parts[-1]
