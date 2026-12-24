"""The engine given pictures sent in parts tells the same as from whole pictures of the same moments (work item
2026-12-20-server-part-6a-sending-less-the-python, criteria 4, 5, 8 to 13)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from leafpeek.engine.inputs import MOST_WAITING
from leafpeek.engine.learning import OFTEN
from leafpeek.extend import AreaSpec, Extension, Reading, Reasons, Unread
from leafpeek.host.plugins import areas_for_plugins, plain
from leafpeek.plugin import Area, State, Value
from parts_pictures import DESCRIPTION_AT, INVENTORY_AT, PANELS, WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, only, paste, scene
from parts_sender import Reads
from on_overlay import on_display
from test_learning import inventory_with, made, taught
from test_market_analyzer import Game
from test_parts_reading import Corner, Told, each_panel, names_of, scene_with
from test_player_shop_browser import row

BASE = ("status_bar", "gain_messages", "minimap")


def shop_rows(first=18, second=5):
    return row("Moon Rock", 33333, first), row("Blue Moon", 1111, second)


def doubled(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


sizes = pytest.mark.parametrize("drawn", [lambda pixels: pixels, doubled], ids=["normal size", "double size"])

# Pictures half a second apart: how each goes, and what it shows. Each panel opens in a picture that goes whole, and closes in any.
STORY = [
    ("P", BASE, {"exp": "244,913[75.53%]", "messages": ()}),
    ("whole", BASE, {"exp": "244,913[75.53%]", "messages": ()}),
    ("part", BASE, {"exp": "245,013[75.56%]", "messages": ("You received EXP (+100)",)}),
    ("part", BASE, {"exp": "245,113[75.59%]", "messages": ("You received EXP (+100)", "You received EXP (+100)")}),
    ("part", BASE, {"exp": "245,113[75.59%]", "messages": ("You received EXP (+100)", "You received EXP (+100)")}),
    ("whole", (*BASE, "player_shop"), {"exp": "245,113[75.59%]", "messages": (), "rows": shop_rows()}),
    ("part", (*BASE, "player_shop"), {"exp": "245,113[75.59%]", "messages": (), "rows": shop_rows()}),
    ("part", (*BASE, "player_shop"), {"exp": "245,113[75.59%]", "messages": ("You have gained mesos (+66666)",), "rows": shop_rows(16)}),
    ("part", (*BASE, "player_shop"), {"exp": "245,113[75.59%]", "messages": ("You have gained mesos (+66666)",), "rows": shop_rows(16)}),
    ("whole", (*BASE, "player_shop", "inventory"), {"exp": "245,113[75.59%]", "messages": (), "rows": shop_rows(16)}),
    ("part", (*BASE, "player_shop", "inventory"), {"exp": "245,113[75.59%]", "messages": (), "rows": shop_rows(16), "counts": {0: "2", 6: "44"}}),
    ("part", (*BASE, "inventory"), {"exp": "245,113[75.59%]", "messages": (), "counts": {0: "2", 6: "43"}}),
    ("part", (*BASE, "inventory"), {"bar": "level-42", "messages": ("You received EXP (+80000)",), "counts": {0: "2", 6: "43"}}),
    ("whole", (*BASE, "inventory"), {"bar": "level-42", "messages": ("You received EXP (+80000)",)}),
    ("part", BASE, {"bar": "level-42", "messages": ()}),
    ("part", BASE, {"bar": "level-42", "messages": ()}),
    ("part", ("minimap",), {}),
    ("part", ("minimap",), {}),
    ("whole", BASE, {"bar": "level-42", "messages": ()}),
    ("whole", (*BASE, "player_shop"), {"bar": "level-42", "messages": (), "rows": shop_rows(14, 3)}),
    *[("part", (*BASE, "player_shop"), {"bar": "level-42", "messages": (), "rows": shop_rows(14, 3)})] * 2,
    *[("part", BASE, {"bar": "level-42", "messages": ()})] * 6,
]
SECOND_VISIT = 19  # the picture in which the shop is opened again; a minute and a half later on the Market Analyzer's clock


def told(events):
    return [(event.kind, event.stint, event.time, event.sequence, dict(event.data)) for event in events]


class Analyzed:
    """The Market Analyzer beside an engine, given the state after every picture as the host gives it."""

    def __init__(self, reads):
        self.reads, self.game, self.later = reads, Game(), 0

    def step(self, later=0):
        """`later`: how much more time has passed for it than for the engine, in seconds."""
        self.later += later
        state = self.reads.engine.state
        values = {name: Value(plain(one.value), one.read_at, one.visible) for name, one in state.snapshot().items()}
        areas = {name: Area(**area) for name, area in areas_for_plugins(state.areas()).items()}
        self.game.now = 1_000_000 + self.reads.now + self.later
        on_display(self.game.analyzer.rows(State(self.reads.now, values, areas, picture_time=state.picture_time, new_picture_time=state.new_picture_time), {}))

    def kept(self):
        database = self.game.store._db
        return [database.execute(f"select * from {table}").fetchall() for (table,) in
                database.execute("select name from sqlite_master where type = 'table' order by name").fetchall()]


@sizes
def test_a_story_told_in_parts_is_the_one_told_in_wholes(drawn):
    """Criterion 8, first sequence: every event, and after every picture every value, its time, whether it is visible, and every area."""
    whole, parts = Reads(), Reads()
    markets = Analyzed(whole), Analyzed(parts)
    for number, (way, shown, what) in enumerate(STORY):
        picture = drawn(scene(shown, **what))
        whole.show(picture, "P")
        seen = parts.show(picture, way)
        assert (seen.parts is None) == (way == "P") and (way != "part" or seen.parts.places)
        assert told(parts.new) == told(whole.new), number
        assert parts.engine.state.snapshot() == whole.engine.state.snapshot(), number
        assert parts.engine.state.areas() == whole.engine.state.areas(), number
        for market in markets:
            market.step(90 if number == SECOND_VISIT else 0)
    kinds = {event.kind for event in whole.events}
    assert {"value_changed", "level_up", "exp_progress", "mesos_gained"} <= kinds  # it told of something
    kept = markets[0].kept()
    assert kept == markets[1].kept() and any(kept)
    assert STORY[SECOND_VISIT][0] == "whole" and markets[0].game.store.counts()[0] == 2
    assert [sale["items"] for sale in markets[0].game.store.sales("Blue Moon")] == [2]


@sizes
def test_a_window_that_opens_after_a_whole_is_told_of_from_the_next_one(drawn):
    """Criterion 8, second sequence."""
    whole, parts = Reads(), Reads()
    names = names_of("player_shop") | names_of("inventory")

    def values(reads):
        return {name: reads.value(name) for name in names}

    for number, way in enumerate(["P", "whole", "part", "part", "whole", "part", "part"]):
        shown = BASE if number < 2 else WITH_A_PLAYER_SHOP
        picture = drawn(scene(shown, rows=shop_rows(18 - number // 3)))
        whole.show(picture, "P")
        parts.show(picture, way)
        if number in (2, 3):
            assert not any(values(parts).values()) and all(whole.value(name) for name in ("player_shop", "inventory"))
            assert not any(names & dict(event.data).get("new", {}).keys() for event in parts.new)
        else:
            assert values(parts) == values(whole)
        rest = {name: one for name, one in whole.engine.state.snapshot().items() if name not in names}
        assert {name: one for name, one in parts.engine.state.snapshot().items() if name not in names} == rest


@sizes
@each_panel
def test_a_panel_that_closes_is_gone_in_the_next_part_though_the_last_whole_showed_it(panel, drawn):
    """Criterion 9. The gain messages have nothing of their own to be found by: they go with the status bar."""
    shown = scene_with(panel)
    reads = Reads()
    picture = drawn(scene(shown))
    reads.show(picture, "P")
    reads.show(picture, "whole")
    reads.show(picture, "part")
    before = reads.value(PANELS[panel])
    assert before[2] and set(reads.named()) == set(shown)
    gone = {"status_bar", "gain_messages"} if panel in ("status_bar", "gain_messages") else {panel}
    reads.show(drawn(scene(set(shown) - gone)), "part")
    assert set(reads.named()) == set(shown) - gone
    for name in gone:
        value, read_at, visible = reads.value(PANELS[name])
        assert not visible and read_at == reads.now - 0.5
    assert all(reads.value(PANELS[other])[1:] == (reads.now, True) for other in set(shown) - gone)


# --- Old pixels are never read (criterion 10)

@sizes
def test_the_picture_of_a_part_is_black_outside_its_places(drawn):
    beyond = Extension("beyond", (Corner("corner", {"all": AreaSpec(0, 0, 10, 10)}),), (Told("told", "corner", ("bright",)),))
    reads = Reads(extensions=[beyond])
    bright = drawn(np.full_like(scene(()), 200))
    reads.show(drawn(scene(BASE)), "P")
    reads.show(drawn(scene(BASE)), "whole")
    reads.show(bright, "whole")
    assert reads.value("bright")[0] == ("told", 200, 200)
    places = {"corner": (0, 0, 20, 20)}
    seen = reads.show(drawn(np.full_like(scene(()), 60)), "part", places)
    assert reads.value("bright")[0] == ("told", 60, 60)  # its reader looks at all of the picture, which was 200 everywhere
    full = drawn(only(np.full_like(scene(()), 60), places.values()))
    assert np.array_equal(seen.pixels, full)


def test_a_panel_that_is_not_named_keeps_its_value_its_time_its_area_and_whether_it_is_visible():
    reads = Reads()
    picture = scene(WITH_A_PLAYER_SHOP)
    reads.show(picture, "P")
    before, area = reads.value("inventory"), reads.engine.state.areas()["inventory"]
    places = {name: place for name, place in reads.named().items() if name != "inventory"}
    for _ in range(3):
        reads.show(scene(WITH_A_PLAYER_SHOP, inventory_at=(INVENTORY_AT[0], 100)), "part", places)
        assert reads.value("inventory") == before and before[2] and reads.engine.state.areas()["inventory"] == area
        assert reads.value("player_shop")[1] == reads.now
    reads.show(scene(BASE), "whole")
    assert not reads.value("inventory")[2] and "inventory" not in reads.engine.state.areas()


@pytest.mark.parametrize("then", [{"shown": BASE}, {"description_at": (DESCRIPTION_AT[0] + 20, DESCRIPTION_AT[1])},
                                  {"description_at": (700, 100), "name": "Red Potion"}], ids=["closes", "moves", "gives way to another"])
def test_a_named_description_that_goes_is_not_visible_in_the_next_part(then):
    reads = Reads()
    for way in ("P", "whole", "part"):
        reads.show(scene(WITH_A_DESCRIPTION), way)
    assert reads.value("descriptions")[2] and "descriptions" in reads.engine.state.areas()
    reads.show(scene(**{"shown": WITH_A_DESCRIPTION} | then), "part")
    assert not reads.value("descriptions")[2] and "descriptions" not in reads.engine.state.areas()


def test_an_open_inventory_that_is_not_named_does_not_stop_the_reading(tmp_path):
    """Its area is kept for the displays only: `Engine._name` takes an inventory among this picture's areas to be read in it. An engine's
    error would be told as an event and hide everything read."""
    taught(tmp_path, (made(1), "Leaf"))
    reads = Reads(browser=True, learned=tmp_path)
    picture = scene(WITH_A_PLAYER_SHOP)
    reads.show(picture, "P")
    given, looked = [], reads.engine._name
    reads.engine._name = lambda pixels, readings, areas, used: given.append(set(areas)) or looked(pixels, readings, areas, used)
    reads.show(picture, "part", {name: place for name, place in reads.named().items() if name != "inventory"})
    assert reads.value("inventory")[2] and "inventory" in reads.engine.state.areas()
    assert "inventory" not in given[0] and "player_shop" in given[0] and not reads.engine._naming_failed


def with_an_unknown_item(shown=(*BASE, "inventory"), **what):
    """The inventory holds an item that no table knows, in plain view."""
    pixels = scene(shown, **what)
    paste(pixels, inventory_with(made(1))[50:326, 100:284], INVENTORY_AT)
    return pixels


def test_an_item_s_picture_is_learned_only_while_descriptions_are_looked_for_everywhere(tmp_path):
    """A description over an item could be there unseen, and the item's picture be learned with it. That is so when descriptions were not
    looked for at all, and also when they were looked for only in the place of one that has closed."""
    def learned(name, first, then, way, but=()):
        reads = Reads(learn=tmp_path / name)
        reads.show(first, "P")
        places = {panel: place for panel, place in reads.named().items() if panel not in but} | {"inventory": INVENTORY_PLACE}
        for _ in range(OFTEN):
            reads.show(then, way, places)
        assert reads.value("inventory")[1:] == (reads.now, True)
        return len(list(reads.engine._learner.seen.pictures()))

    INVENTORY_PLACE = (INVENTORY_AT[0] - 8, INVENTORY_AT[1] - 8, 210, 292)  # its slots and its scroll bar
    without, described = scene(BASE), scene(WITH_A_DESCRIPTION)
    assert learned("whole", without, with_an_unknown_item(), "whole") == 1
    assert learned("not looked for", without, with_an_unknown_item(), "part") == 0
    assert learned("closed", described, with_an_unknown_item(), "part") == 0


def test_a_kept_picture_has_only_the_areas_that_were_looked_at_in_it():
    """A report saves them beside the picture, which is black where a panel was not looked for."""
    reads = Reads(keep_last_picture=True)
    reads.show(scene(WITH_A_PLAYER_SHOP), "P")
    assert "inventory" in reads.engine._kept_picture().areas
    reads.show(scene(WITH_A_PLAYER_SHOP), "part", {name: place for name, place in reads.named().items() if name != "inventory"})
    kept = reads.engine._kept_picture()
    assert "inventory" in reads.engine.state.areas() and "inventory" not in kept.areas and "player_shop" in kept.areas
    assert kept.readings["inventory"].reason == "not_looked_for"


# --- Panels that nobody needs (work item 2026-12-24-leafpeek-reads-only-what-a-running-plugin-…, part 2)

ALWAYS = {"status_bar", "minimap"}


@sizes
def test_a_panel_that_becomes_needed_between_two_parts_is_read_with_the_next_one(drawn):
    """Its place was known all along, so the part names it."""
    whole, parts = Reads(), Reads()
    parts.engine._need(ALWAYS)
    picture = drawn(scene(WITH_A_PLAYER_SHOP))
    for way in ("P", "whole", "part"):
        whole.show(picture, "P")
        parts.show(picture, way)
    assert parts.value("player_shop") is None and parts.engine.state.areas()["player_shop"].reason == "not_needed"
    parts.engine._need(None)
    whole.show(picture, "P")
    seen = parts.show(picture, "part")
    assert set(seen.parts.places) == set(WITH_A_PLAYER_SHOP)
    assert parts.engine.state.snapshot() == whole.engine.state.snapshot() and parts.engine.state.areas() == whole.engine.state.areas()


def test_what_a_part_does_not_name_is_let_go_too_once_nobody_needs_it():
    """The area keeps its place, and the rows that did not read, and what the search said of a panel without a place, are not carried on."""
    class Hidden(Corner):
        def locate(self, pixels):
            return Reading.none("covered", (Unread("box", "covered"),))

    hidden = Extension("hidden", (Hidden("hidden", {"all": AreaSpec(0, 0, 10, 10)}),), (Told("told", "hidden", ("nothing",)),), reasons=Reasons({"box": ("covered",)}))
    picture = scene(WITH_A_PLAYER_SHOP, rows=(row("No Such Thing", 33333, 18), row("Blue Moon", 1111, 5)))

    def after_a_part(need):
        reads = Reads(extensions=[hidden])
        for way in ("P", "whole"):
            reads.show(picture, way)
        reads.engine._need(need)
        reads.show(picture, "part", {name: place for name, place in reads.named().items() if name not in ("player_shop", "hidden")})
        return reads.engine.state

    kept, left = after_a_part(None), after_a_part({*ALWAYS, "inventory"})
    assert [one.reader for one in kept.unread()] == ["player_shop"] and [one.reader for one in kept._looked.perhaps] == ["told"]
    assert left.unread() == () and left._looked.perhaps == ()
    assert left.areas()["player_shop"] == replace(kept.areas()["player_shop"], reason="not_needed") and kept.areas()["player_shop"].reason == ""
    assert "player_shop" in kept.snapshot() and "player_shop" not in left.snapshot() and "inventory" in left.snapshot()


# --- Pictures sent again, dropped, or alike

def test_a_part_sent_again_is_the_same_picture_and_no_second_reading():
    """Criterion 4. A level that rises is held until a second look agrees."""
    for way in ("whole", "part"):
        reads = Reads()
        reads.show(scene(BASE, bar="level-40"), "P")
        reads.show(scene(BASE, bar="level-40"), "whole")
        first = reads.show(scene(BASE, bar="level-41"), way)
        for _ in range(5):
            seen = reads.again()
            assert seen.again and seen.parts == first.parts and np.array_equal(seen.pixels, first.pixels)
        assert reads.value("level")[0] == 40 and reads.value("hp")[1] == reads.now
        reads.show(scene(BASE, bar="level-41"), way)  # criterion 13: a new look, though nothing changed
        assert reads.value("level")[0] == 41


@sizes
def test_the_picture_keeps_its_size_and_no_other_window_is_found(drawn):
    """Criterion 5."""
    reads, picture = Reads(), drawn(scene(BASE))
    for way in ("P", "whole", "part", "part"):
        reads.show(picture, way)
        assert reads.engine.state.picture == (picture.shape[1], picture.shape[0])
    assert [event.kind for event in reads.events].count("game_window_found") == 1


def test_the_reading_rate_is_that_of_the_pictures():
    """Criterion 13."""
    reads = Reads()
    reads.show(scene(BASE), "P")
    for number in range(12):
        reads.show(scene(BASE), "part" if number % 4 else "whole")
    assert reads.engine.state.reading.per_second == 2


def test_a_sale_is_in_one_picture_whatever_waits_or_is_dropped():
    """Criterion 12: the shop's row and the message of the mesos change together. The engine stands still while five pictures arrive."""
    reads = Reads()
    before = {"rows": shop_rows(18), "messages": ()}
    after = {"rows": shop_rows(16), "messages": ("You have gained mesos (+66666)",)}
    reads.show(scene(WITH_A_PLAYER_SHOP, **before), "P")
    places = reads.named()
    for what in (before, before, after, after, after):
        reads.now += 0.5
        reads.hand_over(scene(WITH_A_PLAYER_SHOP, **what), "part", places)
    pairs = []
    for _ in range(MOST_WAITING):
        reads.read()
        lines = [line.amount for line in reads.value("gain_lines")[0] if line]
        pairs.append((reads.value("player_shop")[0].rows[0].count, lines))
    assert reads.frames._waiting.empty()
    assert pairs == [(18, []), (16, [66666]), (16, [66666]), (16, [66666])]
