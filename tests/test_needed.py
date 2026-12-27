"""LeafPeek reads only the panels that somebody needs, and always the status bar, the minimap and the window "Change Channel". The others are still looked for (work item
2026-12-24-leafpeek-reads-only-what-a-running-plugin-or-an-open-page-needs-and-the-debugger-is-off-until-the-player, part 2)."""

from __future__ import annotations

import logging
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import leafpeek

from leafpeek.builtin import slots
from leafpeek.builtin.inventory import CHOSEN, TAB_ROW, TABS
from leafpeek.engine import samples
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.learning import OFTEN
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread
from leafpeek.host.diagnostics import FAILING, Failures
from leafpeek.host.driven import DrivenHost
from leafpeek.host.plugins import PANELS as KNOWN
from leafpeek.host.plugins import Manifest
from leafpeek.plugin import Area, State
from leafpeek.plugins.debugger import main as debugger
from leafpeek.tools import browser_app, run
from parts_pictures import PANELS, READERS, paste, scene
from parts_sender import Reads
from test_learning import art
from test_parts_reading import doubled, names_of
from test_samples import frame as unread_name
from test_samples import kept, twice
from test_shop_row_covered import AT, npc

ALWAYS = frozenset({"status_bar", "minimap", "change_channel"})
FIVE = frozenset(PANELS) - ALWAYS  # those that are read only while somebody needs them
NEEDS = {"everything but a player's shop": FIVE - {"player_shop"}, "a player's shop and descriptions": {"player_shop", "descriptions"}, "nothing": set(),
         "messages alone": {"gain_messages"}, "all": FIVE}
needs = pytest.mark.parametrize("need", [ALWAYS | need for need in NEEDS.values()], ids=NEEDS)
sizes = pytest.mark.parametrize("drawn", [lambda pixels: pixels, doubled], ids=["normal size", "double size"])


def everything(shown=tuple(PANELS), **more):
    """A picture in which every panel is open and reads, or these."""
    at = {"size": (1900, 1000), "shop_at": (300, 60), "inventory_at": (1500, 60), "description_at": (40, 600), "channels_at": (420, 620)}
    pixels = scene(set(shown) - {"shop"}, **at | more)
    if "shop" in shown:
        paste(pixels, npc("Leaf", "Apple")[AT[1]:AT[1] + 376, AT[0]:AT[0] + 461], (900, 60))
    return pixels


def read(pixels, need=None, extensions=BUILT_IN_EXTENSIONS):
    """What `analyse` gives: the readings, the areas and what does not read."""
    areas, unread = {}, []
    return analyse(pixels, extensions, areas, unread=unread, needed=need), areas, unread


@pytest.fixture
def ran(monkeypatch):
    """How often each built-in reader read something."""
    times = Counter()
    for reader in READERS:
        def noted(area, reader=reader, really=reader.read):
            times[reader.name] += 1
            return really(area)
        monkeypatch.setattr(reader, "read", noted, raising=False)
    return times


# --- The engine reads what is needed, and nothing else changes (criteria 1 and 2)

@needs
def test_only_the_readers_of_the_needed_panels_run(ran, need):
    read(everything(), need)
    assert set(ran) == {reader.name for reader in READERS if reader.panel in need}


@sizes
@needs
def test_the_places_and_all_that_is_read_are_those_of_reading_everything(need, drawn):
    pixels = drawn(everything())
    (whole, areas, _), (readings, its, _) = read(pixels), read(pixels, need)
    left_out = {name for panel in FIVE - need for name in names_of(panel)}
    assert all(whole[PANELS[panel]].value is not None for panel in PANELS)  # every panel is open, and reads
    assert {name: one for name, one in readings.items() if name not in left_out} == {name: one for name, one in whole.items() if name not in left_out}
    assert {readings[name] for name in left_out} <= {Reading.none("not_needed")}
    out = {reader.name for reader in READERS if reader.panel not in need}
    assert its == {name: replace(area, reason="not_needed") if name in out else area for name, area in areas.items()}


