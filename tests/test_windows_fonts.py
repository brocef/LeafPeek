"""The `windows` font set (design section 9), on crops of pictures taken on Windows (tests/fixtures/windows): what reads with
the Windows letters and not with the shared ones. The crops hold only the player's own job and gains, and shop rows (an item's
picture, name and price), and one equipment description's jobs row, white line and first stat (its see-through background
blurred), and single signs cut from shop lines (names/); no seller, title or other player's name."""

from __future__ import annotations

import fnmatch
import json
import tomllib
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import gain_messages, player_shop, status_bar
from leafpeek.engine import glyphs
from leafpeek.engine.glyphs import Font
from leafpeek.frames import pictures
from fakes import HAND_FORMS, hand, pasted

FIXTURES = Path(__file__).parent / "fixtures" / "windows"
REPOSITORY = Path(__file__).parents[1]


@pytest.fixture(autouse=True)
def fresh():
    glyphs.clear_caches()
    yield
    glyphs.clear_caches()


def reading(font_set, function, *args):
    token = extend._FONT_SET.set(font_set)
    try:
        return function(*args)
    finally:
        extend._FONT_SET.reset(token)


def crop(name):
    return pictures.read(str(FIXTURES / name))


def test_the_job_reads_with_the_windows_letters_only():
    area = crop("job-bandit.png")
    assert reading("windows", status_bar.Job().read, area)["job"].value == "Bandit"
    assert reading("crossover", status_bar.Job().read, area)["job"].value is None


GAINS = {
    "gain-exp.png": ("exp", 10, "", ""),
    "gain-mesos.png": ("mesos", 13, "", ""),
    "gain-item-tree-branch.png": ("item", 1, "Tree Branch", "Etc"),
    "gain-item-leaf.png": ("item", 1, "Leaf", "Etc"),
    "gain-item-firewood.png": ("item", 1, "Firewood", "Etc"),
    "gain-item-ligator-skin.png": ("item", 1, "Ligator Skin", "Etc"),
    "gain-item-arrows-for-cros.png": ("item", 26, "Arrows for Cros...", "Use"),
    "gain-item-orange-potion.png": ("item", 1, "Orange Potion", "Use"),
}


def _gain(line):
    return gain_messages._phrase(line) or gain_messages._item(line)


@pytest.mark.parametrize("name, expected", GAINS.items())
def test_each_gain_line_reads_with_the_windows_letters_only(name, expected):
    line = crop(name).astype(float)
    found = reading("windows", _gain, line)
    assert found is not None and (found.kind, found.amount, found.item, found.category) == expected
    assert reading("crossover", _gain, line) is None


ROWS = {  # name, count, per bundle, price, sold
    "row-blue-calas.png": ("Blue Calas", 1, 1, 1799999, False),
    "row-blue-potion-sold.png": ("Blue Potion", 0, 1, 210, True),
    "row-bazlud.png": ("Bazlud", 1, 1, 66666, False),  # the only z seen in an item name
    "row-blue-polka-dot-pajama-pants-sold.png": ("Blue Polka-Dot Pajama Pants", 0, 1, 111999, True),  # the only j in an item name
    "row-bunny-earmuffs.png": ("Bunny Earmuffs", 1, 1, 244444, False),
    "row-cherub-s-bow.png": ("Cherub's Bow", 1, 1, 194433, False),
    "row-king-slime-balloon.png": ("King Slime Balloon", 2, 1, 4799, False),
    "row-metal-wardrobe.png": ("Metal Wardrobe", 1, 1, 19999, False),
    "row-mystery-palette-exchange-coupon.png": ("Mystery Palette Exchange Coupon", 1, 1, 455555, False),
    "row-orange-potion-sold.png": ("Orange Potion", 0, 1, 140, True),
    "row-pet-equip-speed-scroll-intermediate-sold.png": ("Pet Equip Speed Scroll: Intermediate", 0, 1, 325000, True),
    "row-pink-angel-uniform.png": ("Pink Angel Uniform", 1, 1, 96666, False),
    "row-pink-angel-wing-cap.png": ("Pink Angel Wing Cap", 1, 1, 96666, False),
    "row-pink-angel-wing-shoes-sold.png": ("Pink Angel Wing Shoes", 0, 1, 84999, True),
    "row-sailor-outfit.png": ("Sailor Outfit", 1, 1, 149999, False),
    "row-sprout-antennae.png": ("Sprout Antennae", 1, 1, 15555, False),
    "row-tania-tartan-pants.png": ("Tania Tartan Pants", 1, 1, 96666, False),
    "row-vintage-hoodie-jacket.png": ("Vintage Hoodie Jacket", 1, 1, 96666, False),
    "row-zelya-s-golden-statue.png": ("Zelya’s Golden Statue", 1, 1, 8999, False),  # the curly apostrophe, with the pointer's hand at its end
    "row-yellow-snowboard-top.png": ("Yellow Snowboard Top", 1, 1, 96666, False),
    "row-yellow-snowboard-top-sold.png": ("Yellow Snowboard Top", 0, 1, 84999, True),
}


