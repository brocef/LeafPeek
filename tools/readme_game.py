"""The README's pictures of the overlay on the real game (docs/screenshots/README.md). `tools/readme_pictures.py` makes them; this file says from what.

THE EXCEPTION. Whole pictures of the game never enter the repository, since they show other players' names and chat (docs/design.md, section 14.5). On 2026-12-26 the
owner allowed one exception, for the finished pictures of the README alone: they may show the real game under the overlay, with every name and all chat covered.

HOW A PICTURE IS MADE. A real host reads pictures of the game that the owner stored in the data folder. Before it reads them, the names that LeafPeek itself would show (the
seller's and the player's own) are replaced by invented ones. The prices of the market before that are invented too. Then the last picture is covered, and only then is the real
overlay drawn on it, at its true place.

NAMES. Every box in `cover` is filled with black, not blurred: a blur can be undone. The boxes are listed by hand for each picture, from a look at the whole picture, since a
search could miss one. They cover the names under figures and over shops, guilds, chat balloons, shop titles, the chat window and its input line, the player's own name, and
lists of players. What stands outside `part` is cut off and never saved. Who changes a scene looks at the finished picture at full size, and has somebody else look too.

The stored pictures are only read, and never copied. Without them this says so and stops."""

from __future__ import annotations

import random
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from leafpeek.builtin import player_shop, status_bar
from leafpeek.extend import PanelPlace
from leafpeek.frames.data import data_folder

Box = tuple[int, int, int, int]  # left, top, right and bottom, in the game's pixels

OWNER, SELLER, TITLE = "YourName", "ShopSeven", "Made-up wares"  # what the host reads in the place of the real names
SHOP_AT = (422, 152)  # where the open shop's window stands in these pictures, as the player-shop reader gives it
HUNT_EXP, HUNT_NEEDS = 283_428, 324_251  # what the status bar shows in the hunt's picture, and what level 41 needs
# An invented hunt that ends at that picture: the message of one moment, and the EXP in it. One moment follows the other every 6 seconds.
HUNT = (("You received EXP (+92)", 92), ("You have gained mesos (+87)", 0), ("You received EXP (+92)", 92), ("Leather x1 earned. (Etc)", 0), ("You received EXP (+138)", 138),
        ("Firewood x1 earned. (Etc)", 0), ("You received EXP (+92)", 92), ("You have gained mesos (+112)", 0))
MOMENTS = 140


@dataclass(frozen=True)
class Read:
    """Pictures `first` to `last` of a recording, each `every`th, with `seconds` on the host's clock between two."""

    first: int
    last: int
    every: int = 1
    seconds: float = 0.25


@dataclass(frozen=True)
class Scene:
    recording: str  # its folder in the data folder's `recordings`
    reads: tuple[Read, ...]  # the last picture of the last one is the picture shown
    cover: tuple[Box, ...]  # in the picture shown
    part: Box  # what the README's picture keeps of it
    shop: bool = False  # whether a player's shop is open, whose seller gets an invented name
    hunt: bool = False  # whether the invented hunt comes before the picture shown
    settings: str = ""  # the plugin at which the overlay's settings window is open
    hidden: tuple[str, ...] = ()  # plugins that the player does not show on the game
    placed: tuple[tuple[str, tuple[int, int]], ...] = ()  # where the player dragged a plugin's card


def _file(scene: Scene, number: int) -> Path:
    return data_folder(make=False) / "recordings" / scene.recording / "frames" / f"{number:06d}.png"


def missing(scene: Scene) -> str:
    """Why this scene cannot be made on this computer; "" when it can."""
    for read in scene.reads:
        for number in (read.first, read.last):
            if not _file(scene, number).is_file():
                return (f"The stored picture {_file(scene, number)} is not on this computer. The README's pictures of the game can be made only where the owner's recordings are; "
                        "they never enter the repository.")
    return ""


def _picture(scene: Scene, number: int) -> np.ndarray:
    pixels = cv2.imread(str(_file(scene, number)))
    if pixels is None:
        raise SystemExit(missing(scene) or f"{_file(scene, number)} cannot be read.")
    return pixels


def frames(scene: Scene) -> Iterator[tuple[np.ndarray, float]]:
    """What the host reads: each picture with the invented names in it, and the seconds since the one before."""
    for read in scene.reads:
        for number in range(read.first, read.last + 1, read.every):
            pixels = _picture(scene, number)
            rename(pixels, scene.shop)
            yield pixels, read.seconds


