"""Names the table writes with a curly apostrophe (U+2019): two maps and five items. The game's letters that LeafPeek knows have only
the straight one, so a name read with it must find the table's. How the game draws the curly one has not been seen."""

from __future__ import annotations

from collections import Counter

import numpy as np
import pytest

import test_descriptions
from leafpeek.builtin import descriptions, gain_messages, player_shop, shop
from leafpeek.builtin.gain_messages import font
from leafpeek.extend import Reading
from leafpeek.tables import items, maps, straight
from test_minimap import bar, full, read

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
    assert table in {drawing.text for drawing in gain_messages._names(category).shown}  # a browser's lines are read by drawing


@pytest.mark.parametrize("name, found", ITEMS.items())
def test_a_description_gives_the_table_s_name(name, found):
    read = test_descriptions.read(test_descriptions.picture((name, descriptions.WHITE)))
    assert read.value is not None and [(d.name, d.id) for d in read.value] == [(name.replace("'", CURLY), found[0])]


def test_a_title_with_another_mark_in_the_apostrophe_s_place_finds_no_map():
    assert read(bar("Hidden Street", "Zelya.s Home")).reason == "not_in_table"
    assert read(bar("Hidden Street", "Zelyas Home")) == Reading.none("not_in_table")
