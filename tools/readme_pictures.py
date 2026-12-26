"""Makes the README's pictures of LeafPeek (docs/screenshots/README.md).

    python tools/readme_pictures.py              every picture that the README shows
    python tools/readme_pictures.py overlay      only this one

Everything in them is invented: the shops, their sellers, the prices, the character. A picture of a game window is made here, a real host reads it with LeafPeek's
own plugins, and the real web page and the real overlay show what was read. Nothing is captured from a screen, and no window is opened.

THE NAMES. No name of a real player may ever be readable in these pictures: no seller, character, shop title or chat. Keep to the invented data, whose names say that they
are invented (ShopOne, YourName). If a picture of a real game window is ever used here, every name and the whole chat has to be covered before it is saved, with a full
block of one colour. A blur is not enough, since it can be undone.

THE GAME'S ART. The made game window holds small pieces of the game's own drawing, which the readers look for. It is only read, and never saved. Under the overlay's picture lies
a plain sketch of a shop in its place, drawn like the overlay itself.

It needs the `dev` extra, whose tests draw the made window, and a Chromium, Chrome or Edge. The overlay's picture needs a Mac or Windows."""

from __future__ import annotations

import argparse
import os
import random
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from unittest import mock

TREE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TREE / "tests"), str(TREE), str(TREE / "tools")]  # `conftest` is that of the tests

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from browser_reading import chromium  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import player_shop, status_bar  # noqa: E402
from leafpeek.builtin.gain_messages import GainMessages  # noqa: E402
from leafpeek.engine.inputs import PushInput  # noqa: E402
from leafpeek.host.driven import DrivenHost  # noqa: E402
from leafpeek.host.own_controls import OwnControls  # noqa: E402
from leafpeek.host.screen import Screen  # noqa: E402
from leafpeek.host.web_page import address, serve  # noqa: E402
from leafpeek.overlay import Button, RoundedBox, ScrollArea, Text  # noqa: E402
from leafpeek.plugins.market_analyzer.main import CHAT  # noqa: E402
from leafpeek.plugins.market_analyzer.store import Store  # noqa: E402

TO = TREE / "docs" / "screenshots"
LARGEST = 300_000  # bytes of one picture
LIMIT = 60  # seconds for the browser to make one
FINE = 2  # pixels of the picture for one of the page

# What is invented.
CHARACTER, JOB, HP, MP = "YourName", "Hunter", "[1200/1500]", "[640/800]"
NEEDED, EXP = 324_260, 101_400  # the EXP that level 41 needs here, and what the character begins with
# What happens in the hunt before the shop is opened: the messages of one moment, and the EXP in them. One moment follows the other every 6 seconds.
HUNT = (("You received EXP (+230)", 230), ("You have gained mesos (+184)", 0), ("Leather x1 earned. (Etc)", 0), ("You received EXP (+230)", 230))
MOMENTS = 60
SELLER, TITLE = "ShopSeven", "Made-up wares"
SELLERS = ("ShopOne", "ShopTwo", "ShopThree", "ShopFour", "ShopFive", "ShopSix", "ShopEight", "ShopNine", "ShopTen")
# What an item usually goes for in the invented market.
USUAL = {"Screw": 1_450, "Drake Skull": 2_300, "Leather": 900, "Mithril Ore": 3_800, "Power Crystal Ore": 21_000, "Dragon Skin": 8_600, "White Potion": 310, "Orange Potion": 160,
         "Garnet Ore": 2_900, "Sapphire Ore": 3_400, "Stiff Feather": 520, "Processed Wood": 750}
# The shop that is open: item, price, how many.
OPEN = (("Mithril Ore", 3_100, 24), ("Drake Skull", 2_290, 60), ("Power Crystal Ore", 26_500, 3), ("Leather", 780, 85), ("Dragon Skin", 8_650, 12), ("Garnet Ore", 3_600, 40))
SIZE, SHOP_AT = (1366, 768), (400, 60)  # the made window, and the open shop's place in it


def bar(exp: int) -> np.ndarray:
    """The made window's status bar, with the invented name, job and numbers in the place of what the test's picture shows."""
    from test_status_bar import exp_on_the_bar

    pixels = exp_on_the_bar(f"{exp:,}[{100 * exp / NEEDED:.2f}%]", "crossover", *SIZE)
    place, areas = status_bar.StatusBar().locate(pixels), status_bar.StatusBar.areas

    def part(name: str) -> np.ndarray:
        spec = areas[name]
        return pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width]

    for name, text in (("name", CHARACTER), ("job", JOB)):
        area = part(name)
        area[:] = np.array(status_bar.BEHIND[name], np.uint8)[:, None]
        area[status_bar._names().draw(text, area.shape[1], start=4)] = 255
    for name, text in (("hp", HP), ("mp", MP)):
        area = part(name)
        area[1:-1] = area[1:-1, 2:3]  # the bar's own colour in each row, beside the first bracket
        area[status_bar._numbers().draw(text, area.shape[1], start=-1)] = 255
    return pixels