@needs
def test_a_panel_that_is_not_open_says_so_also_when_nobody_needs_it(need):
    pixels = everything(("status_bar", "minimap"))
    (whole, areas, _), (readings, its, _) = read(pixels), read(pixels, need)
    closed = FIVE - {"gain_messages"}  # which has no picture of its own: it is found by the status bar
    assert {readings[PANELS[panel]].reason for panel in closed} == {"not_open"}
    assert its.keys() == areas.keys() and {name: one for name, one in readings.items() if name not in names_of("gain_messages")} == {
        name: one for name, one in whole.items() if name not in names_of("gain_messages")}


@sizes
@pytest.mark.parametrize("ways", [("P",) * 5, ("P", "whole", "part", "part", "part")], ids=["wholes", "parts"])
@needs
def test_the_engine_tells_the_same_of_all_that_is_needed(need, ways, drawn):
    """Every value with its time, every area and every event, for whole pictures and for parts."""
    every, needed, left_out = Reads(), Reads(), {name for panel in FIVE - need for name in names_of(panel)}
    needed.engine._need(need)
    kinds = set() if "gain_messages" in need else {"exp_received", "mesos_gained", "item_gained", "item_not_in_table"}
    messages = [(), ("You received EXP (+100)",), ("You have gained mesos (+66)", "You received EXP (+100)"), (), ("You received EXP (+7)",)]
    out = {reader.name for reader in READERS if reader.panel not in need}
    for number, way in enumerate(ways):
        picture = drawn(everything(exp=f"{244_913 + 100 * number}[75.5{number}%]".replace("244", "244,").replace("245", "245,"), messages=messages[number]))
        every.show(picture, way)
        needed.show(picture, way)
        assert {name: one for name, one in every.engine.state.snapshot().items() if name not in left_out} == needed.engine.state.snapshot()
        assert needed.engine.state.areas() == {name: replace(area, reason="not_needed") if name in out else area for name, area in every.engine.state.areas().items()}
        assert [(one.kind, one.time, dict(one.data)) for one in needed.new] == [(one.kind, one.time, dict(one.data)) for one in every.new if one.kind not in kinds]
    assert {"exp_progress", "exp_received", "mesos_gained"} <= {one.kind for one in every.events}  # it told of something


class Hidden(PanelDefinition):
    """A panel that cannot be found, and whose search says why."""
    name, areas = "hidden", {"all": AreaSpec(0, 0, 10, 10)}

    def locate(self, pixels):
        return Reading.none("covered", (Unread("box", "covered"),))


class Nothing(Reader):
    name, panel, area, produces = "nothing", "hidden", "all", ("nothing",)

    def read(self, area):
        raise AssertionError("its panel is never found")


def test_what_the_search_says_of_a_panel_that_nobody_needs_is_left_out():
    more = [*BUILT_IN_EXTENSIONS, Extension("hidden", (Hidden(),), (Nothing(),), reasons=Reasons({"box": ("covered",)}))]
    pixels = everything()
    assert [one.reader for one in read(pixels, None, more)[2]] == ["nothing"] == [one.reader for one in read(pixels, ALWAYS | {"hidden"}, more)[2]]
    readings, _, unread = read(pixels, ALWAYS, more)
    assert unread == [] and readings["nothing"].reason == "covered"


class Corner(PanelDefinition):
    areas = {"all": AreaSpec(0, 0, 10, 10)}

    def __init__(self, name):
        self.name = name

    def locate(self, pixels):
        return PanelPlace(0, 0)


class Says(Reader):
    area, produces = "all", ("shared",)

    def __init__(self, panel):
        self.name = self.panel = panel

    def read(self, area):
        return {"shared": Reading.of(self.name)}


@pytest.mark.parametrize("order", [("one", "other"), ("other", "one")])
def test_a_value_that_a_needed_panel_gives_too_is_kept(order):
    """As somebody's own readers can: the panel that nobody needs does not take it away."""
    reads = Reads(extensions=[Extension(name, (Corner(name),), (Says(name),)) for name in order])
    reads.engine._need(ALWAYS | {"one"})
    reads.show(everything(), "P")
    assert reads.value("shared") == ("one", reads.now, True)


