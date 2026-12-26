"""The debugger plugin, with made states and on the project owner's recordings."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import pytest
import yaml

import leafpeek
from debugger_on import debugger_on
from leafpeek.frames import data
from leafpeek.host.ui_parts import read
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
from leafpeek.plugins.debugger.main import AREA_GROUPS, ITEMS, LABELS, SAME_PLACE, group_of, last, noticed, plugin
from on_overlay import on_display, sent_on_display

GROUPS = tuple(group.name for group in Manifest.read(Path(main.__file__).parent).groups)


def boxes(state):
    """Every box and label, out of their groups."""
    return on_display(main.boxes(state))


def items(state, memory=None):
    return on_display(main.placed(state, memory)[0])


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

    def texts(values):
        return [r.parts[0] for r in main.numbers(_state(values, {}))]

    whole = (Description("Blood Avarice", 6, None, None, kit, place), Description("Meba", place=place))
    assert texts({"descriptions": whole, "equipment_numbers": (read, nothing)}) == []
    assert texts({"descriptions": whole, "equipment_numbers": (read, nameless)}) == rows
    assert texts({"equipment_numbers": (nothing, nameless)}) == rows  # `descriptions` did not read at all
    assert not list(main.numbers(State(9.0, {"equipment_numbers": Value(plain((nameless,)), 1.0, True)}, {}, 2, picture_time=9.0)))  # an older picture's


@pytest.mark.parametrize("first, last, said, one, two, empty", [
    (True, False, "page 1 of ?, start of the list shown", "  1", "  2", "3, 4, 5 and 6"),
    (False, True, "page 2? of 2?, end of the list shown", " 7?", " 8?", "9?, 10?, 11? and 12?"),
    (False, False, "page unknown, middle of the list shown", "?+1", "?+2", "?+3, ?+4, ?+5 and ?+6"),
    (True, True, "page 1 of 1, start and end of the list shown", "  1", "  2", "3, 4, 5 and 6"),
    (None, None, "page unknown, part of the list unknown", "?+1", "?+2", "?+3, ?+4, ?+5 and ?+6"),
])
def test_a_player_shop_says_which_part_of_its_list_is_shown(first, last, said, one, two, empty):
    shop = PlayerShop("Shop", "Seller", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)), None), first, last)
    shown = [r.parts[0] for r in items(State(1.0, {"player_shop": Value(plain(shop), 1.0, True)}, {"player_shop": Area(0, 0, 1024, 800, "", 2)}, 2))
             if isinstance(r, Row)]
    assert shown == [f"player shop: Shop by Seller, {said}", f"{one}. Leaf #4000000, 1 for 10 mesos, 3 left", f"{two}. unreadable or covered", f"{empty}: empty"]


@pytest.mark.parametrize("first, last, position, said", [
    (False, False, 93, "page 2 of 3, middle of the list shown, scroll bar at 93 of 186"),
    (True, False, 0, "page 1 of ?, start of the list shown, scroll bar at 0 of 186"),  # 0 is a position, shown like any other
    (False, False, None, "page unknown, middle of the list shown"),  # a guard against going backwards: the line as before the change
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
    assert {r.colour for r in rows} == {b.colour for b in boxes_drawn} == {main.OWN if mine else main.GREEN, main.EMPTY}


def test_everything_the_core_reads_is_shown():
    """A new reader has to be added to the debugger too, under one of its groups."""
    names = {r.name for e in BUILT_IN_EXTENSIONS for r in e.readers}
    assert names == {*LABELS, *ITEMS, *SAME_PLACE, "gain_lines"}
    assert not (set(LABELS) & set(AREA_GROUPS) or set(LABELS) & SAME_PLACE or set(AREA_GROUPS) & SAME_PLACE)
    assert all(group_of(name) in GROUPS for name in names - SAME_PLACE)
    # a new reader that comes with LeafPeek is a read area only when it has a label; otherwise it needs a place in AREA_GROUPS
    assert {name for name in names - SAME_PLACE if group_of(name) == "read_areas"} == set(LABELS)
    assert {*AREA_GROUPS.values(), "read_areas", "recent_events"} == set(GROUPS)  # every group covers something


def test_the_last_events_are_listed():
    last.clear()
    for i in range(9):
        plugin.receive({"type": "event", "event": {"kind": "level_up", "stint": 1, "time": float(i), "sequence": i, "data": {"old": 41, "new": 42, "across_gap": False}}})
    rows = [r.parts[0] for r in noticed(last, 10.0)]
    last.clear()
    assert len(rows) == 5 and rows[0] == "   2 s ago  level_up  old 41, new 42"


def test_the_world_and_the_channel_are_told_in_words(monkeypatch):
    """Only what changed (criterion 22), also when the event that named the world has left the list."""
    monkeypatch.setattr(main, "world", None)
    last.clear()
    for number, (world, channel) in enumerate((("Windia", 27), ("Windia", None), ("Windia", 18), (None, None), ("Zenith", None), ("Zenith", 9))):
        data = {"server": world, "channel": channel, "since": None}
        plugin.receive({"type": "event", "event": {"kind": "whereabouts_changed", "stint": 1, "time": float(number), "sequence": number, "data": data}})
        if number == 0:
            assert [r.parts[0] for r in noticed(last, 1.0)] == ["   1 s ago  world Windia, channel 27"]
    rows = [r.parts[0] for r in noticed(last, 5.0)]
    last.clear()
    assert rows == ["   0 s ago  channel 9", "   1 s ago  world Zenith", "   2 s ago  the world is not known any more", "   3 s ago  channel 18",
                    "   4 s ago  the channel is not known any more"]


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
    events and nothing remembered."""
    last.clear()
    main.seen.clear()
    yield
    last.clear()
    main.seen.clear()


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
    """What a display draws of the Debugger, as JSON holds it, with the groups named in `off` shown or hidden as given and the rest shown."""
    return sent_on_display(json.loads(json.dumps(plugin.drawing(state))), **off)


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


