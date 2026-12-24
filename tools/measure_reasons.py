"""How much longer LeafPeek takes to read a picture than at an earlier commit, and with it what the reasons for unread parts cost (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, spec section 5).

Give it folders of whole pictures (PNG) as a browser shared them, and the commit to compare with. Each picture is read by both, in turns, the status bar, a player's
shop and the item descriptions, and of the runs of each the quickest counts. It prints the median, the 95th percentile and the largest of the differences, for all
pictures, for those in which something did not read, and for the others. The earlier version is timed twice, side by side: what its two
times differ by is the noise of this computer at that moment, and a difference no larger than that says nothing. With `--in-browser` the same goes through the reader for a web page (tools/browser_reading).

The pictures show other players' names. So it prints numbers alone, and no name of a file. It writes only in a temporary folder.

    .venv/bin/python -P tools/measure_reasons.py COMMIT FOLDER [FOLDER ...] [--runs 5] [--computer windows|mac] [--in-browser] [--all]

The exit code is 1 when the median or the 95th percentile of the differences is over the limit of 1 ms. Look at the noise before you believe it.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import statistics
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
# A worker's LeafPeek is that of the tree in its PYTHONPATH (`on_the_desktop`)
sys.path[:0] = [str(TREE / "tools")] if sys.argv[1:2] == ["--serve"] else [str(TREE), str(TREE / "tools")]

import build_reader  # noqa: E402
import cv2  # noqa: E402
import leafpeek  # noqa: E402
from browser_reading import chromium, reading  # noqa: E402
from leafpeek.builtin import descriptions, player_shop, status_bar  # noqa: E402
from leafpeek.engine.analysis import analyse  # noqa: E402

LIMIT = 1.0  # milliseconds
WORKER = ["-P", __file__, "--serve"]  # what Python is given to read as this file's `serve`
Timer = Callable[[bytes, int], list[float]]


def percentile(numbers: Sequence[float], share: float) -> float:
    """The smallest of the numbers that this share of them does not exceed."""
    return sorted(numbers)[max(0, -int(-share * len(numbers) // 1) - 1)]


def lines(title: str, before: Sequence[float], after: Sequence[float]) -> str:
    """One set of pictures, times in milliseconds."""
    more = [a - b for a, b in zip(after, before)]
    return (f"{title}: {len(more)} pictures, median {statistics.median(before):.2f} ms before and {statistics.median(after):.2f} after; "
            f"longer by {statistics.median(more):+.2f} (median), {percentile(more, 0.95):+.2f} (95th percentile), {max(more):+.2f} (largest)")


def within(before: Sequence[float], after: Sequence[float]) -> bool:
    more = [a - b for a, b in zip(after, before)]
    return statistics.median(more) <= LIMIT and percentile(more, 0.95) <= LIMIT


def in_turns(picture: bytes, timers: Sequence[Timer], runs: int) -> list[float]:
    """The quickest of the runs of each, in milliseconds. The first of each is not counted, and who begins changes with each run."""
    for timer in timers:
        timer(picture, 1)
    taken: list[list[float]] = [[] for _ in timers]
    for run in range(runs):
        for n in sorted(range(len(timers)), reverse=run % 2 == 1):
            taken[n] += timers[n](picture, 1)
    return [1000 * min(times) for times in taken]


def export(commit: str, folder: Path) -> list[str]:
    """Puts the tree of a commit in the folder, and gives the names that `build_reader.tracked` would."""
    git = ["git", "-C", str(TREE)]
    names = subprocess.run([*git, "ls-tree", "-r", "--name-only", "-z", commit, "leafpeek", "tasks"], check=True, stdout=subprocess.PIPE).stdout.decode("utf-8")
    packed = subprocess.run([*git, "archive", commit, "leafpeek", "tasks", "tools", "web/library/reader", "LICENSE"], check=True, stdout=subprocess.PIPE).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        archive.extractall(folder, filter="data")
    return [name for name in names.split("\0") if name]


@contextlib.contextmanager
def on_the_desktop(tree: Path, computer: str) -> Iterator[Timer]:
    """A Python of its own that reads with this tree's LeafPeek."""
    worker = subprocess.Popen([sys.executable, *WORKER, computer], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(tree)})

    def seconds(picture: bytes, times: int) -> list[float]:
        worker.stdin.write(json.dumps([len(picture), times]).encode() + b"\n" + picture)
        worker.stdin.flush()
        return json.loads(worker.stdout.readline())

    try:
        first = worker.stdout.readline()
        if not first:
            raise RuntimeError("the worker ended before it said which LeafPeek it reads with; its own error stands above")
        if Path(json.loads(first)) != (tree / "leafpeek" / "__init__.py").resolve():
            raise RuntimeError("the worker reads with another LeafPeek")
        yield seconds
    finally:
        worker.stdin.close()
        worker.wait()
        worker.stdout.close()


def serve(computer: str) -> None:
    print(json.dumps(str(Path(leafpeek.__file__).resolve())), flush=True)
    while line := sys.stdin.buffer.readline():
        size, times = json.loads(line)
        print(json.dumps(reading.seconds(sys.stdin.buffer.read(size), True, computer, times)), flush=True)


@contextlib.contextmanager
def in_a_browser(tree: Path, names: list[str], computer: str, profile: Path) -> Iterator[Timer]:
    program = chromium.program()
    if program is None:
        raise chromium.Failed("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    version, files = build_reader.make(tree, names, build_reader.the_list(), build_reader.downloads_folder())
    with chromium.Browser(program, version, files, profile) as browser:
        yield lambda picture, times: browser.seconds(picture, True, computer, times)


def looked_at(path: Path, computer: str) -> tuple[bool, bool]:
    """Whether the picture shows a description, and whether a part of one did not read."""
    unread: list = []
    found = analyse(cv2.imread(str(path)), (status_bar.EXTENSION, player_shop.EXTENSION, descriptions.EXTENSION), {}, browser=True,
                    font_set="windows" if computer == "windows" else "crossover", unread=unread)
    return found["descriptions"].reason != "not_open", any(one.reader == "descriptions" for one in unread)


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("commit")
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--computer", default="windows", choices=("windows", "mac"))
    parser.add_argument("--in-browser", action="store_true")
    parser.add_argument("--all", action="store_true", help="also the pictures without a description")
    given = parser.parse_args(arguments)
    pictures = [(path, failed) for folder in given.folders for path in sorted(folder.glob("*.png"))
                for shown, failed in [looked_at(path, given.computer)] if shown or given.all]
    if not pictures:
        print("no picture shows a description", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, contextlib.ExitStack() as open_:
        old = Path(folder) / "before"
        names = export(given.commit, old)
        if given.in_browser:
            timers = [open_.enter_context(in_a_browser(tree, its, given.computer, Path(folder) / f"profile-{n}"))
                      for n, (tree, its) in enumerate(((old, names), (TREE, build_reader.tracked(TREE)), (old, names)))]
        else:
            timers = [open_.enter_context(on_the_desktop(tree, given.computer)) for tree in (old, TREE, old)]
        taken = [in_turns(path.read_bytes(), timers, given.runs) for path, _ in pictures]
    before, after, again = zip(*taken)
    print(lines("all" if given.all else "with a description", before, after))
    for title, which in (("in which a part of one did not read", True), ("the others", False)):
        if some := [times[:2] for times, (_, failed) in zip(taken, pictures) if failed is which]:
            print(lines(title, *zip(*some)))
    print(lines("noise, the earlier version against itself", before, again))
    return 0 if within(before, after) else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--serve"]:
        serve(sys.argv[2])
    else:
        sys.exit(main())