# --- Values go and come (criterion 5)

def test_values_go_with_the_next_picture_and_come_as_in_an_engine_that_has_just_begun():
    reads = Reads()
    reads.show(everything(), "P")
    before = set(reads.engine.state.snapshot())
    reads.engine._need(ALWAYS)
    assert set(reads.engine.state.snapshot()) == before  # the picture was read with them
    reads.show(everything(), "P")
    gone = {name for panel in FIVE for name in names_of(panel)}
    assert before - set(reads.engine.state.snapshot()) == gone  # each was there
    reads.engine._need(None)
    reads.show(everything(), "P")
    fresh = Reads()
    fresh.now = reads.now - 0.5
    fresh.show(everything(), "P")
    assert reads.engine.state.snapshot() == fresh.engine.state.snapshot() and set(reads.engine.state.snapshot()) == before


def test_an_unneeded_value_is_forgotten_also_when_its_panel_was_closed_long_ago():
    reads = Reads()
    reads.show(everything(), "P")
    reads.show(everything(("status_bar", "minimap")), "P")
    assert reads.value("player_shop")[2] is False  # remembered
    reads.engine._need(FIVE - {"player_shop"} | ALWAYS)
    reads.show(everything(("status_bar", "minimap")), "P")
    assert reads.value("player_shop") is None and reads.value("inventory") is not None


def test_an_engine_by_itself_reads_everything(ran):
    """Criterion 12: beside one that is told what is needed."""
    reads = Reads()
    reads.show(everything(), "P")
    assert set(ran) == {reader.name for reader in READERS} and reads.engine._needed is None
    ran.clear()
    reads.engine._need(ALWAYS)
    reads.show(everything(), "P")
    assert set(ran) == {reader.name for reader in READERS if reader.panel in ALWAYS}


# --- Whatever else looks at a panel (criteria 8 and 9, and points 1, 6 and 12 of the review)

def area_of(reason):
    return ReadArea(0, 0, 10, 10, reason)


def test_what_is_not_needed_is_no_failure_that_a_debug_picture_is_saved_for():
    reads, failures, others = Reads(), Failures(), Failures()
    reads.engine._need(ALWAYS)
    for number in range(20):
        reads.show(everything(), "P")
        areas = reads.engine.state.areas()
        assert areas["player_shop"].reason == "not_needed"
        assert "player_shop" not in failures.of(areas, reads.now)
        of_another_reason = others.of({name: replace(area, reason="unreadable") if name == "player_shop" else area for name, area in areas.items()}, reads.now)
        if of_another_reason:
            break
    assert "player_shop" in of_another_reason and number * 0.5 >= FAILING  # the same for that long would be saved


def test_a_panel_that_nobody_needed_for_a_while_begins_a_new_time_of_failure():
    """Else the first bad picture after a plugin is turned on would be saved at once."""
    failures, bar = Failures(), {"exp_text": area_of("")}
    assert failures.of(bar | {"shop": area_of("unreadable")}, 0.0) == {}
    assert failures.of(bar | {"shop": area_of("not_needed")}, 3.0) == {}
    assert failures.of(bar | {"shop": area_of("unreadable")}, 10.0) == {}
    assert failures.of(bar | {"shop": area_of("unreadable")}, 10.0 + FAILING) == {"shop": "unreadable"}


def learned(tmp_path, need, shown):
    reads = Reads(learn=tmp_path)
    reads.engine._need(need)
    for _ in range(OFTEN):
        reads.show(everything(shown), "P")
    reads.engine.stop()
    return reads, len(list(reads.engine._learner.seen.pictures()))


def test_no_picture_is_learned_under_a_description_that_is_not_read(ran, tmp_path):
    need = ALWAYS | {"inventory", "shop"}
    reads, pictures = learned(tmp_path / "open", need, tuple(PANELS))
    assert pictures == 0 and "descriptions" not in ran and reads.engine.state.areas()["descriptions"].reason == "not_needed"
    _, pictures = learned(tmp_path / "closed", need, tuple(set(PANELS) - {"descriptions"}))
    assert pictures > 0  # nobody needs descriptions here either, and none is open