@pytest.mark.parametrize("group", GROUPS)
def test_each_group_hides_only_its_own(fresh, group):
    """Criterion 3: the drawing with only one group shown is that group's part; the seven parts make up the whole drawing, each item
    in exactly one; and hiding one takes out exactly its part, in order."""
    level_up()
    whole = drawn(everything())
    parts = {name: drawn(everything(), **{other: other == name for other in GROUPS}) for name in GROUPS}
    for kind in ("shapes", "panel"):
        rest = whole[kind]
        for name in GROUPS:
            rest = _less(rest, parts[name][kind])
            assert rest is not None, name
        assert rest == []
    own, off = parts[group], drawn(everything(), **{group: False})
    assert off["shapes"] == _less(whole["shapes"], own["shapes"]) and off["panel"] == _less(whole["panel"], own["panel"])
    texts, boxes_drawn = _texts(_all(own)), [(s["x"], s["y"]) for s in own["shapes"] if s["shape"] == "box"]
    expected = {
        "inventory": (["inventory: use, 1,234 mesos", "  1. 44 × Red Potion #270", "  3. unknown or covered", "1", "3"], [(100, 138), (244, 138)]),
        "shops": (["shop: stock and own etc, ? mesos", "  1. Leaf, 11 mesos", "  2. unreadable or covered", "1"], [(508, 302)]),
        "player_shops": (["player shop: Shop by Seller, page 1 of ?, start of the list shown", "  1. Leaf #4000000, 1 for 10 mesos, 3 left", "  2. unreadable or covered",
                               "3, 4, 5 and 6: empty", "1", "3 empty", "4 empty", "5 empty", "6 empty"], [(10, 312 + 80 * k) for k in (0, 2, 3, 4, 5)]),
        "descriptions": (["under the mouse: Blood Avarice (+6)", "     Claw, Fast, 0 enhancements left", "     for thief; needs level 40", "     Weapon Attack 36 (+7)",
                               "worn: Meba"], [(200, 300), (676, 300)]),
        "gain_messages": (["exp 120", "item 1 Leaf"], [(2000, 1200)]),
        "read_areas": (["13/20", "covered"], [(448, 1386), (670, 1386)]),
        "recent_events": (["   0 s ago  level_up  old 41, new 42"], []),
    }[group]
    assert sorted(texts) == sorted(expected[0]) and boxes_drawn == expected[1]
    if group == "recent_events":
        assert not own["shapes"]
    else:
        assert all(r["parts"][0]["text"] != "   0 s ago  level_up  old 41, new 42" for r in own["panel"])


