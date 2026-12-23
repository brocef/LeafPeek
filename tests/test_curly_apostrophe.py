"""Names the table writes with a curly apostrophe (U+2019): two maps and five items. The game's letters that LeafPeek knows have only
the straight one, so a name read with it must find the table's. In a shop's row and in a description's name the game draws the curly one with the same ink and one more
empty column after it (a real row: `row-zelya-s-golden-statue.png`, tests/test_windows_fonts.py)."""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import test_descriptions
import test_minimap_font
from leafpeek import cli
from leafpeek.builtin import descriptions, gain_messages, player_shop, shop
from leafpeek.builtin.gain_messages import font
from leafpeek.engine import samples
from leafpeek.extend import PanelPlace, Reading
from leafpeek.tables import equipment, items, maps, straight
from leafpeek.tables.seen import SeenItems
from leafpeek.tools import description_font, minimap_font
from test_market_analyzer import ITEMS as ITEM_LIST
from test_market_analyzer import Game, row
from test_minimap import bar, full, read
from test_shop_capital_i import window_of

CURLY = "\N{RIGHT SINGLE QUOTATION MARK}"
MAPS = {"Zelya's Home": 80004600, "Road's End": 80004700}
ITEMS = {"Nyroth's Mystery Deco Box": (2430001, "Use"), "Zelya's Bronze Statue": (3000069, "Setup"),
         "Zelya's Golden Statue": (3000070, "Setup"), "Zelya's Platinum Statue": (3000071, "Setup"),
         "Hearthkeeper's Lantern": (3000085, "Setup")}


def test_these_are_the_tables_names_with_a_curly_apostrophe():
    assert {straight(m.name): m.id for m in maps.table() if CURLY in m.street + m.name} == MAPS
    assert {straight(i.name): (i.id, i.category) for i in items.table() if CURLY in i.name} == ITEMS


def test_no_two_names_become_the_same_with_one_kind_of_apostrophe():
    """If a table refresh ever adds such a pair, the two could no longer be told apart by a reading."""
    for names in ({(m.street, m.name) for m in maps.table()}, {(i.category, i.name) for i in items.table()}):
        alike = Counter(tuple(straight(part) for part in name) for name in names)
        assert not [name for name, times in alike.items() if times > 1]


@pytest.mark.parametrize("drawn, name, map_id", [
    (drawn, name, map_id) for drawn in (bar, full) for name, map_id in MAPS.items()
    if drawn is bar or name != "Zelya's Home"])  # the full title's letters have no Z yet
def test_a_title_drawn_with_a_straight_apostrophe_finds_its_map(drawn, name, map_id):
    found = read(drawn("Hidden Street", name))
    assert isinstance(found.value, maps.Map) and found.value.id == map_id
    assert found.value.name == name.replace("'", CURLY)  # as the table writes it


@pytest.mark.parametrize("name, map_id", MAPS.items())
def test_a_title_is_found_with_either_apostrophe(name, map_id):
    for written in (name, name.replace("'", CURLY)):
        assert [m.id for m in maps.titled("Hidden Street", written)] == [map_id]


@pytest.mark.parametrize("name, found", ITEMS.items())
def test_an_item_is_found_with_either_apostrophe(name, found):
    (item_id, category), table = found, name.replace("'", CURLY)
    for written in (name, table):
        item = items.named(written)
        assert item is not None and (item.id, item.name) == (item_id, table)
        assert items.identify(written, category) == item and items.known(written, category) and items.known(written)
        assert items.shown_anywhere(written) == (table, item)
        begun = written[:written.index(" ") + 4] + "..."  # "Zelya's Bro..."
        assert items.identify(begun, category) == item and items.shown_anywhere(begun) == (table, item)
    assert table in items.names(category)


@pytest.mark.parametrize("name, found", ITEMS.items())
def test_the_lists_that_show_an_item_give_the_table_s_name(name, found):
    """An NPC shop row, a player shop row and a gain message drawn with the straight apostrophe."""
    table, category = name.replace("'", CURLY), found[1]
    assert shop._named(name, items.in_tab(category.lower()), np.zeros((36, 36, 3), np.uint8)) == (table, items.named(table))
    assert shop._named(name, None, np.zeros((36, 36, 3), np.uint8)) == (table, items.named(table))
    line = np.empty((player_shop.LINE, player_shop.TEXT_WIDTH, 3), np.uint8)
    line[:] = player_shop.FOR_SALE[1]
    line[font().draw(name, player_shop.TEXT_WIDTH, start=4)] = player_shop.FOR_SALE[0]
    text = player_shop._row_line(line, *player_shop.FOR_SALE, False)
    assert text is not None and items.shown_anywhere(text) == (table, items.named(table))
    assert gain_messages.item_name(name.replace("I", "l"), category) == name  # the event takes the table's name (helpers/gains.py)
    assert table in gain_messages._names(category).shown  # a browser's lines are read by drawing


