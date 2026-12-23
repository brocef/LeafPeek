"""The debugger plugin, with made states and on the project owner's recordings."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import pytest
import yaml

import leafpeek
from leafpeek.frames import data
from leafpeek.host.plugins import Manifest, areas_for_plugins, plain
from leafpeek.builtin.descriptions import Description, Equipment, EquipmentNumbers, Stat
from leafpeek.builtin.gain_messages import GainLine
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.overlay import Button
from leafpeek.plugin import Area, Box, Event, Row, State, Text, Value
from leafpeek.plugins.debugger import main
from test_host import Display, until
from test_status_bar import frame_with
from leafpeek.plugins.debugger.main import AREA_SETTINGS, ITEMS, LABELS, SAME_PLACE, SETTINGS, boxes, items, last, noticed, plugin, setting_for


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


def test_numbers_are_listed_only_where_the_description_has_none():
    """A name or word that does not read leaves `descriptions` without the stats: they are then shown from `equipment_numbers`."""
    place = (0, 0, 224, 200)
    kit = Equipment("Claw", "Fast", (("level", 40),), ("thief",), (Stat("Weapon Attack", 36, 7),), 0)
    read = EquipmentNumbers(kit.stats, 0, "Claw", "Blood Avarice", 6, None, place, False)
    nameless = EquipmentNumbers((Stat("STR", 4, 0), Stat("Weapon Def.", 49, -1)), 7, None, None, None, None, place, False)
    nothing = EquipmentNumbers(None, None, None, "Meba", 0, None, place, False)
    rows = ["worn: name not read, Type not read, 7 enhancements left", "     STR 4", "     Weapon Def. 49 (-1)"]

    def texts(values, **settings):
        return [r.parts[0] for r in main.numbers(_state(values, {}), **settings)]

    whole = (Description("Blood Avarice", 6, None, None, kit, place), Description("Meba", place=place))
    assert texts({"descriptions": whole, "equipment_numbers": (read, nothing)}) == []
    assert texts({"descriptions": whole, "equipment_numbers": (read, nameless)}) == rows
    assert texts({"equipment_numbers": (nothing, nameless)}) == rows  # `descriptions` did not read at all
    assert texts({"equipment_numbers": (nothing, nameless)}, shown=frozenset()) == []
    assert not list(main.numbers(State(9.0, {"equipment_numbers": Value(plain((nameless,)), 1.0, True)}, {}, 2, picture_time=9.0)))  # an older picture's


@pytest.mark.parametrize("first, last, said, one, two", [
    (True, False, "start of the list shown", "  1", "  2"), (False, True, "end of the list shown", " 7?", " 8?"),
    (False, False, "middle of the list shown", "?+1", "?+2"), (True, True, "start and end of the list shown", "  1", "  2"),
    (None, None, "part of the list unknown", "?+1", "?+2"),
])
def test_a_player_shop_says_which_part_of_its_list_is_shown(first, last, said, one, two):
    shop = PlayerShop("Shop", "Seller", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)), None), first, last)
    shown = [r.parts[0] for r in items(State(1.0, {"player_shop": Value(plain(shop), 1.0, True)}, {"player_shop": Area(0, 0, 1024, 800, "", 2)}, 2))
             if isinstance(r, Row)]
    assert shown == [f"player shop: Shop by Seller, {said}", f"{one}. Leaf #4000000, 1 for 10 mesos, 3 left", f"{two}. unreadable or covered"]


@pytest.mark.parametrize("first, last, position, said", [
    (False, False, 93, "middle of the list shown, scroll bar at 93 of 186"),
    (True, False, 0, "start of the list shown, scroll bar at 0 of 186"),  # 0 is a position, shown like any other
    (False, False, None, "middle of the list shown"),  # a guard against going backwards: the line as before the change
])
def test_a_player_shop_says_where_its_scroll_bar_is_when_known(first, last, position, said):
    """Criterion 9."""
    shop = PlayerShop("Shop", "Seller", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)),), first, last, position)
    shown = [r.parts[0] for r in items(State(1.0, {"player_shop": Value(plain(shop), 1.0, True)}, {"player_shop": Area(0, 0, 1024, 800, "", 2)}, 2))
             if isinstance(r, Row)]
    assert shown[0] == f"player shop: Shop by Seller, {said}"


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
    """A new reader has to be added to the debugger too, under one of its settings."""
    names = {r.name for e in BUILT_IN_EXTENSIONS for r in e.readers}
    assert names == {*LABELS, *ITEMS, *SAME_PLACE, "gain_lines"}
    assert not (set(LABELS) & set(AREA_SETTINGS) or set(LABELS) & SAME_PLACE or set(AREA_SETTINGS) & SAME_PLACE)
    assert all(setting_for(name) in SETTINGS for name in names - SAME_PLACE)
    # a new reader that comes with LeafPeek is a read area only when it has a label; otherwise it needs a place in AREA_SETTINGS
    assert {name for name in names - SAME_PLACE if setting_for(name) == "show_read_areas"} == set(LABELS)
    assert {*AREA_SETTINGS.values(), "show_read_areas", "show_recent_events"} == set(SETTINGS)  # every setting covers something


def test_the_last_events_are_listed():
    last.clear()
    for i in range(9):
        plugin.receive({"type": "event", "event": {"kind": "level_up", "stint": 1, "time": float(i), "sequence": i, "data": {"old": 41, "new": 42, "across_gap": False}}})
    rows = [r.parts[0] for r in noticed(last, 10.0)]
    last.clear()
    assert len(rows) == 5 and rows[0] == "   2 s ago  level_up  old 41, new 42"


def test_the_debugger_is_told_about_the_events_it_lists():
    assert set(Manifest.read(Path(main.__file__).parent).events) == set(plugin._functions)


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path("gains-2560").exists(), reason="needs the project owner's recording")
def test_what_is_read_in_a_recording_can_be_drawn():
    engine = leafpeek.Engine(frames=leafpeek.Replay("gains-2560"))
    engine.start()
    assert engine.wait(120)
    engine.stop()
    state = plain({"values": engine.state.snapshot(), "areas": areas_for_plugins(engine.state.areas())})  # as a plugin gets it
    assert list(boxes(State(1.0, {n: Value(**v) for n, v in state["values"].items()}, {n: Area(**a) for n, a in state["areas"].items()})))


# Every kind of thing the Debugger draws, on made states

ALL_ON = Path(__file__).parent / "fixtures" / "debugger" / "all-on.json"  # the whole drawing of `everything()`, made from the code before its settings


@pytest.fixture
def fresh():
    """The module's plugin, its list of events and its memory of covered rows are shared by every test: each starts and ends with no
    settings, no events and nothing remembered."""
    last.clear()
    main.seen.clear()
    plugin.receive({"type": "settings", "settings": {}})
    yield
    last.clear()
    main.seen.clear()
    plugin.receive({"type": "settings", "settings": {}})


def _state(values, areas):
    return State(1.0, {n: Value(v, 1.0, True) for n, v in plain(values).items()}, areas, 2)


def everything():
    """An inventory, an NPC shop, a player shop, descriptions, gain lines, an HP that was read and an MP that was not."""
    values = {
        "inventory": Inventory("use", (Slot("Red Potion", 44, 270, place=(0, 44, 32, 32)), Slot(empty=True, place=(36, 44, 32, 32)), Slot(place=(72, 44, 32, 32))), 1234),
        "shop": Shop((ShopItem("Leaf", 11, place=(4, 126, 199, 36)),), (None,), "etc", False, None),
        "player_shop": PlayerShop("Shop", "Seller", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)), None), True, False),
        "descriptions": (Description("Blood Avarice", 6, None, None, Equipment("Claw", "Fast", (("level", 40), ("str", 0)), ("thief",), (Stat("Weapon Attack", 36, 7),), 0), (0, 0, 224, 200)),
                         Description("Meba", place=(238, 0, 60, 14))),
        "gain_lines": (GainLine("exp", 120), GainLine("item", 1, "Leaf")),
        "hp": 13, "hp_max": 20}
    areas = {"inventory": Area(100, 50, 348, 552, "", 2), "shop": Area(500, 50, 922, 752, "", 2), "player_shop": Area(0, 0, 1024, 800, "", 2),
             "descriptions": Area(200, 300, 960, 760, "", 2), "gain_lines": Area(2000, 1200, 400, 100, "", 2),
             "hp_text": Area(448, 1386, 180, 24, "", 2), "mp_text": Area(670, 1386, 180, 24, "covered", 2)}
    return _state(values, areas)


def unread():
    """The inventory, both shops, the descriptions and the gain lines not read, each with its reason, and an HP that was read."""
    areas = {name: Area(100 * i, 50, 300, 300, f"{name} covered", 2) for i, name in enumerate(("inventory", "shop", "player_shop", "descriptions", "gain_lines"))}
    return _state({"hp": 13, "hp_max": 20}, {**areas, "hp_text": Area(448, 1386, 180, 24, "", 2)})


def drawn(state, **off):
    """The Debugger's whole drawing, as JSON holds it, with the settings named in `off` set as given and the rest on."""
    plugin.receive({"type": "settings", "settings": {**{name: True for name in SETTINGS}, **off}})
    return json.loads(json.dumps(plugin.drawing(state)))