def _at(drawing, area):
    return [s for s in drawing["shapes"] if (s["x"], s["y"]) in ((area.x, area.y), (area.x, area.y - 28))]


def test_an_unread_gain_area_follows_its_group(fresh):
    """Criterion 3, on a second state: the red box of the gain lines and its reason go with gain_messages, and nothing else."""
    state = unread()
    whole, area = drawn(state), state.areas["gain_lines"]
    red = _at(whole, area)
    assert [s.get("text") for s in red] == [None, "gain_lines covered"] and red[0]["colour"] == main.RED
    assert drawn(state, gain_messages=False)["shapes"] == _less(whole["shapes"], red)
    for other in set(GROUPS) - {"gain_messages"}:
        assert _at(drawn(state, **{other: False}), area) == red, other


@pytest.mark.parametrize("name, group", AREA_GROUPS.items())
def test_an_item_area_that_was_not_read_follows_its_item_s_group(fresh, name, group):
    """Criterion 4."""
    state = unread()
    area = state.areas[name]
    assert [s.get("text") for s in _at(drawn(state), area)] == [None, f"{name} covered"]
    assert not _at(drawn(state, **{group: False}), area)
    assert [s.get("text") for s in _at(drawn(state, read_areas=False), area)] == [None, f"{name} covered"]


def test_a_player_s_own_reader_is_one_of_the_read_areas(fresh):
    """Criterion 5."""
    state = State(1.0, {"my_value": Value(3, 1.0, True)}, {"my_reader": Area(10, 20, 30, 40, "", 1)})
    assert drawn(state)["shapes"] == [{"shape": "box", "x": 10, "y": 20, "width": 30, "height": 40, "colour": main.GREEN}]
    assert drawn(state, read_areas=False)["shapes"] == []


def test_the_groups_are_declared():
    """The spec of the overlay's own settings: seven groups, all shown at first, and no setting of the Debugger's own."""
    manifest = Manifest.read(Path(main.__file__).parent)
    assert GROUPS == ("inventory", "shops", "player_shops", "descriptions", "gain_messages", "read_areas", "recent_events")
    assert manifest.group_problems == () and all(group.shown for group in manifest.groups) and not manifest.settings


STATUS_BAR = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()


@pytest.fixture
def host(tmp_path, monkeypatch):
    """A host that is reading the status bar, with the Debugger drawing its EXP."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    debugger_on(tmp_path)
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
    debugger_on(tmp_path)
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
    debugger_on(tmp_path)
    host, frame = leafpeek.Host(PushInput(), tmp_path), frame_with("level-41")
    events = host._by_name["debugger"]._events
    host.stop()
    host.engine.process(Observation(time.monotonic(), frame.window, frame.pixels, None))
    assert events.poll() == []


def _pid(host):
    return host._by_name["debugger"]._process._program.pid


def _handle_count(plugins):
    return sum(isinstance(s, Button) and s.drag is not None and bool(s.text) for s in Display(plugins).now())  # a card's title bar


def has_handle(view, name):
    """Whether the overlay draws a card for this plugin, which is dragged by its title bar: the plugin's view is drawn on its own
    (spec decision 9), and compared with no plugin at all, since the dock's mark drags too (it has no text)."""
    return _handle_count([p for p in view["plugins"] if p["name"] == name]) > _handle_count([])


def _with_handles(view):
    return {p["name"] for p in view["plugins"] if has_handle(view, p["name"])}


def test_with_every_group_hidden_the_overlay_draws_nothing_of_it_and_the_page_everything(host):
    """No shapes and an empty panel, so the overlay has no card or chip for it, while the view that the web page gets stays as it was."""
    until(lambda: _drawn(host) and has_handle(host.view(), "debugger"))  # its panel may come a drawing later than the EXP the fixture waits for
    view = host.view()
    screen = Display(view["plugins"], chosen={"groups": {"debugger": dict.fromkeys(GROUPS, False)}})
    assert _with_handles(view) >= {"debugger"} and _handle_count(view["plugins"]) - 1 == sum(isinstance(s, Button) and s.drag is not None and bool(s.text) for s in screen.now())
    assert not [s for s in screen.now() if getattr(s, "text", None) == "244913 75.53%"]
    screen._own.groups["debugger"]["read_areas"] = True
    assert [s for s in screen.now() if getattr(s, "text", None) == "244913 75.53%"]
    page = read(next(p for p in view["plugins"] if p["name"] == "debugger"))  # as a display without choices
    assert "stint_started" in json.dumps(page["panel"]) and any(s.get("text") == "244913 75.53%" for s in page["shapes"])


