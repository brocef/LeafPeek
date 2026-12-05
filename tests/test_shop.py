"""Reading an NPC shop, on made pictures."""

import cv2
import numpy as np
import pytest

from leafpeek.builtin.gain_messages import font
from leafpeek.builtin.shop import EXTENSION, PLAIN, SELECTED, Shop, ShopItem, digits
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.tables import items

INK = (51, 51, 51)
STOCK, OWN = 500, 730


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
        ink = font().draw(text.replace("I", "l"), width=400)[:, :side + 157 - x]  # the row ends there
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
    assert shop.mesos == 1203456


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