def test_an_item_of_the_inventory_is_learned_only_while_no_description_is_open(tmp_path):
    """The same with nothing but the inventory needed, and an item in it that nobody knows."""
    shown = scene(("status_bar", "inventory"))
    readings, areas, _ = read(shown)
    inventory, (x, y, *_) = areas["inventory"], readings["inventory"].value.slots[0].place
    for folder, more in (("open", ("descriptions",)), ("closed", ())):
        pixels = scene(("status_bar", "inventory", *more))
        slot = np.full((slots.SIZE + 2, slots.SIZE + 2, 3), slots.FRAME, np.uint8)  # with its frame, by which the learner sees that nothing covers it
        slot[1:-1, 1:-1] = art(2)
        paste(pixels, slot, (inventory.x + x - 1, inventory.y + y - 1))
        pixels[inventory.y + TAB_ROW, inventory.x + TABS["etc"]] = CHOSEN  # it learns only from a tab that it knows
        reads = Reads(learn=tmp_path / folder)
        reads.engine._need(ALWAYS | {"inventory"})
        for _ in range(OFTEN):
            reads.show(pixels, "P")
        reads.engine.stop()
        assert ("descriptions" in reads.engine.state.areas()) is bool(more)
        learned_ones = [picture for _, picture in reads.engine._learner.seen.pictures()]
        assert learned_ones == [] if more else any((picture == art(2)).all() for picture in learned_ones)


def test_samples_of_names_are_not_taken_from_a_description_that_nobody_needs(tmp_path):
    engine = leafpeek.Engine(frames=leafpeek.Replay("unused"), font_set="windows", keep_samples=tmp_path / "samples")
    engine._need(ALWAYS | {"shop"})
    twice(engine, 0.0, unread_name())
    assert "descriptions" in engine.state.areas() and kept(tmp_path) == []
    engine._need(ALWAYS | {"shop", "descriptions"})
    twice(engine, 0.25, unread_name())
    assert len(kept(tmp_path)) == 1


def test_samples_of_the_letters_are_not_taken_from_a_description_that_nobody_needs(tmp_path, monkeypatch):
    """They read the description by themselves."""
    asked, really = [], samples.descriptions.value_boxes
    monkeypatch.setattr(samples.descriptions, "value_boxes", lambda *given: asked.append(1) or really(*given))
    pixels = everything()
    reads = Reads(font_set="windows", keep_samples=tmp_path)
    reads.show(pixels, "P")
    assert asked == [1]
    reads.engine._need(ALWAYS)
    reads.show(pixels, "P")
    assert asked == [1] and "descriptions" in reads.engine.state.areas()
    reads.engine.stop()


def test_the_debugger_draws_no_box_for_what_is_not_needed():
    """In the one drawing before the first picture after it was turned on."""
    def boxes(reason):
        state = State(1.0, {}, {"player_shop": Area(5, 5, 50, 50, reason, 1), "exp_text": Area(0, 90, 50, 10, "unreadable", 1)})
        return [(shape.x, shape.y) for one in debugger.boxes(state) for shape in one.items if type(shape).__name__ == "Box"]

    assert boxes("not_needed") == [(0, 90)] and boxes("unreadable") == [(5, 5), (0, 90)]


# --- The host goes by the plugins that are on (criteria 1, 3, 4 and 12)

TRACKER, MARKET = "progression_tracker", "market_analyzer"
OF = {TRACKER: {"gain_messages", "inventory", "shop", "descriptions"}, MARKET: {"player_shop", "descriptions"}, "party_quester": {"inventory", "shop", "descriptions"}, "debugger": set(FIVE)}
PLUGIN = """
from leafpeek.plugin import Plugin, Row
plugin = Plugin()
@plugin.on_click
def clicked(id):
    raise SystemExit(3)
@plugin.draw
def draw(state):
    return [Row("here")]
plugin.run()
"""


def read_by(panels):
    return {reader.name for reader in READERS if reader.panel in ALWAYS | set(panels)}