# What the mouse covers, drawn from the Debugger's memory of earlier pictures (item 2026-12-13-debugger-overlay-keep-drawing-...).
# The memory is the plugin's own, not the game state's, which keeps whole values only. A player's shop goes by `leafpeek.helpers.RememberedShop` since
# 2026-12-24 (item 2026-12-23-plugins-keep-showing-what-was-read-before-...), whose rule has its tests in test_remembered.py.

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
    assert _rows(now) == [(text + f", from 3 s ago{main.LEFT}", main.REMEMBERED) if text.startswith(f"{number:3}.") else (text, colour)
                          for text, colour in _rows(before)]
    green, violet = (list(main._outline(SHOP_AREA, rows[place]["place"], colour, number)) for colour in (main.GREEN, main.REMEMBERED))
    assert _shapes(now) == [violet[green.index(s)] if s in green else s for s in _shapes(before)]


@pytest.mark.parametrize("before, now", [(SIX_ROWS[:1], [None]), (SIX_ROWS, [None] * 6), (_covered(SIX_ROWS, 3, 4, 5), _covered(SIX_ROWS, 0, 1, 2))],
                         ids=["a list of one row", "every row", "no row read both times"])
def test_where_no_row_is_read_both_times_the_bar_says_that_the_page_stayed(before, now):
    """A player's shop turns whole pages, and its bar was read each time. After more than 2 seconds without a state the page can have been left: then a row must agree."""
    remembered = [n for n, row in enumerate(now, 1) if row is None]
    assert [int(text.split(".")[0]) for text in _remembered_rows(_shown(now, 2.0, before))] == remembered
    late = _shown(now, 4.0, before)
    assert not _remembered_rows(late) and [text for text, colour in _rows(late) if colour == main.RED] == [f"{n:3}. unreadable or covered" for n in remembered]


@pytest.mark.parametrize("between, key, left", [
    ([], {}, False), ([(_covered(SIX_ROWS, 2), {})], {}, False),
    ([([{**row, "price": row["price"] + 7} for row in SIX_ROWS], {"first_row_visible": False, "scroll_position": 93})], {}, True),
    ([], {"seller": None}, True)], ids=["the next picture", "covered twice", "another page between", "the seller covered too"])
def test_a_remembered_row_says_whether_its_page_was_perhaps_left(between, key, left):
    """`RememberedRow.left`. With the title and a row that agree, the Debugger shows what the helper has, and the Market Analyzer's page shows nothing old: a display for
    finding faults shows what is remembered, and says that it is in doubt."""
    memory, time = main.Remembered(), 1.0
    for rows, its in [(SIX_ROWS, {}), *between, (_covered(SIX_ROWS, 2), key)]:
        drawn = list(items(_shop(rows, time, **its), memory=memory))
        time += 0.5
    row, = _remembered_rows(drawn)
    assert row.endswith("page perhaps left since") == left and " s ago" in row


def test_alike_rows_do_not_hide_a_covered_one():
    """The list of an NPC shop could have moved by a row here. A player's shop never does."""
    alike = [_shop_row(n, 500 if n < 3 else 600) for n in range(6)]
    assert _remembered_rows(_shown(_covered(alike, 2), before=alike)) == [f"  3. Leaf #4000000, 1 for 500 mesos, 3 left, from 3 s ago{main.LEFT}"]


def test_a_place_past_the_list_s_end_is_not_said_to_be_a_row():
    """A cover over the empty places below a short list looks like more rows. They were seen to be empty."""
    assert _rows(_shown([*SIX_ROWS[:2], None, None], 2.0, SIX_ROWS[:2]))[-3:-1] == [(f"  {n}. unreadable or covered; {main.PAST_THE_END}", main.RED) for n in (3, 4)]


