"""Writes rust/python/src/unicode.rs: what Python knows of the letters of all scripts, where Rust has nothing built in or knows a newer Unicode.

    python tools/unicode_tables.py          writes the file
    python tools/unicode_tables.py check    says whether it is what this Python would write

Rust's own functions change with its version, and Python's with its own. With these tables LeafPeek in Rust says of each letter what Python 3.14 said."""

from __future__ import annotations

import re
import sys
import unicodedata
from collections.abc import Callable, Iterable
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "rust" / "python" / "src" / "unicode.rs"
LETTERS = [chr(code) for code in range(0x110000) if not 0xD800 <= code < 0xE000]
HANGUL = range(0xAC00, 0xD7A4)  # their parts are worked out, not looked up


def ranges(name: str, about: str, holds: Callable[[str], bool]) -> str:
    found: list[list[int]] = []
    for code in (ord(letter) for letter in LETTERS if holds(letter)):
        if found and found[-1][1] == code - 1:
            found[-1][1] = code
        else:
            found.append([code, code])
    return table(name, about, "(u32, u32)", (f"({first:#x}, {last:#x})" for first, last in found))


def table(name: str, about: str, kind: str, entries: Iterable[str]) -> str:
    lines, line = [], "   "
    for entry in entries:
        if len(line) + len(entry) > 170:
            lines.append(line)
            line = "   "
        line += f" {entry},"
    return "\n".join([f"/// {about}", "#[rustfmt::skip]", f"pub(crate) static {name}: &[{kind}] = &[", *lines, line, "];", ""])


def written(text: str) -> str:
    return '"' + "".join(f"\\u{{{ord(letter):x}}}" for letter in text) + '"'


def whole() -> str:
    apart = [(letter, unicodedata.normalize("NFD", letter)) for letter in LETTERS if ord(letter) not in HANGUL]
    apart = [(letter, parts) for letter, parts in apart if parts != letter]
    # Two letters that become one. The first may itself be made of several, so its own form is taken, not its parts.
    pairs = []
    for letter, _ in apart:
        two = [chr(int(code, 16)) for code in unicodedata.decomposition(letter).split()]
        if len(two) == 2 and unicodedata.normalize("NFC", letter) == letter:
            pairs.append((two[0], two[1], letter))
    folded = [(letter, letter.casefold()) for letter in LETTERS if letter.casefold() != letter.lower()]
    return "\n".join([
        f"//! Written by tools/unicode_tables.py from Python {sys.version_info.major}.{sys.version_info.minor}, which knows Unicode {unicodedata.unidata_version}. Not to be edited by hand.",
        "",
        "/// The version of Unicode that these tables are of.",
        f'pub const VERSION: &str = "{unicodedata.unidata_version}";',
        "",
        ranges("HIDDEN", "Letters that have no picture of their own, from the first to the last of each run (`not str.isprintable()`).", lambda letter: not letter.isprintable()),
        ranges("UNKNOWN", "Codes that are no letter yet.", lambda letter: unicodedata.category(letter) == "Cn"),
        ranges("ALPHANUMERIC", "Letters and digits (`str.isalnum()`).", str.isalnum),
        ranges("DIGITS", r"Digits from 0 to 9 in any script (`\d` in a pattern).", str.isdecimal),
        table("APART", "A letter and the parts it is made of, in their order (NFD). Korean syllables are worked out.", "(char, &str)",
              (f"('\\u{{{ord(letter):x}}}', {written(parts)})" for letter, parts in apart)),
        table("TOGETHER", "Two letters that are written as one (NFC), in the order of the first and then the second.", "(char, char, char)",
              (f"('\\u{{{ord(a):x}}}', '\\u{{{ord(b):x}}}', '\\u{{{ord(c):x}}}')" for a, b, c in sorted(pairs))),
        table("CLASSES", "The place in which a mark stands after its letter, for marks alone (`unicodedata.combining`).", "(char, u8)",
              (f"('\\u{{{ord(letter):x}}}', {found})" for letter in LETTERS if (found := unicodedata.combining(letter)))),
        table("FOLDED", "Letters that `str.casefold` turns into something else than `str.lower`.", "(char, &str)",
              (f"('\\u{{{ord(letter):x}}}', {written(parts)})" for letter, parts in folded)),
        table("SAME_LETTERS", "Small letters that a pattern without regard to capitals takes for each other, though neither is the other's small letter.", "(char, &str)",
              (f"('\\u{{{code:x}}}', {written(''.join(map(chr, same)))})" for code, same in sorted(re._casefix._EXTRA_CASES.items()))),
    ])


def main() -> int:
    if sys.argv[1:] == ["check"]:
        same = FILE.read_text(encoding="utf-8") == whole()
        print("the tables are those of this Python" if same else "the tables differ from those of this Python")
        return 0 if same else 1
    FILE.write_text(whole(), encoding="utf-8", newline="\n")
    print(f"wrote {FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