def window(exp: int, message: str = "", shop: bool = False) -> np.ndarray:
    """The made game window, with a fresh message of the game, or with the invented shop open."""
    from parts_pictures import paste
    from test_gain_messages import write
    from test_minimap import bar as minimap_title
    from test_player_shop_browser import drawn, row
    from test_shop_row_covered import AT

    pixels = bar(exp)
    paste(pixels, minimap_title("Victoria Road", "Kerning City")[:24, :330], (0, 0))
    if message:
        area, place = GainMessages.areas["lines"], GainMessages().locate(pixels)
        part = pixels[place.y + area.y:place.y + area.y + area.height, place.x + area.x:place.x + area.x + area.width]
        part[:] = write(part, 0, message)
    if shop:
        made = drawn(*(row(name, price, count) for name, price, count in OPEN), title=TITLE, seller=SELLER)
        paste(pixels, made[AT[1]:AT[1] + 400, AT[0]:AT[0] + 512], SHOP_AT)
    return pixels


def fill(file: Path) -> None:
    """Two weeks of the invented market, as the Market Analyzer keeps it."""
    from test_market_page import visited

    file.parent.mkdir(parents=True)
    store, chance, now = Store(file), random.Random(4), time.time()
    for day in range(13, -1, -1):
        for seller in chance.sample(SELLERS, 6):
            rows = []
            for n, name in enumerate(chance.sample(list(USUAL), 5)):
                price = int(round(USUAL[name] * chance.uniform(0.88, 1.14), -1))
                rows.append((name, price, {"category": "Use" if "Potion" in name else "Etc", "count": 0 if n < 2 else chance.randint(1, 90), "sold": n < 2}))
            visited(store, seller, now - day * 86400 - chance.uniform(600, 40_000), *rows, title=TITLE, channel=chance.randint(1, 9))
    store.close()


class Shown:
    """A host that has read the made windows, and its web page."""

    def __init__(self, folder: Path) -> None:
        fill(folder / "plugin-data" / "market_analyzer" / "scans.sqlite3")
        # While the hunt is played the clock is this program's own, so that its minutes take seconds. It ends at about the real time.
        self._clock = time.monotonic() - MOMENTS * 6 - 60
        with mock.patch("leafpeek.host.host.time", mock.Mock(wraps=time, monotonic=lambda: self._clock)):
            self._frames = PushInput(clock=lambda: self._clock, most_waiting=1, pictures_from="mac")
            self.host = DrivenHost(self._frames, folder)
            self.host.start()
            try:
                self._play()
            except BaseException:
                self.host.stop()
                raise
        self.view = self.host.view()
        self.server = serve(self.host, 0, OwnControls("leafpeek run"))  # so that the side bar is that of `leafpeek run`; no program's loop carries anything out

    def _read(self, pixels: np.ndarray, times: int = 1, seconds: float = 2) -> None:
        for _ in range(times):
            self._clock += seconds
            self._frames.submit(pixels)
            self.host.step()

    def _play(self) -> None:
        exp = EXP
        with extend._reading_as(False, "crossover"):  # the made window has a Mac's letters
            self._read(window(exp), 3)
            self.host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
            self._read(window(exp))
            self.host.send({"type": "click", "plugin": "progression_tracker", "id": "Not now"})
            for n in range(MOMENTS):
                message, gained = HUNT[n % len(HUNT)]
                exp += gained
                self._read(window(exp, message), 2)
                self._read(window(exp))
            self._read(window(exp, shop=True), 24, 0.25)  # for long enough that the page says how many pictures are read each second

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.host.stop()


def save(file: Path, pixels: np.ndarray) -> None:
    _, packed = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    if len(packed) > LARGEST:
        raise SystemExit(f"{file.name} would have {len(packed):,} bytes, more than {LARGEST:,}: show less in it.")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(packed.tobytes())
    print(f"{file.name}: {pixels.shape[1]} x {pixels.shape[0]}, {len(packed):,} bytes")


Picture = Callable[[Shown], np.ndarray]