def level_up(time=0.5):
    plugin.receive({"type": "event", "event": {"kind": "level_up", "stint": 1, "time": time, "sequence": 1, "data": {"old": 41, "new": 42, "across_gap": False}}})


def test_with_everything_on_the_drawing_is_as_before(fresh):
    level_up()
    assert drawn(everything()) == json.loads(ALL_ON.read_text(encoding="utf-8"))


def _all(drawing):
    return [*drawing["shapes"], *drawing["panel"]]


def _less(whole, part):
    """`whole` with the items of `part` taken out, in order, each once; None when `part` is not all in it."""
    rest, left = [], list(part)
    for item in whole:
        if left and item == left[0]:
            left.pop(0)
        else:
            rest.append(item)
    return None if left else rest


def _texts(items):
    return [i.get("text") or i["parts"][0]["text"] for i in items if "text" in i or "parts" in i]


@pytest.mark.parametrize("setting", SETTINGS)
def test_each_setting_hides_only_its_own(fresh, setting):
    """Criterion 3: the drawing with only one setting on is that setting's part; the seven parts make up the whole drawing, each item
    in exactly one; and turning one off takes out exactly its part, in order."""
    level_up()
    whole = drawn(everything())
    parts = {name: drawn(everything(), **{other: other == name for other in SETTINGS}) for name in SETTINGS}
    for kind in ("shapes", "panel"):
        rest = whole[kind]
        for name in SETTINGS:
            rest = _less(rest, parts[name][kind])
            assert rest is not None, name
        assert rest == []
    own, off = parts[setting], drawn(everything(), **{setting: False})
    assert off["shapes"] == _less(whole["shapes"], own["shapes"]) and off["panel"] == _less(whole["panel"], own["panel"])
    texts, boxes_drawn = _texts(_all(own)), [(s["x"], s["y"]) for s in own["shapes"] if s["shape"] == "box"]
    expected = {
        "show_inventory": (["inventory: use, 1,234 mesos", "  1. 44 × Red Potion #270", "  3. unknown or covered", "1", "3"], [(100, 138), (244, 138)]),
        "show_shops": (["shop: stock and own etc, ? mesos", "  1. Leaf, 11 mesos", "  2. unreadable or covered", "1"], [(508, 302)]),
        "show_player_shops": (["player shop: Shop by Seller, start of the list shown", "  1. Leaf #4000000, 1 for 10 mesos, 3 left", "  2. unreadable or covered", "1"],
                              [(10, 312)]),
        "show_descriptions": (["under the mouse: Blood Avarice (+6)", "     Claw, Fast, 0 enhancements left", "     for thief; needs level 40", "     Weapon Attack 36 (+7)",
                               "worn: Meba"], [(200, 300), (676, 300)]),
        "show_gain_messages": (["exp 120", "item 1 Leaf"], [(2000, 1200)]),
        "show_read_areas": (["13/20", "covered"], [(448, 1386), (670, 1386)]),
        "show_recent_events": (["   0 s ago  level_up  old 41, new 42"], []),
    }[setting]
    assert sorted(texts) == sorted(expected[0]) and boxes_drawn == expected[1]
    if setting == "show_recent_events":
        assert not own["shapes"]
    else:
        assert all(r["parts"][0]["text"] != "   0 s ago  level_up  old 41, new 42" for r in own["panel"])


