"""The answer book of the collection guides: what Python's `leafpeek/frames/guide.py` reads from each, for the Rust version.

    PYTHONPATH=. python tools/answers_guides.py      writes rust/books/guides.jsonl
    leafpeek-dev guides rust/books/guides.jsonl      compares Rust with it

After its head, each line is {"function": "guide", "case": ..., "arguments": {"text": the file, or "hex"}, "answer": ...}. The answer is the guide's
fields, or {"raises": "GuideError", "words": ...}, or {"raises": true} for an error that is Python's own. "{file}" stands for the file's path. Of a file
that cannot be read as YAML, the words end after "could not be read".
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from leafpeek.frames import guide  # noqa: E402

ROOT = Path(__file__).parent.parent
BOOK = ROOT / "rust" / "books" / "guides.jsonl"
HEAD = {"book": "guides", "format": 1}
STEP = "purpose: x\nsteps:\n  - id: a\n    instructions: look\n"


def texts() -> Iterator[tuple[str, str]]:
    for path in sorted((ROOT / "guides").glob("*.yaml")):
        yield f"guides/{path.name}", path.read_text(encoding="utf-8")
    yield "as short as can be", "steps: [{id: a, instructions: look}]"
    for name, text in {"empty": "", "null": "null", "a text": "hello", "a list": "[1, 2]", "a number": "5", "broken": "steps: [", "a tab": "\tsteps: []",
                       "a tag": "steps: !!python/none x", "no steps": "purpose: x\nset: none\nsteps: []\n", "steps left out": "purpose: x\n",
                       "steps null": "steps:\n", "steps a mapping": "steps: {a: 1}", "steps a text": "steps: ab", "steps an empty text": "steps: ''",
                       "steps a number": "steps: 5", "steps 0": "steps: 0", "a step that is a text": "steps: [a]", "a step that is null": "steps: [null]",
                       "two of one id": "steps: [{id: a, instructions: b}, {id: a, instructions: c}]",
                       "ids alike as text": "steps: [{id: 1, instructions: b}, {id: '1', instructions: c}]",
                       "the second step is wrong": "steps: [{id: a, instructions: b}, {id: c}]",
                       "white space around": "purpose: '  x\t'\nsteps: [{id: ' a ', instructions: '\u3000look \\n'}]", "a BOM": "\ufeff" + STEP,
                       "Windows' line ends": STEP.replace("\n", "\r\n"), "Korean": "purpose: 여름\nsteps: [{id: 가, instructions: 나}]"}.items():
        yield name, text
    for name in ("building", "checking", "none", "other", "null", "''", "5", "None"):
        yield f"set {name}", f"set: {name}\n{STEP}"
    for value in ("5", "null", "[a, 1]", "{a: 1}", "true", "1.50", "2026-12-01"):
        yield f"purpose {value}", f"purpose: {value}\nsteps: [{{id: a, instructions: b}}]"
    for value in ("0", "7", "2.5", "'3'", "x", "null", "true", "[1]", ".inf", "-1", "1e3"):
        yield f"threshold {value}", f"threshold: {value}\n{STEP}"
    for name in ("id", "instructions"):
        for value in ("''", "0", "null", "false", "5", "1.0", "true", "[x]", "2026-12-01", "~"):
            other = {"id": "instructions", "instructions": "id"}[name]
            yield f"{name} {value}", f"steps: [{{{name}: {value}, {other}: b}}]"
    for value in ("{}", "null", "{ui_size: ideal}", "{ui_size: huge}", "{ui_size: null}", "{ui_size: [a]}", "{ui_size: 1}", "{ui_size: it's}", "{filter: true}",
                  "{filter: false}", "{filter: null}", "{filter: x}", "{filter: 1}", "{filter: 0.0}", "{filter: 2}", "{more: [1, {a: 2}], ui_size: default}",
                  "x", "[1]", "5", "[]", "''"):
        yield f"settings {value}", f"{STEP}    settings: {value}\n"
    for value in ("null", "{width: 1280, height: 720}", "{width: 1280}", "{width: '1280', height: ' 7_20 '}", "{width: 1.9, height: -1.9}", "{width: x, height: 1}",
                  "{width: true, height: 1}", "{width: null, height: 1}", "[1, 2]", "5", "1280x720", "{}", "{width: 1, height: 2, more: 3}", "{width: .nan, height: 1}"):
        yield f"window {value}", f"{STEP}    window: {value}\n"
    for name in ("rate", "duration"):
        for value in ("0", "10", "10.01", "0.1", "-1", "null", "'5'", "' 5e0 '", "x", "true", "false", ".nan", ".inf", "[1]", "1_0"):
            yield f"{name} {value}", f"{STEP}    {name}: {value}\n"
    for value in ("all", "distinct", "none", "null", "1"):
        yield f"sample {value}", f"{STEP}    sample: {value}\n"
    for value in ("true", "false", "null", "yes", "0", "1", "'no'", "[]", "0.0"):
        yield f"full_screen {value}", f"{STEP}    full_screen: {value}\n"
    yield "a field that nobody knows", f"{STEP}    other: 1\nmore: 2\n"
    yield "wrong in two ways: the settings are told first", f"{STEP}    settings: {{ui_size: x}}\n    rate: 0\n    sample: x\n"
    yield "wrong in two ways: the sample before the rate", f"{STEP}    rate: 0\n    sample: x\n"
    yield "wrong in two ways: the set before the steps", "set: x\nsteps: []"


def plain(value: Any) -> Any:
    """JSON has no such numbers, and only the text of a day."""
    return json.loads(json.dumps(value, default=str))


def answer(content: bytes | None) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "guide.yaml"
        if content is not None:
            path.write_bytes(content)
        try:
            found = asdict(guide.load(path))
        except guide.GuideError as error:
            words = str(error).replace(str(path), "{file}")
            return {"raises": "GuideError", "words": re.sub(r"(?s)^(\{file\} could not be read): .*", r"\1", words)}
        except Exception:
            return {"raises": True}
    del found["path"]
    return plain(found)


def lines() -> Iterator[dict[str, Any]]:
    yield HEAD
    for name, text in texts():
        yield {"function": "guide", "case": name, "arguments": {"text": text}, "answer": answer(text.encode())}
    yield {"function": "guide", "case": "not UTF-8", "arguments": {"hex": "ff"}, "answer": answer(b"\xff")}
    yield {"function": "guide", "case": "no file", "arguments": {}, "answer": answer(None)}


def written() -> str:
    return "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines())


if __name__ == "__main__":
    BOOK.write_text(written(), encoding="utf-8", newline="\n")
    print(f"{BOOK.relative_to(ROOT)}: {sum(1 for _ in texts()) + 2} cases")
