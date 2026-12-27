"""Answer books with many cut-outs of pictures: an array as packed bytes, which takes a tenth of the room and less.

    from answers_packed import read_back, same, written

In the place of `{"array": <base64>, "shape": [...], "kind": "u1"}` (`tools/answers.py`) stands `{"zlib": <base64 of the packed bytes>, "shape": [...], "kind": "u1"}`.
Both forms can stand in one book, and Rust reads both (`rust/web/src/proof/arrays.rs`). The same bytes are packed otherwise by another version of zlib, so
compare what is unpacked (`same`, or `plain` of both), never the lines of two books."""

from __future__ import annotations

import base64
import zlib
from typing import Any

import answers

LEAST = 64  # an array of fewer bytes is not packed


def written(what: Any) -> Any:
    """A value as the books hold it, its arrays packed."""
    return _packed(answers.written(what))


def _packed(what: Any) -> Any:
    if isinstance(what, list):
        return [_packed(one) for one in what]
    if not isinstance(what, dict):
        return what
    if what.keys() != {"array", "shape", "kind"}:
        return {name: _packed(one) for name, one in what.items()}
    data = base64.b64decode(what["array"])
    if len(data) < LEAST:
        return what
    return {"zlib": base64.b64encode(zlib.compress(data, 9)).decode("ascii"), "shape": what["shape"], "kind": what["kind"]}


def plain(what: Any) -> Any:
    """What stands in a book, with every packed array in the form of `answers.written`."""
    if isinstance(what, list):
        return [plain(one) for one in what]
    if not isinstance(what, dict):
        return what
    if what.keys() != {"zlib", "shape", "kind"}:
        return {name: plain(one) for name, one in what.items()}
    return {"array": base64.b64encode(zlib.decompress(base64.b64decode(what["zlib"]))).decode("ascii"), "shape": what["shape"], "kind": what["kind"]}


def read_back(what: Any) -> Any:
    """`answers.read_back` for a book with arrays of either form."""
    return answers.read_back(plain(what))


def same(one: Any, other: Any) -> bool:
    """Whether two values, as books hold them, are the same, however their arrays are packed."""
    return plain(one) == plain(other)
