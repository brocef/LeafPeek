"""Reading an NPC shop, on made pictures."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

import fakes
from chrome_like import LINED_UP, starts, systems, through_browser
from leafpeek import extend
from leafpeek.builtin import shop as shop_module
from leafpeek.builtin.gain_messages import font
from leafpeek.builtin.shop import EXTENSION, PLAIN, SELECTED, Shop, ShopItem, digits
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.tables import items

INK = (51, 51, 51)
STOCK, OWN = 500, 730
LETTERS = {"mac": "crossover", "windows": "windows"}  # by the system a browser's picture comes from


def empty_shop(width=1366, height=768):
    pixels = np.full((height, width, 3), 90, np.uint8)
    pixels[197:573, 454:915] = PLAIN
    coin = cv2.imread(str(TEMPLATES / "shop.png"))
    pixels[261:261 + coin.shape[0], 795:795 + coin.shape[1]] = coin
    pixels[260:277, 814:902] = 255
    return pixels


def write(pixels, side, row, name, price, behind=PLAIN):
    y = 328 + 40 * row
    pixels[y:y + 11, side:side + 157] = behind
    pixels[y + 18:y + 29, side + 15:side + 157] = behind
    for text, x, top in ((name, side, y), (f"{price:,} Mesos", side + 15, y + 18)):
        ink = font().draw(text.replace("I", "l"), width=400, start=shop_module.ROW_PEN)[:, :side + 157 - x]  # the row ends there
        pixels[top:top + 11, x:x + ink.shape[1]][ink] = INK


def mesos(pixels, text):
    ink = digits().draw(text)
    pixels[264:274, 899 - ink.shape[1] + 1:900][ink] = INK


def item(name, price):
    found = items.named(name)
    return ShopItem(name, price, None, found.id if found else None)


def read(pixels):
    return analyse(pixels, [EXTENSION])["shop"]


def test_items_prices_and_mesos_are_read():
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Red Potion", 50)
    write(pixels, STOCK, 1, "Pure Water", 1120)
    write(pixels, OWN, 0, "Iron Ore", 20, SELECTED[0])
    mesos(pixels, "1,203,456")
    shop = read(pixels).value
    assert shop.stock == (item("Red Potion", 50), item("Pure Water", 1120))
    assert shop.own == (item("Iron Ore", 20),)
    assert [i.id for i in shop.stock + shop.own] == [None, 2022000, 4010001]  # two Red Potions share the name
    assert shop.mesos == 1203456


def test_the_players_rows_are_named_within_the_chosen_tab(monkeypatch):
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Leaf", 11)
    write(pixels, OWN, 0, "Leaf", 11, SELECTED[0])
    monkeypatch.setattr(shop_module, "_own_tab", lambda window: "etc")
    found = read(pixels).value
    assert (found.stock[0].id, found.own[0].id) == (None, 4000011)  # Leaf is also a cash hat; the own side is the Etc tab


@pytest.mark.parametrize("width", [1, 3, 10, 40])
def test_a_covered_row_is_never_read_as_a_shorter_text(width):
    for x in range(STOCK, STOCK + 155 - width, 2):
        pixels = empty_shop()
        write(pixels, STOCK, 0, "Slime Bubble", 18)
        write(pixels, STOCK, 1, "Leaf", 11)
        pixels[325:360, x:x + width] = (255, 255, 255)
        assert read(pixels).value.stock in ((None, item("Leaf", 11)), (item("Slime Bubble", 18), item("Leaf", 11)))


def test_a_selected_row_with_its_darker_edge_is_read():
    pixels = empty_shop()
    write(pixels, OWN, 0, "Leaf", 11, SELECTED[0])
    pixels[328:357, OWN + 155:OWN + 157] = SELECTED[2]
    assert read(pixels).value.own == (item("Leaf", 11),)


def rechargeable(name="Kumbi Throwing Stars", price=1500, cost=" 420", behind=PLAIN, button=(28, 154, 216)):
    """A row with the game's button for recharging. Its price is written over the end of "Mesos"."""
    pixels = empty_shop()
    write(pixels, OWN, 0, name, price, behind)
    write(pixels, OWN, 1, "Leaf", 11)
    pixels[327:341, OWN + 126:OWN + 157] = (187, 179, 169)
    pixels[327:341, OWN + 127:OWN + 155] = 0
    pixels[328:340, OWN + 128:OWN + 154] = button
    ink = font().draw(f"Recharge:{cost}")
    pixels[346:357, OWN + 155 - ink.shape[1]:OWN + 155][ink] = INK
    return pixels


