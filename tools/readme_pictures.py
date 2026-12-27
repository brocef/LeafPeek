"""Makes the README's pictures of LeafPeek (docs/screenshots/README.md).

    python tools/readme_pictures.py              every picture that the README shows
    python tools/readme_pictures.py overlay      only this one

A real host reads pictures with LeafPeek's own plugins, and the real web page and the real overlay show what was read. Nothing is captured from a screen, and no window is opened.
There are two kinds:

- **Pictures of the web page.** Everything in them is invented: the shops, their sellers, the prices, the character. The host reads a game window that is made here. It holds
  small pieces of the game's own drawing, which the readers look for, so it is only read and never saved.
- **Pictures of the overlay on the real game.** The host reads pictures that the owner stored, and the overlay is drawn on them. The owner allowed this on 2026-12-26 for the
  README's pictures alone; `tools/readme_game.py` says from which pictures they are made and what is covered in each. The prices that LeafPeek compares with are invented.

THE NAMES. No name of a real player may ever be readable in a picture: no seller, character, guild, shop title or chat. Invented names say that they are invented (ShopOne,
YourName). In a picture of the real game every name and all chat is covered with full black before the picture is saved. A blur is not enough, since it can be undone.

It needs the `dev` extra, whose tests draw the made window, and a Chromium, Chrome or Edge for the web page. The overlay's pictures need a Mac and the owner's recordings."""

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
from leafpeek.builtin import status_bar  # noqa: E402
from leafpeek.builtin.gain_messages import GainMessages  # noqa: E402
from leafpeek.engine.inputs import PushInput  # noqa: E402
from leafpeek.host.driven import DrivenHost  # noqa: E402
from leafpeek.host.own_controls import OwnControls  # noqa: E402
from leafpeek.host.screen import Screen  # noqa: E402
from leafpeek.host.targets import LocalTargets  # noqa: E402
from leafpeek.host.web_page import address, serve  # noqa: E402
from leafpeek.overlay import Button, Dialog, ScrollArea  # noqa: E402
from leafpeek.plugins.market_analyzer.store import Store  # noqa: E402
import readme_game  # noqa: E402
from readme_game import Scene  # noqa: E402

TO = TREE / "docs" / "screenshots"
LARGEST, LARGEST_OF_THE_GAME = 300_000, 900_000  # bytes of one picture: the game's drawing holds far more than a web page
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
    """A host that has read pictures of the game, and its web page. While it reads, the clock is this program's own, so that minutes take seconds. It ends at about the real time."""

    def __init__(self, folder: Path, records: Callable[[Path], None], seconds: float) -> None:
        """`records` writes the invented market; `seconds` is how long the pictures take on the host's clock."""
        records(folder / "plugin-data" / "market_analyzer" / "scans.sqlite3")
        self._clock = time.monotonic() - seconds
        with mock.patch("leafpeek.host.host.time", mock.Mock(wraps=time, monotonic=lambda: self._clock)):
            self._frames = PushInput(clock=lambda: self._clock, most_waiting=1, pictures_from="mac")
            self.host = DrivenHost(self._frames, folder)
            self.host.start()
            try:
                with extend._reading_as(False, "crossover"):  # the pictures have a Mac's letters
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

    def _begin_session(self, pixels: np.ndarray) -> None:
        self.host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        self._read(pixels)
        self.host.send({"type": "click", "plugin": "progression_tracker", "id": "Not now"})

    def search(self, item: str) -> None:
        """Types an item into the Market Analyzer's search; "" ends the search."""
        self.host.send({"type": "input", "plugin": "market_analyzer", "id": "search", "text": item})
        self.host.step()

    def _play(self) -> None:
        raise NotImplementedError

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.host.stop()