def page(route: str, size: tuple[int, int]) -> Picture:
    """Makes a picture of the web page at `route`, as large as a browser's window of this size, in a browser without a window."""

    def make(shown: Shown) -> np.ndarray:
        program = chromium.program()
        if program is None:
            raise SystemExit("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            file = Path(folder) / "page.png"
            browser = chromium.start(program, Path(folder) / "profile", f"{address(shown.server)}/#/{route}", more=[
                f"--screenshot={file}", f"--window-size={size[0]},{size[1]}", f"--force-device-scale-factor={FINE}", "--hide-scrollbars",
                "--virtual-time-budget=5000"])  # the page's own clock: it has drawn everything long before
            try:
                browser.wait(LIMIT)
            finally:
                browser.kill()
                browser.wait()
            if not file.is_file():
                raise SystemExit(f"The browser made no picture of {route}.")
            return cv2.imread(str(file))

    return make


def sketch() -> list:
    """What stands in for the game under the overlay: a shop's window in plain boxes and letters, at the places where the made window has it."""
    ground, paper, line, ink = "#5b6b72", "#eef1f3", "#c9d3d9", "#2c3a41"
    (x, y), (left, top, width, height) = SHOP_AT, player_shop.ROW_PLACE
    bar_x, bar_y, bar_width, bar_height = player_shop.TRACK
    chat = x + left + width + CHAT - 6  # the labels lie in the game's chat box, beside the list's scroll bar
    shapes = [RoundedBox(0, 0, *SIZE, fill=ground), RoundedBox(x, y, 512, 400, fill=paper, large=6, small=6),
              RoundedBox(x + bar_x + 4, y + top, bar_width - 8, bar_y + bar_height + 12 - top, fill=line, large=3, small=3),
              RoundedBox(x + bar_x + 6, y + bar_y, bar_width - 12, 60, fill="#93a4ad", large=3, small=3),
              RoundedBox(chat, y + top, x + 502 - chat, 236, fill="#ffffff", border=line, large=3, small=3),
              Text(x + 14, y + 14, TITLE, colour=ink, size=13, face="system", weight=600, backed=False),
              Text(x + 14, y + 60, "A sketch in the place of the game", colour=ink, size=11, face="system", weight=400, backed=False),
              Text(x + 14, y + player_shop.SELLER[0] - 2, f"Seller: {SELLER}", colour=ink, size=11, face="system", weight=500, backed=False)]
    for n, (name, price, count) in enumerate(OPEN):
        at = y + top + 40 * n
        shapes += [RoundedBox(x + left, at, width, height, fill=line, large=3, small=3),
                   Text(x + left + 8, at + 3, name, colour=ink, size=11, face="system", weight=600, backed=False),
                   Text(x + left + 8, at + 18, f"{count} for sale, {price:,} mesos each", colour=ink, size=10, face="system", weight=400, backed=False)]
    return shapes


def overlay(size: tuple[int, int]) -> Picture:
    """Makes a picture of the overlay over the sketch, cut to its left upper part of this size. It is drawn into memory, without a window."""

    def make(shown: Shown) -> np.ndarray:
        from leafpeek import platform

        canvas, now = platform.drawing_in_memory(), [0.0]
        if canvas is None:
            raise SystemExit("The overlay's picture can be made only on a Mac or on Windows.")
        screen = Screen(lambda message: None, clock=lambda: now[0])
        screen.measure = lambda text, points, face="mono", weight=500: canvas.text_widths([(text, face, weight, points)])[0]
        for _ in range(60):  # the overlay's cards come to rest within a few seconds
            shapes = screen.shapes(shown.view)
            now[0] += 0.1
        flat = [one for shape in shapes if not isinstance(shape, ScrollArea) for one in ((shape.drawn or ()) if isinstance(shape, Button) else (shape,))]
        drawn = canvas.sample_picture([*sketch(), *flat], (SIZE[0] * FINE, SIZE[1] * FINE), FINE)
        return drawn[:size[1] * FINE, :size[0] * FINE, :3]

    return make


# Every picture that can be made, and how. A page that has changed needs only its name on the command line.
PICTURES = {
    "market-analyzer": page("plugin/market_analyzer", (1120, 867)),
    "overview": page("overview", (1200, 812)),  # from this width on the plugins' cards stand side by side, and here their second row ends
    "overlay": overlay((960, 480)),
}
IN_README = ("overlay", "overview", "market-analyzer")  # made when none is named


def main() -> None:
    parser = argparse.ArgumentParser(description="Makes the README's pictures, from invented data.")
    parser.add_argument("pictures", nargs="*", metavar="PICTURE", help=f"which ones: {', '.join(PICTURES)}; without any, {', '.join(IN_README)}, which the README shows")
    parser.add_argument("--to", type=Path, default=TO, metavar="FOLDER", help="where to write them, to look at them first; else docs/screenshots")
    given = parser.parse_args()
    chosen = given.pictures
    if wrong := [name for name in chosen if name not in PICTURES]:
        parser.error(f"there is no picture {wrong[0]}: there are {', '.join(PICTURES)}")
    os.environ["TZ"] = "UTC"  # for the times on the pages, in the browser too
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        shown = Shown(Path(folder))
        try:
            for name in chosen or IN_README:
                save(given.to / f"{name}.png", PICTURES[name](shown))
        finally:
            shown.close()


if __name__ == "__main__":
    main()
