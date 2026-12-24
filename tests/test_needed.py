"""LeafPeek reads only the panels that somebody needs, and always the status bar and the minimap. The others are still looked for (work item
2026-12-24-leafpeek-reads-only-what-a-running-plugin-or-an-open-page-needs-and-the-debugger-is-off-until-the-player, part 2)."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.engine import samples
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.learning import OFTEN
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread
from leafpeek.host.diagnostics import FAILING, Failures
from leafpeek.plugin import Area, State
from leafpeek.plugins.debugger import main as debugger
from parts_pictures import PANELS, READERS, paste, scene
from parts_sender import Reads
from test_parts_reading import doubled, names_of
from test_shop_row_covered import AT, npc

ALWAYS = frozenset({"status_bar", "minimap"})
FIVE = frozenset(PANELS) - ALWAYS  # those that are read only while somebody needs them
NEEDS = {"everything but a player's shop": FIVE - {"player_shop"}, "a player's shop and descriptions": {"player_shop", "descriptions"}, "nothing": set(),
         "messages alone": {"gain_messages"}, "all": FIVE}
needs = pytest.mark.parametrize("need", [ALWAYS | need for need in NEEDS.values()], ids=NEEDS)
sizes = pytest.mark.parametrize("drawn", [lambda pixels: pixels, doubled], ids=["normal size", "double size"])


def everything(shown=tuple(PANELS), **more):
    """A picture in which every panel is open and reads, or these."""
    at = {"size": (1900, 1000), "shop_at": (300, 60), "inventory_at": (1500, 60), "description_at": (40, 600)}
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
