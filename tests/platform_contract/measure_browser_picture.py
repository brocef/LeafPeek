"""Measures what Chrome and Edge picture of a shared window on Windows ("the game's place", plan, step 0).

    **IT COVERS THE WHOLE SCREEN OF THIS COMPUTER FOR SOME MINUTES. RUN IT ONLY WHEN THE OWNER HAS SAID WHEN.**
    Nobody may work or play at the computer meanwhile. The game must be closed.

    .venv\\Scripts\\python tests\\platform_contract\\measure_browser_picture.py --the-owner-said-now

The overlay lays a browser's picture of the game's window on the window's visible frame (leafpeek/host/placing.py). That Chrome pictures just that rectangle was
assumed and never measured. This shares a stand-in window (standin_window.py) three times with each browser: in a window, in a window that lies partly outside the
screen, and without a border over the whole screen. For each it prints one row: the frame and the inside as LeafPeek measures them, the picture's size, and where
in the picture the inside begins.

It fits when each side of the picture differs by at most 2 pixels from the frame, and the inside begins where frame and inside say. The browser is one of its own,
with an empty profile folder that is deleted afterwards, and it is never the owner's. It opens this computer's pages alone. No input is sent to anything: the
button on the page is pressed through the browser's own debugging port, by measure_browser_picture.mjs, which needs Node 24.

It does not change the screen's scaling. Run it once at each: 100 %, 125 % and, where the monitor allows it, 150 %. Then put the scaling back."""

from __future__ import annotations

import argparse
import json
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1]), str(HERE.parents[1] / "tools")]

NEAR = 2  # pixels, as in leafpeek/host/placing.py
LIMIT = 60.0  # seconds for one browser and one window


def verdict(frame: list[int], inside: list[int], picture: list[int], begins: list[int] | None) -> str:
    """What the numbers mean. Rectangles are left, top, width, height; `begins` is where the inside begins in the picture."""
    wrong = []
    if any(abs(picture[side] - frame[2 + side]) > NEAR for side in (0, 1)):
        wrong.append(f"the picture is {picture[0] - frame[2]:+d} wide and {picture[1] - frame[3]:+d} high beside the frame")
    expected = [inside[0] - frame[0], inside[1] - frame[1]]
    if begins != expected:
        wrong.append(f"the inside begins at {begins}, and not at {expected}")
    return "; ".join(wrong) or "fits"


def outside_place(monitors: list[tuple[int, int, int, int]], width: int, height: int) -> tuple[int, int] | None:
    """A top-left corner that leaves about a third of a window of this size outside every monitor, or None. The first monitor is taken that has a free side."""
    for x, y, wide, high in monitors:
        for place in ((x + wide - width * 2 // 3, y + 80), (x + 80, y + high - height * 2 // 3), (x - width // 3, y + 80)):
            covered = sum(max(0, min(place[0] + width, a + w) - max(place[0], a)) * max(0, min(place[1] + height, b + h) - max(place[1], b)) for a, b, w, h in monitors)
            if covered < width * height * 0.75:
                return place
    return None


def measured(standin, browser: Path) -> dict:
    """What the browser pictures of the stand-in, which changes all the while: Windows gives a new picture only then."""
    with tempfile.TemporaryDirectory(prefix="leafpeek-measure-", ignore_cleanup_errors=True) as profile:
        helper = subprocess.Popen(["node", str(HERE / "measure_browser_picture.mjs"), str(browser), profile, "LeafPeek stand-in"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        answers: queue.SimpleQueue[str] = queue.SimpleQueue()
        listening = threading.Thread(target=lambda: answers.put(helper.stdout.read().strip()), daemon=True)  # it says one thing, at its end
        listening.start()
        said, end = None, time.monotonic() + LIMIT
        try:
            while said is None:
                standin.ask("blink")
                try:
                    said = answers.get(timeout=0.1)
                except queue.Empty:
                    if time.monotonic() > end:
                        raise RuntimeError(f"{browser.name} gave no picture within {LIMIT:g} seconds") from None
        finally:
            helper.kill()
        try:
            return json.loads(said.splitlines()[-1])
        except (IndexError, ValueError):
            raise RuntimeError(f"{browser.name}: {said or 'it said nothing'}") from None


def rows(browser: Path):
    """One row for each form of the window."""
    import ctypes

    from test_win_overlay import StandIn, monitors

    standin = StandIn()
    try:
        scaling = round(ctypes.WinDLL("user32").GetDpiForWindow(ctypes.c_void_p(standin.main)) / 96 * 100)
        for form in ("in a window", "partly outside the screen", "without a border"):
            if form == "partly outside the screen":
                frame = standin.refreshed().frame
                place = outside_place(monitors(), int(frame.width), int(frame.height))
                answer = "no free side" if place is None else standin.ask(f"move {place[0]} {place[1]}")
                if answer != "ok":
                    yield browser.stem, scaling, form, f"not measured: {answer}"
                    continue
            elif form == "without a border":
                assert standin.ask("borderless") == "ok"
            seen = standin.finder.look(standin.main)
            frame, inside = ([int(v) for v in (r.x, r.y, r.width, r.height)] for r in (seen.frame, seen.inside))
            try:
                found = measured(standin, browser)
            except RuntimeError as error:
                yield browser.stem, scaling, form, f"not measured: {error}"
                continue
            yield (browser.stem, scaling, form, frame, inside, found["first"], found["last"], found["begins"], found["surface"],
                   verdict(frame, inside, found["last"], found["begins"]))
    finally:
        standin.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description="Measures what Chrome and Edge picture of a shared window on Windows. It covers the whole screen for some minutes.")
    parser.add_argument("--the-owner-said-now", action="store_true", help="the owner has said that the computer's screen may be covered now")
    given = parser.parse_args()
    if sys.platform != "win32":
        print("This measures on Windows only.", file=sys.stderr)
        return 1
    if not given.the_owner_said_now:
        print("This covers the whole screen for some minutes. Ask the owner when it may run, then add --the-owner-said-now.", file=sys.stderr)
        return 1
    from test_win_overlay import game_is_open

    from browser_reading import chromium
    from leafpeek import platform

    if game_is_open():
        print("The game is open. Close it first: nothing here may run beside it.", file=sys.stderr)
        return 1
    platform.prepare_process()  # every size in physical pixels
    print("| Browser | Scaling | Window | Frame | Inside | First picture | Last picture | The inside begins | Kind | Result |\n|---|---|---|---|---|---|---|---|---|---|")
    for browser in (path for path in chromium._installed() if path.is_file()):
        for row in rows(browser):
            print("| " + " | ".join(str(cell) for cell in row) + " |", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