def _window_with(row):
    """A player shop's window, empty but for this row in its first place."""
    left, top, width, height = player_shop.ROW_PLACE
    window = np.zeros((top + player_shop.ROWS * player_shop.PITCH + 20, left + width + 30, 3), np.uint8)
    window[top:top + height, left:left + width] = row
    return window


@pytest.mark.parametrize("name, expected", ROWS.items())
def test_each_shop_row_reads_with_the_windows_letters_only(name, expected):
    window = _window_with(crop(name))
    found = reading("windows", player_shop._row, window, 0)
    assert isinstance(found, player_shop.PlayerShopRow)
    assert (found.name, found.count, found.per_bundle, found.price, found.sold) == expected
    assert reading("crossover", player_shop._row, window, 0) is None


# Signs no other set has, each cut from one line of LeafPeek's own captures (2026-12-19). "~" is in five titles; each of the others
# is in one, and Windows' own drawing is its second witness (design section 9)
SIGNS = {"~": "tilde", "$": "dollar", "]": "right-bracket", "^": "caret", "}": "right-brace"}


@pytest.mark.parametrize("letter, file", [*SIGNS.items(), ("j", "j")])
def test_the_signs_are_as_the_captures_show_them(letter, file):
    ink = (crop(f"names/{file}.png") == 0).all(axis=-1)
    glyph = Font.load("names", "windows").glyphs[letter]
    assert glyph.ink.shape == ink.shape and (glyph.ink == ink).all()


def as_the_game_draws() -> Font:
    """The Windows letters with the j and the signs standing where the captures show them, whatever the letters file says."""
    letters = dict(Font.load("names", "windows").glyphs) | {" ": glyphs.Glyph(np.zeros((11, 0), bool), 0, 3)}
    places = {"j": (1, 1), "~": (1, 0), "$": (1, 1), "]": (0, 1), "^": (0, 0), "}": (1, 0)}  # its empty columns, left and right
    for c, (before, after) in places.items():
        letters[c] = glyphs.Glyph((crop(f"names/{(SIGNS | {'j': 'j'})[c]}.png") == 0).all(axis=-1), before, after)
    return Font(letters)


