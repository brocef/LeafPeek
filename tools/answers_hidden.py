"""The answer book of what stays on the game while groups of drawings are hidden, for the Rust version.

    python tools/answers_hidden.py write      writes rust/books/hidden.jsonl.gz
    python tools/answers_hidden.py check      says whether Python still gives the same, and writes nothing
    leafpeek-dev hidden rust/books/hidden.jsonl.gz      compares Rust with it

After its head, each line is a scene of `tests/hidden_drawings.py`: `scene`, `plugin`, `evening` (as in the book of the Market Analyzer's evenings,
tools/answers_market.py; null for the Debugger), and `steps`, the messages that the host sends until the scene is drawn. `left` says what a display then draws, by the
names of the groups that are shown: the numbers of its shapes, whose order says nothing, and of its panel's parts, among `entries`.

`left` is not worked out here. It is `tests/fixtures/hidden_drawings.json`, which was written while each group was still a setting that the plugin itself obeyed.
`tests/test_hidden_drawings.py` compares Python with it. Every seller and title is invented (`MADE_UP` in tools/answers_market.py)."""

from __future__ import annotations

import gzip
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers_market  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))  # before the folder above, which has a `conftest` too

BOOK = ROOT / "rust" / "books" / "hidden.jsonl.gz"
HEAD = {"book": "hidden", "format": 1}
TEXT_SIZE = 1.2  # of the Debugger's scene, as in tests/test_hidden_drawings.py


def of_the_market() -> Iterator[dict[str, Any]]:
    import hidden_drawings

    answers_market._listen()
    for size in hidden_drawings.TEXT_SIZES:
        for name, scene in hidden_drawings.SCENES.items():
            answers_market._heard.clear()
            scene(size)
            # A scene can fill its store through other Analyzers first; the last one made is the one that draws
            heard = answers_market._heard[-1][1]
            evening = {"evening": f"{name} at {size}", "database": heard.database, "notice": heard.notice}
            answers_market.refuse_real_names(evening, heard.steps)
            yield {"scene": f"{name} at {size}", "plugin": "market_analyzer", "evening": evening, "steps": heard.steps}


def of_the_debugger() -> dict[str, Any]:
    from dataclasses import replace

    from answers_small_plugins import state_message
    from test_debugger import everything

    level_up = {"type": "event", "event": {"kind": "level_up", "stint": 1, "time": 0.5, "sequence": 1, "data": {"old": 41, "new": 42, "across_gap": False}}}
    return {"scene": "the debugger", "plugin": "debugger", "evening": None,
            "steps": [{"at": 0.0, "message": level_up}, {"at": 1.0, "message": state_message(replace(everything(), text_size=TEXT_SIZE))}]}


def written() -> str:
    import hidden_drawings

    left = json.loads(hidden_drawings.FIXTURE.read_text(encoding="utf-8"))
    scenes = [*of_the_market(), of_the_debugger()]
    if sorted(one["scene"] for one in scenes) != sorted(left):
        raise SystemExit("the scenes are not those of tests/fixtures/hidden_drawings.json")
    return "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n" for line in [HEAD, *(one | {"left": left[one["scene"]]} for one in scenes)])


def main() -> int:
    if sys.argv[1:] == ["write"]:
        BOOK.write_bytes(gzip.compress(written().encode(), 9, mtime=0))
        print(f"{BOOK.relative_to(ROOT)}: {BOOK.stat().st_size / 1000:.0f} kB")
        return 0
    if sys.argv[1:] == ["check"]:
        with gzip.open(BOOK, "rt", encoding="utf-8") as file:
            same = file.read() == written()
        print("Python gives the book's messages" if same else "Python gives OTHER messages than the book has")
        return not same
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