@pytest.mark.parametrize("case", ["title", "seller", "first_row_visible", "another page", "another row differs", "one place fewer"])
def test_a_covered_row_is_not_remembered_once_the_list_may_have_moved(case):
    """Criterion 5. Another shop or another page, or the rows showing that one was taken out or put in."""
    before, now, key = SIX_ROWS, _covered(SIX_ROWS, 2), {}
    if case in KEY:
        key = {case: {"title": "Other", "seller": "Other", "first_row_visible": False}[case]}
    elif case == "another page":
        key = {"first_row_visible": False, "scroll_position": 93}
    elif case == "another row differs":
        now = [*now[:4], _shop_row(4, 999), now[5]]
    elif case == "one place fewer":
        now = now[:5]
    drawn = _shown(now, before=before, key_now=key)
    number = {"first_row_visible": "?+3", "another page": "  9"}.get(case, "  3")
    assert not _remembered_rows(drawn) and (f"{number}. unreadable or covered", main.RED) in _rows(drawn)


@pytest.mark.parametrize("before, now", [({}, {"first_row_visible": None, "last_row_visible": None, "scroll_position": None}),
                                         ({"first_row_visible": None, "last_row_visible": None, "scroll_position": None}, {}),
                                         ({}, {"title": None}), ({}, {"seller": None})],
                         ids=["scroll bar unread now", "scroll bar unread before", "title unread", "seller unread"])
def test_unread_key_fields_let_the_rows_decide(before, now):
    """Criterion 6. The owner's Windows pictures: the description box and the hand cover the scroll bar in almost every
    picture with a covered row, and the title or seller in some."""
    assert _remembered_rows(_shown(_covered(SIX_ROWS, 2), key_before=before, key_now=now)) == [f"  3. Leaf #4000000, 1 for 102 mesos, 3 left, from 3 s ago{main.LEFT}"]


def test_with_neither_title_nor_seller_nothing_old_is_shown():
    """Nothing then says that it is the same shop, and two shops can have the same rows. Before 2026-12-24 the rows decided here too."""
    unknown = {n: None for n in KEY}
    assert not _remembered_rows(_shown(_covered(SIX_ROWS, 2), key_before=unknown, key_now=unknown))
    assert not _remembered_rows(_shown(_covered(SIX_ROWS, 2), key_now={"title": None, "seller": None}))


def test_a_remembered_row_keeps_the_time_it_was_read():
    """Criterion 7: the age counts from the picture that read it, not the last one."""
    memory = main.Remembered()
    for time, rows in ((1.0, SIX_ROWS), (4.0, _covered(SIX_ROWS, 2)), (9.0, _covered(SIX_ROWS, 2))):
        drawn = list(items(_shop(rows, time), memory=memory))
    assert _remembered_rows(drawn) == [f"  3. Leaf #4000000, 1 for 102 mesos, 3 left, from 8 s ago{main.LEFT}"]


def test_a_cleared_memory_forgets_the_page_and_the_rows_of_a_player_s_shop():
    memory = main.Remembered()
    memory.slots.take({"rows": SIX_ROWS, "first_row_visible": False, "last_row_visible": False, "scroll_position": 93})
    assert memory.slots.text(0) == "7"
    memory.clear()
    assert memory.slots.text(0) == "?+1"
    list(items(_shop(SIX_ROWS, 1.0), memory=memory))
    memory.clear()
    assert not _remembered_rows(items(_shop(_covered(SIX_ROWS, 2), 1.5), memory=memory))


def test_the_pointer_moving_down_a_row():
    memory = main.Remembered()
    for time, rows in ((1.0, SIX_ROWS), (2.0, _covered(SIX_ROWS, 2)), (3.0, _covered(SIX_ROWS, 3))):
        drawn = list(items(_shop(rows, time), memory=memory))
    assert ("  3. Leaf #4000000, 1 for 102 mesos, 3 left", main.GREEN) in _rows(drawn)
    assert _remembered_rows(drawn) == ["  4. Leaf #4000000, 1 for 103 mesos, 3 left, from 1 s ago"]  # read last at time 2