@pytest.mark.parametrize("behind", [PLAIN, SELECTED[0]])
@pytest.mark.parametrize("button", [(28, 154, 216), (0, 162, 242)])
def test_stars_that_can_be_recharged_are_read(behind, button):
    for price in (5, 11, 1000, 1111, 1500):
        assert read(rechargeable(price=price, behind=behind, button=button)).value.own == (item("Kumbi Throwing Stars", price), item("Leaf", 11))


@pytest.mark.parametrize("width", [1, 3, 10, 40])
def test_a_covered_row_with_the_button_is_never_read_wrongly(width):
    for x in range(OWN, OWN + 157 - width, 2):
        pixels = rechargeable()
        pixels[325:360, x:x + width] = (255, 255, 255)
        assert read(pixels).value.own[0] in (None, item("Kumbi Throwing Stars", 1500)), x


# A strip of the row's own colour over the beginning of a line. It cannot be seen, and what is left is a whole text: 500 Mesos of 24,500.

def hidden_start(pixels, side, row, start_of_line, price, behind=PLAIN, shade=0):
    """A strip of the row's colour, or `shade` lighter in each channel, over this beginning of the row's name or price line."""
    x, y = side + 15 * price, 328 + 40 * row + 18 * price
    pixels[y - 2:y + 13, x - 2:x + shop_module.ROW_PEN + font().advance(start_of_line)] = np.array(behind) + shade


def one_side(shop, side):
    return shop.stock if side == STOCK else shop.own


LINES = pytest.mark.parametrize("price, start_of_line", [(False, "Mana "), (True, "24,")], ids=["name", "price"])


@starts
@systems
@pytest.mark.parametrize("side", [STOCK, OWN], ids=["stock", "own"])
@pytest.mark.parametrize("shade", [-20, -2, 0, 2])
@LINES
def test_a_line_whose_beginning_is_hidden_in_a_browser_is_not_read(system, start, side, shade, price, start_of_line):
    pixels = empty_shop()
    with extend._reading_as(True, LETTERS[system]):  # drawn with the letters it is read with
        write(pixels, side, 0, "Mana Elixir", 24500)
        write(pixels, side, 1, "Leaf", 11)
        hidden_start(pixels, side, 0, start_of_line, price, shade=shade)
    shop = analyse(through_browser(pixels, *start, system=system), [EXTENSION], browser=True, font_set=LETTERS[system])["shop"].value
    assert one_side(shop, side) == (None, item("Leaf", 11))


@pytest.mark.parametrize("side, behind", [(STOCK, PLAIN), (OWN, PLAIN), (OWN, SELECTED[0])], ids=["stock", "own", "own, chosen"])
@LINES
def test_a_line_whose_beginning_is_hidden_is_not_read_in_the_game_s_own_pictures(side, behind, price, start_of_line):
    pixels = empty_shop()
    write(pixels, side, 0, "Mana Elixir", 24500, behind)
    write(pixels, side, 1, "Leaf", 11)
    assert one_side(read(pixels).value, side) == (item("Mana Elixir", 24500), item("Leaf", 11))
    hidden_start(pixels, side, 0, start_of_line, price, behind)
    assert one_side(read(pixels).value, side) == (None, item("Leaf", 11))


@pytest.mark.parametrize("behind", [PLAIN, SELECTED[0]], ids=["plain", "chosen"])
def test_the_price_of_stars_that_can_be_recharged_is_not_read_when_its_beginning_is_hidden(behind):
    pixels = rechargeable(price=1500, behind=behind)
    hidden_start(pixels, OWN, 0, "1,", True, behind)
    assert read(pixels).value.own == (None, item("Leaf", 11))


@pytest.mark.parametrize("letters", LETTERS.values())
def test_a_line_that_begins_at_any_other_column_is_not_read(letters):
    """Not even as a text that begins with spaces, which can explain every third column: "   Elixir"."""
    with extend._reading_as(False, letters):
        found = {column: shop_module._text(font().draw("Elixir", 157, start=column).tobytes(), 157) for column in range(100)}
    assert {column: text for column, text in found.items() if text is not None} == {shop_module.ROW_PEN: "Elixir"}


def test_a_covered_total_is_not_read():
    pixels = empty_shop()
    mesos(pixels, "46,668")
    pixels[262:270, 860:872] = (10, 20, 30)
    assert read(pixels).value.mesos is None


def test_a_closed_shop():
    pixels = empty_shop()
    pixels[261:277, 795:812] = 90
    assert read(pixels).reason == "not_open"
    assert read(empty_shop()).value == Shop((), (), None, None, None)


@pytest.mark.parametrize("name", ["VIP Ticket", "Iron Ore", "All Cure Potion", "Blue Snail Shell", "Scroll II"])
def test_a_capital_i_is_told_from_a_lowercase_l(name):
    pixels = empty_shop()
    write(pixels, STOCK, 0, name, 10)
    assert read(pixels).value.stock == (item(name, 10),)