@pytest.mark.parametrize("name, found", ITEMS.items())
def test_a_shop_s_row_drawn_with_the_curly_apostrophe_is_read(name, found):
    ink = gain_messages._curly().draw(name, player_shop.TEXT_WIDTH, start=4)
    assert (ink != font().draw(name, player_shop.TEXT_WIDTH, start=4)).any() and font().texts(ink) == []
    line = np.empty((player_shop.LINE, player_shop.TEXT_WIDTH, 3), np.uint8)
    line[:] = player_shop.FOR_SALE[1]
    line[ink] = player_shop.FOR_SALE[0]
    text = player_shop._row_line(line, *player_shop.FOR_SALE, False)
    assert text is not None and items.shown_anywhere(text) == (name.replace("'", CURLY), items.named(name))
    npc = gain_messages._curly().draw(name, 160, start=shop.ROW_PEN)
    assert shop._text(npc.tobytes(), 160) == name.replace("I", "l")


@pytest.mark.parametrize("text", ["Hero's Gladius", "Players'", "'", "It's Zelya's"])
def test_a_text_that_reads_with_the_straight_apostrophe_has_one_reading(text):
    for letters in (font(), gain_messages._curly()):
        ink = letters.draw(text.replace("I", "l"), 160, start=4)
        assert gain_messages.shop_texts(ink) == [text.replace("I", "l")]


@pytest.mark.parametrize("name, found", ITEMS.items())
def test_a_description_gives_the_table_s_name(name, found):
    read = test_descriptions.read(test_descriptions.picture((name, descriptions.WHITE)))
    assert read.value is not None and [(d.name, d.id) for d in read.value] == [(name.replace("'", CURLY), found[0])]


@pytest.mark.parametrize("name", ITEMS)
def test_a_description_s_name_drawn_with_the_curly_apostrophe_is_read(name):
    bold = descriptions._bold(14)
    ink = gain_messages.with_curly(bold).draw(name)
    assert bold.texts(ink, limit=40) == []
    found = descriptions._all(14, ink)
    assert name.replace("I", "l") in {text.replace("I", "l") for text in found}


def test_a_title_with_another_mark_in_the_apostrophe_s_place_finds_no_map():
    assert read(bar("Hidden Street", "Zelya.s Home")).reason == "not_in_table"
    assert read(bar("Hidden Street", "Zelyas Home")) == Reading.none("not_in_table")


def test_no_equipment_has_a_curly_apostrophe():
    """The equipment table's lookups (`of`, `named`) and the Market Analyzer's check of which shop row a description is under
    (`verdict._matches`, for equipment alone) compare names as they are written. If this fails, they need `straight` too."""
    table = equipment._table()
    assert not [name for name in table.by_name if CURLY in name]
    assert not [scroll.name for scrolls in table.scrolls.values() for scroll in scrolls if CURLY in scroll.name]


# Learning letters: in the straight form, so that no second letter with the straight apostrophe's ink can arise

STATUES = [name for name in ITEMS if name.endswith("Statue")]


@pytest.mark.parametrize("name", ITEMS)
def test_a_row_s_text_gives_the_table_s_name_as_a_candidate(name):
    table = name.replace("'", CURLY)
    for written in (name, table):
        assert descriptions.candidates(written) == [table]
        assert descriptions.candidates(written[:written.index(" ") + 4] + "...") == [table]  # "Zelya's Bro..."


def bold_but(*unknown):
    """The shared bold letters' ink, less those named: what the learning starts from."""
    return {c: g.ink for c, g in descriptions._bold(14).glyphs.items() if c != " " and c not in unknown}


def statue_lines():
    """The name line of each statue's description over its shop row, as `description-font` takes it from a picture. The row is a read
    one, whose name is the table's."""
    found = []
    for name in STATUES:
        areas, pixels = {}, test_descriptions.shop_frame(["Opal", name], name=name)
        readings = dict(description_font.analyse(pixels, description_font.EXTENSIONS, areas=areas))
        (table, item), value = items.shown_anywhere(name), readings["player_shop"].value
        read = player_shop.PlayerShopRow(table, item.id, item.category, 1, 1, 10, False, (0, 0, 0, 0))
        readings["player_shop"] = Reading.of(replace(value, rows=(None, read, *value.rows[2:])))
        ink, text = descriptions.name_line(pixels, readings, areas)
        assert text == name.replace("'", CURLY)
        found.append(description_font.Line(ink, tuple(descriptions.candidates(text)), name))
    return found


def test_the_rows_of_the_statues_teach_the_straight_apostrophe_and_no_curly_one():
    """The three names agree on the apostrophe's ink, so a curly one would be learned beside the straight one the letters have."""
    for known in (bold_but("'"), bold_but()):
        letters, report = description_font.learn(statue_lines(), known)
        assert report == [(name, f"taken: {name}") for name in STATUES]
        assert "'" in letters and not [c for c in letters if CURLY in c]


def test_one_name_in_both_spellings_is_one_name_to_the_learning():
    """A letter is learned only when lines of two different names agree on it."""
    line = statue_lines()[0]
    both = [description_font.Line(line.ink, (written,), written) for written in (STATUES[0], STATUES[0].replace("'", CURLY))]
    letters, report = description_font.learn(both, bold_but("B"))
    assert [outcome for _, outcome in report] == [f"taken: {STATUES[0]}"] * 2 and "B" not in letters