@pytest.mark.parametrize("gone", ["missing", "older than OLD", "its area not read"])
def test_a_shop_out_of_sight_is_forgotten(gone):
    """Criterion 11: what separates one shop from the next. It is closed once it was out of sight for 2 seconds."""
    memory = main.Remembered()
    list(items(_shop(SIX_ROWS, 1.0), memory=memory))
    if gone == "missing":
        state = State(2.0, {}, {}, 2)
    elif gone == "older than OLD":
        state = _shop(SIX_ROWS, 2.0 + main.OLD, read_at=1.0)
    else:
        state = State(2.0, _shop(SIX_ROWS, 2.0, read_at=1.0, visible=False).values, {"player_shop": Area(0, 0, 1024, 800, "not_open", 2)}, 2)
    list(items(state, memory=memory))
    assert not _remembered_rows(items(_shop(_covered(SIX_ROWS, 2), state.time + 1.0), memory=memory))


def test_a_shop_out_of_sight_for_a_moment_is_not_forgotten():
    """One picture in which its window did not read says nothing of its rows."""
    memory = main.Remembered()
    for state in (_shop(SIX_ROWS, 1.0), State(1.5, {}, {}, 2)):
        list(items(state, memory=memory))
    assert _remembered_rows(items(_shop(_covered(SIX_ROWS, 2), 2.0), memory=memory)) == [f"  3. Leaf #4000000, 1 for 102 mesos, 3 left, from 1 s ago{main.LEFT}"]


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


def test_the_inventory_s_row_says_which_part_is_in_sight():
    def row(part):
        state = _inventory(SLOTS, 1.0)
        state.values["inventory_part"] = part
        return next(r for r in items(state) if isinstance(r, Row)).parts[0]

    assert row(Value("whole", 1.0, True)) == "inventory: use, 1,234 mesos, part whole" and row(Value(90, 1.0, True)).endswith(", part 90")
    assert row(Value(90, 0.5, False)) == "inventory: use, 1,234 mesos"  # not read in the newest picture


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


def _with(state, name=None, part=None, **fields):
    """The state with these fields of its value, and `part` as the inventory's part in sight."""
    name = name or next(iter(state.values))
    state.values[name] = Value({**state.values[name].value, **fields}, state.time, True)
    if part is not None:
        state.values["inventory_part"] = Value(part, state.time, True)
    return state


def test_an_old_item_is_never_drawn_over_a_slot_in_plain_view():
    """An item without a name in LeafPeek's list took the slot: the reader says that nothing covers it. What was there is forgotten, also once the slot is covered again."""
    other = {**_slot(1), "covered": False}
    states = [_inventory(SLOTS, 1.0), _inventory([SLOTS[0], other, *SLOTS[2:]], 2.0), _inventory([SLOTS[0], {**_slot(1), "covered": True}, *SLOTS[2:]], 3.0)]
    for last, said in ((2, "unknown"), (3, "covered")):
        drawing = _in_turn(*states[:last])
        assert not _remembered_rows(drawing) and (f"  2. {said}", main.RED) in _rows(drawing)


@pytest.mark.parametrize("side", ["stock", "own"])
def test_an_old_row_of_an_npc_shop_is_never_drawn_over_one_in_plain_view(side):
    lists = {"stock": STOCK, "own": OWN}
    hidden = {**lists, side: [lists[side][0], None, lists[side][2]]}
    at = 1 if side == "stock" else 4
    for covered, remembered in ((True, 1), (None, 1), (False, 0)):
        drawing = _in_turn(_npc(STOCK, OWN, 1.0), _with(_npc(hidden["stock"], hidden["own"], 2.0), covered=[covered if n == at else None for n in range(6)]))
        assert len(_remembered_rows(drawing)) == remembered, covered


def test_a_tab_that_does_not_read_shows_no_old_item_and_takes_none_into_the_next_tab():
    covered = [SLOTS[0], _slot(1), *SLOTS[2:]]
    other = [_slot(0, "Leaf", 9), _slot(1), *[_slot(n, empty=True) for n in range(2, 30)]]
    unread = _inventory(covered, 2.0, tab=None)
    assert not _remembered_rows(_in_turn(_inventory(SLOTS, 1.0), unread))
    assert not _remembered_rows(_in_turn(_inventory(SLOTS, 1.0), _inventory([_slot(n) for n in range(30)], 2.0, tab=None), _inventory(other, 3.0, tab="etc")))
    # the same tab again: nothing says that it changed
    assert _remembered_rows(_in_turn(_inventory(SLOTS, 1.0), unread, _inventory(covered, 3.0))) == ["  2. 3 × Blue Potion, from 2 s ago"]