def test_a_word_that_could_be_either_is_not_read():
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Mark VI", 10)
    assert read(pixels).value.stock == (None,)


def test_a_name_that_is_cut_off_is_never_read_as_a_shorter_one():
    for length in range(1, 45):
        pixels, name = empty_shop(), "Scroll for One-Handed Sword and Processed Wood"[:length].strip()
        write(pixels, STOCK, 0, name, 10)
        assert read(pixels).value.stock in ((None,), (item(name, 10),)), name


# Pictures from a browser's screen sharing: near colours, never exact (`leafpeek.extend.from_browser`).

HAND = fakes.POINTER_HAND  # the open hand, as the game draws it


def a_shop():
    pixels = empty_shop()
    write(pixels, STOCK, 0, "Red Potion", 50)
    write(pixels, STOCK, 1, "Pure Water", 1120)
    write(pixels, OWN, 0, "Iron Ore", 20, SELECTED[0])
    mesos(pixels, "1,203,456")
    return pixels


def with_hand(pixels, x, y):
    shown = HAND[..., 3] > 0
    pixels[y:y + 32, x:x + 32][shown] = HAND[..., :3][shown]
    return pixels


@starts
def test_a_shop_from_a_browser_is_found_and_read(start):
    shop = analyse(through_browser(a_shop(), *start, seed=sum(start)), [EXTENSION], browser=True)["shop"].value
    assert shop.stock == (item("Red Potion", 50), item("Pure Water", 1120))
    assert [i.id for i in shop.stock] == [None, 2022000]  # two Red Potions share the name
    # The player's own selected row, white on a colour, is not read at the starts that are off (2026-12-19).
    assert shop.own == (item("Iron Ore", 20),) and shop.own[0].id == 4010001 or (start != LINED_UP and shop.own == (None,))
    assert shop.mesos == 1203456


@starts
def test_without_being_told_it_came_from_a_browser_its_shop_is_not_found(start):
    assert read(through_browser(a_shop(), *start)).reason == "not_open"


@starts
@pytest.mark.parametrize("x", range(STOCK + 10, STOCK + 60, 6))
def test_a_price_under_the_pointer_in_a_browser_is_never_read_wrongly(x, start):
    pixels = through_browser(with_hand(a_shop(), x, 328 + 40 + 6), *start)  # over the second row's price
    shop = analyse(pixels, [EXTENSION], browser=True)["shop"].value
    assert shop.stock[0] == item("Red Potion", 50) and shop.stock[1] in (None, item("Pure Water", 1120))


@starts
def test_a_coin_under_the_pointer_in_a_browser_is_not_found(start):
    pixels = through_browser(with_hand(a_shop(), 790, 255), *start)
    assert analyse(pixels, [EXTENSION], browser=True)["shop"].reason == "not_open"


# "Bronze Viking Helm" as the game wrote it in a shop row (a browser's picture, 2026-12-06): the game puts the V a column further
# right than Arial's own drawing does, so the gap before it is 4 columns and the one after it 2.
VIKING = [
    "#####....................................#.....#..#..#.....#...................#.....#.........#...........",
    "#....#...................................#.....#.....#.........................#.....#.........#...........",
    "#....#..#.#..###...#.##..#####...###......#...#...#..#...#.#..#.##....##.#.....#.....#...###...#..#.##..##.",
    "#....#..##..#...#..##..#....#...#...#.....#...#...#..#..#..#..##..#..#..##.....#.....#..#...#..#..##..##..#",
    "######..#...#...#..#...#....#...#...#.....#...#...#..#.#...#..#...#..#...#.....#######..#...#..#..#...#...#",
    "#....#..#...#...#..#...#...#....#####......#.#....#..###...#..#...#..#...#.....#.....#..#####..#..#...#...#",
    "#....#..#...#...#..#...#..#.....#..........#.#....#..#..#..#..#...#..#...#.....#.....#..#......#..#...#...#",
    "#....#..#...#...#..#...#..#.....#...#.......#.....#..#..#..#..#...#..#..##.....#.....#..#...#..#..#...#...#",
    "#####...#....###...#...#.#####...###........#.....#..#...#.#..#...#...##.#.....#.....#...###...#..#...#...#",
    ".........................................................................#.................................",
    ".....................................................................####..................................",
]


def test_a_v_is_spaced_as_the_game_spaces_it():
    ink = np.array([[p == "#" for p in row] for row in VIKING])
    assert font().texts(ink, limit=2) == ["Bronze Viking Helm"]
    drawn = font().draw("Bronze Viking Helm")
    assert np.array_equal(drawn[:, np.flatnonzero(drawn.any(axis=0))[0]:], ink)