def test_a_sample_is_kept_once_whichever_way_its_row_gives_the_name(tmp_path, monkeypatch):
    """A row that was read gives the table's spelling, and the name line of one whose price is covered the straight one."""
    line, table = statue_lines()[0], STATUES[0].replace("'", CURLY)
    for text in (STATUES[0], table):
        monkeypatch.setattr(samples.Samples, "_line", staticmethod(lambda *_: (line.ink, text)))
        keeper = samples.Samples(tmp_path)
        for _ in range(2):  # a line is kept only when the frame before showed it too
            keeper.keep(None, {}, {}, "windows")
        keeper.wait()
    sample, = tmp_path.rglob("*.json")
    assert json.loads(sample.read_text(encoding="utf-8"))["candidates"] == [table]


def test_a_map_title_typed_with_the_curly_apostrophe_teaches_the_straight_one(monkeypatch):
    ink = [test_minimap_font.drawn([*part]) for part in ("Hidden Street", "Road's End")]
    monkeypatch.setattr(minimap_font, "frames", lambda source: [Path("1.png")])
    monkeypatch.setattr(minimap_font.pictures, "read", lambda path: None)
    monkeypatch.setattr(minimap_font, "lines_of", lambda pixels: tuple(ink))
    for typed in ("Road's End", f"Road{CURLY}s End"):
        lines = minimap_font.titled_lines("recording", "Hidden Street", typed)
        for known in (test_minimap_font.known_but("'"), test_minimap_font.known_but()):
            font, unsettled = minimap_font.learn(lines, known)
            assert "'" in font.letters and not [c for c in font.letters if CURLY in c] and unsettled == []


# Other places where a straight and a curly spelling meet

def learn_pictures():
    path = Path(__file__).parent.parent / "tools" / "learn_pictures.py"
    spec = importlib.util.spec_from_file_location("learn_pictures", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("by_hand", [STATUES[0], STATUES[0].replace("'", CURLY)])
def test_a_picture_named_by_hand_keeps_its_name_when_a_shop_row_shows_it(by_hand, tmp_path, monkeypatch):
    tool, window = learn_pictures(), window_of([STATUES[0]])
    named, = (r for r in shop._rows(window, shop.OWN) if r)
    assert named.name == STATUES[0].replace("'", CURLY)
    picture = shop.slot(window, shop.OWN, 0)[2:34, 2:34]
    table = tmp_path / "pictures.json"
    table.write_text(json.dumps({"pictures": {tool.slots.fingerprint(picture): by_hand}}), encoding="utf-8")
    monkeypatch.setattr(tool, "TABLE", table)
    monkeypatch.setattr(tool, "PICTURES", tmp_path / "item-pictures")
    monkeypatch.setattr(tool, "frames", lambda recording: [(f"{i}.png", window) for i in range(tool.OFTEN)])
    monkeypatch.setattr(tool.shop.ShopWindow, "locate", lambda self, pixels: PanelPlace(0, 0))
    monkeypatch.setattr(tool.inventory.InventoryWindow, "locate", lambda self, pixels: None)
    tool.main(["recording"])
    assert list(json.loads(table.read_text(encoding="utf-8"))["pictures"].values()) == [by_hand]


def test_a_learned_picture_s_name_is_not_taken_for_another_item_s_for_its_apostrophe(tmp_path):
    """A name learned while the table lacked the item is kept as it was read, with the straight one; the table then brings the curly one."""
    seen, art = SeenItems(tmp_path), np.zeros((32, 32, 3), np.uint8)
    seen.picture("0123456789abcdef", art, STATUES[0])
    seen.picture("0123456789abcdef", None, STATUES[0].replace("'", CURLY))
    assert seen.named("0123456789abcdef") == STATUES[0]
    seen.picture("0123456789abcdef", None, STATUES[1])
    assert seen.named("0123456789abcdef") is None  # two items


@pytest.mark.parametrize("mark", ["'", CURLY])
def test_the_items_command_finds_names_typed_with_either_apostrophe(mark, capsys):
    assert cli.main(["items", "--find", f"zelya{mark}s"]) == 0
    shown = capsys.readouterr().out
    assert "items: 5" in shown and f"Zelya{CURLY}s Bronze Statue" in shown
    assert "maps: 1" in shown and f"Hidden Street / Zelya{CURLY}s Home" in shown


@pytest.mark.parametrize("mark", ["'", CURLY])
def test_the_market_analyzer_s_search_finds_names_typed_with_either_apostrophe(mark):
    """A player shop row gives the table's spelling, so that is how the scans are kept."""
    game, table = Game(), STATUES[0].replace("'", CURLY)
    game.visit([row(table, 100)])
    game.visit([row(STATUES[1].replace("'", CURLY), 100)])
    assert game.searched(STATUES[0].replace("'", mark).lower())[0] == table
    _, _, tables = game.searched(f"zelya{mark}s")
    assert {r["cells"][0]["text"] for r in tables[ITEM_LIST]["rows"]} == {table, STATUES[1].replace("'", CURLY)}
