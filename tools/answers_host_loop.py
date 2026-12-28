"""Writes Python's answers for the part of the host that follows leafpeek/host/host.py, screen.py, collecting.py, driven.py and in_browser.py, and for the
JSON that comes in and goes out there. Rust has to give the same (`leafpeek-dev host rust/books/host-loop.jsonl`).

    python tools/answers_host_loop.py write            the book: rust/books/host-loop.jsonl
    python tools/answers_host_loop.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_host_loop.py random PART N FILE    N more cases of `json`, `collecting`, `evening` or `screen` from a random generator, into a file that is not kept"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import answers_host_collecting as collecting  # noqa: E402
import answers_host_evenings as evenings  # noqa: E402
import answers_host_report as reports  # noqa: E402
import answers_host_screen as screens  # noqa: E402
import leafpeek  # noqa: E402
from answers_host_wanted import as_in_rust  # noqa: E402
from leafpeek.host import process  # noqa: E402

BOOK = ROOT / "rust" / "books" / "host-loop.jsonl"
FORMAT = 1

Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


def line(what: Any) -> str:
    """ASCII alone, since an answer can hold half a letter."""
    return json.dumps(what, separators=(",", ":")) + "\n"


# JSON

def read_json(content: str, strict: bool) -> dict[str, Any]:
    """What Python makes of bytes (`content`, in hexadecimal), and how it writes that again (half a letter by its number, since no file can hold it); or its words for what is wrong. `strict` is host-process's
    way, without its look at how deep lists stand in each other."""
    data = bytes.fromhex(content)
    try:
        found = json.loads(data, parse_constant=process._refuse_constant, parse_float=process._finite) if strict else json.loads(data)
    except ValueError as error:
        return {"error": str(error)}
    return {"written": json.dumps(found), "in_letters": json.dumps(json.dumps(found, ensure_ascii=False).encode("utf-8", "backslashreplace").decode()), "repr": repr(found)}


JSON_TEXTS = [
    "", " ", "null", "true", "false", "nul", "tru", "falsehood", "0", "-0", "-", "01", "-01", "1.", "1.5", "-1.50", ".5", "+1", "1e5", "1E+5", "1e-7", "1e", "1e+", "1.5e", "1.e5",
    "1e400", "-1e400", "1e-400", "NaN", "Infinity", "-Infinity", "-Inf", "Nan", "9223372036854775807", "9223372036854775808", "-9223372036854775808", "-9223372036854775809",
    "1" * 4300, "1" * 4301, "-" + "1" * 4300, "[" + "1" * 4301 + "]", "0.1", "1e15", "1e16", "123456789012345680.0", "0.0001", "0.00001", "5e-324", "1.7976931348623157e308",
    '""', '"a', '"', '"\\', '"\\"', '"a\\', '"\\x"', '"\\u"', '"\\u12"', '"\\u123"', '"\\u1234"', '"\\u12g4"', '"\\u00e9"', '"\\ud83d"', '"\\ude00"', '"\\ud83d\\ude00"',
    '"\\ud83d\\u0041"', '"\\ud83d\\uzzzz"', '"\\ud83d\\u12"', '"\\ud83d\\n"', '"\\ud83d\\ud83d\\ude00"', '"\\ud83d\\ude00', '"\\ud83da"', '"a\nb"', '"a\tb"', '"\x7f"', '"\\u0000\\u001f"',
    '"\\"\\\\\\/\\b\\f\\n\\r\\t"', '"it\'s"', '"it\'s \\"so\\""', '"\\"so\\""', '"é ü 葉 🍁"', '"\\u00a0\\u200b\\u00ad\\ue000\\ufeff\\u0301"', '"\\u0085\\u2028\\u2029"', '"\\udb40\\udc01"',
    '"it\'s \\ud83d"', '"\\"it\'s\\" \\ud83d \\\\ \\n"',
    "[]", "[ ]", "[", "[1", "[1,", "[1,]", "[1, ]", "[1 2]", "[,1]", "[1]]", "[1] x", "]", "[[1, [2]], []]", "[1,\n 2,\n x]", "\n\n  [1,\n]", "{}", "{ }", "{", '{"a"', '{"a":', '{"a":1', '{"a":1,', '{"a":1,}',
    '{"a":1 , }', '{"a" 1}', '{a:1}', "{'a':1}", '{1:2}', '{"a":1 "b":2}', '{"a":1,"b":2,"a":3}', '{"b":1,"a":{"d":[1,2.0,null,true]},"":0}', '{"a":}', '{"a":1}}', '{"a\\ud83d',
    "{" + ",".join(f'"n{n % 20}":{n}' for n in range(45)) + "}", '{"type":"click","plugin":"nobody","id":"x"}', "\ufeff[]", "\ufeff", "x", "é", "[1,é]", "\x00", "[\x00]", "\x0b1", "\u00a01",
]
JSON_BYTES = [
    b"\xff", b"\x80", b'"\xc3"', b'"\xc3\xa9"', b'"\xc3', b'"\xe2\x82"', b'"\xe2\x82', b'"\xe2(\xa1"', b'"\xf0\x9f\x8d\x81"', b'"\xf0\x9f\x8d"', b'"\xf0\x9f"', b'"\xf0\x80\x80\x80"', b'"\xf4\x90\x80\x80"', b'"\xf5"',
    b'"\xc0\x80"', b'"\xc1\xbf"', b'"\xe0\x80\x80"', b'"\xe0\xa0\x80"', b'"\xed\xa0\x80"', b'"\xed\xa0\x80\xed\xb0\x80"', b'"\xed\xbf\xbf"', b'"\xee\x80\x80"', b"\xef\xbb\xbf[1]", b"\xef\xbb\xbf\xef\xbb\xbf[1]",
    b"\xef\xbb", b"\xef\xbb\xbf\xff",
    *("[1, \"\u00e9\U0001f341\"]".encode(way) for way in ("utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be")), b"1\x00", b"\x001", b"[\x00]\x00\x00", b"\xff\xfe1\x00\x00",
    b"\xfe\xff\x001", b"\xff\xfe\x00\x00", b"\xff\xfe", b"\x00\x00\x00", b"\x00\x00\x00\x00", b"\x00\x11\x00\x00", b"1\x00\x00\x00\x00", b"1\x00\x00\x00\x00\x00", b"\x00\x00\x01\x00\x00\x11\x00\x00",
    '"\ud83d"'.encode("utf-16-le", "surrogatepass"),
]


def json_cases() -> Iterator[Case]:
    for number, one in enumerate([*(text.encode("utf-8", "surrogatepass") for text in JSON_TEXTS), *JSON_BYTES]):
        for strict in (False, True):
            yield "read_json", f"{number}{' strict' * strict}", {"content": one.hex(), "strict": strict}


PIECES = ['"', "\\", "\\u", "d83d", "de00", "00e9", "{", "}", "[", "]", ",", ":", " ", "\n", "0", "1", "9", ".", "e", "E", "-", "+", "null", "true", "NaN", "Infinity", "a", "'", "é", "\u200b", "\x1f",
          '"a"', '"b":', '{"a":', "[1,", "]}", "1.5", "123456789", "\\n", "\\q"]


def random_json(count: int, seed: int = 1) -> Iterator[Case]:
    """Pieces of JSON in any order, and whole ones with a letter changed, taken out or put in."""
    chance = random.Random(seed)
    whole = [text for text in JSON_TEXTS if len(text) < 200]
    for number in range(count):
        if number % 2:
            text = "".join(chance.choices(PIECES, k=chance.randrange(1, 9)))
        else:
            text = chance.choice(whole)
            for _ in range(chance.randrange(1, 4)):
                at = chance.randrange(len(text) + 1)
                text = text[:at] + chance.choice(["", *PIECES]) + text[at + chance.randrange(2):]
        content = text.encode("utf-8", "surrogatepass")
        if number % 10 == 0:
            content = content[:-1] + bytes([chance.randrange(256)])
        yield "read_json", f"random {number}", {"content": content.hex(), "strict": bool(number % 3)}


ASKED: dict[str, Callable[..., Any]] = {"read_json": read_json, "collecting": collecting.run, "evening": evenings.run, "page": evenings.page, "screen": screens.run, "report": reports.report}


def cases() -> Iterator[Case]:
    yield from json_cases()
    yield from collecting.cases()
    yield from evenings.cases()
    yield from screens.cases()
    yield from reports.cases()


def lines(given: Iterator[Case]) -> Iterator[str]:
    yield line({"book": "host-loop", "format": FORMAT, "leafpeek": leafpeek.__version__})
    for function, name, arguments in given:
        with as_in_rust():
            answer = ASKED[function](**arguments)
        yield line({"function": function, "case": name, "arguments": arguments, "answer": answer})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random"))
    parser.add_argument("part", nargs="?", choices=("json", "collecting", "evening", "screen"))
    parser.add_argument("count", nargs="?", type=int)
    parser.add_argument("file", nargs="?", type=Path)
    given = parser.parse_args()
    if given.what == "random":
        if given.count is None or given.file is None:
            parser.error("random needs a part, a number and a file")
        given.file.write_text("".join(lines({"json": random_json, "collecting": collecting.random_cases, "evening": evenings.random_cases, "screen": screens.random_cases}[given.part or "json"](given.count))), encoding="ascii")
        return 0
    book = "".join(lines(cases()))
    if given.what == "write":
        BOOK.write_text(book, encoding="ascii", newline="\n")
        print(f"{book.count(chr(10)) - 1} cases, {len(book) / 1e6:.2f} MB")
        return 0
    different = [number for number, (one, other) in enumerate(zip(book.splitlines()[1:], BOOK.read_text(encoding="ascii").splitlines()[1:], strict=True), 1) if one != other]
    print(f"{len(different)} cases differ{': ' + ', '.join(map(str, different[:10])) if different else ''}")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
