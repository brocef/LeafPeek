"""The button "Open Store" of the player's own shop (`player_shop.PlayerShop.own_open`; work item
2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open), laid into made windows with no name in them."""

from __future__ import annotations

import random
from collections import Counter
from itertools import product
from pathlib import Path

import cv2
import pytest

from chrome_like import SENDERS, STARTS, through_browser
from conftest import owner_data_folder
from leafpeek import extend
from leafpeek.builtin import player_shop, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from test_player_shop import _cut_window, _full_names
from test_shop_row_covered import AT, players

FIXTURES = Path(__file__).parent / "fixtures"
CUTS = {**{number: FIXTURES / f"windows/own-shop/open-store-button-{number}.png" for number in (855, 856, 862, 863, 870, 892)},
        "buy": FIXTURES / "player-shop-buttons-buy.png", "buy lit": FIXTURES / "player-shop-buttons-buy-lit.png"}
COIN = FIXTURES / "player-shop-coin.png"
PLACE = (138, 88)  # where the cuts begin in the window
# 855 orange with the hand on the button below, 863 with the hand over its end; 856 lit and 862 pressed; 870 grey, 892 with the hand on it
READS = {855: False, 863: False, 856: None, 862: None, 870: True, 892: True, "buy": None, "buy lit": None}


def shop_with(which, cover=None):
    """A picture with a player's shop that has these buttons. `cover`: the colour that lies over the left 60% of the upper one."""
    pixels, cut = players("Leaf"), cv2.imread(str(CUTS[which]))
    x, y = AT[0] + PLACE[0], AT[1] + PLACE[1]
    pixels[y:y + cut.shape[0], x:x + cut.shape[1]] = cut
    pixels[AT[1] + 129:AT[1] + 153, AT[0] + 107:AT[0] + 131] = cv2.imread(str(COIN))  # with what is around it, as a browser mixes neighbours' colours
    if cover is not None:
        left, top, width, height = player_shop.OPEN_STORE
        pixels[AT[1] + top:AT[1] + top + height, AT[0] + left:AT[0] + left + width * 6 // 10] = cover
    return pixels


def own_open(pixels, browser=False):
    return analyse(pixels, [player_shop.EXTENSION], browser=browser, font_set=extend.font_set())["player_shop"].value.own_open


@pytest.mark.parametrize("which", READS)
def test_the_button_says_whether_the_own_shop_is_open(which):
    """Criterion 1, and "BUY ITEM" of criterion 2."""
    assert own_open(shop_with(which)) is READS[which]


def test_a_shop_without_either_button_says_nothing():
    assert own_open(players("Leaf")) is None


@pytest.mark.parametrize("which", [855, 870])
@pytest.mark.parametrize("cover", [(110, 62, 60), (168, 173, 181), (81, 145, 226)], ids=["description", "the grey's average", "the orange's average"])
def test_a_button_mostly_covered_says_nothing(which, cover):
    """Criterion 2, also as a browser sends it."""
    pixels = shop_with(which, cover)
    assert own_open(pixels) is None
    assert {own_open(through_browser(pixels, *start, noise=1.0, system=system), browser=True) for system, start in product(SENDERS, STARTS)} == {None}


def test_a_window_cut_off_above_the_button_s_end_says_nothing():
    """The picture ends in the middle of the button, which can only be in a window that is read by itself."""
    window = shop_with(870)[AT[1]:AT[1] + 100, AT[0]:]
    assert player_shop._own_open(window) is None


@pytest.mark.parametrize("which", READS)
def test_the_button_reads_from_a_browser_s_picture(which):
    """Criterion 3. Lit and pressed can read as orange there, which is right: the shop is not open yet."""
    pixels = shop_with(which)
    found = {own_open(through_browser(pixels, *start, noise=1.0, system=system), browser=True) for system, start in product(SENDERS, STARTS)}
    assert found <= {False, None} if which in (856, 862) else found == {READS[which]}


@pytest.mark.owner_data
@pytest.mark.parametrize("name, expected", [("m0-p2-1366-sharp-2026-12-03", True), ("four-page-shop-2026-12-25", None)])
def test_the_owner_s_recordings(name, expected):
    """Criterion 4: the own shop, open, and another player's."""
    frames = sorted((data.recording_path(name) / "frames").glob("*.png"))
    if not frames:
        pytest.skip("needs the owner's recordings of player shops")
    found = [analyse(cv2.imread(str(path)), [player_shop.EXTENSION])["player_shop"].value for path in frames]
    said = [shop.own_open for shop in found if shop is not None]
    assert said and set(said) == {expected}


@pytest.mark.owner_data
def test_the_opening_that_was_recorded():
    """Criterion 19: the key moments of the recording that the cuts are from, on the Windows computer. Their pictures keep the whole recording's
    numbers. `-s` shows the counts."""
    frames = sorted(data.recording_path("own-shop-1-opened-empty").parent.glob("own-shop-[1-8]-*/frames/*.png"), key=lambda path: path.stem)
    if not frames:
        pytest.skip("needs the owner's recording of a shop's opening, on the Windows computer")
    said = {"stocking": Counter(), "opening": Counter(), "open": Counter()}
    for path in frames:
        number = int(path.stem)
        shop = analyse(cv2.imread(str(path)), [player_shop.EXTENSION], font_set="windows")["player_shop"].value if number >= 165 else None
        if shop is not None:
            said["stocking" if number <= 855 else "opening" if number < 870 else "open"][shop.own_open] += 1
    print({when: dict(found) for when, found in said.items()})
    for when, right in (("stocking", False), ("open", True)):
        assert said[when][not right] == 0 and said[when][right] >= 0.9 * said[when].total() > 0


SHARED = owner_data_folder(data.leafpeek_folder()) / "browser-check/player-shops-20261219-123426"  # Chrome 159 on Windows


@pytest.mark.owner_data
@pytest.mark.skipif(not (SHARED / "400.png").exists(), reason="needs the owner's pictures from Chrome on Windows of 2026-12-19")
def test_the_own_shop_shared_by_a_real_browser():
    """The player's own shop while it is stocked, and once open."""
    extensions = [status_bar.EXTENSION, player_shop.EXTENSION]  # the status bar tells that the interface is doubled
    found = {number: analyse(cv2.imread(str(SHARED / f"{number:03}.png")), extensions, browser=True, font_set="windows")["player_shop"].value
             for number in (*range(240, 400, 8), 399, 400)}
    assert {number: shop and shop.own_open for number, shop in found.items()} == {**dict.fromkeys(found, False), 400: True}


@pytest.mark.parametrize("which", [855, 870, "buy"])
def test_the_button_reads_beside_a_seller_whose_name_fills_its_box(which):
    """A name of 12 wide letters, which ends in the box's last column, is the player's own as well as any other."""
    name = _full_names(random.Random(5), "D", "k", 1)[0]
    window, cut = _cut_window(name, (player_shop.SELLER[2] - font().advance(name)) // 2), cv2.imread(str(CUTS[which]))
    window[PLACE[1]:PLACE[1] + cut.shape[0], PLACE[0]:PLACE[0] + cut.shape[1]] = cut
    shop = player_shop.read_window(window)
    assert (shop.seller, shop.own_open) == (name, READS[which])
