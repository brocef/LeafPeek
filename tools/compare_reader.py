"""Compares what LeafPeek reads in a browser with what it reads on the desktop, over the pictures kept in the data folder. For whoever takes a new
Pyodide, NumPy or OpenCV (docs/browser-reader.md, "Taking a new version"); the made pictures are compared by tests/test_reader_in_browser.py.

    nice python tools/compare_reader.py

The pictures show other players' names. So this prints counts, and nothing that was read, no name of a file and no picture. It only reads the data folder.
It ends with an error when anything differs, and when one of the sets has no pictures or nothing was read from them."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import build_reader  # noqa: E402
from browser_reading import chromium, reading  # noqa: E402
from leafpeek.engine.inputs import system_of  # noqa: E402
from leafpeek.frames import data  # noqa: E402

SPREAD = 760  # pictures taken from all recordings together, as in the first comparison, of 2026-12-22
KINDS = ("value", "reason", "area", "accepted", "events", "unread")


class Set(NamedTuple):
    """Pictures that are read in one way. Those of one folder follow each other."""

    name: str
    browser: bool  # read by the rules for a browser's screen sharing
    pictures: list[tuple[Path, str]]  # each with the computer whose letters it shows


def _first(path: Path) -> dict[str, Any]:
    """What the first line of a list, or a whole JSON file, says."""
    try:
        text = path.read_text(encoding="utf-8")
        found = json.loads(text.split("\n", 1)[0] if path.suffix == ".jsonl" else text)
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _shared(folder: Path) -> Iterator[tuple[Path, str]]:
    """The pictures that a browser shared, of each folder that says which browser it was."""
    for kept in sorted(path for path in folder.glob("*") if path.is_dir()):
        says = (_first(path) for path in sorted(kept.glob("*.json*")))
        computer = next((found for first in says if (found := system_of((first.get("about") or first).get("browser")))), None)
        if computer is not None:
            yield from ((path, computer) for path in sorted(kept.glob("*.png")))


def _recorded(folder: Path) -> Iterator[tuple[Path, str]]:
    for recording in sorted(path for path in folder.glob("*") if path.is_dir()):
        platform = _first(recording / "recording.jsonl").get("platform")
        yield from ((path, "windows" if platform == "windows" else "mac") for path in sorted((recording / "frames").glob("*.png")))


def kept_pictures(folder: Path, most: int = SPREAD) -> list[Set]:
    recorded = list(_recorded(folder / "recordings"))
    spread = [recorded[n * len(recorded) // most] for n in range(most)] if len(recorded) > most else recorded
    return [Set("shared by a browser", True, list(_shared(folder / "browser-check"))), Set("recorded", False, spread), Set("recorded, by a browser's rules", True, spread)]


def compare(kept: Set, read: Callable[[bytes, bool, str, bool], dict[str, str]], told: Callable[[int], object] = lambda n: None) -> Counter[str]:
    """Counts over a set. `read` reads a picture in the browser."""
    counts: Counter[str] = Counter()
    folder, desktop = None, None
    for n, (path, computer) in enumerate(kept.pictures):
        new = path.parent != folder
        if new:
            folder, desktop = path.parent, reading.Reader(kept.browser, computer)
        picture = path.read_bytes()
        ours, theirs = desktop.read(picture), read(picture, kept.browser, computer, new)
        counts["pictures"] += 1
        counts["values read"] += sum(text != "None" for name, text in ours.items() if name.startswith("value "))
        counts.update(f"different {name}" for name in reading.differences(ours, theirs))
        told(n + 1)
    return counts


def lines(name: str, counts: Counter[str]) -> Iterable[str]:
    yield f"{name}: {counts['pictures']} pictures, {counts['values read']} values read"
    for kind in KINDS:
        differ = {what.removeprefix(f"different {kind}").strip(): count for what, count in sorted(counts.items()) if what.split()[:2] == ["different", kind]}
        which = ", ".join(f"{what} {count}" for what, count in differ.items() if what)
        yield f"  different, {kind}: {sum(differ.values())}{f' ({which})' if which else ''}"


def wrong(results: Iterable[tuple[str, Counter[str]]]) -> list[str]:
    """Why these sets do not show that both read the same."""
    found = []
    for name, counts in results:
        if not counts["values read"]:
            found.append(f"{name}: nothing was compared, from {counts['pictures']} pictures")
        if differ := sum(count for what, count in counts.items() if what.startswith("different ")):
            found.append(f"{name}: {differ} differences")
    return found


def main(arguments: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.split("\n", 1)[0]).parse_args(arguments)
    results = []
    try:
        version, files = build_reader.make(build_reader.TREE, build_reader.tracked(build_reader.TREE), build_reader.the_list(), build_reader.downloads_folder())
        if (program := chromium.program()) is None:
            raise chromium.Failed("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, chromium.Browser(program, version, files, Path(profile) / "profile") as browser:
            print(f"files {version}\nbrowser: {browser.versions}\ndesktop: {reading.versions()}", flush=True)
            for kept in kept_pictures(data.leafpeek_folder()):
                counts = compare(kept, browser.read, lambda n, of=len(kept.pictures): n % 100 or print(f"  {n} of {of}", file=sys.stderr, flush=True))
                print("\n".join(lines(kept.name, counts)), flush=True)
                results.append((kept.name, counts))
    except (build_reader.Stop, chromium.Failed) as error:
        print(f"{error}\nTo fetch the downloads: python tools/build_reader.py --download-only" if isinstance(error, build_reader.Stop) else error, file=sys.stderr)
        return 1
    if reasons := wrong(results):
        print("\n".join(["Browser and desktop are not shown to read the same:", *reasons]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
