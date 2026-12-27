"""How sharp the answer books are for the Rust reader: which small faults, planted in its source one at a time, they would not notice.

    python tools/rust_faults.py                          the packages reader, picture and helpers, whole (2,500 faults, 3 minutes on a Mac with 18 cores and --jobs 10)
    python tools/rust_faults.py status_bar scale:95      only these files, or this line of a file
    python tools/rust_faults.py cash_shop --book before-play    with the cases of rust/books/before-play.jsonl too, a book of single functions; more may be named
<<<<<<< HEAD
    python tools/rust_faults.py --plugin debugger        the package of a plugin whose book `leafpeek-dev small-plugins` plays, instead of these three; the other options hold too
    python tools/rust_faults.py gains rates --book helpers     files of the package helpers, which only their own book asks for
    python tools/rust_faults.py --package tracker --book tracker    another package, planted alone, and asked with this book alone; no pictures are read then
=======
    python tools/rust_faults.py --package tracker --book tracker    another package, planted alone, and asked with this book alone; no pictures are read then
    python tools/rust_faults.py gains rates --book helpers     files of the package helpers, which only their own book asks for
>>>>>>> origin/rust-next-tracker
    python tools/rust_faults.py --jobs 10                so many faults tried side by side (6 without it)

What is planted, each alone:
- number: a number written inside a function, a step down and a step up (`steps` in answers_strength.py).
- constant: one use, inside a function, of a named number, a step down, a step up and a big change. Another use of the same name keeps its value.
- comparison: turned, `<` for `<=`, `>` for `>=`, and the other way round.
- None: in place of `Some(<number>)` where a function is called.
- condition: one side of `&&` or `||` left out.

How it works: the source is copied to a temporary folder and rewritten there, so that every fault stands in it beside the right code, behind a number:
`crate::faults::either(17, own, other)` gives `other` only when the environment variable LEAFPEEK_FAULT is 17. So the program is built once and then run
once for each fault. A fault that the compiler refuses is taken out again, and the program is built anew until it builds.

A fault counts as noticed when a book has a different answer, and also when the program breaks, finds no end or takes too much memory. The cases of the
function `constant` are left out, since they compare a number with itself and say nothing of its use.

First each picture is read once to see which places it asks for, and a fault is then tried with those pictures alone. "Never asked for" is a fault in a place
that neither book comes to: it is not noticed either, and needs a case of its own rather than a sharper one.

It prints what is not noticed, and everything that could not be planted. It ends with 0 however much that is, and with 1 when it could not do its work.
It writes nothing into the repository. It needs Rust, and nothing for Python but its own library."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from answers_strength import steps  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("reader", "picture", "helpers")
NEEDED = ("leafpeek/builtin/templates", "leafpeek/tables", "leafpeek/look", "leafpeek/reasons.yaml", "leafpeek/host/settings.yaml")  # what the packages' build.rs read beside rust/
KINDS = ("number", "constant", "comparison", "None", "condition")
MEMORY = 2_000_000_000  # bytes that the program may hold; it needs far less

# Source files are read as Latin-1, in which each byte is one character: so a place in the text is the place in bytes that the compiler tells.

# Taking the source apart.

WHOLE = ("u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16", "i32", "i64", "i128", "isize")
FLOATS = ("f32", "f64")
SUFFIX = "|".join(WHOLE + FLOATS)
TOKEN = re.compile(
    rf"""(?P<skip>\s+|//[^\n]*|/\*.*?\*/)
    |(?P<text>[bc]?r(?P<fence>\#*)".*?"(?P=fence)|[bc]?"(?:\\.|[^"\\])*"|b?'(?:\\u\{{[^}}]*\}}|\\x..|\\.|[\x80-\xff]{{2,4}}|[^'\\\n])')
    |(?P<life>'\w+)
    |(?P<number>0[xob][0-9a-fA-F_]+(?:{SUFFIX})?|\d[\d_]*(?:\.\d[\d_]*|\.(?![.\w]))?(?:[eE][+-]?\d+)?(?:{SUFFIX})?)
    |(?P<name>\w+)
    |(?P<sign>\.\.=|\.\.\.|<<=|>>=|->|=>|==|!=|<=|>=|&&|\|\||[-+*/%^&|]=|::|\.\.|<<|>>|.)""",
    re.DOTALL | re.VERBOSE,
)
OPEN, CLOSE = {"(": ")", "[": "]", "{": "}"}, {")", "]", "}"}
KEYWORDS = {"if", "while", "match", "return", "in", "else", "break", "move", "let", "as", "mut", "ref", "for", "loop", "unsafe"}
# After these an expression begins, so that `|` opens a closure there and `&&` borrows twice.
BEGINS = {"(", "[", "{", ",", ";", "=", "=>", "&&", "||", ":", "<", "->", "&", "|", "!", "==", "!=", "+=", "&=", "|=", "return", "move", "in", "if", "while", "match", "else", "break"}
# Where an operand of a comparison, of `&&` or of `||` ends at the latest.
ENDS = {",", ";", "=", "=>", "..", "..=", ":", "+=", "-=", "*=", "/=", "%=", "^=", "&=", "|=", "<<=", ">>=", "||",
        "return", "in", "if", "while", "match", "else", "break", "move"}
TURNED = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
FIRST_OF_A_BLOCK = {"if", "match", "unsafe", "loop", "{", "return", "while", "for"}


class Token(NamedTuple):
    kind: str  # "text", "life", "number", "name", "sign"; "field" for the 0 of `pair.0`, and "pipe" for the bars of a closure
    text: str
    start: int
    end: int


def tokens(text: str) -> list[Token]:
    """The source without its spaces and comments."""
    found: list[Token] = []
    at = 0
    while at < len(text):
        if found and found[-1].text == "." and (digits := re.compile(r"\d+").match(text, at)):
            found.append(Token("field", digits[0], at, digits.end()))
            at = digits.end()
            continue
        match = TOKEN.match(text, at)
        assert match and match.lastgroup
        kind = next(name for name in ("skip", "text", "life", "number", "name", "sign") if match[name] is not None)
        if kind != "skip":
            found.append(Token(kind, match[0], at, match.end()))
        at = match.end()
    return _closures(found)


def _closures(found: list[Token]) -> list[Token]:
    """The same with the bars of closures told from those that mean "or"."""
    at = 0
    while at < len(found):
        if found[at].text in ("|", "||") and (at == 0 or found[at - 1].text in BEGINS or found[at - 1].kind == "pipe"):
            last = at
            if found[at].text == "|":
                depth = 0
                for last in range(at + 1, len(found)):
                    depth += (found[last].text in OPEN) - (found[last].text in CLOSE)
                    if found[last].text == "|" and depth == 0:
                        break
            for one in {at, last}:
                found[one] = found[one]._replace(kind="pipe")
            at = last
        at += 1
    return found


def value_of(number: str) -> tuple[int | float, str]:
    """A number as Rust writes it, and its suffix (`_f32`)."""
    if not number.startswith(("0x", "0b", "0o")) and (suffixed := re.fullmatch(rf"(.*?)(_?(?:{SUFFIX}))", number)):
        digits, suffix = suffixed[1], suffixed[2]
    elif suffixed := re.fullmatch(rf"(.*?)(_?(?:{'|'.join(WHOLE)}))", number):
        digits, suffix = suffixed[1], suffixed[2]
    else:
        digits, suffix = number, ""
    digits = digits.replace("_", "")
    if digits.startswith(("0x", "0b", "0o")):
        return int(digits, 0), suffix
    return (float(digits) if re.search("[.eE]", digits) or suffix.endswith(FLOATS) else int(digits)), suffix


def stepped(value: int | float) -> list[int | float]:
    """A step down and a step up. A twenty-fifth of nothing is nothing, so 0.0 is moved by 0.04."""
    return [-0.04, 0.04] if isinstance(value, float) and value == 0 else [to for to in steps(value) if not isinstance(to, str)]


def rust_number(value: int | float) -> str:
    """As Rust and a reader of the list can take it: a float with as many digits as matter to a step."""
    return str(value) if isinstance(value, int) else repr(float(f"{value:.12g}"))


# Finding the places.


@dataclass
class Place:
    """A part of the source that is rewritten. `others` has what stands there instead, one text for each fault: in place of the whole, or, for a comparison,
    of its sign, which lies at `sign`. For a condition it is `&&` or `||`, the sign beside it."""

    kind: str
    start: int
    end: int
    shown: str
    others: list[tuple[str, str]]  # as Rust's source, and as the list shows it
    sign: tuple[int, int] = (0, 0)
    numbers: list[int] = field(default_factory=list)
    inner: list[Place] = field(default_factory=list)


class Constant(NamedTuple):
    file: str
    type: str  # "" for one that is no single number
    value: int | float | None  # None for one worked out from others


OUTSIDE = None  # not in a function, or in a test: nothing is planted there, and nothing is said of it
HERE = ""


class Source:
    """One file taken apart. `where` says for each token whether a fault can stand there, and if not, why."""

    def __init__(self, name: str, text: str) -> None:
        self.name, self.text = name, text
        self.tokens = tokens(text)
        self.partner: dict[int, int] = {}
        self.opener: list[int | None] = []
        self._pair()
        self.where: list[str | None] = [OUTSIDE] * len(self.tokens)
        self.of_let: set[int] = set()  # the `=` after which stands what a pattern of `if let` must fit
        self._functions()
        self._closures_in_statics()
        self._patterns()
        self._other_places()
        self._no_part()
        self.left_out: list[tuple[str, int]] = []  # why, and where
        self.imported = self._imported()

    def said(self, at: int) -> str:
        return self.tokens[at].text if 0 <= at < len(self.tokens) else ""

    def line(self, start: int) -> int:
        return self.text.count("\n", 0, start) + 1

    def _pair(self) -> None:
        stack: list[int] = []
        for at, token in enumerate(self.tokens):
            if token.kind == "sign" and token.text in CLOSE and stack:
                begin = stack.pop()
                self.partner[begin], self.partner[at] = at, begin
            self.opener.append(stack[-1] if stack else None)
            if token.kind == "sign" and token.text in OPEN:
                stack.append(at)
        for at in range(1, len(self.tokens)):  # `::<…>`
            if self.said(at) == "<" and self.said(at - 1) == "::":
                depth = 0
                for last in range(at, len(self.tokens)):
                    depth += {"<": 1, ">": -1, ">>": -2}.get(self.said(last), 0)
                    if depth <= 0:
                        self.partner[at], self.partner[last] = last, at
                        break

    def _until(self, at: int, *wanted: str) -> int:
        """The first of these at or after `at`, outside every bracket that opens later."""
        while at < len(self.tokens):
            if self.said(at) in wanted and self.tokens[at].kind != "text":
                return at
            at = self.partner.get(at, at) + 1 if self.said(at) in OPEN else at + 1
        return at

    def _mark(self, first: int, last: int, why: str | None, *, everywhere: bool = False) -> None:
        """Both ends too. What lies outside functions stays outside, unless `everywhere`."""
        for at in range(first, min(last + 1, len(self.tokens))):
            if everywhere or self.where[at] is not OUTSIDE:
                self.where[at] = why

    def _functions(self) -> None:
        for at, token in enumerate(self.tokens):
            if token.kind == "name" and token.text == "fn" and self.tokens[min(at + 1, len(self.tokens) - 1)].kind == "name":
                body = self._until(at, "{", ";")
                self._mark(at, body, OUTSIDE)
                if self.said(body) == "{":
                    words = {self.said(before) for before in (at - 1, at - 2)}
                    self._mark(body, self.partner.get(body, body), "in a const fn" if "const" in words else HERE, everywhere=True)

    def _closures_in_statics(self) -> None:
        """The value of a const or static is worked out by the compiler, but a closure in it (`LazyLock::new(|| …)`) runs with the program."""
        for at in range(len(self.tokens) - 2):
            if self.said(at) in ("const", "static") and self.tokens[at + 1].kind == "name" and self.said(at + 2) == ":" and self.said(at - 1) not in ("<", ",", "*"):
                end = self._until(at, ";")
                self._mark(at, end, "in a value that the compiler works out")
                inside = at
                while inside < end:
                    if self.said(inside) == "new" and self.said(inside + 1) == "(" and self.tokens[inside + 2].kind == "pipe":
                        self._mark(inside + 2, self.partner[inside + 1] - 1, HERE, everywhere=True)
                        inside = self.partner[inside + 1]
                    inside += 1

    def _patterns(self) -> None:
        why = "in a pattern"
        for at, token in enumerate(self.tokens):
            if token.kind == "pipe" and token.text == "|" and self.where[at] is not OUTSIDE:
                last = next((one for one in range(at + 1, len(self.tokens)) if self.tokens[one].kind == "pipe"), at)
                if at == 0 or self.said(at - 1) in BEGINS:  # the first of the two bars
                    self._mark(at, last, why)
            if token.kind != "name":
                continue
            if token.text == "let":
                end = self._until(at, "=", ";")
                self._mark(at, end, why)
                if self.said(at - 1) in ("if", "while", "&&"):
                    self.of_let.add(end)
            elif token.text == "for" and self.where[at] is not OUTSIDE and self.said(at + 1) != "<":
                self._mark(at, self._until(at, "in", "{"), why)
            elif token.text == "match" and self.said(body := self._until(at, "{", ";")) == "{":
                self._arms(body + 1, self.partner[body], why)
            elif token.text == "matches" and self.said(at + 1) == "!":
                end = self.partner[at + 2]
                comma = self._until(at + 3, ",")
                self._mark(comma, min(self._until(comma, "if"), end), why)

    def _arms(self, at: int, end: int, why: str) -> None:
        while at < end:
            arrow = self._until(at, "=>")
            self._mark(at, min(self._until(at, "if"), arrow), why)
            at = arrow + 1
            if self.said(at) == "{":
                at = self.partner[at] + 1
                at += self.said(at) == ","
            else:
                at = self._until(at, ",") + 1

    def _other_places(self) -> None:
        for at, token in enumerate(self.tokens):
            opener = self.opener[at]
            if token.text == ";" and opener is not None and self.said(opener) == "[" and self.said(opener - 1) != "!":
                self._mark(at, self.partner[opener], "in an array's length")
            if token.text == "<" and at in self.partner:
                self._mark(at, self.partner[at], "in a generic argument")
            if token.text == "!" and self.said(at + 1) in OPEN and self.tokens[at - 1].kind == "name" and self.said(at - 1) not in KEYWORDS | {"vec", "matches"}:
                self._mark(at, self.partner[at + 1], "in a macro")

    def _no_part(self) -> None:
        """Tests, macros' own rules, attributes and `use`."""
        for at, token in enumerate(self.tokens):
            if token.text == "#" and self.said(bracket := at + 1 + (self.said(at + 1) == "!")) == "[":
                end = self.partner[bracket]
                self._mark(at, end, OUTSIDE)
                if [one.text for one in self.tokens[bracket + 1:end]] in (["cfg", "(", "test", ")"], ["test"]):
                    last = self._until(end + 1, "{", ";")
                    self._mark(at, self.partner.get(last, last), OUTSIDE)
            elif token.text == "macro_rules" and self.said(at + 1) == "!":
                self._mark(at, self.partner[at + 3], OUTSIDE)
            elif token.kind == "name" and token.text == "use":
                self._mark(at, self._until(at, ";"), OUTSIDE)

    def _imported(self) -> dict[str, str]:
        """The module that each name of a `use` comes from: `use crate::slots::{self, EDGE}` gives EDGE from `slots`."""
        found = {}
        for at, token in enumerate(self.tokens):
            if token.text == "use" and token.kind == "name":
                for one in range(at, self._until(at, ";")):
                    before = one if self.said(one - 1) == "::" else self.opener[one]
                    if self.tokens[one].kind == "name" and before is not None and before > at + 1 and self.said(before - 1) == "::":
                        found[self.said(one)] = self.said(before - 2)
        return found

    # What stands there.

    def constants(self) -> Iterator[tuple[str, Constant]]:
        """The named values of the file, with those that a type has (`Self::SIZE`)."""
        for at in range(len(self.tokens) - 3):
            if self.said(at) == "static" and self.said(at + 2) == ":":
                yield self.said(at + 1), Constant(self.name, "", None)
            if self.said(at) == "const" and self.said(at + 2) == ":" and self.said(equals := self._until(at, "=", ";", ">", ",")) == "=":
                one_word = equals == at + 4 and self.said(at + 3) in WHOLE + FLOATS
                value, end = None, self._until(equals, ";")
                if one_word and end == equals + 2 and self.tokens[equals + 1].kind == "number":
                    value = value_of(self.said(equals + 1))[0]
                elif one_word and end == equals + 3 and self.said(equals + 1) == "-" and self.tokens[equals + 2].kind == "number":
                    value = -value_of(self.said(equals + 2))[0]
                yield self.said(at + 1), Constant(self.name, self.said(at + 3) if one_word else "", value)

    def places(self, known: dict[str, list[Constant]]) -> list[Place]:
        """Every place for a fault, those inside another within it. What the text alone shows to be impossible goes to `left_out`."""
        found: dict[tuple[int, int, str], Place] = {}
        for at, token in enumerate(self.tokens):
            if (why := self.where[at]) is OUTSIDE:
                continue
            made: list[Place | str] = []
            if token.kind == "number":
                made = [self._number(at)]
            elif token.kind == "name" and token.text in known:
                made = [self._constant(at, known)]
            elif token.kind == "name" and token.text == "Some":
                made = [self._some(at, known)]
            elif token.kind == "sign" and self._compares(at):
                made = [self._comparison(at)]
            elif token.kind == "sign" and token.text in ("&&", "||") and self.said(at - 1) not in BEGINS and self.tokens[at - 1].kind != "pipe":
                made = [self._condition(at, left) for left in (True, False)]
            for place in made:
                if place == "":
                    continue
                if isinstance(place, str) or why:
                    self.left_out.append((why or str(place), self.line(token.start)))
                else:
                    found.setdefault((place.start, place.end, place.kind), place)
        return self._nested(list(found.values()))

    def _nested(self, places: list[Place]) -> list[Place]:
        outer: list[Place] = []
        stack: list[Place] = []
        for place in sorted(places, key=lambda one: (one.start, -one.end, -KINDS.index(one.kind))):
            while stack and stack[-1].end <= place.start:
                stack.pop()
            if stack and place.end > stack[-1].end:
                self.left_out.append(("across another fault's place", self.line(place.start)))
                continue
            (stack[-1].inner if stack else outer).append(place)
            stack.append(place)
        return outer

    def _number(self, at: int) -> Place:
        token = self.tokens[at]
        value, suffix = value_of(token.text)
        others = [(rust_number(to) + suffix, rust_number(to)) for to in stepped(value)]
        return Place("number", token.start, token.end, token.text, others)

    def _path(self, at: int) -> int:
        """Where the path that ends with this name begins: `colours` of `colours::LIGHT`."""
        while self.said(at - 1) == "::" and self.tokens[at - 2].kind == "name":
            at -= 2
        return at

    def _meant(self, at: int, known: dict[str, list[Constant]]) -> Constant | str:
        """The constant that is meant by the name here, or why that cannot be told; "" for one that is no single number."""
        if self.said(at + 1) in ("::", "(", "!") or self.said(at - 1) in ("const", "static"):
            return ""
        every = known[self.said(at)]
        beside = self.said(at - 2) if self.said(at - 1) == "::" else ""
        own = [one for one in every if one.file == self.name] if beside in ("", "self") or beside[:1].isupper() else []  # a type's own, too
        module = beside or self.imported.get(self.said(at), "")
        named = [one for one in every if one.file.endswith((f"/{module}.rs", f"/{module}/mod.rs"))]
        these = own or named or every
        if len({one.type for one in these}) > 1:
            return "a name with several meanings"
        return these[0]._replace(value=these[0].value if len(these) == 1 else None) if these[0].type else ""

    def _constant(self, at: int, known: dict[str, list[Constant]]) -> Place | str:
        meant = self._meant(at, known)
        if isinstance(meant, str):
            return meant
        start = self.tokens[self._path(at)].start
        name = self.text[start:self.tokens[at].end]
        if meant.type in FLOATS:
            if meant.value is None:
                codes = [f"{name} * 0.96", f"{name} * 1.04", f"{name} * 3.0"]
            else:
                codes = [rust_number(to) for to in (*stepped(float(meant.value)), float(meant.value) * 3 or 1.0)]
            others = [(code, code) for code in codes]
        else:
            others = [(code, code) for code in (f"{name} - 1", f"{name} + 1")]
            others.append((f"{name}.saturating_mul(3).saturating_add(5)", f"{name} * 3 + 5"))
        return Place("constant", start, self.tokens[at].end, name + (f" ({meant.value})" if meant.value is not None else ""), others)

    def _some(self, at: int, known: dict[str, list[Constant]]) -> Place | str:
        call = self.opener[at]
        if self.said(at + 1) != "(" or call is None or self.said(call) != "(" or self.said(at - 1) not in ("(", ","):
            return ""
        if self.tokens[call - 1].kind != "name" and not (self.said(call - 1) in (">", ">>") and call - 1 in self.partner) or self.said(call - 1) in KEYWORDS:
            return ""  # a pair or a bracket, and no call
        end = self.partner[at + 1]
        inside = at + 2 + (self.said(at + 2) == "-")
        number = self.tokens[inside].kind == "number" and inside == end - 1
        name = self.said(end - 1) in known and self._path(end - 1) == inside and isinstance(self._meant(end - 1, known), Constant)
        if not (number or name) or self.said(end + 1) not in (",", ")"):
            return ""
        return Place("None", self.tokens[at].start, self.tokens[end].end, self.text[self.tokens[at].start:self.tokens[end].end], [("None", "None")])

    def _compares(self, at: int) -> bool:
        """`<` and `>` have a space on both sides where they compare, and none where they hold a type."""
        token = self.tokens[at]
        spaced = self.text[token.start - 1:token.start].isspace() and self.text[token.end:token.end + 1].isspace()
        return token.text in TURNED and spaced and at not in self.partner

    def _operand(self, at: int, step: int, ends: Iterable[str]) -> tuple[int, int] | None:
        """The first and the last token of what stands before (`step` -1) or after the sign at `at`; None where that is not simple."""
        one = at + step
        if step > 0 and (self.said(one) in FIRST_OF_A_BLOCK or self.tokens[one].kind == "pipe"):
            return None
        while 0 <= one < len(self.tokens) and self.said(one) not in ends and self.tokens[one].kind != "pipe":
            if step < 0:
                if self.said(one) in OPEN and one in self.partner:
                    break
                if self.said(one) == "}":
                    if one == at - 1 or self.said(one + 1) in (".", "?"):
                        return None
                    break  # the end of the statement before
                one = self.partner.get(one, one) - 1
            else:
                if self.said(one) in CLOSE or self.said(one) == "{":
                    break
                one = self.partner.get(one, one) + 1
        if one == at + step:
            return None
        return (one + 1, at - 1) if step < 0 else (at + 1, one - 1)

    def _comparison(self, at: int) -> Place | str:
        ends = ENDS | {"&&", "==", "!="}
        left, right = self._operand(at, -1, ends), self._operand(at, 1, ends)
        if left is None or right is None:
            return "a side that is not simple"
        token = self.tokens[at]
        return Place("comparison", self.tokens[left[0]].start, self.tokens[right[1]].end, token.text, [(TURNED[token.text],) * 2], (token.start, token.end))

    def _condition(self, at: int, left: bool) -> Place | str:
        sign = self.said(at)
        side = self._operand(at, -1 if left else 1, ENDS | {"&&"} if sign == "&&" else ENDS)
        if side is None:
            return "a side that is not simple"
        first, last = side
        if any(self.said(one) == "let" for one in range(first, last + 1)) or first - 1 in self.of_let:
            return "a side with `let`"
        start, end = self.tokens[first].start, self.tokens[last].end
        whole = re.sub(r"\s+", " ", self.text[start:end])
        return Place("condition", start, end, f"{whole} {sign}" if left else f"{sign} {whole}", [(sign, "left out")])


# Rewriting.


@dataclass
class Fault:
    number: int
    file: str
    line: int
    column: int
    kind: str
    shown: str
    to: str
    text: str

    def place(self) -> str:
        return f"rust/{self.file}:{self.line}:{self.column}"


class Region(NamedTuple):
    """A part of the rewritten text that belongs to these faults."""

    start: int
    end: int
    numbers: tuple[int, ...]


class Rewritten:
    """The text with every fault that is not in `dropped` planted, and where in it each stands."""

    def __init__(self, text: str, places: list[Place], dropped: set[int]) -> None:
        self._own, self._dropped = text, dropped
        self._parts: list[str] = []
        self._length = 0
        self.regions: list[Region] = []
        self._part(0, len(text), places)
        self.text = "".join(self._parts)

    def _add(self, text: str) -> None:
        self._parts.append(text)
        self._length += len(text)

    def _part(self, start: int, end: int, places: list[Place]) -> None:
        for place in places:
            self._add(self._own[start:place.start])
            self._place(place)
            start = place.end
        self._add(self._own[start:end])

    def _place(self, place: Place) -> None:
        live = [(number, code) for number, (code, _) in zip(place.numbers, place.others, strict=True) if number not in self._dropped]
        begin = self._length
        if not live:
            self._part(place.start, place.end, place.inner)
            return
        if place.kind == "comparison":
            number, other = live[0]
            self._add(f"(if crate::faults::on({number}) {{ ")
            self._compared(place, other)
            self._add(" } else { ")
            self._compared(place, self._own[slice(*place.sign)])
            self._add(" })")
        elif place.kind == "condition":
            number, sign = live[0]
            self._add(f"(crate::faults::on({number}) || (" if sign == "&&" else f"(!crate::faults::on({number}) && (")
            self._part(place.start, place.end, place.inner)
            self._add("))")
        else:
            for number, _ in reversed(live):
                self._add(f"crate::faults::either({number}, ")
            self._part(place.start, place.end, place.inner)
            for number, code in live:
                self._add(", ")
                self.regions.append(Region(self._length, self._length + len(code), (number,)))
                self._add(code + ")")
        self.regions.append(Region(begin, self._length, tuple(number for number, _ in live)))

    def _compared(self, place: Place, sign: str) -> None:
        self._part(place.start, place.sign[0], [one for one in place.inner if one.end <= place.sign[0]])
        self._add(sign)
        self._part(place.sign[1], place.end, [one for one in place.inner if one.start >= place.sign[1]])

    def blamed(self, start: int, end: int) -> set[int]:
        """The faults that an error at this part of the text comes from: of the smallest place around it, or of all inside it."""
        around = [one for one in self.regions if one.start <= start and end <= one.end]
        if around:
            return set(min(around, key=lambda one: one.end - one.start).numbers)
        return {number for one in self.regions if start <= one.start and one.end <= end for number in one.numbers}

    def on_lines(self, start: int, end: int) -> set[int]:
        first, last = self.text.rfind("\n", 0, start) + 1, self.text.find("\n", end)
        return {number for one in self.regions if one.start < (len(self.text) if last < 0 else last) and one.end > first for number in one.numbers}


def _every(places: Iterable[Place]) -> Iterator[Place]:
    for place in places:
        yield place
        yield from _every(place.inner)


def _wanted(file: str, line: int, asked: list[str]) -> bool:
    """`reader/src/tables/items.rs` is meant by `items`, `tables/items`, `reader/tables/items`, and with a line by `items:95`."""
    if not asked:
        return True
    module = file.removesuffix(".rs").replace("/src/", "/")
    for one in asked:
        name, _, its = one.replace("\\", "/").partition(":")
        if (not its or int(its) == line) and f"/{module}".endswith(f"/{name}"):
            return True
    return False


def _chosen(source: Source, places: list[Place], asked: list[str]) -> list[Place]:
    """Only the places that are asked for."""
    found = []
    for place in places:
        place.inner = _chosen(source, place.inner, asked)
        found += [place] if _wanted(source.name, source.line(place.sign[0] or place.start), asked) else place.inner
    return found


class Plan:
    """All files with their places, and the faults, which have numbers from 1 on over all files."""

    def __init__(self, texts: dict[str, str], asked: list[str] | None = None) -> None:
        self.sources = {name: Source(name, text) for name, text in texts.items()}
        known: dict[str, list[Constant]] = {}
        for source in self.sources.values():
            for name, constant in source.constants():
                known.setdefault(name, []).append(constant)
        self.places: dict[str, list[Place]] = {}
        self.faults: dict[int, Fault] = {}
        self.left_out: dict[str, list[str]] = {}
        for name, source in self.sources.items():
            self.places[name] = _chosen(source, source.places(known), asked or [])
            for place in _every(self.places[name]):
                at = place.sign[0] or place.start
                line, column = source.line(at), at - source.text.rfind("\n", 0, at)
                text = source.text.split("\n")[line - 1].strip()
                for _, to in place.others:
                    number = len(self.faults) + 1
                    place.numbers.append(number)
                    self.faults[number] = Fault(number, name, line, column, place.kind, *(one.encode("latin-1").decode("utf-8") for one in (place.shown, to, text)))
            for why, line in source.left_out:
                if _wanted(name, line, asked or []):
                    self.left_out.setdefault(why, []).append(f"{name}:{line}")

    def rewritten(self, dropped: set[int]) -> dict[str, Rewritten]:
        return {name: Rewritten(source.text, self.places[name], dropped) for name, source in self.sources.items()}


# Building.

# A plain static, which `main` sets before anything else: the compiler can take it out of the inner loops. A `LazyLock` or an atomic there made the
# program three times as slow.
FAULTS = """//! Which fault is switched on (tools/rust_faults.py).
static mut ON: u32 = 0;

pub fn switch_on(number: u32) {
    unsafe { ON = number }
}

#[inline(always)]
pub fn on(number: u32) -> bool {
    unsafe { ON == number }
}

#[inline(always)]
pub fn either<T>(number: u32, own: T, other: T) -> T {
    if on(number) { other } else { own }
}
"""
# Another program, in which no fault can be switched on, tells once on standard error of each whose place is asked for.
TELLING = """//! Which places are asked for (tools/rust_faults.py).
static TOLD: std::sync::Mutex<std::collections::BTreeSet<u32>> = std::sync::Mutex::new(std::collections::BTreeSet::new());

pub fn switch_on(_: u32) {}

pub fn on(number: u32) -> bool {
    if TOLD.lock().is_ok_and(|mut told| told.insert(number)) {
        eprintln!("fault {number}");
    }
    false
}

pub fn either<T>(number: u32, own: T, _: T) -> T {
    on(number);
    own
}
"""
MAIN = "fn main() -> ExitCode {\n"
SWITCH = """    let on = std::env::var("LEAFPEEK_FAULT").ok().and_then(|number| number.parse().ok()).unwrap_or(0);
"""
MODULE = "\npub mod faults;\n"
# A fault can make a list grow without end, which would fill the computer's memory long before the time is over.
BOUNDED = """
struct Bounded;
static HELD: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
fn more(bytes: usize) {
    if HELD.fetch_add(bytes, std::sync::atomic::Ordering::Relaxed) + bytes > MEMORY {
        std::process::exit(99);
    }
}
fn less(bytes: usize) {
    HELD.fetch_sub(bytes, std::sync::atomic::Ordering::Relaxed);
}
unsafe impl std::alloc::GlobalAlloc for Bounded {
    unsafe fn alloc(&self, layout: std::alloc::Layout) -> *mut u8 {
        more(layout.size());
        unsafe { std::alloc::System.alloc(layout) }
    }
    unsafe fn alloc_zeroed(&self, layout: std::alloc::Layout) -> *mut u8 {
        more(layout.size());
        unsafe { std::alloc::System.alloc_zeroed(layout) }
    }
    unsafe fn realloc(&self, old: *mut u8, layout: std::alloc::Layout, size: usize) -> *mut u8 {
        more(size);
        less(layout.size());
        unsafe { std::alloc::System.realloc(old, layout, size) }
    }
    unsafe fn dealloc(&self, old: *mut u8, layout: std::alloc::Layout) {
        less(layout.size());
        unsafe { std::alloc::System.dealloc(old, layout) }
    }
}
#[global_allocator]
static BOUNDED: Bounded = Bounded;
""".replace("MEMORY", str(MEMORY))
TOO_MUCH = 99


class Failed(Exception):
    """The tool could not do its work."""


def _read(path: Path) -> str:
    return path.read_bytes().decode("latin-1")


def _write(path: Path, text: str) -> None:
    path.write_bytes(text.encode("latin-1"))


<<<<<<< HEAD
def copied(folder: Path, packages: tuple[str, ...]) -> Path:
=======
def copied(folder: Path, packages: Iterable[str]) -> Path:
>>>>>>> origin/rust-next-small-plugins
    """The Rust packages and what they are built from, in `folder`, with the lints that deny turned off."""
    shutil.copytree(ROOT / "rust", folder / "rust", ignore=lambda at, names: {"target", "books"} & set(names) if Path(at) == ROOT / "rust" else ())
    for name in NEEDED:
        if (ROOT / name).is_dir():
            shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
<<<<<<< HEAD
<<<<<<< HEAD
=======
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
>>>>>>> origin/rust-next-small-plugins
=======
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
>>>>>>> origin/rust-next-tracker
            shutil.copy2(ROOT / name, folder / name)
    rust = folder / "rust"
    head, mark, lints = _read(rust / "Cargo.toml").partition("[workspace.lints")
    lints, following, rest = lints.partition("[profile")
    _write(rust / "Cargo.toml", head + mark + re.sub(r'"(deny|forbid)"', '"allow"', lints) + following + rest)
    main = rust / "dev" / "src" / "main.rs"
    text = _read(main).replace("\r\n", "\n")
    if MAIN not in text:
        raise Failed(f"{main.name} of leafpeek-dev has another beginning of `main` than this tool knows")
<<<<<<< HEAD
    switched = "".join(f"    {package}::faults::switch_on(on);\n" for package in packages)
    _write(main, text.replace(MAIN, MAIN + SWITCH + switched) + BOUNDED)
    dev = rust / "dev" / "Cargo.toml"
    names = "".join(f"{package}.workspace = true\n" for package in packages if not re.search(rf"^{package}\b", _read(dev), re.MULTILINE))
    _write(dev, _read(dev).replace("[dependencies]\n", "[dependencies]\n" + names, 1))
    return rust


def cargo(rust: Path, faults: str, packages: tuple[str, ...], *, quick: bool) -> tuple[Path | None, list[dict]]:
=======
    _write(main, text.replace(MAIN, MAIN + SWITCH + "".join(f"    {package}::faults::switch_on(on);\n" for package in packages)) + BOUNDED)
    return rust


def cargo(rust: Path, packages: Iterable[str], faults: str, *, quick: bool) -> tuple[Path | None, list[dict]]:
>>>>>>> origin/rust-next-small-plugins
    """Builds the program with this text as `faults.rs`: where it lies, or None and the compiler's errors. `quick`: the program is, and not its building."""
    for package in packages:
        _write(rust / package / "src" / "faults.rs", faults)
    how = {} if quick else {"CARGO_PROFILE_RELEASE_LTO": "off", "CARGO_PROFILE_RELEASE_CODEGEN_UNITS": "16"}
    env = {**os.environ, "CARGO_TARGET_DIR": str(rust / "target"), **how}
    command = ["cargo", "build", "--release", "--locked" if packages == PACKAGES else "--offline", "-p", "leafpeek-dev", "--message-format=json"]
    done = subprocess.run(command, cwd=rust, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    said = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    if done.returncode == 0:
        for one in said:
            if one.get("executable") and one["target"]["name"] == "leafpeek-dev":
                return Path(one["executable"]), []
        raise Failed("cargo names no program")
    errors = [one["message"] for one in said if one.get("reason") == "compiler-message" and one["message"]["level"].startswith("error") and one["message"]["spans"]]
    if not errors:
        raise Failed(f"cargo failed:\n{done.stderr[-3000:]}")
    return None, errors


def _spans(error: dict) -> Iterator[dict]:
    """Where an error is, the likeliest place first."""
    spans = sorted(error["spans"], key=lambda one: not one["is_primary"])
    for span in spans:
        while span:
            yield span
            span = (span.get("expansion") or {}).get("span")
    for child in error.get("children", []):
        yield from _spans(child)


def blamed(error: dict, texts: dict[str, Rewritten]) -> set[int]:
    """The faults that one of the compiler's errors comes from."""
    spans = [(texts[name], span["byte_start"], span["byte_end"]) for span in _spans(error) if (name := span["file_name"].replace("\\", "/")) in texts]
    for text, start, end in spans:
        if found := text.blamed(start, end):
            return found
    for text, start, end in spans:
        if found := text.on_lines(start, end):
            return found
    return set()


<<<<<<< HEAD
def built(plan: Plan, rust: Path, packages: tuple[str, ...]) -> tuple[Path, Path, dict[int, str]]:
=======
def built(plan: Plan, rust: Path, packages: Iterable[str]) -> tuple[Path, Path, dict[int, str]]:
>>>>>>> origin/rust-next-small-plugins
    """The program with all faults that can be planted, the one that tells which places are asked for, and the other faults, each with what the compiler says."""
    dropped: dict[int, str] = {}
    while True:
        texts = plan.rewritten(set(dropped))
        for name, text in texts.items():
            _write(rust / name, text.text + (MODULE if name.endswith("src/lib.rs") else ""))
<<<<<<< HEAD
        telling, errors = cargo(rust, TELLING, packages, quick=False)
        if telling:
            kept = Path(shutil.copy2(telling, rust / f"telling{telling.suffix}"))
            program, errors = cargo(rust, FAULTS, packages, quick=True)
=======
        telling, errors = cargo(rust, packages, TELLING, quick=False)
        if telling:
            kept = Path(shutil.copy2(telling, rust / f"telling{telling.suffix}"))
            program, errors = cargo(rust, packages, FAULTS, quick=True)
>>>>>>> origin/rust-next-small-plugins
            if program:
                return program, kept, dropped
        before = len(dropped)
        for error in errors:
            for number in blamed(error, texts):
                dropped.setdefault(number, error["message"].split("\n")[0])
        if len(dropped) == before:
            raise Failed("the changed source does not build, and no fault is to blame:\n" + "\n".join(error.get("rendered") or error["message"] for error in errors[:3]))
        print(f"the compiler refuses {len(dropped) - before} faults; building again without them", flush=True)


# Running.


def _env(number: int) -> dict[str, str]:
    return {**os.environ, "LEAFPEEK_FAULT": str(number)}


class Books:
    """What the program is asked. For each fault only the pictures that ask for its place are read, since the others cannot tell of it."""

    def __init__(self, program: Path, telling: Path, folder: Path, jobs: int, more: list[str], *, alone: bool) -> None:
        self._program, self._telling, self._folder = program, telling, folder
        books = ROOT / "rust" / "books"
        self._by_pictures: dict[int, list[str]] = {}
        if alone:
            first, *_ = (books / f"{more[0]}.jsonl").read_text(encoding="utf-8").splitlines()
            self._functions = self._written("functions", [first, *(line for name in more for line in (books / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()[1:])])
            self._limits = {"functions": 600.0}
            self._pass("functions", self._functions)
            self._by_functions = self._told(["functions", str(self._functions)])
            return
        # Unpacking the pictures is most of a run's work, so it is done once. Another file of the same pixels has another checksum, which is left out.
        unpacked = [str(program), "unpack", str(books / "made.jsonl"), "--pictures", str(ROOT), "--to", str(folder / "unpacked")]
        if (done := subprocess.run(unpacked, env=_env(0), capture_output=True, text=True, encoding="utf-8")).returncode:
            raise Failed(f"the pictures cannot be unpacked: {done.stderr}")
        first, *cases = (books / "functions.jsonl").read_text(encoding="utf-8").splitlines()
        for name in more:
            cases += (books / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()[1:]
        self._functions = self._written("functions", [first, *(case for case in cases if json.loads(case)["function"] != "constant")])
        self._first, *pictures = (books / "made.jsonl").read_text(encoding="utf-8").splitlines()
        # In an order spread over their kinds, so that most faults are noticed soon.
        pictures = [json.dumps({name: said for name, said in json.loads(line).items() if name != "sha256"}) for line in pictures]
        self._pictures = [pictures[number] for number in sorted(range(len(pictures)), key=lambda number: number * 0.6180339887 % 1)]
        # The program does not accept a book in which nothing was read, so each has this picture at its end.
        self._sure = next(line for line in self._pictures if any(one["value"] is not None for one in json.loads(line)["readings"].values()))
        self._limits = {"functions": 600.0, "books": 600.0}
        whole = self._written("whole", [self._first, *self._pictures])
        for book, file in (("functions", self._functions), ("books", whole)):
            self._pass(book, file)
        self._by_functions = self._told(["functions", str(self._functions)])
        with ThreadPoolExecutor(jobs) as workers:
            for line, numbers in zip(self._pictures, workers.map(self._picture_told, range(len(self._pictures))), strict=True):
                for number in numbers:
                    self._by_pictures.setdefault(number, []).append(line)

    def _pass(self, book: str, file: Path) -> None:
        begun = time.monotonic()
        if became := self._ask(book, file, 0):
            raise Failed(f"with no fault switched on, the changed program does not pass the book \"{book}\": {became}")
        self._limits[book] = 10 + 6 * (took := time.monotonic() - begun)
        print(f"without a fault the book \"{book}\" passes, in {took:.2f} s", flush=True)

    def _written(self, name: str, lines: list[str]) -> Path:
        file = self._folder / f"{name}.jsonl"
        file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return file

    def _command(self, book: str, file: Path) -> list[str]:
        return [book, str(file), "--first", *(["--pictures", str(self._folder / "unpacked")] if book == "books" else [])]

    def _picture_told(self, number: int) -> set[int]:
        # A program of its own for each picture: what is worked out once and kept would else be put down to the first picture alone.
        file = self._written(f"picture-{number}", [self._first, self._pictures[number]])
        return self._told(self._command("books", file))

    def _told(self, command: list[str]) -> set[int]:
        """The faults whose places are asked for."""
        done = subprocess.run([str(self._telling), *command], capture_output=True, text=True, encoding="utf-8", timeout=600)
        return {int(number) for number in re.findall(r"^fault (\d+)$", done.stderr, re.MULTILINE)}

    def _ask(self, book: str, file: Path, number: int) -> str:
        command = [str(self._program), *self._command(book, file)]
        try:
            done = subprocess.run(command, env=_env(number), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=self._limits[book])
        except subprocess.TimeoutExpired:
            return "no end"
        if done.returncode == 0:
            return ""
        if done.returncode == TOO_MUCH:
            return "too much memory"
        if done.returncode == 1 and re.search(r"^different, |^  DIFFERENT|^  NOT ASKED", done.stdout, re.MULTILINE):
            return book
        return "broke"

    def became(self, number: int) -> str:
        """What becomes of a fault: which book notices it, or how the program fails, or that nothing does."""
        lines = self._by_pictures.get(number, [])
        if not lines and number not in self._by_functions:
            return "never asked for"
        if number in self._by_functions and (became := self._ask("functions", self._functions, number)):
            return became
        if lines:
            file = self._written(f"fault-{number}", [self._first, *lines, self._sure])
            became = self._ask("books", file, number)
            file.unlink()
            if became:
                return became
        return "not noticed"


<<<<<<< HEAD
def run(places: list[str], jobs: int, more: list[str], packages: tuple[str, ...]) -> None:
    start = time.monotonic()
    names = [path for package in packages for path in sorted((ROOT / "rust" / package / "src").rglob("*.rs"))]
=======
class PluginBook(Books):
    """The book of one plugin, which is played whole for each fault up to the first difference."""

    def __init__(self, program: Path, telling: Path, plugin: str) -> None:
        self._program, self._telling = program, telling
        self._file = ROOT / "rust" / "books" / f"{plugin}.jsonl"
        self._limits = {"small-plugins": 600.0}
        begun = time.monotonic()
        if became := self._ask("small-plugins", self._file, 0):
            raise Failed(f"with no fault switched on, the changed program does not pass the plugin's book: {became}")
        self._limits["small-plugins"] = 10 + 6 * (time.monotonic() - begun)
        self._asked_for = self._told(self._command("small-plugins", self._file))

    def became(self, number: int) -> str:
        return (self._ask("small-plugins", self._file, number) or "not noticed") if number in self._asked_for else "never asked for"


def run(places: list[str], jobs: int, more: list[str], plugin: str | None = None) -> None:
    start = time.monotonic()
    packages = (plugin,) if plugin else PACKAGES
    names = [path for package in packages for path in sorted((ROOT / "rust" / package / "src").rglob("*.rs")) if path.name != "tests.rs"]
>>>>>>> origin/rust-next-small-plugins
    plan = Plan({path.relative_to(ROOT / "rust").as_posix(): _read(path) for path in names}, places)
    for place in places:
        if not any(_wanted(fault.file, fault.line, [place]) for fault in plan.faults.values()):
            raise Failed(f"{place}: there is nothing to plant a fault in")
    print(f"{len(plan.faults)} faults found to plant", flush=True)
    for why, where in plan.left_out.items():
        print(f"left out, {why}: {len(where)} ({', '.join(dict.fromkeys(where))})")
    with tempfile.TemporaryDirectory(prefix="leafpeek-faults-", ignore_cleanup_errors=True) as temporary:
        folder = Path(temporary).resolve()
        program, telling, dropped = built(plan, copied(folder, packages), packages)
        reasons: dict[str, list[str]] = {}
        for number, why in sorted(dropped.items()):
            fault = plan.faults[number]
            reasons.setdefault(why, []).append(f"{fault.file}:{fault.line}:{fault.column} {fault.shown} -> {fault.to}")
        for why, where in reasons.items():
            print(f"dropped, the compiler says \"{why}\": {len(where)} ({'; '.join(where)})")
<<<<<<< HEAD
        books = Books(program, telling, folder, jobs, more, alone=packages != PACKAGES)
=======
        books = PluginBook(program, telling, plugin) if plugin else Books(program, telling, folder, jobs, more)
>>>>>>> origin/rust-next-small-plugins
        print(f"built and prepared; {time.monotonic() - start:.0f} s so far", flush=True)
        counts: Counter[tuple[str, str]] = Counter((plan.faults[number].kind, "dropped") for number in dropped)
        left = [fault for number, fault in plan.faults.items() if number not in dropped]
        with ThreadPoolExecutor(jobs) as workers:
            try:
                for fault, became in zip(left, workers.map(books.became, [fault.number for fault in left]), strict=True):
                    counts[fault.kind, became] += 1
                    if became not in ("functions", "books", "small-plugins"):
                        print(f"{became}: {fault.place()}, {fault.kind}, {fault.shown} -> {fault.to} | {fault.text}", flush=True)
            except BaseException:  # Ctrl+C too: the faults that wait are not tried any more
                workers.shutdown(wait=False, cancel_futures=True)
                raise
    columns = (*(("small-plugins",) if plugin else ("functions", "books")), "broke", "no end", "too much memory", "not noticed", "never asked for", "dropped")
    print("\nHow many of each kind were noticed, by which book or since the program broke, and how many were not:")
    print("kind".ljust(12) + "".join(column.rjust(17) for column in columns))
    for kind in KINDS:
        print(kind.ljust(12) + "".join(str(counts[kind, column]).rjust(17) for column in columns))
    print("all".ljust(12) + "".join(str(sum(counts[kind, column] for kind in KINDS)).rjust(17) for column in columns))
    print(f"{len(plan.faults) - len(dropped)} faults planted, {len(dropped)} dropped, {time.monotonic() - start:.0f} s")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # the source has signs that a Windows console's own encoding lacks
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("places", nargs="*", help="a file's name without .rs, and a line after a colon if wanted")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--book", action="append", default=[], help="the name of another book of single functions, without .jsonl")
<<<<<<< HEAD
    parser.add_argument("--package", action="append", default=[], help="plant in this package alone, in place of reader and picture; more may be named")
=======
    parser.add_argument("--plugin", help="a plugin's package, with the book of its name")
>>>>>>> origin/rust-next-small-plugins
    given = parser.parse_args()
    if given.package and not given.book:
        parser.error("--package needs --book, the book that asks for that package")
    try:
<<<<<<< HEAD
        run(given.places, given.jobs, given.book, tuple(given.package) or PACKAGES)
=======
        run(given.places, given.jobs, given.book, given.plugin)
>>>>>>> origin/rust-next-small-plugins
    except (Failed, OSError, ValueError) as error:
        print(f"failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
