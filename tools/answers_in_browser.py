"""Writes what the tests in tests/browser/ need of LeafPeek's Python, so that they can go on without it: the made-up pictures, and what the reader in Python answered in a real browser.

    python tools/answers_in_browser.py draw      the pictures again (tests/browser/pictures); only when they are to change
    python tools/answers_in_browser.py write     Python's answers, from a Chromium without a window: tests/browser/python.json.gz. It needs the reader's downloads and the built library
    python tools/answers_in_browser.py check     says whether both are still what Python gives, and writes nothing

The steps and the pictures are those of tests/test_rust_reader_in_browser.py, which compares both readers side by side as long as there is a Python. Every name in the pictures is made up."""

from __future__ import annotations

import argparse
import gzip
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(Path(__file__).resolve().parent)]

import conftest  # noqa: E402, F401  # the tests' own, before one of them puts another folder first

import test_rust_reader_in_browser as both  # noqa: E402
import test_showable as showable  # noqa: E402
from browser_reading import chromium  # noqa: E402
from chrome_like import SENDERS  # noqa: E402
from parts_pictures import WITH_A_PLAYER_SHOP, scene  # noqa: E402

FOLDER = ROOT / "tests" / "browser"
PICTURES, BOOK = FOLDER / "pictures", FOLDER / "python.json.gz"
SMALLEST = (cv2.IMWRITE_PNG_COMPRESSION, 9)
LATER = 5_000_000  # milliseconds, by the made-up clock, at which the second visit begins
STEPS = {"first": both.FIRST, "second": both.SECOND, "checking": both.CHECKING}


def pixels_of(png: bytes) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def pictures() -> dict[str, np.ndarray]:
    """Every picture by the name of its file."""
    found = {name: pixels_of(png) for name, png in both.pictures().items()}
    found["canvas.png"] = SENDERS["mac"](both.doubled(scene(WITH_A_PLAYER_SHOP, exp="244,913[75.53%]")))
    for names in (showable.ONE, showable.OTHER):  # which differ in the names of players alone
        shown = showable.game((showable.an_inventory(), (560, 250)), (showable.a_shop(names), showable.SHOP), names=names)
        found[f"names-{names}.png"] = showable.sent(shown, ("mac", "double"))
    return found


def draw() -> None:
    PICTURES.mkdir(parents=True, exist_ok=True)
    for name, pixels in pictures().items():
        assert cv2.imwrite(str(PICTURES / name), pixels, SMALLEST), name


def drawn_otherwise() -> list[str]:
    """The names of the pictures that Python draws in another way than they are kept."""
    drawn = pictures()
    kept = {path.name: cv2.imread(str(path)) for path in PICTURES.glob("*.png")}
    return sorted(name for name in drawn.keys() | kept.keys() if not np.array_equal(drawn.get(name), kept.get(name)))


def answers() -> dict[str, Any]:
    """What Python's reader does by the steps, the first time and then with the files that it had kept; and the places that nobody else may see."""
    program = chromium.program()
    if program is None:
        raise SystemExit("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        first, = both.played(program, [({"who": "python"}, both.FIRST)], Path(folder) / "first")
        kept = {path: file["bytes"] for path, file in first["steps"][-1]["files"].items() if not path.startswith("logs/")}  # keeping.ts keeps no logs
        starts = [("second", {"start": LATER}), ("checking", {"start": LATER, "checking": True})]
        again = both.played(program, [({"who": "python", "kept": kept, **start}, STEPS[name]) for name, start in starts], Path(folder) / "second")
    places = showable.s.showable(pictures()["names-1.png"])
    assert places is not None
    return {"steps": STEPS, "format": first["start"]["format"], "colour": showable.s.COVER, "places": {"shown": places.shown, "hidden": places.hidden},
            "runs": [{"name": name, "start": start, "steps": [{what: told for what, told in step.items() if what != "took"} for step in run["steps"]]} for (name, start), run in zip([("first", {}), *starts], [first, *again], strict=True)]}


def written(found: dict[str, Any]) -> bytes:
    return json.dumps(found, ensure_ascii=False, separators=(",", ":"), default=int).encode("utf-8")


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("what", choices=("draw", "write", "check"))
    what = p.parse_args(arguments).what
    if what == "draw":
        draw()
    elif what == "write":
        BOOK.write_bytes(gzip.compress(written(answers()), 9, mtime=0))
        print(f"{BOOK}: {BOOK.stat().st_size:,} bytes")
    else:
        wrong = drawn_otherwise()
        if gzip.decompress(BOOK.read_bytes()) != written(answers()):
            wrong.append(BOOK.name)
        if wrong:
            print(f"Python gives something else now: {', '.join(wrong)}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