def _at(drawing, area):
    return [s for s in drawing["shapes"] if (s["x"], s["y"]) in ((area.x, area.y), (area.x, area.y - 28))]


def test_an_unread_gain_area_follows_its_setting(fresh):
    """Criterion 3, on a second state: the red box of the gain lines and its reason go with show_gain_messages, and nothing else."""
    state = unread()
    whole, area = drawn(state), state.areas["gain_lines"]
    red = _at(whole, area)
    assert [s.get("text") for s in red] == [None, "gain_lines covered"] and red[0]["colour"] == main.RED
    assert drawn(state, show_gain_messages=False)["shapes"] == _less(whole["shapes"], red)
    for other in set(SETTINGS) - {"show_gain_messages"}:
        assert _at(drawn(state, **{other: False}), area) == red, other


@pytest.mark.parametrize("name, setting", AREA_SETTINGS.items())
def test_an_item_area_that_was_not_read_follows_its_item_s_setting(fresh, name, setting):
    """Criterion 4."""
    state = unread()
    area = state.areas[name]
    assert [s.get("text") for s in _at(drawn(state), area)] == [None, f"{name} covered"]
    assert not _at(drawn(state, **{setting: False}), area)
    assert [s.get("text") for s in _at(drawn(state, show_read_areas=False), area)] == [None, f"{name} covered"]


def test_a_player_s_own_reader_is_one_of_the_read_areas(fresh):
    """Criterion 5."""
    state = State(1.0, {"my_value": Value(3, 1.0, True)}, {"my_reader": Area(10, 20, 30, 40, "", 1)})
    assert drawn(state)["shapes"] == [{"shape": "box", "x": 10, "y": 20, "width": 30, "height": 40, "colour": main.GREEN}]
    assert drawn(state, show_read_areas=False)["shapes"] == []


def test_events_are_kept_while_their_list_is_hidden(fresh):
    """Criterion 7."""
    state = State(10.0, {}, {})
    plugin.receive({"type": "settings", "settings": {"show_recent_events": False}})
    for i in range(3):
        level_up(float(i))
    assert plugin.drawing(state)["panel"] == []
    plugin.receive({"type": "settings", "settings": {"show_recent_events": True}})
    assert [r["parts"][0]["text"][:10] for r in plugin.drawing(state)["panel"]] == ["   8 s ago", "   9 s ago", "  10 s ago"]


# Its settings, declared and through a host

def test_the_settings_are_declared():
    """Criterion 1, first half."""
    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    assert tuple(declared) == SETTINGS
    for name, setting in declared.items():
        assert set(setting) == {"type", "default", "description"} and setting["type"] == "boolean" and setting["default"] is True, name
        assert isinstance(setting["description"], str) and "\n" not in setting["description"] and len(setting["description"]) < 200, name


def test_the_settings_file_is_made_with_them_all_on(tmp_path, monkeypatch):
    """Criterion 1, second half: a declaration the host refused would be missing from the file."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    leafpeek.Host(PushInput(), tmp_path)
    on_disk = yaml.safe_load((tmp_path / "settings" / "plugins" / "debugger.yaml").read_text(encoding="utf-8"))
    assert list(on_disk) == ["started", "shown", *SETTINGS] and all(value is True for value in on_disk.values())


STATUS_BAR = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()


@pytest.fixture
def host(tmp_path, monkeypatch):
    """A host that is reading the status bar, with the Debugger drawing its EXP."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host = leafpeek.Host(PushInput(), tmp_path)
    host.start()
    try:
        until(lambda: _exp_drawn(host))
        yield host
    finally:
        host.stop()


def _drawn(host):
    """What the Debugger draws, after sending the picture again: 3 seconds without a picture count as the game lost. For every
    wait in a test that uses `host`."""
    host.engine._frames.submit(STATUS_BAR)
    return _debugger(host)


def _exp_drawn(host):
    return "244913 75.53%" in [s.get("text") for s in _drawn(host)["shapes"]]


def _debugger(host):
    return next(p for p in host.view()["plugins"] if p["name"] == "debugger")


