"""The debugger plugin, with made states and on the project owner's recordings."""

from pathlib import Path

import pytest

import leafpeek
from leafpeek.frames import data
from leafpeek.host.plugins import Manifest, areas_for_plugins, plain
from leafpeek.builtin.descriptions import Description, Equipment, Stat
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.plugin import Area, Box, Event, Row, State, Text, Value
from leafpeek.plugins.debugger import main
from leafpeek.plugins.debugger.main import ITEMS, LABELS, SAME_PLACE, boxes, items, last, noticed, plugin


def test_the_values_are_printed_above_their_places():
    values = {n: Value(v, 1.0, True) for n, v in {"character_name": "Somebody", "job": "Bandit", "hp": 13, "hp_max": 20}.items()}
    areas = {"name_text": Area(67, 108, 128, 11, "", 1), "job_text": Area(67, 94, 128, 11, "", 1), "hp_text": Area(224, 93, 90, 12, "", 1),
             "mp_text": Area(335, 93, 90, 12, "covered", 1), "exp_text": Area(451, 93, 106, 12, "", 1),
             "name_folded_text": Area(67, 108, 128, 11, "ambiguous", 1)}  # the name's own area, already outlined: not drawn again
    drawn = list(boxes(State(1.0, values, areas)))
    texts = {s.text: (s.x, s.y) for s in drawn if isinstance(s, Text)}
    assert texts == {"Bandit": (67, 66), "Somebody": (67, 80), "13/20": (224, 79), "covered": (335, 79)}  # EXP was not accepted yet
    assert len([b for b in drawn if isinstance(b, Box)]) == 5


def test_items_are_outlined_and_described():
    values = {
        "inventory": Inventory("use", (Slot("Red Potion", 44, 270, place=(0, 44, 32, 32)), Slot(empty=True, place=(36, 44, 32, 32)), Slot(place=(72, 44, 32, 32))), 1234),
        "shop": Shop((ShopItem("Leaf", 11, place=(4, 126, 199, 36)),), (None,), "etc", False, None),
        "descriptions": (Description("Blood Avarice", 6, None, None, Equipment("Claw", "Fast", (("level", 40), ("str", 0)), ("thief",), (Stat("Weapon Attack", 36, 7),), 0), (0, 0, 224, 200)),
                         Description("Meba", place=(238, 0, 60, 14)))}
    areas = {"inventory": Area(100, 50, 348, 552, "", 2), "shop": Area(500, 50, 922, 752, "", 2), "descriptions": Area(200, 300, 960, 760, "", 2)}
    shown = list(items(State(1.0, {n: Value(v, 1.0, True) for n, v in plain(values).items()}, areas, 2)))
    assert [r.parts[0] for r in shown if isinstance(r, Row)] == [
        "inventory: use, 1,234 mesos", "  1. 44 × Red Potion #270", "  3. unknown or covered",
        "shop: stock and own etc, ? mesos", "  1. Leaf, 11 mesos", "  2. unreadable or covered",
        "under the mouse: Blood Avarice (+6)", "     Claw, Fast, 0 enhancements left", "     for thief; needs level 40", "     Weapon Attack 36 (+7)", "worn: Meba"]
    assert [(b.x, b.y, b.width, b.height) for b in shown if isinstance(b, Box)] == [
        (100, 138, 64, 64), (244, 138, 64, 64), (508, 302, 398, 72), (200, 300, 448, 400), (676, 300, 120, 28)]
    assert not list(items(State(1.0, {n: Value(v, 1.0, False) for n, v in plain(values).items()}, {})))  # closed
    assert not list(items(State(9.0, {n: Value(v, 1.0, True) for n, v in plain(values).items()}, areas, 2)))  # not accepted for a while


@pytest.mark.parametrize("first, last, said", [
    (True, False, "start of the list shown"), (False, True, "end of the list shown"), (False, False, "middle of the list shown"),
    (True, True, "start and end of the list shown"), (None, None, "part of the list unknown"),
])
def test_a_player_shop_says_which_part_of_its_list_is_shown(first, last, said):
    shop = PlayerShop("Shop", "Seller", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)), None), first, last)
    shown = [r.parts[0] for r in items(State(1.0, {"player_shop": Value(plain(shop), 1.0, True)}, {"player_shop": Area(0, 0, 1024, 800, "", 2)}, 2))
             if isinstance(r, Row)]
    assert shown == [f"player shop: Shop by Seller, {said}", "  1. Leaf #4000000, 1 for 10 mesos, 3 left", "  2. unreadable or covered"]


@pytest.mark.parametrize("seller, player, shown, mine", [
    ("Seller", "Seller", True, True), ("Seller", "Someone Else", True, False), ("Seller", None, True, False),
    ("SeIIer", "Seller", True, True),  # the status bar offers the name with every capital I written as l; the seller is compared so
    ("Seller", "Seller", False, True),  # the status bar hidden: the last name read, as the Market Analyzer uses
])
def test_the_player_s_own_shop_is_shown_as_theirs_in_another_colour(seller, player, shown, mine):
    shop = PlayerShop("Shop", seller, (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)),), True, True)
    values = {"player_shop": Value(plain(shop), 1.0, True)}
    if player is not None:
        values["character_name_folded"] = Value(player, 1.0, shown)
    shown = list(items(State(1.0, values, {"player_shop": Area(0, 0, 1024, 800, "", 2)}, 2)))
    rows, boxes_drawn = [r for r in shown if isinstance(r, Row)], [b for b in shown if isinstance(b, Box)]
    assert rows[0].parts[0].startswith("your shop: " if mine else "player shop: ")
    assert {r.colour for r in rows} == {main.OWN if mine else main.GREEN} and {b.colour for b in boxes_drawn} == {main.OWN if mine else main.GREEN}


def test_everything_the_core_reads_is_shown():
    """A new reader has to be added to the debugger too."""
    assert {r.name for e in BUILT_IN_EXTENSIONS for r in e.readers} == {*LABELS, *ITEMS, *SAME_PLACE, "gain_lines"}


def test_the_last_events_are_listed():
    last.clear()
    for i in range(9):
        plugin.receive({"type": "event", "event": {"kind": "level_up", "session": 1, "time": float(i), "sequence": i, "data": {"old": 41, "new": 42, "across_gap": False}}})
    rows = [r.parts[0] for r in noticed(last, 10.0)]
    last.clear()
    assert len(rows) == 5 and rows[0] == "   2 s ago  level_up  old 41, new 42"


def test_the_debugger_is_told_about_the_events_it_lists():
    assert set(Manifest.read(Path(main.__file__).parent).events) == set(plugin._functions)


@pytest.mark.skipif(not data.recording_path("gains-2560").exists(), reason="needs the project owner's recording")
def test_what_is_read_in_a_recording_can_be_drawn():
    engine = leafpeek.Engine(frames=leafpeek.Replay("gains-2560"))
    engine.start()
    assert engine.wait(120)
    engine.stop()
    state = plain({"values": engine.state.snapshot(), "areas": areas_for_plugins(engine.state.areas())})  # as a plugin gets it
    assert list(boxes(State(1.0, {n: Value(**v) for n, v in state["values"].items()}, {n: Area(**a) for n, a in state["areas"].items()})))