@pytest.mark.parametrize("seen", [_slot(1, "Garnet", 9), _slot(1, empty=True), {**_slot(1), "covered": False}], ids=["another item", "empty", "in plain view"])
def test_what_a_picture_without_its_tab_shows_still_ends_what_was_there(seen):
    covered = [SLOTS[0], _slot(1), *SLOTS[2:]]
    drawing = _in_turn(_inventory(SLOTS, 1.0), _inventory([SLOTS[0], seen, *SLOTS[2:]], 2.0, tab=None), _inventory(covered, 3.0))
    assert not _remembered_rows(drawing)


def test_another_part_or_other_mesos_count_also_while_the_tab_does_not_read():
    covered = [SLOTS[0], _slot(1), *SLOTS[2:]]
    assert not _remembered_rows(_in_turn(_with(_inventory(SLOTS, 1.0), part=15), _with(_inventory(covered, 2.0, tab=None), part=90), _inventory(covered, 3.0)))
    own = [OWN[0], None, OWN[2]]
    for mesos, remembered in ((100, 1), (140, 0)):
        states = [_with(_npc(STOCK, OWN, 1.0), mesos=100), _with(_npc(STOCK, own, 2.0, own_tab=None), mesos=mesos), _npc(STOCK, own, 3.0)]
        assert not _remembered_rows(_in_turn(*states[:2]))
        assert len(_remembered_rows(_in_turn(*states))) == remembered, mesos


def test_the_stock_and_what_can_be_bought_back_are_two_lists():
    hidden = [STOCK[0], None, STOCK[2]]
    first, other, unread = _npc(STOCK, OWN, 1.0), _with(_npc(hidden, OWN, 2.0), buy_back=True), _with(_npc(hidden, OWN, 2.0), buy_back=None)
    assert not _remembered_rows(_in_turn(first, other)) and not _remembered_rows(_in_turn(first, unread))
    assert _remembered_rows(_in_turn(first, unread, _npc(hidden, OWN, 3.0))) == ["  2. Opal, 20 mesos, from 2 s ago"]


@pytest.mark.parametrize("last", [_slot(29, empty=True), _slot(29)], ids=["an empty slot reads", "no slot reads"])
def test_with_every_item_covered_the_old_ones_wait_for_one_that_reads(last):
    full = [*[_slot(n, f"Thing {n}", 1) for n in range(29)], _slot(29, empty=True)]
    all_covered = _inventory([*[_slot(n) for n in range(29)], last], 2.0)
    assert not _remembered_rows(_in_turn(_inventory(full, 1.0), all_covered))
    assert len(_remembered_rows(_in_turn(_inventory(full, 1.0), all_covered, _inventory([full[0], *[_slot(n) for n in range(1, 29)], last], 3.0)))) == 28


def test_an_item_that_reads_for_the_first_time_does_not_say_that_the_others_stood_still():
    full = [_slot(0), *[_slot(n, f"Thing {n}", 1) for n in range(1, 29)], _slot(29, empty=True)]
    drawing = _in_turn(_inventory(full, 1.0), _inventory([_slot(0, "Leaf", 1), *[_slot(n) for n in range(1, 29)], full[29]], 2.0))
    assert not _remembered_rows(drawing)


def test_mesos_first_read_without_the_tab_count_from_then_on():
    own = [OWN[0], None, OWN[2]]
    first, unread = _npc(STOCK, OWN, 1.0), _with(_npc(STOCK, own, 2.0, own_tab=None), mesos=100)
    for mesos, remembered in ((100, 1), (140, 0)):
        assert len(_remembered_rows(_in_turn(first, unread, _with(_npc(STOCK, own, 3.0), mesos=mesos)))) == remembered, mesos