class Made(Shown):
    """It has read the made windows: a hunt, and then a shop."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder, fill, MOMENTS * 6 + 60)

    def _play(self) -> None:
        exp = EXP
        self._read(window(exp), 3)
        self._begin_session(window(exp))
        for n in range(MOMENTS):
            message, gained = HUNT[n % len(HUNT)]
            exp += gained
            self._read(window(exp, message), 2)
            self._read(window(exp))
        self._read(window(exp, shop=True), 24, 0.25)  # for long enough that the page says how many pictures are read each second


class Played(Shown):
    """It has read the stored pictures of the real game that a scene names, with invented names in them."""

    def __init__(self, folder: Path, scene: Scene) -> None:
        self._scene = scene
        super().__init__(folder, readme_game.market, readme_game.MOMENTS * 6 + 30 if scene.hunt else 30)

    def _play(self) -> None:
        if self._scene.hunt:
            for n, (pixels, seconds) in enumerate(readme_game.hunt(self._scene)):
                self._read(pixels, seconds=seconds)
                if n == 0:
                    self._begin_session(pixels)
        else:
            for pixels, seconds in readme_game.frames(self._scene):
                self._read(pixels, seconds=seconds)
        self._read(pixels, 8, 0.25)  # the last one stands for two seconds, so that all that waits a moment is there


def largest(name: str) -> int:
    return LARGEST_OF_THE_GAME if name in readme_game.SCENES else LARGEST


def save(file: Path, pixels: np.ndarray) -> None:
    """Writes the picture alone: the file holds no name, path or date."""
    _, packed = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    if len(packed) > largest(file.stem):
        raise SystemExit(f"{file.name} would have {len(packed):,} bytes, more than {largest(file.stem):,}: show less in it.")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(packed.tobytes())
    print(f"{file.name}: {pixels.shape[1]} x {pixels.shape[0]}, {len(packed):,} bytes")


Picture = Callable[[Shown], np.ndarray]


def page(route: str, size: tuple[int, int], item: str = "", part: readme_game.Box | None = None) -> Picture:
    """Makes a picture of the web page at `route`, as large as a browser's window of this size, in a browser without a window. `item` is what the player searched in the
    Market Analyzer, and `part` what the picture keeps of the page, in the page's pixels."""

    def make(shown: Shown) -> np.ndarray:
        program = chromium.program()
        if program is None:
            raise SystemExit("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
        shown.search(item)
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
            left, top, right, bottom = part or (0, 0, *size)
            return cv2.imread(str(file))[top * FINE:bottom * FINE, left * FINE:right * FINE]

    return make


def laid(under: np.ndarray, drawn: np.ndarray, x: float = 0, y: float = 0) -> None:
    """Lays what a canvas drew (its colours are already times their opacity) over the picture, with its corner at (x, y)."""
    left, top = round(x), round(y)
    part = under[top:top + drawn.shape[0], left:left + drawn.shape[1]]
    drawn = drawn[:part.shape[0], :part.shape[1]].astype(float)
    part[:] = np.clip(np.floor(drawn[..., :3] + part * (1 - drawn[..., 3:] / 255) + 0.5), 0, 255).astype(np.uint8)


def settings_window(dialog: Dialog, under: np.ndarray) -> None:
    """Draws the overlay's settings window on the picture, with the Mac overlay's own views, which are windows of their own on the game."""
    import AppKit
    from leafpeek.platform.mac import overlay as mac

    def view(kind: type, shape: Dialog | Button, **given: object) -> None:
        width, height = round(shape.width * FINE), round(shape.height * FINE)
        one = kind.alloc().initWithFrame_(((0, 0), (width, height)))
        one.scale = FINE
        for name, value in given.items():
            setattr(one, name, value)
        bitmap = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
            None, width, height, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
        one.cacheDisplayInRect_toBitmapImageRep_(one.bounds(), bitmap)
        rows = np.frombuffer(bytes(bitmap.bitmapData()), np.uint8).reshape(height, bitmap.bytesPerRow())[:, :width * 4].reshape(height, width, 4)
        laid(under, rows[..., [2, 1, 0, 3]], shape.x * FINE, shape.y * FINE)

    view(mac.DialogView, dialog, dialog=dialog)
    for button in dialog.contents:
        if isinstance(button, Button):
            view(mac.ButtonView, button, button=button)


def on_the_game(name: str) -> Picture:
    """Makes a picture of the overlay on the real game, from the scene of this name. The overlay is drawn into memory, without a window."""

    def make(shown: Shown) -> np.ndarray:
        from leafpeek import platform

        scene, canvas, now = readme_game.SCENES[name], platform.drawing_in_memory(), [0.0]
        if canvas is None:
            raise SystemExit("The overlay's pictures can be made only on a Mac or on Windows, and the one of its settings only on a Mac.")
        targets = LocalTargets(shown.host, "http://127.0.0.1:8770")  # as `leafpeek run --overlay` has it
        screen = Screen(lambda message: None, None, lambda: None, targets=targets, clock=lambda: now[0])
        screen.measure = lambda text, points, face="mono", weight=500: canvas.text_widths([(text, face, weight, points)])[0]
        for plugin in scene.hidden:
            screen._show(plugin, None, False)
        screen._own.places["x".join(map(str, shown.view["picture"]))] = dict(scene.placed)
        for n in range(80):  # the overlay's cards come to rest within a few seconds
            if n == 60 and scene.settings:
                screen._window.open_at(scene.settings)
            shapes = screen.shapes(shown.view)
            now[0] += 0.1
        game = readme_game.covered(scene)
        under = cv2.resize(game, None, fx=FINE, fy=FINE, interpolation=cv2.INTER_NEAREST)
        flat = [one for shape in shapes if not isinstance(shape, (Dialog, ScrollArea)) for one in ((shape.drawn or ()) if isinstance(shape, Button) else (shape,))]
        laid(under, canvas.sample_picture(flat, (under.shape[1], under.shape[0]), FINE))
        for shape in shapes:
            if isinstance(shape, Dialog):
                settings_window(shape, under)
        left, top, right, bottom = (FINE * edge for edge in scene.part)
        return under[top:bottom, left:right]

    return make


# Every picture that can be made, and how. A page that has changed needs only its name on the command line.
PICTURES = {
    "market-analyzer": page("plugin/market_analyzer", (1120, 867)),
    "overview": page("overview", (1200, 812)),  # from this width on the plugins' cards stand side by side, and here their second row ends
    "item-history": page("plugin/market_analyzer", (1440, 2600), item="Mithril Ore", part=(264, 824, 1412, 1670)),
    **{name: on_the_game(name) for name in readme_game.SCENES},
}
IN_README = ("overlay", "overlay-equipment", "overlay-unread", "overlay-tracker", "overlay-settings", "overview", "market-analyzer", "item-history")  # made when none is named


def main() -> None:
    parser = argparse.ArgumentParser(description="Makes the README's pictures.")
    parser.add_argument("pictures", nargs="*", metavar="PICTURE", help=f"which ones: {', '.join(PICTURES)}; without any, {', '.join(IN_README)}, which the README shows")
    parser.add_argument("--to", type=Path, default=TO, metavar="FOLDER", help="where to write them, to look at them first; else docs/screenshots")
    given = parser.parse_args()
    chosen = given.pictures
    if wrong := [name for name in chosen if name not in PICTURES]:
        parser.error(f"there is no picture {wrong[0]}: there are {', '.join(PICTURES)}")
    os.environ["TZ"] = "UTC"  # for the times on the pages, in the browser too
    chosen = chosen or list(IN_README)
    for name in chosen:
        if why := name in readme_game.SCENES and readme_game.missing(readme_game.SCENES[name]):
            raise SystemExit(why)
    for scene in dict.fromkeys(readme_game.SCENES.get(name) for name in chosen):  # each one's host; None for the made windows, which all other pictures share
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            shown = Made(Path(folder)) if scene is None else Played(Path(folder), scene)
            try:
                for name in chosen:
                    if readme_game.SCENES.get(name) == scene:
                        save(given.to / f"{name}.png", PICTURES[name](shown))
            finally:
                shown.close()


if __name__ == "__main__":
    main()