def hunt(scene: Scene) -> Iterator[tuple[np.ndarray, float]]:
    """The invented hunt: the picture shown, with other EXP on its status bar and one message at a time."""
    from test_gain_messages import write
    from test_status_bar import FRAME

    from leafpeek.builtin.gain_messages import GainMessages

    kept = next(frames(scene))[0]
    bar, lines = status_bar.StatusBar().locate(kept), GainMessages().locate(kept)

    def at(exp: int, message: str = "") -> np.ndarray:
        pixels = kept.copy()
        area = status_bar.StatusBar.areas["exp"]
        text = pixels[bar.y + area.y:bar.y + area.y + area.height, bar.x + area.x:bar.x + area.x + area.width]
        text[1:-1, :FRAME] = text[1:-1, FRAME - 1:FRAME]
        text[status_bar._numbers().draw(f"{exp:,}[{100 * exp / HUNT_NEEDS:.2f}%]", 200, start=3)[:, :text.shape[1]]] = 255
        area = GainMessages.areas["lines"]
        part = pixels[lines.y + area.y:lines.y + area.y + area.height, lines.x + area.x:lines.x + area.x + area.width]
        part[:] = 60  # without the messages of the real picture
        if message:
            part[:] = write(part, 0, message)
        return pixels

    exp = HUNT_EXP - sum(HUNT[n % len(HUNT)][1] for n in range(MOMENTS))
    yield at(exp), 2
    for n in range(MOMENTS):
        message, gained = HUNT[n % len(HUNT)]
        exp += gained
        for _ in range(2):
            yield at(exp, message), 2
        yield at(exp), 2


def covered(scene: Scene) -> np.ndarray:
    """The picture shown, with every box black. It is never given out without them."""
    pixels = _picture(scene, scene.reads[-1].last)
    for left, top, right, bottom in scene.cover:
        pixels[top:bottom, left:right] = 0
    return pixels