@pytest.fixture
def host_with(tmp_path, ran, caplog):
    """Makes a host without threads. `on`: the plugins that are on, none at first; `added`: more, each with the lines after its command."""
    made = []
    caplog.set_level(logging.INFO, "leafpeek")

    def make(on=(), added=None, reads=(), checking=False):
        folder = tmp_path / f"plugins{len(made)}"
        for name, lines in (added or {}).items():
            (folder / name).mkdir(parents=True)
            (folder / name / "main.py").write_text(PLUGIN, encoding="utf-8")
            (folder / name / "plugin.yaml").write_text(f"title: {name.title()}\ncommand: [python, main.py]\n{lines}\n", encoding="utf-8")
        host = DrivenHost(PushInput(clock=lambda: time.monotonic()), tmp_path / f"host{len(made)}", [folder], checking=checking, **({} if reads == "nothing said" else {"reads": reads}))
        made.append(host)
        host.start()
        for name in (*OF, *(added or {})):
            host.send({"type": "turn", "plugin": name, "on": name in on})
        host.step(look=False)
        return host

    yield make
    for host in made:
        host.stop()


def picture(host, ran):
    """The readers that read something of the next picture, in which every panel is open."""
    ran.clear()
    host._pictures.submit(everything())
    host.step()
    assert host.engine._error == ""
    return set(ran)


def turn(host, name, on):
    host.send({"type": "turn", "plugin": name, "on": on})
    host.step(look=False)


@pytest.mark.parametrize("on", [(TRACKER,), (MARKET,), (TRACKER, MARKET), (), ("debugger",)], ids=["the tracker", "the market analyzer", "both", "neither", "the debugger"])
def test_what_the_plugins_that_are_on_use_is_read_and_nothing_else(host_with, ran, on):
    host = host_with(on)
    used = set().union(*(OF[name] for name in on))
    assert picture(host, ran) == read_by(used)
    view = host.view()
    assert set(view["not_needed"]) == FIVE - used and view["silent"] == []
    assert {name for name in FIVE if set(host.engine.state.snapshot()) >= names_of(name)} == used


def test_the_plugins_of_leafpeek_name_what_they_use():
    folder = Path(leafpeek.__file__).parent
    assert {name: Manifest.read(folder / "plugins" / name).reads & FIVE for name in OF} == OF
    assert Manifest.read(folder / "devtools" / "development").reads == frozenset()
    assert set(KNOWN) == set(PANELS)


def test_a_plugin_that_is_turned_on_and_off_has_its_panels_with_the_next_picture(host_with, ran, caplog):
    host = host_with((TRACKER,))
    assert picture(host, ran) == read_by(OF[TRACKER])
    caplog.clear()
    turn(host, MARKET, True)
    (shown,) = [plugin for plugin in host.view()["plugins"] if plugin["name"] == MARKET]
    assert shown["on"] and shown["problem"] == "" and shown["panel"]  # it has drawn from a state with the shop's place and nothing in it
    assert host.engine.state.areas()["player_shop"].reason == "not_needed" and "player_shop" not in host.engine.state.snapshot()
    assert picture(host, ran) == read_by(FIVE)
    assert "not read, since no plugin that is on needs it: nothing" in caplog.text
    turn(host, TRACKER, False)
    assert picture(host, ran) == read_by(OF[MARKET])
    assert caplog.text.count("what is read:") == 2  # once for each change
    assert host.view()["not_needed"] == [panel for panel in KNOWN if panel in {"gain_messages", "inventory", "shop"}]


SILENT = {"no line": "", "nothing in it": "reads:", "an unknown name": "reads: [inventory, bag]", "no list": "reads: inventory", "a mapping": "reads: {inventory: true}",
          "a list in it": "reads: [[inventory]]"}