def seller_window(name, right=0):
    """A window with this seller, centred as the game centres it, then moved `right` columns."""
    window = np.full((400, 512, 3), 120, np.uint8)
    top, left, width = player_shop.SELLER
    area, font = window[top:top + player_shop.LINE, left:left + width], as_the_game_draws()
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[font.draw(name, width=width, start=(width - font.advance(name)) // 2 + right)] = 255
    return window


def title_window(title):
    window = np.full((400, 512, 3), 120, np.uint8)
    top, left, width = player_shop.TITLE
    window[top:top + player_shop.LINE, left:left + width] = 255
    window[top:top + player_shop.LINE, left:left + width][as_the_game_draws().draw(title, width=width, start=player_shop.TITLE_PEN)] = 0
    return window


@pytest.mark.parametrize("name", ["jeeker", "jKeeker", "Keejer", "Kejjer", "Keekerj", "Keekej", "jej"])
def test_a_seller_with_a_j_reads_where_the_game_centres_it(name):
    assert reading("windows", player_shop._seller, seller_window(name)) == name
    assert reading("windows", player_shop._seller, seller_window(name, -1)) is None
    assert reading("windows", player_shop._seller, seller_window(name, 1)) is None


TITLES = ["~ Sale ~", "Sale~", "Sale $", "$2 each", "Sale 1]", "Sale ^.^", "Sale ^", "Sale }", "Jam ~$]^} jar~"]


@pytest.mark.parametrize("title", TITLES)
def test_a_title_with_a_new_sign_reads(title):
    assert reading("windows", player_shop._title, title_window(title)) == title


@pytest.mark.parametrize("form", sorted(HAND_FORMS))
def test_the_hand_never_shortens_a_seller_with_a_j_or_a_title_that_ends_in_a_new_sign(form):
    """The same text or nothing. The last sign is where it matters: without it, the title would still look whole."""
    colours, where = hand(form)
    for field, texts, draw in (("seller", ("jeeker", "Keekej"), seller_window), ("title", ("Sale~", "Sale $", "Sale 1]", "Sale ^", "Sale }"), title_window)):
        top, left, width = getattr(player_shop, field.upper())
        for text in texts:
            window = draw(text)
            whole = window[top:top + player_shop.LINE, left:left + width]
            ink = np.flatnonzero((whole == (255 if field == "seller" else 0)).all(axis=-1).any(axis=0))
            found = set()
            for x in range(left + int(ink[-1]) - 30, left + int(ink[-1]) + 6, 3):
                for y in (top - 30, top - 24, top - 12, top - 3, top + 2, top + 7, top + 12):
                    found.add(reading("windows", getattr(player_shop, f"_{field}"), pasted(window, colours, where, y, x)))
            assert found == {text, None}, (field, text)


def test_no_two_letters_beside_each_other_read_as_a_new_sign_nor_a_new_sign_as_others():
    """Every pair that holds the j or a new sign, with a space between them and without, reads as itself alone."""
    letters = as_the_game_draws().glyphs
    letters.pop("I")  # it looks exactly like an l
    drawn, font = Font(letters), reading("windows", gain_messages.font)
    for new in [*SIGNS, "j"]:
        for other in letters:
            if other != " ":
                for text in (new + other, other + new, f"{new} {other}", f"{other} {new}"):
                    ink = drawn.draw(text, width=60, start=4)
                    assert font.texts(ink[:, int(np.argmax(ink.any(axis=0))):], limit=3) == [text]


def overlay():
    return json.loads((glyphs.TEMPLATES / "windows" / "names.json").read_text(encoding="utf-8"))


def test_the_overlay_holds_only_letters_that_differ_and_none_is_still_predicted():
    shared = json.loads((glyphs.TEMPLATES / "names.json").read_text(encoding="utf-8"))
    letters = overlay()["letters"]
    assert set(letters) == set(">AMVXYdjmsvxyz") | set(SIGNS)
    assert not set(SIGNS) & set(shared)  # the Mac's font has none of them
    for c, entry in letters.items():
        if c in SIGNS:
            continue
        assert {k: entry[k] for k in ("rows", "before", "after")} != {k: shared[c][k] for k in ("rows", "before", "after")}
    assert not [c for c, entry in letters.items() if entry.get("predicted")]  # > was measured in the minimized bar's "<3>"
    assert "left_out" not in overlay()


@pytest.mark.parametrize("text", ["<1>", "<12>", "<3>", "x>y"])  # single words: `texts` reads no spaces
def test_a_text_with_a_predicted_letter_is_read_rightly_or_not_at_all(text):
    """A predicted letter's spacing comes from Windows' own drawing, not from a picture: a text holding it, drawn by either set,
    is read by the windows letters as itself or not at all, never as another text."""
    windows, shared = Font.load("names", "windows"), Font.load("names", "crossover")
    assert windows.texts(windows.draw(text, 200, start=2), start=2) == [text]
    assert set(windows.texts(shared.draw(text, 200, start=2), start=2)) <= {text}


def test_every_template_file_is_packaged():
    patterns = tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["leafpeek"]
    files = [p.relative_to(REPOSITORY / "leafpeek").as_posix() for p in glyphs.TEMPLATES.rglob("*") if p.is_file()]
    assert [f for f in files if not any(fnmatch.fnmatchcase(f, p) and f.count("/") == p.count("/") for p in patterns)] == []



MESOS = {"mesos-1549506.png": 1549506, "mesos-1550025.png": 1550025}


@pytest.mark.parametrize("name", sorted(MESOS))
def test_the_inventory_mesos_read_with_the_windows_comma_only(name):
    """Windows draws the comma's digits one column further on; every digit is drawn as on the Mac."""
    from leafpeek.builtin import inventory

    box = crop(name)
    window = np.full((300, 200, 3), 255, np.uint8)
    x, y, w, h = inventory.TOTAL
    window[y:y + h, x:x + w] = box
    assert reading("windows", inventory._mesos, window) == MESOS[name]
    assert reading("crossover", inventory._mesos, window) is None


def test_the_mesos_overlay_holds_only_the_comma():
    overlay = json.loads((glyphs.TEMPLATES / "windows" / "mesos.json").read_text(encoding="utf-8"))
    shared = json.loads((glyphs.TEMPLATES / "mesos.json").read_text(encoding="utf-8"))
    assert list(overlay["letters"]) == [","]
    assert overlay["letters"][","]["rows"] == shared[","]["rows"]
    assert overlay["letters"][","]["after"] == shared[","]["after"] + 1


@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_an_inventory_count_reads_with_either_set(font_set):
    """The counts stay shared: Windows draws them as the Mac does."""
    from leafpeek.builtin import slots

    assert reading(font_set, slots.count, crop("slot-mithril-ore-28.png")) == 28



def minimap_title(font_set, name):
    from leafpeek.builtin import minimap

    return reading(font_set, minimap.read_title, crop(f"minimap-{name}.png"))


@pytest.mark.parametrize("name, title", [("hidden-street-free-market-entrance", "Free Market Entrance"),
                                         ("hidden-street-free-market-2", "Free Market <2>"),
                                         ("hidden-street-monkey-swamp-i-1x", "Monkey Swamp I")])
def test_a_full_minimap_title_reads_with_the_windows_letters_only(name, title):
    assert minimap_title("windows", name).value.name == title
    assert minimap_title("crossover", name).value is None



@pytest.mark.parametrize("name, title", [("hidden-street-free-market-3", "Free Market <3>"),
                                         ("hidden-street-free-market-20", "Free Market <20>"),
                                         ("victoria-road-kerning-city-self-defence-item-store", "Kerning City Self-Defence Item Store")])
def test_a_minimized_minimap_bar_reads_with_the_windows_letters_only(name, title):
    """The bar alone, pasted into an empty minimap area. Its > is the one measured in these pictures."""
    from leafpeek.builtin import minimap

    bar = crop(f"minimap-bar-{name}.png")
    area = np.zeros((minimap.AREA.height, minimap.AREA.width, 3), np.uint8)
    area[2:2 + bar.shape[0], :bar.shape[1]] = bar
    assert reading("windows", minimap.read_title, area).value.name == title
    assert reading("crossover", minimap.read_title, area).value is None

@pytest.mark.parametrize("name", ["victoria-road-perion-street-corner", "warning-street-the-swamp-of-despair-i"])
def test_a_title_with_letters_that_touch_reads_as_nothing_with_the_shared_letters(name):
    """On Windows the W and a of "Warning", and the V and i of "Victoria", are one piece of ink each. The shared letters read
    such a title as no map at all, never as another."""
    found = minimap_title("crossover", name)
    assert found.value is None and found.reason == "unreadable"


def test_a_title_with_touching_letters_reads_with_the_windows_letters():
    """The windows letters hold each touching pair as one entry of two characters."""
    found = minimap_title("windows", "victoria-road-perion-street-corner").value
    assert (found.street, found.name) == ("Victoria Road", "Perion Street Corner")


@pytest.mark.parametrize("name, title", [
    ("warning-street-the-swamp-of-despair-i", ("Warning Street", "The Swamp of Despair I")), ("victoria-road-ellinia", ("Victoria Road", "Ellinia")),
    ("victoria-road-remains-cliff", ("Victoria Road", "Remains <Cliff>")), ("hidden-street-free-market-10", ("Hidden Street", "Free Market <10>")),
    ("hidden-street-happyville", ("Hidden Street", "Happyville")),
    *((f"hidden-street-free-market-{n}", ("Hidden Street", f"Free Market <{n}>")) for n in (3, 4, 5, 6, 7, 9, 18)),
    ("victoria-road-the-forest-of-wisdom", ("Victoria Road", "The Forest of Wisdom")),
    ("victoria-road-henesys", ("Victoria Road", "Henesys")), ("victoria-road-excavation-site-i", ("Victoria Road", "Excavation Site I")),
    ("kerning-city-subway-line-1-area-1", ("Kerning City Subway", "Line 1 <Area 1>")),
    ("victoria-road-tree-dungeon-forest-up-north-vi", ("Victoria Road", "Tree Dungeon, Forest Up North VI"))])
def test_the_titles_that_taught_the_rest_of_the_letters_read(name, title):
    """The l has the ink of the I, so without it Ellinia read as letters that no map has."""
    found = minimap_title("windows", name).value
    assert (found.street, found.name) == title
    assert minimap_title("crossover", name).value is None


def test_a_title_beside_an_icon_with_white_on_its_dark_edge_reads():
    """Forgotten Hollow's wreath: only 23 rows of its frame's last column are dark, where other icons have 33, and three of its white
    pixels stand one column further right. The cut is at double size."""
    from leafpeek.builtin import minimap

    found = reading("windows", minimap.read_title, crop("party-quest/minimap-title-174125.png")[::2, ::2]).value
    assert (found.street, found.name) == ("Hidden Street", "The Dimlit Path")


def as_windows_draws(font, text, letter_gap, space_gap):
    """A line's ink with each touching pair as its one entry, and whether two of its entries touch or overlap; None where a letter is not known."""
    ink, at, last, touching = np.zeros((11, 600), bool), 0, None, False
    for word in text.split(" "):
        inside = False
        while word:
            entry = next((pair for pair in font.letters if len(pair) > 1 and word.startswith(pair)), word[0])
            if entry not in font.letters:
                return None
            if last is not None:
                expected = font.expected_gap(last[-1], entry[0]) if inside else space_gap
                at += letter_gap if expected is None else expected
                touching |= expected is not None and expected < 1
            letter = font.letters[entry]
            ink[:, at:at + letter.shape[1]] |= letter
            at, last, inside, word = at + letter.shape[1], entry, True, word[len(entry):]
    return ink[:, :at], touching


@pytest.mark.parametrize("which, least, touch", [("street", 11, 0), ("name", 229, 5)])
def test_every_title_in_the_windows_letters_reads_as_itself_alone(which, least, touch):
    """A wrong map is worse than none. Each street and name that the letters can write, at every gap seen between letters and between words. One whose
    letters touch where no entry holds the pair, such as the y and w of Sleepywood, reads as nothing."""
    from leafpeek.builtin import minimap
    from leafpeek.tables import straight

    font = reading("windows", minimap.title_font)
    texts = {straight(getattr(one, which)) for one in minimap.maps.table()}
    read, silent = set(), set()
    for text in texts:
        for letter_gap, space_gap in product(font.letter_gaps, font.space_gaps):
            if (drawn := as_windows_draws(font, text, letter_gap, space_gap)) is not None:
                ink, touching = drawn
                found = set(font.fitting(font.readings(ink) or [], texts))
                assert found <= (set() if touching else {text}), text
                read |= found
                silent |= {text} if touching else set()
    assert len(read) >= least and len(silent) == touch


def test_the_minimap_overlay_is_learned_from_windows_pictures_alone():
    """Every shared letter not seen in a Windows title is left out, so the overlay gives exactly what was learned."""
    overlay = json.loads((glyphs.TEMPLATES / "windows" / "minimap.json").read_text(encoding="utf-8"))
    shared = json.loads((glyphs.TEMPLATES / "minimap.json").read_text(encoding="utf-8"))
    learned = set(overlay["letters"])
    assert {"Vi", "Wa"} <= learned  # touching pairs, learned as one entry each
    assert "W" not in learned and "V" not in learned  # never seen apart on Windows yet
    assert learned | set(overlay["left_out"]) >= set(shared["letters"])
    assert not learned & set(overlay["left_out"])
    # A key the overlay does not name would be the Mac's. Its pairs are those of the Windows title pictures.
    assert {"Mo", "wa", "Co"} <= set(overlay["pair_gaps"]) and {"pI", "yS"} <= set(overlay["word_pair_gaps"])
    assert set(overlay["pair_gaps"].values()) <= set(overlay["letter_gaps"])


NPC_ROWS = {  # side, name, price, count
    "npc-row-pointed-shovel.png": ("stock", "Pointed Shovel", 11700, None),
    "npc-row-triple-tipped-zamadar.png": ("stock", "Triple-Tipped Zamadar", 5800, None),
    "npc-row-brown-jangoon-armor.png": ("own", "Brown Jangoon Armor", 7000, None),
    "npc-row-mokbi-throwing-stars-700.png": ("own", "Mokbi Throwing Stars", 1700, 700),
    "npc-row-kumbi-throwing-stars-recharge.png": ("own", "Kumbi Throwing Stars", 1502, 1),  # the price under "Recharge"
}


def _npc_window_with(row, side):
    """An NPC shop's window, empty but for this row (from its slot's corner to the end of its colour) in the first place of a side."""
    from leafpeek.builtin import shop

    left, top = shop.PICTURE[side]
    window = np.zeros((376, 461, 3), np.uint8)
    window[top:top + row.shape[0], left:left + row.shape[1]] = row
    return window


@pytest.mark.parametrize("name, expected", NPC_ROWS.items())
def test_each_npc_shop_row_reads_with_the_windows_letters_only(name, expected):
    """The rows use the gain lines' letters and the mesos digits, so the names overlay is all they need."""
    from leafpeek.builtin import shop

    side = {"stock": shop.STOCK, "own": shop.OWN}[expected[0]]
    window = _npc_window_with(crop(name), side)
    found = reading("windows", shop._rows, window, side)[0]
    assert (found.name, found.price, found.count) == expected[1:]
    assert reading("crossover", shop._rows, window, side)[0] is None


def test_the_npc_shop_mesos_read_with_the_windows_comma_only():
    from leafpeek.builtin import shop

    window = np.full((376, 461, 3), 255, np.uint8)
    x, y, w, h = shop.TOTAL
    window[y:y + h, x:x + w] = crop("npc-mesos-1518206.png")
    assert reading("windows", shop._mesos, window) == 1518206
    assert reading("crossover", shop._mesos, window) is None


def test_a_description_whose_dot_is_covered_is_found_by_its_line():
    """The owner's report report-item-20261213-184541: Iron Truncheon's description moved up, the pointer over its dot. The crop
    is the box's columns and the line's row plus and minus 20 rows, from the frame halved as analyse reads it; only the pixels
    of the box's own text colours were kept sharp. So the hand is not in it, and nothing says that the dot is covered."""
    from leafpeek.builtin import descriptions

    found = reading("windows", descriptions.DescriptionPanel().locate, crop("description-covered-dot-line.png"))
    assert (found.value, found.reason) == (None, "no_dot")