def rename(pixels: np.ndarray, shop: bool) -> None:
    """Writes the invented names where the readers look for the player's own and, with `shop`, for the seller's and the shop's title."""
    from test_player_shop_browser import font, write

    place, area = status_bar.StatusBar().locate(pixels), status_bar.StatusBar.areas["name"]
    if isinstance(place, PanelPlace):  # else the reader finds no bar either, and reads no name
        name = pixels[place.y + area.y:place.y + area.y + area.height, place.x + area.x:place.x + area.x + area.width]
        name[:] = np.array(status_bar.BEHIND["name"], np.uint8)[:, None]
        name[status_bar._names().draw(OWNER, name.shape[1], start=4)] = 255
    if shop:
        window = pixels[SHOP_AT[1]:, SHOP_AT[0]:]
        top, left, width = player_shop.TITLE
        window[top - 4:top + 15, left - 1:left + width] = 255
        write(window, TITLE, top, left, (0, 0, 0), width, player_shop.TITLE_PEN)
        top, left, width = player_shop.SELLER
        window[top:top + player_shop.LINE, left:left + width] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
        write(window, SELLER, top, left, (255, 255, 255), width, (width - font().advance(SELLER)) // 2)


# What the invented market of these pictures knows: an item, what it usually goes for, and in how many shops it was sold.
KNOWN = (("Moon Rock", 41_000, 6), ("Black Crystal", 9_800, 7), ("Diamond", 3_300, 5), ("Drake's Blood", 3_450, 4), ("Dragon Skin", 1_050, 8), ("Mystery Hair Coupon", 262_000, 5),
         ("Cape LUK Scroll: Lesser", 95_000, 4), ("Cape LUK Scroll: Intermediate", 640_000, 5), ("Cape LUK Scroll: Greater", 210_000, 4))
# Equipment that was held under the mouse in those shops: what a scroll added to its stats, the enhancements left, the price, and in how many shops it was sold.
PIECES = (("Black Napoleon", {}, 5, 340_000, 4), ("Black Napoleon", {"LUK": 8}, 0, 5_300_000, 4), ("Shinkita", {}, 7, 8_100_000, 3), ("Dark Cleave", {}, 5, 900_000, 3))
SELLERS = ("ShopOne", "ShopTwo", "ShopThree", "ShopFour", "ShopFive", "ShopSix", "ShopEight", "ShopNine")


def market(file: Path) -> None:
    """The invented shops of the last week, each seen once with things for sale and sold."""
    from test_market_groups import check
    from test_market_page import visited

    from leafpeek.plugins.market_analyzer.store import Store
    from leafpeek.plugins.market_analyzer.visits import Row, Visit

    file.parent.mkdir(parents=True)
    store, chance, now = Store(file), random.Random(7), time.time()
    for n, seller in enumerate(SELLERS):
        when, rows = now - (n * 0.8 + 0.2) * 86400, []
        for name, usual, shops in KNOWN:
            if (n + len(name)) % len(SELLERS) < shops:
                rows += [(name, int(round(usual * chance.uniform(0.95, 1.06), -1)), {"count": 0 if sold else chance.randint(1, 40), "sold": sold}) for sold in (True, False)]
        visited(store, seller, when, *rows, title=TITLE, channel=chance.randint(1, 9))
    for n, (name, added, left, usual, shops) in enumerate(PIECES):
        for seller in SELLERS[:shops]:
            when = now - (n + SELLERS.index(seller) * 0.7 + 0.1) * 86400
            visit = Visit(seller, TITLE, None, 4, "Free Market <1>", when, when)
            for sold in (True, False):
                price = int(round(usual * chance.uniform(0.96, 1.05), -3)) + (0 if sold else 1_000)
                visit.rows[Row(name, None, "Equip", price, 1, 0 if sold else 1, sold)] += 1
                visit.checks._held.append(check(name, left, sold=sold, read=when, price=price, **added))
            store.write(visit, True, [], {})
    store.close()


MARKET, TRACKER = "market_analyzer", "progression_tracker"
WINDOW = ((436, 158, 932, 177), (435, 286, 520, 301), (663, 286, 749, 301))  # an open shop's title, its seller and the player's own name

SCENES = {
    # A shop that sells for more and for less than the market.
    "overlay": Scene("capture-20261208-123008", (Read(1, 1),), (
        (206, 2, 312, 34), (361, 0, 467, 27), (493, 0, 600, 27), (626, 0, 735, 27), (776, 3, 881, 34), (901, 0, 950, 27),  # shops' names and balloons, from the left
        (226, 129, 300, 147), (372, 129, 444, 147), (505, 129, 588, 147), (653, 129, 709, 147), (808, 129, 852, 147), (934, 129, 950, 147),  # the names under those
        (160, 210, 268, 244), (300, 210, 409, 244), (196, 339, 235, 356), (317, 339, 392, 356),
        (136, 443, 242, 478), (262, 451, 369, 483), (391, 443, 422, 478),
        *WINDOW, (660, 313, 806, 332)), (0, 0, 950, 570), shop=True),
    # The mouse on a scrolled cape.
    "overlay-equipment": Scene("four-page-shop-2026-12-25", (Read(230, 262),), (
        (660, 313, 822, 358), (648, 580, 748, 601), (654, 602, 710, 620), (801, 579, 846, 597)), (423, 304, 964, 694), shop=True),
    # The pointer on the name in an item's description, which stands there with its maker's name above it.
    "overlay-unread": Scene("four-page-shop-2026-12-25", (Read(230, 268),), (
        (192, 0, 300, 27), (330, 0, 438, 27), (478, 2, 587, 34), (622, 0, 729, 27), (746, 0, 853, 27), (874, 0, 950, 27),
        (219, 129, 273, 147), (357, 129, 414, 147), (505, 129, 563, 147), (632, 129, 718, 147), (783, 129, 815, 147), (912, 128, 947, 148),
        (200, 147, 276, 166), (505, 148, 950, 152), (148, 203, 257, 238), (271, 203, 380, 238), (390, 210, 422, 241),
        (182, 339, 224, 356), (154, 356, 235, 377), (300, 339, 352, 356), (408, 350, 422, 374),
        (131, 452, 237, 483), (251, 444, 360, 480), (377, 444, 422, 480), *WINDOW, (660, 313, 822, 358), (696, 524, 786, 543)), (0, 0, 950, 570), shop=True),
    # A hunt, with the Tracker's card dragged below the minimap.
    "overlay-tracker": Scene("gains-bright", (Read(259, 259),), ((664, 579, 750, 598),), (0, 0, 1010, 612), hunt=True, hidden=(MARKET,), placed=((TRACKER, (8, 200)),)),
    # The overlay's own settings.
    "overlay-settings": Scene("auto-new-level-digit-20261211-113610", (Read(1, 1),), ((846, 546, 918, 566),), (0, 0, 940, 600), settings=MARKET,
                              placed=((MARKET, (505, 44)), (TRACKER, (505, 110)))),
}