@pytest.mark.parametrize("line", SILENT.values(), ids=SILENT)
def test_a_plugin_that_does_not_say_what_it_uses_gets_everything_and_the_log_says_so(host_with, ran, caplog, line):
    host = host_with(("counter",), {"counter": line})
    said = [record.getMessage() for record in caplog.records if "plugin counter" in record.getMessage() and "`reads`" in record.getMessage()]
    assert len(said) == 1 and "everything is read while it is on" in said[0]
    assert picture(host, ran) == read_by(FIVE)
    view = host.view()
    assert (view["silent"], view["not_needed"]) == (["counter"], [])
    assert next(plugin for plugin in view["plugins"] if plugin["name"] == "counter")["panel"]  # it runs
    turn(host, "counter", False)
    assert picture(host, ran) == read_by(())  # only it needed them
    assert host.view()["silent"] == [] and set(host.view()["not_needed"]) == FIVE


def test_the_log_s_own_file_names_a_plugin_without_the_line_and_what_is_read(tmp_path):
    """The host works both out before its log is open, and at the level of a program that has set none."""
    folder = tmp_path / "plugins/counter"
    folder.mkdir(parents=True)
    (folder / "main.py").write_text(PLUGIN, encoding="utf-8")
    (folder / "plugin.yaml").write_text("title: Counter\ncommand: [python, main.py]\n", encoding="utf-8")
    host = DrivenHost(PushInput(), tmp_path / "host", [folder.parent], reads=())
    host.start()
    host.stop()
    text = (host.logs / "core.log").read_text(encoding="utf-8")
    assert text.count("the plugin counter does not say in its plugin.yaml which panels it uses (`reads`), so everything is read while it is on") == 1
    assert text.count("what is read: ") == 1 and "not read, since no plugin that is on needs it: nothing" in text


@pytest.mark.parametrize("lines, used", [
    ("reads: []", set()), ("reads: []\nevents: [level_up, died]", set()), ("reads: [status_bar, minimap]", set()), ("reads: all", FIVE), ("reads: [shop, shop]", {"shop"}),
    *[(f"reads: []\nevents: [{event}]", {"gain_messages"}) for event in ("exp_received", "mesos_gained", "item_gained", "item_not_in_table")],
    ("reads: []\nevents: [new_item, level_up]", {"inventory", "shop", "descriptions", "gain_messages"})])
def test_a_plugin_gets_what_it_names_and_what_its_events_are_told_from(host_with, ran, lines, used):
    host = host_with(("counter",), {"counter": lines})
    assert picture(host, ran) == read_by(used) and host.view()["silent"] == []


def test_a_plugin_that_crashed_and_waits_to_start_again_keeps_its_panels(host_with, ran):
    host = host_with(("counter",), {"counter": "reads: [shop]"})
    picture(host, ran)
    host.send({"type": "click", "plugin": "counter", "id": "crash"})
    host.step(look=False)
    host.step(look=False)
    (counter,) = [plugin for plugin in host._plugins.all if plugin.manifest.name == "counter"]
    assert counter.problem and counter._process is None and counter.on
    assert picture(host, ran) == read_by({"shop"})


def test_before_the_plugins_begin_only_what_is_always_read_is_read(host_with, ran):
    """The check before sharing starts."""
    host = host_with((TRACKER, MARKET), checking=True)
    assert picture(host, ran) == read_by(())
    host.begin()
    host.step(look=False)
    assert picture(host, ran) == read_by(FIVE)


def test_the_very_first_picture_is_read_by_what_is_needed_too(tmp_path, ran, caplog):
    """A driven host reads it before its first step."""
    caplog.set_level(logging.INFO, "leafpeek")
    host = DrivenHost(PushInput(), tmp_path, reads=(), checking=True)
    host.start()
    assert "what is read: status_bar, minimap, change_channel; not read, since no plugin that is on needs it: gain_messages, shop, " in caplog.text
    assert picture(host, ran) == read_by(())
    host.stop()


def test_a_program_that_makes_a_host_gets_everything_unless_it_says_what_it_uses(host_with, ran):
    assert picture(host_with(reads="nothing said"), ran) == read_by(FIVE)
    assert picture(host_with(), ran) == read_by(())
    assert picture(host_with((MARKET,), reads=["inventory"]), ran) == read_by({"inventory", *OF[MARKET]})


@pytest.mark.parametrize("reads", [["bag"], "shop"])
def test_a_program_that_names_an_unknown_panel_is_told(tmp_path, reads):
    with pytest.raises(ValueError, match="reads must name panels, which are status_bar, "):
        DrivenHost(PushInput(), tmp_path, reads=reads)