def test_the_first_picture_s_events_are_listed_however_late_the_debugger_starts(tmp_path, monkeypatch):
    """First events, criterion 2: the engine handles the picture before any plugin's program is started."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host, frame = leafpeek.Host(PushInput(), tmp_path), frame_with("level-41")
    host.engine.process(Observation(time.monotonic(), frame.window, frame.pixels, None))

    def listed(kind):
        texts = [piece.get("text", "") for part in _debugger(host)["panel"] for piece in part.get("pieces", ())]
        return sum(f"  {kind}  " in text for text in texts)

    host.start()
    try:
        until(lambda: listed("stint_started") and listed("game_window_found"))
        assert listed("stint_started") == listed("game_window_found") == 1
    finally:
        host.stop()


def test_a_host_stopped_before_it_started_leaves_no_subscription(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host, frame = leafpeek.Host(PushInput(), tmp_path), frame_with("level-41")
    events = host._by_name["debugger"]._events
    host.stop()
    host.engine.process(Observation(time.monotonic(), frame.window, frame.pixels, None))
    assert events.poll() == []


def _pid(host):
    return host._by_name["debugger"]._process._program.pid


def test_a_setting_applies_without_a_restart(host, tmp_path):
    """Criterion 8, with show_read_areas (the plan's decision 6): the status bar is the only picture a test host reads."""
    pid = _pid(host)

    def outlines():
        return {(s["x"], s["y"]) for s in _drawn(host)["shapes"] if s["shape"] == "outline"}

    beside = set()  # the areas of the other settings, kept from the look that found everything drawn

    def all_drawn():
        exp = _exp_drawn(host)  # first, since it sends the picture: with the game lost there are no areas until it has
        beside.clear()
        beside.update((a.x, a.y) for name, a in host.engine.state.areas().items() if setting_for(name) != "show_read_areas")
        return exp and beside and not outlines() <= beside  # the status bar's boxes

    until(all_drawn)
    host.send({"type": "setting", "owner": "debugger", "name": "show_read_areas", "value": False})
    # what is left is drawn at the areas of the other settings only (the gain lines' box, beside the status bar)
    until(lambda: not _exp_drawn(host) and outlines() and outlines() <= beside)
    assert _pid(host) == pid
    assert yaml.safe_load((tmp_path / "settings" / "plugins" / "debugger.yaml").read_text(encoding="utf-8"))["show_read_areas"] is False


def _handle_count(plugins):
    return sum(isinstance(s, Button) and s.drag is not None and bool(s.text) for s in Display(plugins).now())  # a card's title bar


def has_handle(view, name):
    """Whether the overlay draws a card for this plugin, which is dragged by its title bar: the plugin's view is drawn on its own
    (spec decision 9), and compared with no plugin at all, since the dock's mark drags too (it has no text)."""
    return _handle_count([p for p in view["plugins"] if p["name"] == name]) > _handle_count([])


def _with_handles(view):
    return {p["name"] for p in view["plugins"] if has_handle(view, p["name"])}


def test_with_everything_off_the_debugger_draws_nothing_and_keeps_running(host):
    """Criterion 9: no shapes and an empty panel, so the overlay draws no panel or handle for it; it still gets states."""
    until(lambda: _drawn(host) and has_handle(host.view(), "debugger"))  # its panel may come a drawing later than the EXP the fixture waits for
    pid, before = _pid(host), _with_handles(host.view())
    assert "debugger" in before
    for name in SETTINGS:
        host.send({"type": "setting", "owner": "debugger", "name": name, "value": False})
    until(lambda: not (drawn := _drawn(host))["shapes"] and not drawn["panel"])
    view = host.view()
    after = _with_handles(view)
    # Only the debugger's handle goes. A plugin whose first panel arrives late (the market analyzer on Windows) may join `after`.
    assert _debugger(host)["on"] and "debugger" not in after and before - {"debugger"} <= after
    assert not [s for s in Display(view["plugins"]).now() if getattr(s, "text", None) == "244913 75.53%"]
    host.send({"type": "setting", "owner": "debugger", "name": "show_read_areas", "value": True})
    until(lambda: _exp_drawn(host))
    assert _pid(host) == pid


# What the mouse covers, drawn from the Debugger's memory of earlier pictures (item 2026-12-13-debugger-overlay-keep-drawing-...).
# The memory is the plugin's own, not the game state's, which keeps whole values only.

SHOP_AREA = Area(0, 0, 1024, 800, "", 2)
KEY = {"title": "Shop", "seller": "Seller", "first_row_visible": True, "last_row_visible": False, "scroll_position": 0}


def _shop_row(n, price=None):
    return {"name": "Leaf", "id": 4000000, "category": "Etc", "count": 3, "per_bundle": 1, "price": price or 100 + n, "sold": False,
            "place": [5, 156 + 40 * n, 199, 36]}


SIX_ROWS = [_shop_row(n) for n in range(6)]  # all different, so no other shift matches


def _covered(rows, *places):
    return [None if n in places else r for n, r in enumerate(rows)]


def _shop(rows, time, read_at=None, visible=True, **key):
    value = {**KEY, **key, "rows": rows}
    return State(time, {"player_shop": Value(value, time if read_at is None else read_at, visible)}, {"player_shop": SHOP_AREA}, 2)


def _rows(drawing):
    return [(r.parts[0], r.colour) for r in drawing if isinstance(r, Row)]


def _shapes(drawing):
    return [s for s in drawing if not isinstance(s, Row)]


def _remembered_rows(drawing):
    return [text for text, colour in _rows(drawing) if colour == main.REMEMBERED]


def _shown(rows_now, time=4.0, before=SIX_ROWS, key_before=None, key_now=None):
    """The drawing of `rows_now` at `time`, after `before` was drawn at time 1."""
    memory = main.Remembered()
    list(items(_shop(before, 1.0, **(key_before or {})), memory=memory))
    return list(items(_shop(rows_now, time, **(key_now or {})), memory=memory))


@pytest.mark.parametrize("rows, place", [(SIX_ROWS, 0), (SIX_ROWS, 2), (SIX_ROWS, 5), (SIX_ROWS[:2], 1)],
                         ids=["row 1", "row 3", "row 6", "row 2 of two"])
def test_a_covered_player_shop_row_is_remembered_in_violet_with_its_age(rows, place):
    """Criterion 3. Rows 1 and 6 and the two-row list were refused by the old rule (a shift that compared nothing)."""
    memory = main.Remembered()
    before = list(items(_shop(rows, 1.0), memory=memory))
    now = list(items(_shop(_covered(rows, place), 4.0), memory=memory))
    number = place + 1
    assert _rows(now) == [(text + ", from 3 s ago", main.REMEMBERED) if text.startswith(f"{number:3}.") else (text, colour)
                          for text, colour in _rows(before)]
    green, violet = (list(main._outline(SHOP_AREA, rows[place]["place"], colour, number)) for colour in (main.GREEN, main.REMEMBERED))
    assert _shapes(now) == [violet[green.index(s)] if s in green else s for s in _shapes(before)]


def test_a_one_row_list_covered_keeps_nothing():
    """Criterion 4: no row is read both times, so nothing shows the list has not moved."""
    assert _rows(_shown([None], before=SIX_ROWS[:1]))[1:] == [("  1. unreadable or covered", main.RED)]


@pytest.mark.parametrize("case", ["title", "seller", "first_row_visible", "last_row_visible", "scroll_position", "another row differs",
                                  "one place fewer", "a shift comparing read rows matches", "no row read both times"])
def test_a_covered_row_is_not_remembered_once_the_list_may_have_moved(case):
    """Criterion 5. Each of the key's fields known both times and different, or the rows showing a move."""
    before, now, key = SIX_ROWS, _covered(SIX_ROWS, 2), {}
    if case in KEY:
        key = {case: {"title": "Other", "seller": "Other", "first_row_visible": False, "last_row_visible": True, "scroll_position": 93}[case]}
    elif case == "another row differs":
        now = [*now[:4], _shop_row(4, 999), now[5]]
    elif case == "one place fewer":
        now = now[:5]
    elif case == "a shift comparing read rows matches":
        x, y = _shop_row(0, 500), _shop_row(1, 600)
        before = [{**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate([x, x, x, y, y, y])]
        now = _covered(before, 2)
    else:
        before, now = _covered(SIX_ROWS, 3, 4, 5), _covered(SIX_ROWS, 0, 1, 2)
    drawn = _shown(now, before=before, key_now=key)
    number = "?+3" if case == "first_row_visible" else "  3"
    assert not _remembered_rows(drawn) and (f"{number}. unreadable or covered", main.RED) in _rows(drawn)


@pytest.mark.parametrize("before, now", [({}, {"first_row_visible": None, "last_row_visible": None, "scroll_position": None}),
                                         ({"first_row_visible": None, "last_row_visible": None, "scroll_position": None}, {}),
                                         ({}, {"title": None}), ({}, {"seller": None}),
                                         ({n: None for n in KEY}, {n: None for n in KEY})],
                         ids=["scroll bar unread now", "scroll bar unread before", "title unread", "seller unread", "nothing of the key known"])
def test_unread_key_fields_let_the_rows_decide(before, now):
    """Criterion 6. The owner's Windows pictures: the description box and the hand cover the scroll bar in almost every
    picture with a covered row, and the title or seller in some. The last case is the weak case (spec decision 3)."""
    number = "?+3" if before and now else "  3"  # the page is known in one of the two pictures
    assert _remembered_rows(_shown(_covered(SIX_ROWS, 2), key_before=before, key_now=now)) == [
        f"{number}. Leaf #4000000, 1 for 102 mesos, 3 left, from 3 s ago"]


def test_a_remembered_row_keeps_the_time_it_was_read():
    """Criterion 7: the age counts from the picture that read it, not the last one."""
    memory = main.Remembered()
    for time, rows in ((1.0, SIX_ROWS), (4.0, _covered(SIX_ROWS, 2)), (9.0, _covered(SIX_ROWS, 2))):
        drawn = list(items(_shop(rows, time), memory=memory))
    assert _remembered_rows(drawn) == ["  3. Leaf #4000000, 1 for 102 mesos, 3 left, from 8 s ago"]


def test_a_cleared_memory_forgets_the_page_of_a_player_s_shop():
    memory = main.Remembered()
    memory.slots.take({"rows": SIX_ROWS, "first_row_visible": False, "last_row_visible": False, "scroll_position": 93})
    assert memory.slots.text(0) == "7"
    memory.clear()
    assert memory.slots.text(0) == "?+1"


def test_the_pointer_moving_down_a_row():
    memory = main.Remembered()
    for time, rows in ((1.0, SIX_ROWS), (2.0, _covered(SIX_ROWS, 2)), (3.0, _covered(SIX_ROWS, 3))):
        drawn = list(items(_shop(rows, time), memory=memory))
    assert ("  3. Leaf #4000000, 1 for 102 mesos, 3 left", main.GREEN) in _rows(drawn)
    assert _remembered_rows(drawn) == ["  4. Leaf #4000000, 1 for 103 mesos, 3 left, from 1 s ago"]  # read last at time 2


@pytest.mark.parametrize("gone", ["missing", "older than OLD", "its area not read", "its setting off"])
def test_a_shop_not_drawn_is_forgotten(gone):
    """Criterion 11: what separates one shop from the next."""
    memory = main.Remembered()
    list(items(_shop(SIX_ROWS, 1.0), memory=memory))
    shown = frozenset(SETTINGS)
    if gone == "missing":
        state = State(2.0, {}, {}, 2)
    elif gone == "older than OLD":
        state = _shop(SIX_ROWS, 2.0 + main.OLD, read_at=1.0)
    elif gone == "its area not read":
        state = State(2.0, _shop(SIX_ROWS, 2.0).values, {"player_shop": Area(0, 0, 1024, 800, "not_open", 2)}, 2)
    else:
        state, shown = _shop(SIX_ROWS, 2.0), shown - {"show_player_shops"}
    list(items(state, shown=shown, memory=memory))
    assert not _remembered_rows(items(_shop(_covered(SIX_ROWS, 2), 3.0), memory=memory))


def test_the_debugger_draws_from_its_memory(fresh):
    """`draw` keeps the memory between drawings (the plugin's own); the fixture empties it."""
    drawn(_shop(SIX_ROWS, 1.0))
    texts = [row["parts"][0]["text"] for row in drawn(_shop(_covered(SIX_ROWS, 2), 2.0))["panel"]]
    assert "  3. Leaf #4000000, 1 for 102 mesos, 3 left, from 1 s ago" in texts


INVENTORY_AREA = Area(100, 50, 348, 552, "", 2)
NPC_AREA = Area(500, 50, 922, 752, "", 2)


def _slot(n, name=None, count=None, empty=False):
    return {"name": name, "count": count, "id": None, "empty": empty, "place": [n % 5 * 36, 44 + n // 5 * 34, 32, 32]}


def _inventory(slots, time, tab="use"):
    value = {"tab": tab, "slots": [{**s, "place": [n % 5 * 36, 44 + n // 5 * 34, 32, 32]} for n, s in enumerate(slots)], "mesos": 1234}
    return State(time, {"inventory": Value(value, time, True)}, {"inventory": INVENTORY_AREA}, 2)


@pytest.mark.parametrize("covered, said", [(True, "covered"), (False, "unknown"), (None, "unknown or covered")])
def test_a_slot_without_a_name_says_whether_it_is_covered(covered, said):
    value = plain(Inventory("use", (Slot(place=(0, 44, 32, 32), covered=covered),), 1234))
    drawn = list(items(State(1.0, {"inventory": Value(value, 1.0, True)}, {"inventory": INVENTORY_AREA}, 2)))
    assert [(r.parts[0], r.colour) for r in drawn if isinstance(r, Row)][1:] == [(f"  1. {said}", main.RED)]


@pytest.mark.parametrize("covered, said", [(True, "covered"), (False, "unreadable"), (None, "unreadable or covered")])
def test_a_shop_row_that_was_not_read_says_whether_it_is_covered(covered, said):
    """In an NPC shop the stock's rows come first in `covered`, then the player's, as the Debugger numbers them."""
    leaf = ShopItem("Leaf", 11, place=(4, 126, 199, 36))
    row = PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36))
    for name, value, number in (("shop", Shop((leaf, leaf), (leaf, None), "etc", False, None, covered=(None, None, None, covered)), 4),
                                ("shop", Shop((leaf, None), (leaf,), "etc", False, None, covered=(None, covered, None)), 2),
                                ("player_shop", PlayerShop("Shop", "Seller", (row, None), covered=(None, covered)), "?+2")):
        value = plain(value)
        drawn = list(items(State(1.0, {name: Value(value, 1.0, True)}, {name: NPC_AREA}, 2)))
        assert [(r.parts[0], r.colour) for r in drawn if isinstance(r, Row) and r.colour == main.RED] == [(f"{number:>3}. {said}", main.RED)]
        del value["covered"]  # from a LeafPeek from before it was added
        older = list(items(State(1.0, {name: Value(value, 1.0, True)}, {name: NPC_AREA}, 2)))
        assert (f"{number:>3}. unreadable or covered", main.RED) in [(r.parts[0], r.colour) for r in older if isinstance(r, Row)]


SLOTS = [_slot(0, "Red Potion", 44), _slot(1, "Blue Potion", 3), _slot(2, empty=True), _slot(3, "Leaf", 2), _slot(4, "Opal", 7),
         *[_slot(n, empty=True) for n in range(5, 30)]]


def _in_turn(*states):
    memory = main.Remembered()
    for state in states:
        drawing = list(items(state, memory=memory))
    return drawing


def test_a_covered_inventory_slot_is_remembered():
    """Criterion 9."""
    drawing = _in_turn(_inventory(SLOTS, 1.0), _inventory([SLOTS[0], _slot(1), *SLOTS[2:]], 3.0))
    assert _remembered_rows(drawing) == ["  2. 3 × Blue Potion, from 2 s ago"]
    assert [s for s in _shapes(drawing) if s.colour == main.REMEMBERED] == list(main._outline(INVENTORY_AREA, SLOTS[1]["place"], main.REMEMBERED, 2))
    never = _in_turn(_inventory([SLOTS[0], _slot(1), *SLOTS[2:]], 1.0), _inventory([SLOTS[0], _slot(1), *SLOTS[2:]], 3.0))
    assert not _remembered_rows(never) and ("  2. unknown or covered", main.RED) in _rows(never)
    other_tab = _in_turn(_inventory(SLOTS, 1.0), _inventory([SLOTS[0], _slot(1), *SLOTS[2:]], 3.0, tab="etc"))
    assert not _remembered_rows(other_tab)


def test_the_inventory_considers_only_shifts_by_whole_rows():
    """Criterion 9: its slots scroll by rows of 5. Here a shift of one slot matches every slot read (the same item in the whole
    first row), which a shop's every-shift rule would refuse; no shift by a whole row compares a read slot with another."""
    row = [_slot(n, "Leaf", 2) for n in range(5)]
    blank = [_slot(n) for n in range(5, 30)]  # never read: neither empty nor named
    drawing = _in_turn(_inventory([*row, *blank], 1.0), _inventory([*row[:2], _slot(2), *row[3:], *blank], 2.0))
    assert _remembered_rows(drawing) == ["  3. 2 × Leaf, from 1 s ago"]


def _npc(stock, own, time, own_tab="etc"):
    place = lambda x, n: [x, 126 + 40 * n, 157, 36]
    value = {"stock": [None if i is None else {**i, "place": place(4, n)} for n, i in enumerate(stock)],
             "own": [None if i is None else {**i, "place": place(234, n)} for n, i in enumerate(own)], "own_tab": own_tab, "buy_back": False, "mesos": None}
    return State(time, {"shop": Value(value, time, True)}, {"shop": NPC_AREA}, 2)


def _ware(name, price, count=None):
    return {"name": name, "price": price, "count": count, "id": None}


STOCK = [_ware("Leaf", 11), _ware("Opal", 20), _ware("Garnet", 30)]
OWN = [_ware("Red Potion", 25, 14), _ware("Blue Potion", 50, 4), _ware("Orange Potion", 40, 8)]


def test_an_npc_shop_remembers_each_list_by_itself():
    """Criterion 8: a stock row covered while a count of the player's own list changes (they scroll separately)."""
    drawing = _in_turn(_npc(STOCK, OWN, 1.0), _npc([STOCK[0], None, STOCK[2]], [OWN[0], {**OWN[1], "count": 3}, OWN[2]], 2.0))
    assert _remembered_rows(drawing) == ["  2. Opal, 20 mesos, from 1 s ago"]
    other_tab = _in_turn(_npc(STOCK, OWN, 1.0), _npc(STOCK, [OWN[0], None, OWN[2]], 2.0, own_tab="use"))
    assert not _remembered_rows(other_tab)


@pytest.mark.parametrize("kind", ["inventory slot", "NPC shop row"])
def test_a_hidden_count_is_remembered(kind):
    """Criterion 10: the pointer's hand hides the digits (the owner's Windows task captures 6 and 8), so the name is read and
    the count is None. That is no difference, so another covered place is still remembered, and the count is shown violet."""
    if kind == "inventory slot":
        drawing = _in_turn(_inventory(SLOTS, 1.0), _inventory([{**SLOTS[0], "count": None}, SLOTS[1], SLOTS[2], _slot(3), *SLOTS[4:]], 3.0))
        assert _remembered_rows(drawing) == ["  1. 44 × Red Potion, count from 2 s ago", "  4. 2 × Leaf, from 2 s ago"]
    else:
        drawing = _in_turn(_npc(STOCK, OWN, 1.0), _npc(STOCK, [{**OWN[0], "count": None}, None, OWN[2]], 3.0))
        assert _remembered_rows(drawing) == ["  4. 14 × Red Potion, 25 mesos, count from 2 s ago", "  5. 4 × Blue Potion, 50 mesos, from 2 s ago"]


def _bar(values, areas, time, visible=True):
    return State(time, {n: Value(v, 1.0, visible) for n, v in values.items()}, areas)


def test_a_covered_value_shows_its_last_accepted_value_with_its_age():
    """Criterion 12: the game state keeps a covered value's last accepted value (design 7.3), drawn violet with its age and the
    reason, in the red box; without it, the red reason as before."""
    area = {"mp_text": Area(335, 93, 90, 12, "covered", 1)}
    drawing = list(boxes(_bar({"mp": 5, "mp_max": 20}, area, 4.0)))
    assert drawing == [Box(335, 93, 90, 12, main.RED), Text(335, 79, "5/20, 3 s ago (covered)", main.REMEMBERED, 10)]
    assert list(boxes(_bar({}, area, 4.0))) == [Box(335, 93, 90, 12, main.RED), Text(335, 79, "covered", main.RED, 10)]


def test_a_value_not_visible_is_drawn_as_remembered():
    """Criterion 12: during an identity check nothing read is accepted, so the accepted value is not the one read now."""
    area = {"hp_text": Area(224, 93, 90, 12, "", 1)}
    assert list(boxes(_bar({"hp": 13, "hp_max": 20}, area, 3.0, visible=False))) == [
        Box(224, 93, 90, 12, main.GREEN), Text(224, 79, "13/20, 2 s ago", main.REMEMBERED, 10)]


@pytest.mark.parametrize("name", LABELS)
def test_every_label_names_the_values_it_uses(name):
    names, label, _, _ = LABELS[name]
    sample = {"level": 42, "character_name": "Somebody", "job": "Bandit", "hp": 1, "hp_max": 2, "mp": 3, "mp_max": 4, "exp": 5,
              "exp_percent": 6.0, "map": {"street": "Street", "name": "Map", "id": None}}
    label({n: sample[n] for n in names})
    for missing in names:
        with pytest.raises(KeyError):
            label({n: sample[n] for n in names if n != missing})


def test_an_item_value_not_visible_is_drawn_as_remembered():
    """Criterion 13: within `OLD` of its last reading, during an identity check, a whole value is drawn from the game state's
    last accepted value: everything known of it in violet, each row with its age; and the memory is left as it is."""
    values = {"player_shop": Value({**KEY, "rows": SIX_ROWS[:2]}, 1.0, False), "inventory": Value({"tab": "use", "slots": SLOTS[:2], "mesos": None}, 1.0, False),
              "shop": Value({"stock": [{**STOCK[0], "place": [4, 126, 157, 36]}, None], "own": [], "own_tab": "etc", "buy_back": False, "mesos": None}, 1.0, False)}
    memory = main.Remembered()
    drawing = list(items(State(2.0, values, {"player_shop": SHOP_AREA, "inventory": INVENTORY_AREA, "shop": NPC_AREA}, 2), memory=memory))
    assert not memory.memories
    assert [(text, colour) for text, colour in _rows(drawing) if colour != main.REMEMBERED] == [("  2. unreadable or covered", main.RED)]
    assert all(text.endswith(", from 1 s ago") for text in _remembered_rows(drawing)) and len(_remembered_rows(drawing)) == 8
    assert {s.colour for s in _shapes(drawing)} == {main.REMEMBERED}


def _every_remembered_case():
    """One drawing for each way something is drawn from memory or from an older value (steps 2 to 5 of the plan), with the area
    and place of each outline that must be drawn as remembered."""
    own = {**KEY, "seller": "Me"}
    yield "player shop row", _shown(_covered(SIX_ROWS, 2)), [(SHOP_AREA, SIX_ROWS[2]["place"])]
    yield "the player's own shop", _in_turn(State(1.0, {"player_shop": Value({**own, "rows": SIX_ROWS}, 1.0, True), "character_name_folded": Value("Me", 1.0, True)},
                                                  {"player_shop": SHOP_AREA}, 2),
                                            State(2.0, {"player_shop": Value({**own, "rows": _covered(SIX_ROWS, 2)}, 2.0, True),
                                                        "character_name_folded": Value("Me", 2.0, True)}, {"player_shop": SHOP_AREA}, 2)), \
        [(SHOP_AREA, SIX_ROWS[2]["place"])]
    yield "NPC shop row", _in_turn(_npc(STOCK, OWN, 1.0), _npc([STOCK[0], None, STOCK[2]], OWN, 2.0)), [(NPC_AREA, [4, 166, 157, 36])]
    yield "inventory slot", _in_turn(_inventory(SLOTS, 1.0), _inventory([SLOTS[0], _slot(1), *SLOTS[2:]], 3.0)), [(INVENTORY_AREA, SLOTS[1]["place"])]
    yield "hidden count", _in_turn(_inventory(SLOTS, 1.0), _inventory([{**SLOTS[0], "count": None}, *SLOTS[1:]], 3.0)), [(INVENTORY_AREA, SLOTS[0]["place"])]
    yield "covered label", list(boxes(_bar({"mp": 5, "mp_max": 20}, {"mp_text": Area(335, 93, 90, 12, "covered", 1)}, 4.0))), []
    yield "label not visible", list(boxes(_bar({"hp": 13, "hp_max": 20}, {"hp_text": Area(224, 93, 90, 12, "", 1)}, 3.0, visible=False))), []
    yield "value not visible", list(items(State(2.0, {"player_shop": Value({**KEY, "rows": SIX_ROWS[:2]}, 1.0, False)}, {"player_shop": SHOP_AREA}, 2))), \
        [(SHOP_AREA, row["place"]) for row in SIX_ROWS[:2]]


def test_nothing_remembered_is_drawn_as_read_now(fresh):
    """Criteria 14 and 15. Whatever comes from memory or from an older value is violet and carries its age (an outline's number
    is drawn with its row, which does); nothing violet is drawn when nothing is covered; and a place drawn violet is not also
    drawn in another colour: every shape at a remembered place's outline (its box and its number) is violet."""
    for case, drawing, places in _every_remembered_case():
        for area, place in places:
            box = (area.x + place[0] * area.scale, area.y + place[1] * area.scale)
            number = (box[0] + area.scale, box[1] + area.scale)
            there = [s for s in _shapes(drawing) if (s.x, s.y) in (box, number)]
            assert len(there) >= 2 and {s.colour for s in there} == {main.REMEMBERED}, (case, there)
        violet = [d for d in drawing if d.colour == main.REMEMBERED]
        assert violet, case
        for d in violet:
            text = d.parts[0] if isinstance(d, Row) else getattr(d, "text", None)
            assert text is None or text.isdigit() or " s ago" in text, (case, text)
        numbers = [r.parts[0].split(".")[0] for r in drawing if isinstance(r, Row) and r.parts[0][:4].strip().rstrip(".").isdigit()]
        assert len(numbers) == len(set(numbers)), case
    assert not [d for d in drawn(everything())["shapes"] + drawn(everything())["panel"] if d.get("colour") == main.REMEMBERED]


# The item "the label of a value that was read but not accepted": current only when accepted from the newest picture.


def test_a_label_is_current_only_when_its_value_was_accepted_from_the_newest_picture():
    """Criteria 1 and 2: an EXP read in the newest picture but refused is an old value, though it is `visible`; a level worked out from
    the EXP is accepted from that picture without being `visible`."""
    areas = {"exp_text": Area(451, 93, 106, 12, "", 1), "level_badge": Area(20, 93, 40, 12, "", 1)}
    values = {"exp": Value(900, 1.0, True), "exp_percent": Value(99.5, 1.0, True), "level": Value(42, 3.0, False)}
    drawn_at = State(3.1, values, areas, picture_time=3.0)
    assert {t.text: t.colour for t in boxes(drawn_at) if isinstance(t, Text)} == {"900 99.5%, 2 s ago": main.REMEMBERED, "42": main.GREEN}


def test_a_label_of_two_values_is_current_only_when_both_are():
    areas = {"hp_text": Area(224, 93, 90, 12, "", 1)}
    values = {"hp": Value(13, 3.0, True), "hp_max": Value(20, 1.0, True)}
    assert [(t.text, t.colour) for t in boxes(State(3.0, values, areas, picture_time=3.0)) if isinstance(t, Text)] == [("13/20, 2 s ago", main.REMEMBERED)]


def test_the_newest_picture_s_time_reaches_a_plugin(tmp_path, monkeypatch):
    """Criterion 3: the host sends the engine's time of the newest picture, read before the values, so that a picture handled in between
    makes no new value look old; a host from before this sends none."""
    from types import MappingProxyType

    from leafpeek.engine.state import Accepted
    from leafpeek.plugin import Plugin
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    engine = host.engine.state
    engine._values, engine.picture_time, engine.new_picture_time = MappingProxyType({"hp": Accepted(5, 10.0, True)}), 10.0, 9.0
    values = engine.snapshot

    def snapshot():  # the engine handles the picture at 11.1 just before the values are read
        engine._values, engine.picture_time, engine.new_picture_time = MappingProxyType({"hp": Accepted(6, 11.1, True)}), 11.1, 11.1
        return values()

    monkeypatch.setattr(engine, "snapshot", snapshot)
    sent = []
    monkeypatch.setattr(host._plugins, "step", lambda now, state: sent.append(state))
    host._step(12.0)
    assert (sent[0]["picture_time"], sent[0]["new_picture_time"]) == (10.0, 9.0) and sent[0]["values"]["hp"].value == 6

    seen, kit = [], Plugin()
    kit.draw(lambda state: seen.append((state.picture_time, state.new_picture_time)) or [])
    message = {"type": "state", "time": 12.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
    kit._out = open(tmp_path / "out", "w", encoding="utf-8")
    try:
        kit.receive({**message, "picture_time": 10.0, "new_picture_time": 9.0})
        kit.receive(message)
    finally:
        kit._out.close()
    assert seen == [(10.0, 9.0), (None, None)]
