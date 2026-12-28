"""How long a page waits for its first picture, with LeafPeek in Python and in Rust, in a Chromium without a window and with an empty profile each time.

    python rust/web/measure/first_picture.py [rounds]

`loaded`: from the worker's first line until LeafPeek is loaded, with files from this computer, so without a player's download. `started`: until its host stands. `first`: the first picture,
in which the plugins start too. `later`: the usual one of ten pictures after it, between which the EXP changes. All in milliseconds, the median of the rounds.
It needs what tests/test_rust_reader_in_browser.py needs."""

from __future__ import annotations

import json
import statistics
import sys
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(TREE / "tests"), str(TREE / "tools"), str(TREE)]

import conftest  # noqa: E402, F401  # that of tests/, before a tool puts the top folder with another one in front
import test_rust_reader_in_browser as both  # noqa: E402


def main() -> None:
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    steps = [both.share(both.MAC), *[both.picture(("shop", "more")[at % 2]) for at in range(11)]]
    found: dict[str, dict[str, list[float]]] = {}
    for number in range(rounds):
        order = ("python", "rust") if number % 2 == 0 else ("rust", "python")
        for who in order:
            with tempfile.TemporaryDirectory() as folder:
                run = both.played(both.chromium_or_skip(), [({"who": who}, steps)], Path(folder))[0]
            first, *later = [step["took"] for step in run["steps"][1:]]
            its = {"loaded": run["start"]["loaded"], "started": run["start"]["started"], "first": first, "later": statistics.median(later)}
            for what, took in {**its, "until the first picture is read": its["started"] + first}.items():
                found.setdefault(who, {}).setdefault(what, []).append(took)
    print(json.dumps({who: {what: round(statistics.median(took), 1) for what, took in its.items()} for who, its in found.items()}, indent=1))


if __name__ == "__main__":
    main()