def test_leafpeek_s_own_programs_say_that_they_use_nothing_themselves(tmp_path, monkeypatch):
    """The two that need a Mac or a share to run. Those in the browser and behind a server are played in tests/test_in_browser.py and tests/test_host_process.py."""
    class Told(Exception):
        pass

    def told(*_, **more):
        raise Told(more["reads"])

    monkeypatch.setattr(run, "Host", told)
    monkeypatch.setattr(browser_app, "Host", told)
    for make in (lambda: run.build(None, False, tmp_path, tmp_path), lambda: browser_app.host_for(tmp_path, tmp_path, "share")):
        with pytest.raises(Told, match=r"^\(\)$"):
            make()


# --- No number of the Progression Tracker becomes wrong (goal 5)

@pytest.fixture
def play(host_with, monkeypatch):
    """Shows a host pictures half a second apart, and gives what the Tracker shows after each."""
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    def begin():
        host = host_with((TRACKER, MARKET))

        def shown(**what):
            now[0] += 0.5
            host._pictures.submit(everything(**what))
            host.step()
            (tracker,) = [plugin for plugin in host.view()["plugins"] if plugin["name"] == TRACKER]
            assert tracker["problem"] == ""
            return tracker["panel"]

        return host, shown

    begin.now = now
    return begin


def numbers(panel):
    """The Tracker's rows as text."""
    return [" ".join(piece["text"] for piece in row.get("pieces", ()) if "text" in piece) for row in panel]


def click(host, button):
    host.send({"type": "click", "plugin": TRACKER, "id": button})
    host.step(look=False)


def gained(*amounts):
    """The messages of mesos on the screen, the newest first: one came with each picture, and they fade."""
    return [(f"You have gained mesos (+{amount})", 1 - 0.1 * age) for age, amount in enumerate(amounts)]


def mesos(panel):
    (row,) = [text for text in numbers(panel) if text.startswith("mesos  ")]
    return int(row.split()[-1].replace(",", ""))


def test_the_tracker_shows_the_same_whatever_else_is_turned_on_and_off(play):
    """A session with messages, EXP, a bag that changes, and shops that open and close."""
    open_ = {1: tuple(PANELS), 2: ("status_bar", "gain_messages", "minimap", "inventory"), 0: ("status_bar", "gain_messages", "minimap", "player_shop", "inventory")}
    story = [{"shown": open_[number // 4 % 3], "exp": f"245,{number * 10:03}[75.6{number % 10}%]", "counts": {0: "1", 6: str(40 + number // 3)},
              "messages": gained(*range(number, max(0, number - 3), -1))} for number in range(24)]
    found = []
    for changes in ({}, {3: (MARKET, False), 7: (MARKET, True), 9: ("debugger", True), 12: (MARKET, False), 14: ("debugger", False), 19: (MARKET, True)}):
        play.now[0] = 1000.0
        host, shown = play()
        shown(**story[0])
        click(host, "Start session")
        panels, left_out = [], set()
        for number, what in enumerate(story):
            if number in changes:
                turn(host, *changes[number])
            panels.append(numbers(shown(**what)))
            left_out |= set(host.view()["not_needed"])
        assert left_out == ({"player_shop"} if changes else set())  # something really went unread meanwhile
        found.append(panels)
    assert found[0] == found[1] and any(text.split() == ["mesos", str(sum(range(1, 24)))] for text in found[0][-1])


def test_a_message_from_while_the_tracker_was_off_is_never_counted(play, ran):
    host, shown = play()
    shown(messages=())
    click(host, "Start session")
    assert mesos(shown(messages=gained(100))) == 100
    turn(host, TRACKER, False)
    ran.clear()
    shown(messages=gained(20, 100))
    assert "gain_lines" not in ran
    turn(host, TRACKER, True)
    click(host, "Resume")
    assert mesos(shown(messages=gained(7, 20, 100))) == 100  # all three are on the screen in its first picture
    assert mesos(shown(messages=gained(3, 7, 20, 100))) == 103