def test_a_list_of_another_length_ends_the_old_one_also_without_the_tab():
    own = [OWN[0], None, OWN[2]]
    longer = _npc(STOCK, [*own, _ware("Leaf", 5, 1)], 2.0, own_tab=None)
    assert not _remembered_rows(_in_turn(_npc(STOCK, OWN, 1.0), longer, _npc(STOCK, own, 3.0)))


def test_a_row_in_plain_view_still_tells_that_the_list_stood_still():
    """Only the third row rules out that the list moved by two."""
    own = [_ware(name, 5) for name in ("Leaf", "Hat", "Cap", "Hat", "Shoe", "Hat")]
    seen = _with(_npc(STOCK, [*own[:2], None, *own[3:5], None], 2.0), covered=[None] * 5 + [False, None, None, None])
    assert [row[:8] for row in _remembered_rows(_in_turn(_npc(STOCK, own, 1.0), seen))] == ["  9. Hat"]


def test_empty_slots_that_agree_do_not_say_that_the_list_stood_still():
    """Two rows of a tab can have their empty slot in the same place."""
    full = [*[_slot(n, f"Thing {n}", 1) for n in range(29)], _slot(29, empty=True)]
    assert not _remembered_rows(_in_turn(_inventory(full, 1.0), _inventory([*[_slot(n) for n in range(29)], full[29]], 2.0)))
    assert len(_remembered_rows(_in_turn(_inventory(full, 1.0), _inventory([full[0], *[_slot(n) for n in range(1, 29)], full[29]], 2.0)))) == 28


def test_an_old_slot_goes_when_another_part_of_the_tab_is_in_sight():
    """The same two items stand in the same places of both parts, so the slots alone would not say it."""
    covered = [SLOTS[0], _slot(1), *SLOTS[2:]]
    first, other, unread = _with(_inventory(SLOTS, 1.0), part=15), _with(_inventory(covered, 3.0), part=90), _inventory(covered, 2.0)
    assert not _remembered_rows(_in_turn(first, other))
    assert len(_remembered_rows(_in_turn(first, unread))) == 1  # the bar is covered as well: the slots that agree decide
    assert not _remembered_rows(_in_turn(first, unread, other)), "the part from before the bar was covered is forgotten"
    assert len(_remembered_rows(_in_turn(first, unread, _with(_inventory(covered, 3.0), part=15)))) == 1


def test_an_npc_shop_s_own_side_is_forgotten_once_the_mesos_changed():
    """The third row was sold under the cover, and the one below moved up into it. The rows above it still agree."""
    own = [*OWN, _ware("Leaf", 5, 1)]
    def shop(own, mesos, time, stock=STOCK):
        return _with(_npc(stock, own, time), mesos=mesos)

    covered = [*OWN[:2], None, None]
    assert len(_remembered_rows(_in_turn(shop(own, 100, 1.0), shop(covered, 100, 2.0)))) == 2
    assert not _remembered_rows(_in_turn(shop(own, 100, 1.0), shop(covered, 140, 2.0)))
    assert len(_remembered_rows(_in_turn(shop(own, 100, 1.0), shop(covered, None, 2.0)))) == 2  # the mesos are covered as well
    assert not _remembered_rows(_in_turn(shop(own, 100, 1.0), shop(covered, None, 2.0), shop(covered, 140, 3.0)))
    # what the shop sells stands still
    assert _remembered_rows(_in_turn(shop(own, 100, 1.0), shop(own, 140, 2.0, [STOCK[0], None, STOCK[2]]))) == ["  2. Opal, 20 mesos, from 1 s ago"]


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
              "exp_percent": 6.0, "map": {"street": "Street", "name": "Map", "id": None}, "channel_window": {"server": "Windia", "channel": 18}}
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
    debugger_on(tmp_path / "player")
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    engine = host.engine.state
    engine._values, engine.picture_time, engine.new_picture_time = MappingProxyType({"hp": Accepted(5, 10.0, True)}), 10.0, 9.0
    values = engine._of_one_picture

    def snapshot():  # the engine handles the picture at 11.1 just before the values are read
        engine._values, engine.picture_time, engine.new_picture_time = MappingProxyType({"hp": Accepted(6, 11.1, True)}), 11.1, 11.1
        return values()

    monkeypatch.setattr(engine, "_of_one_picture", snapshot)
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
