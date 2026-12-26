"""Players' shops read from a browser's pictures at double size (work item
2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size): on drawn windows, sent as Chrome sends them from Windows
and from a Mac at the four starts, and on the owner's recordings. A wrong price, count, name or seller is worse than none.

Every seller and title here is invented. Where the owner's pictures are read, no seller or title is ever written, in a failure either."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pytest

import fakes
from chrome_like import SENDERS, STARTS, starts, systems, through_browser, windows_like
from conftest import owner_data_folder
from leafpeek import extend
from leafpeek.builtin import player_shop, shop, slots, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.engine import glyphs
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import Engine
from leafpeek.frames import data
from leafpeek.host.plugins import plain
from leafpeek.plugins.market_analyzer.visits import GONE
from leafpeek.tables import items
from leafpeek.tools.browser_share import SharedInput
from test_browser_share import post, share, within  # noqa: F401  (`share` is a fixture)
from test_inventory import write_count
from test_market_analyzer import Messages, _visits
from test_player_shop import _as_read, _full_names, _wider_twins
from test_shop_row_covered import AT, npc, players
from test_status_bar import frame_with

WAYS = list(product(SENDERS, STARTS))
TITLE, SELLER = "Made wares 4 Sale", "Quarmby7"
COIN = Path(__file__).parent / "fixtures" / "player-shop-coin.png"  # the coin in its box, from capture-20261208-123000
OPEN_STORE = Path(__file__).parent / "fixtures/windows/own-shop/open-store-button-870.png"
NPC_COIN = COIN.with_name("npc-shop-coin.png")  # an NPC shop's, from auto-session-20261204-105026
ROW_PEN = player_shop.ROW_PEN  # the column where the game begins a row's two lines
TOP = (player_shop.NAME_TOP, player_shop.PRICE_BELOW, player_shop.TEXT_X, player_shop.TEXT_WIDTH)


@pytest.fixture(autouse=True, params=["crossover", "windows"])
def letters(request):
    """Each test runs with the letters of both systems."""
    glyphs.clear_caches()
    with extend._reading_as(False, request.param):
        yield request.param
    glyphs.clear_caches()


def row(name, price, count=1, bundle=1, sold=False, tier=None):
    """A row to draw: `name` as the shop shows it, and for a scroll the tier its picture shows."""
    return name, price, count, bundle, sold, tier


def write(pixels, text, top, left, colour, width=None, start=0):
    ink = font().draw(text.replace("I", "l"), width=width or 400, start=start)
    ink = ink if width else ink[:, :int(np.flatnonzero(ink.any(0))[-1]) + 1]
    pixels[top:top + player_shop.LINE, left:left + ink.shape[1]][ink] = colour


def drawn(*rows, title=TITLE, seller=SELLER, thumb=0, short=False, own=False):
    """A whole picture with a player's shop: its rows, title, seller and scroll bar, `thumb` None for a bar with none, and with `short`
    the bar of a list too short to scroll: grey arrows and no thumb. `own`: with the grey button "Open Store", as in the player's own shop once it is open."""
    pixels = players(*["Leaf"] * len(rows))
    window = pixels[AT[1]:AT[1] + 400, AT[0]:AT[0] + 512]
    window[129:153, 107:131] = cv2.imread(str(COIN))  # with what is around it, as a browser mixes neighbours' colours
    if own:
        window[88:130, 138:226] = cv2.imread(str(OPEN_STORE))
    name_top, below, text, width = TOP
    for n, (name, price, count, bundle, sold, tier) in enumerate(rows):
        top, (ink, behind) = name_top + 40 * n, player_shop.SOLD if sold else player_shop.FOR_SALE
        window[top - 5:top + 30, text - 2:text + width] = behind
        write(window, name, top, text, ink, start=ROW_PEN)
        write(window, f"{bundle} for {price:,} mesos", top + below, text, ink, start=ROW_PEN)
        x, y = player_shop.SLOT[0], player_shop.SLOT[1] + 40 * n
        slot = window[y:y + slots.SIZE, x:x + slots.SIZE]
        slot[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, :24] = slots.EMPTY
        if tier:
            icon = cv2.imread(str(items.TIER_ICONS / f"{tier.lower()}.png"))
            slot[items.FINGERPRINT] = items.sold_icon(icon) if sold else icon
        if not sold:
            write_count(slot, str(count))
    top, left, width = player_shop.TITLE
    window[top - 4:top + 15, left - 1:left + width] = 255
    write(window, title, top, left, (0, 0, 0), width, player_shop.TITLE_PEN)
    top, left, width = player_shop.SELLER
    window[top:top + player_shop.LINE, left:left + width] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    write(window, seller, top, left, (255, 255, 255), width, (width - font().advance(seller)) // 2)
    left, top, width, height = player_shop.TRACK
    empty, knob = player_shop._bar()
    window[top:top + height, left:left + width] = empty
    if thumb is not None and not short:
        window[top + thumb:top + thumb + len(knob), left:left + width] = knob
    for at, arrow in zip(player_shop.ARROWS, player_shop._arrows()[short]):
        window[at:at + player_shop.ARROW, left:left + width] = arrow
    return pixels


def read(pixels, system=None, start=(0, 0), seed=0):
    """The shop in this picture, as the game draws it, or as `system`'s Chrome sends it from this start."""
    seen = through_browser(pixels, *start, seed=seed, noise=1.0, system=system) if system else pixels
    return analyse(seen, [player_shop.EXTENSION], browser=system is not None, font_set=extend.font_set())["player_shop"].value


def short(found):
    return None if found is None else (found.name, found.count, found.per_bundle, found.price, found.sold)


def unlike(seen, true):
    """What was read otherwise than it is; a part left unread is not. Places only, so that a failure prints no player's words."""
    wrong = [n for n, (one, other) in enumerate(zip(seen.rows, true.rows)) if one is not None and short(one) != short(other)]
    wrong += [field for field in ("title", "seller", "scroll_position") if getattr(seen, field) not in (None, getattr(true, field))]
    return wrong + ([] if len(seen.rows) == len(true.rows) else ["the number of rows"])


ROWS = (row("Moon Rock", 33333, 18), row("Tobi Throwing Stars", 3999999, 690, 690), row("Overall Armor STR Scroll:...", 29999999, 6, tier="Greater"),
        row("Blue Moon", 1111, sold=True), row("Safety Charm", 122222, 3, 3), row("Overall Armor DEF Scroll:...", 54, tier="Chaos", sold=True))
READ = [("Moon Rock", 18, 1, 33333, False), ("Tobi Throwing Stars", 690, 690, 3999999, False), ("Overall Armor STR Scroll: Greater", 6, 1, 29999999, False),
        ("Blue Moon", 0, 1, 1111, True), ("Safety Charm", 3, 3, 122222, False), ("Overall Armor DEF Scroll: Chaos", 0, 1, 54, True)]


@starts
@systems
def test_every_part_of_a_shop_in_plain_view_is_read(system, start):
    pixels = drawn(*ROWS, thumb=93)
    true = read(pixels)
    assert [short(r) for r in true.rows] == READ and (true.title, true.seller, true.scroll_position) == (TITLE, SELLER, 93)
    assert read(pixels, system, start) == true


@starts
@systems
@pytest.mark.parametrize("sold", [False, True], ids=["for sale", "sold"])
def test_each_tier_of_a_scroll_is_told_by_its_picture(system, start, sold):
    """Criterion 6."""
    tiers = ("Lesser", "Intermediate", "Greater", "Chaos")
    pixels = drawn(*[row("Overall Armor STR Scroll:...", 4999, 1, sold=sold, tier=tier) for tier in tiers])
    assert [r.name for r in read(pixels, system, start).rows] == [f"Overall Armor STR Scroll: {tier}" for tier in tiers]


@starts
@systems
def test_another_item_s_picture_names_no_tier(system, start):
    """A shortened name whose picture something changes: none of the four, or between two of them."""
    pixels = drawn(row("Overall Armor STR Scroll:...", 4999), row("Overall Armor STR Scroll:...", 4999, tier="Greater"))
    x, y = AT[0] + player_shop.SLOT[0], AT[1] + player_shop.SLOT[1] + 40
    pixels[y + 2:y + 10, x + 12:x + 30] = (186, 130, 74)  # a box over the upper half
    assert read(pixels, system, start).rows == (None, None)


BUNDLES = [(2, 11), (3, 111), (9, 1111), (10, 19999), (11, 1999999), (100, 29999999), (111, 999), (329, 111111), (690, 3999999), (800, 999999), (999, 11111111), (1000, 10)]


@starts
@systems
@pytest.mark.parametrize("sold", [False, True], ids=["for sale", "sold"])
def test_a_bundle_over_1_keeps_every_digit(system, start, sold):
    """Criterion 10, in plain view; `test_nothing_over_a_shop_is_read_as_something_else` has them under covers."""
    for half in (BUNDLES[:6], BUNDLES[6:]):
        pixels = drawn(*[row("Icicle", price, 5, bundle, sold) for bundle, price in half])
        assert [(r.per_bundle, r.price) for r in read(pixels, system, start).rows] == half


@starts
@systems
@pytest.mark.parametrize("shown, at", [(0, 0), (93, 93), (186, 186), (None, None)])
def test_the_scroll_bar_gives_its_place_or_nothing(system, start, shown, at):
    pixels = drawn(row("Leaf", 5), thumb=shown)
    assert read(pixels, system, start).scroll_position == at
    over_bar(pixels, 120, 140)  # a description's corner over the track
    assert read(pixels, system, start).scroll_position == at
    over_bar(pixels, (shown or 0) + 20, (shown or 0) + 24)  # and over a part of the thumb: the rest of it says where it is
    assert read(pixels, system, start).scroll_position == at
    over_bar(pixels, (shown or 0) - 2, (shown or 0) + 27)  # and over all but its edges
    assert read(pixels, system, start).scroll_position is None


def over_bar(pixels, first, last):
    """A description's corner over these lines of the scroll bar, counted from its track's top."""
    left, top = AT[0] + player_shop.TRACK[0], AT[1] + player_shop.TRACK[1]
    pixels[top + first:top + last, left + 4:left + 12] = (110, 62, 60)


@starts
@systems
@pytest.mark.parametrize("rows", [0, 2, 6])
def test_a_list_too_short_to_scroll_is_known_by_its_grey_arrows(system, start, rows):
    """Criterion 5, with the track free, then partly covered, then with the lower arrow covered too."""
    pixels = drawn(*[row("Leaf", 5)] * rows, short=True)
    for first, last in ((0, 0), (100, 211), (100, 230)):
        over_bar(pixels, first, last)
        found = read(pixels, system, start)
        assert (len(found.rows), found.first_row_visible, found.last_row_visible, found.scroll_position) == (rows, True, True, 0)
    over_bar(pixels, -14, 10)  # no arrow in sight
    found = read(pixels, system, start)
    assert (found.first_row_visible, found.scroll_position) == (None, None)


@starts
@systems
def test_no_cover_gives_a_wrong_place_or_a_wrong_short_list(system, start):
    """Criterion 6: the hand, or a box of the bar's own colours or a description's, somewhere over the bar."""
    random, read_some = np.random.default_rng(STARTS.index(start)), 0
    empty, knob = player_shop._bar()
    for n in range(30):
        at = None if n % 3 == 0 else int(random.integers(0, player_shop.SCROLL_END + 1))
        pixels = drawn(row("Leaf", 5), thumb=at, short=at is None)
        y, x = AT[1] + 150 + int(random.integers(0, 240)), AT[0] + int(random.integers(180, 232))
        if n % 4 == 0:
            pixels = fakes.pasted(pixels, *fakes.hand(FORMS[int(random.integers(len(FORMS)))]), y, x)
        else:
            colour = [(110, 62, 60), empty[0][int(random.integers(25))], knob[int(random.integers(25)), int(random.integers(5, 20))]][n % 4 - 1]
            pixels[y:y + int(random.integers(1, 250)), x:x + 60] = colour
        found = read(pixels, system, start, n)
        seen = (found.first_row_visible, found.scroll_position)
        assert seen in ((None, None), (at in (None, 0), at or 0)), n
        read_some += seen != (None, None)
    assert 0 < read_some < 30


@starts
@systems
def test_the_two_kinds_of_shop_are_never_taken_for_each_other(system, start):
    """Criterion 4: their coins look alike."""
    sells = npc("Leaf", "Apple")
    sells[AT[1] + 60:AT[1] + 84, AT[0] + 337:AT[0] + 362] = cv2.imread(str(NPC_COIN))
    for pixels, mine, other in ((sells, shop.EXTENSION, player_shop.EXTENSION), (drawn(*ROWS), player_shop.EXTENSION, shop.EXTENSION)):
        found = analyse(through_browser(pixels, *start, noise=1.0, system=system), [mine, other], browser=True, font_set=extend.font_set())
        assert found[mine.name].value is not None and found[other.name].reason == "not_open"


FORMS = [name for name in fakes.HAND_FORMS if not name.endswith(("mouse", "red"))]


@pytest.mark.parametrize("form", FORMS)
def test_a_count_under_the_hand_is_never_read_short(form):
    """Criterion 3: each form of the hand over counts of two and three digits, one hand in each row, at places that differ with the start."""
    numbers = (119, 119, 25, 200, 800, 11)
    pixels, random = drawn(*[row("Icicle", 50, number) for number in numbers]), np.random.default_rng(len(form))
    true, read_some = read(pixels), 0
    assert [r.count for r in true.rows] == list(numbers)
    for system, start in WAYS:
        seen = pixels
        for n in range(len(numbers)):
            x, y = AT[0] + player_shop.SLOT[0], AT[1] + player_shop.SLOT[1] + 40 * n
            seen = fakes.pasted(seen, *fakes.hand(form), y + int(random.integers(0, 30)), x + int(random.integers(-14, 26)))
        found = read(seen, system, start)
        assert [(f.count, n) for f, n in zip(found.rows, numbers) if f is not None and f.count != n] == []
        read_some += sum(f is not None for f in found.rows)
    assert read_some < len(WAYS) * len(numbers)  # some were hidden, so the hands were where they matter


def covers(pixels, random):
    """The picture with one thing over it somewhere: the hand, a description, a see-through one, or a pale or dark bar two rows high."""
    kind = ("hand", "box", "through", "bar")[int(random.integers(4))]
    y, x = AT[1] + int(random.integers(0, 385)), AT[0] + int(random.integers(0, 230))
    out = pixels.copy()
    if kind == "hand":
        return fakes.pasted(out, *fakes.hand(FORMS[int(random.integers(len(FORMS)))]), y, x)
    under = out[y:y + (2 if kind == "bar" else int(random.integers(12, 150))), x:x + int(random.integers(6, 180))]
    if kind == "through":
        under[:] = np.round(under * 0.2 + np.array((110, 62, 60)) * 0.8)
    else:
        under[:] = (110, 62, 60) if kind == "box" else (235, 235, 235) if random.integers(2) else (30, 30, 30)
    return out


@starts
@systems
def test_nothing_over_a_shop_is_read_as_something_else(system, start):
    """Goal 2, with covers of four kinds anywhere over the window. What is not certain is None."""
    pixels, random = drawn(*ROWS, thumb=93), np.random.default_rng(STARTS.index(start))
    true, unread = read(pixels), 0
    for seed in range(12):
        found = read(covers(pixels, random), system, start, seed)
        assert unlike(found, true) == [], seed
        unread += sum(r is None for r in found.rows) + (found.title is None) + (found.seller is None) + (found.scroll_position is None)
    assert unread >= 6  # the covers covered something


@starts
@systems
def test_what_is_nearly_the_background_is_seen_over_a_name(system, start):
    """A pale box over the end of a name, as near the row's background as the limits must still tell: "Blue Moon Pants" is not read as
    "Blue Moon", which is an item too."""
    behind, after = np.array(player_shop.FOR_SALE[1]), ROW_PEN + font().advance("Blue Moon ")
    for other in ((9, 9, 9), (-9, -9, -9), (28, -2, -6)):  # lighter, darker, and as bright but bluer
        pixels = drawn(row("Blue Moon Pants", 777, 2), row("Blue Moon Pants", 777, 2))
        x, y = AT[0] + player_shop.TEXT_X, AT[1] + player_shop.NAME_TOP
        pixels[y - 2:y + 13, x + after:x + ROW_PEN + 120] = behind + other
        found = read(pixels, system, start)
        assert found.rows[0] is None and found.rows[1].name == "Blue Moon Pants", other


def hidden_start(pixels, n, start_of_line, price=False, shade=0):
    """A strip of the row's own colour, or `shade` lighter in each channel, over this beginning of the name or the price line of row `n`."""
    x = AT[0] + player_shop.TEXT_X + ROW_PEN
    y = AT[1] + player_shop.NAME_TOP + 40 * n + (player_shop.PRICE_BELOW if price else 0)
    pixels[y - 2:y + 13, x - 6:x + font().advance(start_of_line)] = np.array(player_shop.FOR_SALE[1]) + shade


def last_of_m(price, bundle):
    """The last column, in the picture, of the "m" of "mesos" in such a price line."""
    return AT[0] + player_shop.TEXT_X + ROW_PEN + font().advance(f"{bundle} for {price:,} ") + int(np.flatnonzero(font().draw("m", 40).any(axis=0))[-1])


@starts
@systems
def test_a_price_whose_mesos_is_covered_after_the_m_is_read(system, start):
    """For sale, in bundles and sold: read with a cover two columns after the "m", as a browser's blocks of colour can join one that is nearer,
    and never with one over the "m"."""
    rows = [row("Moon Rock", 15999, 2), row("Icicle", 386, 3, 11), row("Leaf", 1234567, 0, sold=True)]
    for over, colour in enumerate([(110, 62, 60), (235, 235, 235), (30, 30, 30)]):
        for right, read_there in ((3, True), (0, False), (-2, False)):
            pixels = drawn(*rows)
            for n, (_, price, _, bundle, _, _) in enumerate(rows):
                x, y = last_of_m(price, bundle) + right, AT[1] + player_shop.NAME_TOP + 40 * n + player_shop.PRICE_BELOW
                pixels[y - 2:y + 13, x:AT[0] + player_shop.TEXT_X + player_shop.TEXT_WIDTH] = colour
            found = [short(r) for r in read(pixels, system, start, over).rows]
            assert found == ([short(r) for r in read(drawn(*rows)).rows] if read_there else [None] * 3), (colour, right)


@starts
@systems
@pytest.mark.parametrize("sold", [False, True], ids=["for sale", "sold"])
def test_the_hand_over_the_end_of_a_price_never_gives_another(system, start, sold):
    random, read_ones = np.random.default_rng(STARTS.index(start) + 10 * sold), 0
    for seed in range(12):
        price, bundle = int(random.integers(1, 10 ** int(random.integers(1, 10)))), int(random.choice([1, 1, 10, 250]))
        pixels = drawn(row("Moon Rock", price, 0 if sold else 2, bundle, sold))
        x = last_of_m(price, bundle) + int(random.integers(-8, 12))
        y = AT[1] + player_shop.NAME_TOP + player_shop.PRICE_BELOW + int(random.integers(-4, 9))
        found = read(fakes.pasted(pixels, *fakes.hand(FORMS[seed % len(FORMS)]), y, x), system, start, seed).rows[0]
        assert found is None or (found.price, found.per_bundle) == (price, bundle)
        read_ones += found is not None
    assert read_ones


SHADES = pytest.mark.parametrize("shade", [-2, 0, 2], ids=["darker", "the same", "lighter"])


@starts
@systems
@SHADES
def test_a_price_line_whose_first_digit_is_hidden_is_not_read(system, start, shade):
    """The strip cannot be seen, and what is left is a whole price line: "90 for 49 mesos" of "690 for 49 mesos"."""
    pixels = drawn(row("Moon Rock", 49, 2, 690), row("Icicle", 386, 3, 11), row("Leaf", 5))
    hidden_start(pixels, 0, "6", True, shade)
    hidden_start(pixels, 1, "1", True, shade)
    assert [short(r) for r in read(pixels, system, start).rows] == [None, None, ("Leaf", 1, 1, 5, False)]


@starts
@systems
@SHADES
def test_a_name_whose_first_word_is_hidden_is_not_read(system, start, shade):
    """What is left is another item's whole name: "Elixir", "Spear"."""
    pixels = drawn(row("Mana Elixir", 49, 2), row("Forked Spear", 386, 3), row("Leaf", 5))
    hidden_start(pixels, 0, "Mana ", shade=shade)
    hidden_start(pixels, 1, "Forked ", shade=shade)
    assert [short(r) for r in read(pixels, system, start).rows] == [None, None, ("Leaf", 1, 1, 5, False)]


@pytest.mark.parametrize("line", ["name", "price"])
def test_a_line_whose_beginning_is_hidden_is_not_read_in_the_game_s_own_pictures(line):
    """There only a strip of exactly the row's colour cannot be seen."""
    pixels = drawn(row("Mana Elixir", 49, 2, 690), row("Leaf", 5))
    assert short(read(pixels).rows[0]) == ("Mana Elixir", 2, 690, 49, False)
    hidden_start(pixels, 0, "Mana " if line == "name" else "6", line == "price")
    assert [short(r) for r in read(pixels).rows] == [None, ("Leaf", 1, 1, 5, False)]


@pytest.mark.parametrize("line", ["name", "price"])
def test_a_line_whose_beginning_is_hidden_is_not_read_beside_a_cover_that_is_seen(line):
    """The part before a cover is checked in a place of its own (`_complete`). The cover alone leaves the row read."""
    pixels = drawn(row("Mana Elixir", 49, 2, 690), row("Leaf", 5))
    x, y = AT[0] + player_shop.TEXT_X, AT[1] + player_shop.NAME_TOP + (player_shop.PRICE_BELOW if line == "price" else 0)
    pixels[y - 2:y + 13, x + 120:x + player_shop.TEXT_WIDTH] = (110, 62, 60)
    assert short(read(pixels).rows[0]) == ("Mana Elixir", 2, 690, 49, False)
    hidden_start(pixels, 0, "Mana " if line == "name" else "6", line == "price")
    assert [short(r) for r in read(pixels).rows] == [None, ("Leaf", 1, 1, 5, False)]


WIDE_ON_WINDOWS, WIDE_ON_A_MAC = "KeduvoNasok9", "KeduvoNasok9"
PLAIN_SELLERS = ("Marbozz", "Grimoak", "Tobble9", "Wilterna", "Sunnyvale", "Oakenleaf", "Pondhopper", "Quillfern", "Hollybell88")


def boxed(seller):
    """A shop whose seller's box has the white edge the game draws, whose colour a browser mixes into the box's."""
    pixels = drawn(row("Leaf", 5), seller=seller)
    top, left, width = AT[1] + player_shop.SELLER[0], AT[0] + player_shop.SELLER[1], player_shop.SELLER[2]
    line = pixels[top:top + player_shop.LINE, left:left + width].copy()
    pixels[top - 4:top + 13, left - 1:left + width + 1] = 255
    pixels[top - 3:top, left:left + width], pixels[top + 11, left:left + width] = player_shop.SELLER_BLUE[0], player_shop.SELLER_BLUE[-1]
    pixels[top:top + player_shop.LINE, left:left + width] = line
    return pixels


@starts
@systems
def test_every_seller_in_plain_view_is_read(system, start):
    assert [read(boxed(name), system, start, n).seller for n, name in enumerate(PLAIN_SELLERS)] == list(PLAIN_SELLERS)


@starts
@systems
def test_a_seller_that_fills_its_box_is_read(system, start, letters):
    """12 letters from edge to edge, beside the box's white edge. In a picture that is not lined up it may stay unread, and is never another."""
    name = {"windows": WIDE_ON_WINDOWS, "crossover": WIDE_ON_A_MAC}[letters]
    assert font().advance(name) == 84
    assert read(boxed(name)).seller == name
    assert read(boxed(name), system, start).seller in ((name,) if start == STARTS[0] else (name, None))
    fewer = "WWbdqdwnqkk"  # 11 letters, as wide: one more could be out of sight
    assert font().advance(fewer) in (84, 85) and read(boxed(fewer), system, start).seller is None


def full():
    """Made-up names of 12 letters, whole, with ink in the box's last column, and what each is read as: None for one that a wider name, cut off
    at both ends, looks the same as."""
    rng, found = random.Random(3), []
    for first, last in ("De", "Bo", "hs", "b8", "Dc", "Bl", "en", "Hr", "ln", "lr"):
        names = [(name, bool(_wider_twins(name))) for name in _full_names(rng, first, last, 20)]
        name, twin = next(one for one in names if one[1] is (first in "lv"))
        found.append((name, None if twin else _as_read(name)))
    return found


@starts
@systems
def test_a_seller_that_ends_in_its_box_s_last_column_is_read_from_a_browser(system, start):
    """Beside the box's white edge, which a browser mixes into the last column. Lined up, it is read; else read or left unread, never another."""
    names = full()
    for seed, (name, expected) in enumerate(names):
        found = read(boxed(name), system, start, seed).seller
        assert found == expected if start == STARTS[0] else found in (expected, None), name


@starts
@systems
@pytest.mark.parametrize("seller, column", [("Tobble9", 46), ("Sunnyvale", 56)])
@pytest.mark.parametrize("shade", [50, 52])
def test_a_dark_strip_does_not_make_another_name_of_a_seller(system, start, seller, column, shade):
    """A strip one pixel high, as dark as the box's blue but grey, over the upper part of an l leaves the shape of an i: "Tobbie9", "Sunnyvaie"."""
    pixels = boxed(seller)
    top, left = AT[1] + player_shop.SELLER[0], AT[0] + player_shop.SELLER[1]
    pixels[top + 1, left + column:left + column + 10] = shade
    assert read(pixels).seller is None and read(pixels, system, start).seller is None


def test_a_misread_picture_that_the_share_sends_again_never_enters_the_market_analyzer(share, letters, monkeypatch):
    """Criterion 9, by the way a share goes: pictures at double size posted to it, read by an engine, and passed to the plugin as the host
    does. In the player's own shop, a price shown wrong in one picture, which the page then sends twice more, must end no visit and be kept nowhere."""
    if letters != "windows":
        pytest.skip("a share from Chrome on Windows")

    def sent(price, seed):
        pixels = frame_with("level-41").pixels.copy()
        pixels[60:490, 300:860] = drawn(row("Elixir", price, 14), seller="HeroA", own=True)
        double = windows_like(pixels.repeat(2, 0).repeat(2, 1), noise=1.0, seed=seed)
        return cv2.imencode(".png", double, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes()

    plugin, frames, taken = Messages(monkeypatch), SharedInput(share.address), []
    own = {"character_name_folded": {"value": "HeroA", "read_at": 0.0, "visible": True}}
    engine = Engine(frames, [player_shop.EXTENSION], browser=True, font_set="windows")
    frames.open()
    try:
        for price, times in ((1449, 1), (1449, 1), (144, 3), (1449, 1), (1449, 1)):
            png = sent(price, len(taken))
            for n in range(times):
                assert post(share, png, {"again": True} if n else {}) == 204
                seen = within(frames)
                engine.process(seen)
                values = engine.state.snapshot()
                kept = {**json.loads(json.dumps(plain(values))), **own}
                taken.append((seen.again, values["player_shop"].value.rows[0].price))
                plugin.send({"type": "state", "time": seen.time, "picture_time": engine.state.picture_time, "new_picture_time": engine.state.new_picture_time,
                             "values": kept, "areas": {}, "scale": 1, "text_size": 1.0}, 0.5)
    finally:
        frames.close()
    assert taken == [(False, 1449)] * 2 + [(False, 144), (True, 144), (True, 144)] + [(False, 1449)] * 2
    plugin.send(plugin.message(None, values=own), GONE + 1)
    plugin.send(plugin.message(None, values=own))
    assert _visits(plugin.game.store) == 1
    assert [(r["name"], r["each"]) for r in plugin.game.store.listings()] == [("Elixir", 1449)]


@pytest.mark.parametrize("cover", [False, True], ids=["in plain view", "the empty places covered"])
def test_a_sale_in_a_short_own_shop_is_recorded_from_its_pictures(monkeypatch, cover):
    """Criteria 7 and 8, from the picture to the store: the own shop has two rows and stays open, and one Elixir of five is sold."""
    plugin = Messages(monkeypatch)
    own = {"character_name_folded": {"value": "HeroA", "read_at": 0.0, "visible": True}}
    for count, times in ((5, 3), (4, 2)):
        for n in range(times):
            pixels = drawn(row("Elixir", 1449, count), row("Leaf", 5, 2), seller="HeroA", short=True, own=True)
            if cover and n % 2:  # a box over the empty places makes them look like rows that are not read
                pixels[AT[1] + 250:AT[1] + 340, AT[0]:AT[0] + 190] = (110, 62, 60)
            found = read(pixels, "windows")
            assert len(found.rows) == (5 if cover and n % 2 else 2)
            plugin.send(plugin.message(None, values={**own, "player_shop": {"value": json.loads(json.dumps(plain(found))), "read_at": plugin.game.now, "visible": True}}), 0.5)
    assert plugin.game.analyzer.visits.open is not None
    assert [(s["each"], s["items"]) for s in plugin.game.store.sales("Elixir")] == [(1449, 1)]
    assert _visits(plugin.game.store) == 2  # before the sale, and since


@pytest.mark.parametrize("price, wrong", [(1449, False), (144, True)])
def test_the_command_compares_a_folder_with_own_captures_and_tells_no_player_s_words(tmp_path, letters, capsys, monkeypatch, price, wrong):
    """Criterion 11. The capture and the share agree, or differ in one price."""
    spec = importlib.util.spec_from_file_location("measure_browser_player_shops", Path(__file__).parents[1] / "tools" / "measure_browser_player_shops.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)

    def whole(price):
        pixels = frame_with("level-41").pixels.copy()
        pixels[60:490, 300:860] = drawn(row("Elixir", price, 14), row("Leaf", 5))
        return pixels.repeat(2, 0).repeat(2, 1)

    cv2.imwrite(str(tmp_path / "1-share.png"), windows_like(whole(1449)))
    cv2.imwrite(str(tmp_path / "1-exact.png"), whole(price))
    (tmp_path / "pictures.jsonl").write_text('{"file": "1-share.png", "time": 12.5}\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["tool", str(tmp_path), "--against", str(tmp_path), "--names", "*-share.png", "--replace", "share", "exact",
                                      "--out", str(tmp_path / "out.jsonl"), "--font-set", letters])
    assert tool.main() == int(wrong)
    out, said = (tmp_path / "out.jsonl").read_text(encoding="utf-8"), capsys.readouterr().out
    line = json.loads(out)
    assert (line["file"], line["time"], line["rows"][0], line["title_read"], line["seller_read"]) == ("1-share.png", 12.5, ["Elixir", 14, 1, 1449, False], True, True)
    assert (line["scroll"], line["first_row_visible"], line["last_row_visible"]) == (0, True, True)  # two rows, then empty places
    assert ("row 1: ['Elixir', 14, 1, 1449, False], where the capture has ['Elixir', 14, 1, 144, False]" in said) is wrong
    assert not any(words in out + said for words in (TITLE, SELLER))


# The owner's recordings, sent as a browser would send them

def recorded():
    """A window of each kind from the owner's recordings: rows for sale and sold, both ends of the list, the own shop, and the hand over rows."""
    names = [(f"capture-20261208-{n}", "000001.png") for n in (123000, 123008, 123013, 123018, 132223)]
    names += [("m0-p2-1366-sharp-2026-12-03", "000001.png")] + [("m0-p2-dell-2-2026-12-03", f"{n:06}.png") for n in (304, 305, 306, 315)]
    return [pytest.param(data.recording_path(name) / "frames" / frame, id=f"{name}-{frame[:6]}") for name, frame in names]


@pytest.mark.owner_data
@pytest.mark.parametrize("path", recorded())
def test_a_recorded_shop_sent_by_a_browser_reads_as_the_recording(path, letters):
    """Criterion 2. The recordings are the Mac's, so they are read with its letters."""
    if letters != "crossover":
        pytest.skip("recorded on a Mac")
    if not path.exists():
        pytest.skip("needs the owner's recordings of player shops")
    # Under the pointer's hand, which is beside these two rows' counts, a start that is off may leave the row unread.
    beside_the_hand = {"000305.png": [3], "000306.png": [3]}.get(path.name, []) if "dell" in str(path) else []
    pixels = cv2.imread(str(path))
    place, true = player_shop.PlayerShopWindow().locate(pixels), read(pixels)
    piece = pixels[max(0, place.y - 8):place.y + 408, max(0, place.x - 8):place.x + 520]
    for seed, (system, start) in enumerate(WAYS):
        seen = read(piece, system, start, seed)
        lost = [n for n, (one, other) in enumerate(zip(seen.rows, true.rows)) if one is None and other is not None and (start == (0, 0) or n not in beside_the_hand)]
        lost += [field for field in ("title", "seller", "scroll_position") if getattr(seen, field) is None and getattr(true, field) is not None]
        wrong = unlike(seen, true)
        if path.name == "000304.png" and "dell" in str(path):  # the hand lies over two empty slots, which a browser's picture may leave unread
            assert all(one is None for one in seen.rows[len(true.rows):]) and len(true.rows) <= len(seen.rows) <= len(true.rows) + 2
            wrong = [one for one in wrong if one != "the number of rows"]
        assert (lost, wrong) == ([], []), (system, start)


# The owner's pictures from Chrome on Windows. The rows kept here are items, counts and prices only.

SAMPLE = json.loads((Path(__file__).parent / "data" / "player-shops-from-chrome.json").read_text(encoding="utf-8"))
SHARES = owner_data_folder(data.leafpeek_folder()) / "browser-check"


@pytest.mark.owner_data
@pytest.mark.parametrize("name", SAMPLE)
def test_chrome_s_own_pictures_of_player_shops(name, letters):
    """Criterion 1, on a sample: each row as checked by eye or against an exact capture of the same moment. The whole folder is read by
    `tools/measure_browser_player_shops.py`."""
    if letters != "windows":
        pytest.skip("shared from Windows")
    if not (SHARES / name).exists():
        pytest.skip("needs the owner's pictures of player shops from Chrome on Windows")
    extensions = [status_bar.EXTENSION, player_shop.EXTENSION]  # the status bar tells that the interface is doubled, and where it begins
    found = analyse(cv2.imread(str(SHARES / name)), extensions, browser=True, font_set="windows")["player_shop"].value
    rows = [None if r is None else list(short(r)) for r in found.rows]
    parts = {"rows": rows, "scroll": found.scroll_position, "title_read": found.title is not None, "seller_read": found.seller is not None}
    assert parts == SAMPLE[name]
