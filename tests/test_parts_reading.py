"""Reading a picture that says how it was made, `analyse(…, parts=…)`: where its doubled interface begins, and which places were filled
(work item 2026-12-20-server-part-6a-sending-less-the-python, criteria 6, 9 and 10)."""

from __future__ import annotations

import numpy as np
import pytest

from chrome_like import SENDERS, STARTS, moved
from leafpeek.builtin.gain_messages import GainMessages
from leafpeek.engine import analysis
from leafpeek.engine.analysis import analyse, interface
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading
from leafpeek.frames.parts import Parts
from parts_pictures import (INVENTORY_AT, MESSAGES, PANELS, READERS, SHOP_AT, SIZE, WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, WITH_AN_NPC_SHOP, WITH_THE_CHANNELS, only,
                            places_of, rebuilt, scene)
from test_gain_messages import write as write_message
from test_status_bar import doubled_over_a_map

SCENES = {"channels": WITH_THE_CHANNELS, "player shop": WITH_A_PLAYER_SHOP, "npc shop": WITH_AN_NPC_SHOP, "description": WITH_A_DESCRIPTION}
scenes = pytest.mark.parametrize("shown", SCENES.values(), ids=SCENES)
each_panel = pytest.mark.parametrize("panel", PANELS)


def doubled(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


def read(pixels, parts=None, browser=False):
    """What `analyse` gives: the readings, the areas, and the names that were not looked for and the panels that were lost."""
    areas, unseen, lost = {}, set(), set()
    readings = analyse(pixels, BUILT_IN_EXTENSIONS, areas, browser, "crossover", parts, unseen, lost)
    return readings, areas, unseen, lost


def scene_with(panel):
    return next(shown for shown in SCENES.values() if panel in shown)


def names_of(panel):
    return {name for reader in READERS if reader.panel == panel for name in reader.produces}


# --- The same from a halved picture as from the full-size one (criterion 6)

def alike(full, start, exact, browser, monkeypatch):
    """The full-size picture as it was sent, and the one rebuilt from its halved copy, read the same; returns the readings."""
    readings, areas, _, _ = read(full, browser=browser)
    area = areas["level_badge"]
    assert (area.scale, area.down, area.across, area.exact) == (1 if start is None else 2, *(start or (0, 0)), exact)
    seen = interface(full, area)
    frames, frame = [], analysis.extend.Frame
    monkeypatch.setattr(analysis.extend, "Frame", lambda pixels, start=None: frames.append(start) or frame(pixels, start=start))
    monkeypatch.setattr(analysis, "_scale", None)  # neither is asked: a rebuilt picture passes `_scale` by its making
    monkeypatch.setattr(analysis, "_doubled", None)
    again = rebuilt(seen, start, (full.shape[1], full.shape[0]))
    made, its, unseen, lost = read(again, Parts(start, exact, None), browser)
    assert made == readings and its == areas and not unseen and not lost
    assert frames == [start]
    assert np.array_equal(interface(again, its["level_badge"]), seen)
    return readings


@scenes
@pytest.mark.parametrize("system", SENDERS)
@pytest.mark.parametrize("start", STARTS)
def test_a_browser_s_halved_picture_reads_as_the_whole_one(shown, system, start, monkeypatch):
    full = SENDERS[system](moved(doubled(scene(shown)), *start))
    readings = alike(full, start, False, True, monkeypatch)
    assert all(readings[PANELS[panel]].value is not None for panel in shown)


@pytest.mark.parametrize("cut", [(1, 0), (0, 1), (1, 1)])
def test_a_browser_s_picture_with_odd_sides_reads_the_same(cut, monkeypatch):
    full = SENDERS["windows"](moved(doubled(scene(WITH_A_PLAYER_SHOP)), 1, 1))
    full = full[:full.shape[0] - cut[0], :full.shape[1] - cut[1]].copy()
    alike(full, (1, 1), False, True, monkeypatch)


def test_an_exact_double_over_a_map_reads_the_same_and_keeps_every_other_pixel(monkeypatch):
    """The game's world beside the bar is not doubled, so averaging would give another picture there."""
    full = doubled_over_a_map("level-42")
    assert alike(full, (0, 0), True, False, monkeypatch)["exp"].value == 574


@scenes
def test_an_interface_at_normal_size_reads_the_same(shown, monkeypatch):
    alike(scene(shown), None, False, False, monkeypatch)


@pytest.mark.parametrize("start", [(0, 0), (0, 1), (1, 0), (1, 1)])
@pytest.mark.parametrize("height, width", [(720, 1280), (721, 1281)])
def test_the_readers_get_the_first_pixel_of_each_whole_block(start, height, width, monkeypatch):
    """Of a picture whose blocks are not copies, so that another pixel or an average would show."""
    full, (down, across) = np.random.default_rng(2).integers(0, 256, (height, width, 3), np.uint8), start
    given, frame = [], analysis.extend.Frame
    monkeypatch.setattr(analysis.extend, "Frame", lambda pixels, start=None: given.append(pixels) or frame(pixels, start=start))
    analyse(full, [], parts=Parts(start, True, None))
    rows, columns = (height - down) // 2, (width - across) // 2
    assert np.array_equal(given[0], full[down::2, across::2][:rows, :columns])


# --- Only the named panels, in their places (criteria 9 to 11)

def part_of(pixels, but=(), **changed):
    """What the engine is given for a part that names every panel now open, or all of them but some: the picture and its `Parts`."""
    _, areas, _, _ = read(pixels)
    places = {name: place for name, place in places_of(areas, SIZE).items() if name not in but} | changed
    return only(pixels, places.values()), Parts(None, False, places)


@scenes
def test_every_open_panel_is_found_in_its_place_alone_and_reads_as_in_the_whole(shown):
    pixels = scene(shown)
    readings, areas, _, _ = read(pixels)
    given, parts = part_of(pixels)
    assert set(parts.places) == set(shown)
    found, its, unseen, lost = read(given, parts)
    assert its == areas and not lost
    assert unseen == set().union(*(names_of(panel) for panel in set(PANELS) - set(shown)))
    assert {name: found[name] for name in found if name not in unseen} == {name: readings[name] for name in found if name not in unseen}


@each_panel
@pytest.mark.parametrize("wiped", ["black", "grey", "other pixels"])
def test_a_named_panel_that_closed_is_lost(panel, wiped):
    shown = scene_with(panel)
    given, parts = part_of(scene(shown))
    left, top, width, height = parts.places[panel]
    under = {"black": 0, "grey": 90, "other pixels": np.random.default_rng(4).integers(0, 200, (height, width, 3), np.uint8)}[wiped]
    given[top:top + height, left:left + width] = under
    gone = {panel} | ({"gain_messages"} if panel == "status_bar" else set())  # found by the status bar's badge
    if panel == "gain_messages":  # it has no picture of its own: without its lines it is there, and empty, as in a whole picture
        readings, _, _, lost = read(given, parts)
        assert not lost and readings["gain_lines"].value == (None,) * 6
        return
    readings, areas, unseen, lost = read(given, parts)
    assert lost == gone and all(readings[one].reason == "not_in_its_place" for name in gone for one in names_of(name))
    for name in gone:
        assert not names_of(name) & unseen and all(readings[one].value is None for one in names_of(name))
        assert not {reader.name for reader in READERS if reader.panel == name} & areas.keys()
    assert all(readings[PANELS[other]].value is not None for other in set(shown) - gone)


def test_with_every_place_wiped_nothing_is_found():
    given, parts = part_of(scene(WITH_A_PLAYER_SHOP))
    readings, areas, _, lost = read(np.zeros_like(given), parts)
    assert lost == set(WITH_A_PLAYER_SHOP) and areas == {} and all(reading.value is None for reading in readings.values())


@each_panel
def test_a_panel_that_is_not_named_is_not_looked_for(panel, monkeypatch):
    shown = scene_with(panel)
    pixels = scene(shown)
    given, parts = part_of(pixels, but={panel})
    looked = []
    locate = analysis._locate
    monkeypatch.setattr(analysis, "_locate", lambda one, picture: looked.append(one.name) or locate(one, picture))
    readings, areas, unseen, lost = read(pixels, parts)  # with the panel in the picture, which the engine is never given
    assert panel not in looked and not lost and names_of(panel) <= unseen
    assert all(readings[name] == Reading.none("not_looked_for") for name in names_of(panel))
    assert not {reader.name for reader in READERS if reader.panel == panel} & areas.keys()


@pytest.mark.parametrize("by, lost", [((8, 0), set()), ((-8, -8), set()), ((9, 0), {"inventory"}), ((0, -9), {"inventory"}), ((0, 200), {"inventory"})])
def test_a_panel_that_reaches_out_of_its_place_is_lost_and_not_read(by, lost):
    """The place has 8 pixels to spare on each side. The picture shows the whole window here, to see that the place alone decides."""
    _, parts = part_of(scene(WITH_A_PLAYER_SHOP))
    at = (INVENTORY_AT[0] + by[0], INVENTORY_AT[1] + by[1])
    readings, areas, unseen, gone = read(scene(WITH_A_PLAYER_SHOP, inventory_at=at), parts)
    assert gone == lost and ("inventory" in areas) == (not lost) and "inventory" not in unseen
    assert readings["inventory"] == Reading.none("moved") if lost else readings["inventory"].value is not None


@pytest.mark.parametrize("given", [{"inventory_at": (SIZE[0] - 150, 60)}, {"inventory_at": (1000, SIZE[1] - 100)}, {"shop_at": (400, -90)}],
                         ids=["the right edge", "the lower edge", "the upper edge"])
def test_a_panel_partly_off_the_picture_reads_as_in_a_whole(given):
    shown = ("status_bar", "minimap", "inventory") if "inventory_at" in given else ("status_bar", "player_shop")
    pixels = scene(shown, **given)
    readings, areas, _, _ = read(pixels)
    assert readings["inventory" if "inventory" in shown else "player_shop"].reason == "off_screen"
    found, its, unseen, lost = read(*part_of(pixels))
    assert its == areas and not lost and all(found[name] == readings[name] for name in found if name not in unseen)


# --- The gain messages, whose place is told by the right edge of the game's picture

LINES = GainMessages.areas["lines"]


def messages_at(edge, messages=MESSAGES, ground=5):
    """A picture without a minimap whose game ends at this column: with black bars at both sides when that is not the picture's own
    end. The ground behind the messages, and all the way down to the picture's end, is dark."""
    pixels = scene(("status_bar",))
    left, top = edge + LINES.x - 1070, SIZE[1] - 24 + LINES.y
    pixels[top - 20:, left - 20:] = ground
    for slot, text in enumerate(messages):
        part = pixels[top:top + LINES.height, left:left + LINES.width]
        part[:] = write_message(part, slot, text)
    pixels[:, edge:], pixels[:, :SIZE[0] - edge] = 0, 0
    return pixels


@pytest.mark.parametrize("edge", [1280, 1216, 1120], ids=["no bars", "a 16:10 picture", "a 4:3 picture"])
def test_gain_messages_over_dark_ground_are_found_in_a_part(edge):
    """Columns that were not sent are black too, and were taken for a black bar beside the game's picture."""
    whole = messages_at(edge)
    left = read(whole)[1]["gain_lines"].x
    assert left == edge + LINES.x - 1070 and read(whole)[0]["gain_lines"].value[0].amount == 11
    _, parts = part_of(whole)
    for messages in (MESSAGES, ()):
        pixels = messages_at(edge, messages)
        readings, areas, _, lost = read(only(pixels, parts.places.values()), parts)
        assert not lost and areas["gain_lines"].x == left
        assert [line and line.amount for line in readings["gain_lines"].value] == ([11, 1380] if messages else [None] * 2) + [None] * 4


def test_gain_messages_that_no_right_edge_puts_in_their_place_are_lost():
    pixels = messages_at(1280)
    _, parts = part_of(pixels)
    left, top, width, height = parts.places["gain_messages"]
    for by in (-30, 30):  # no resolution of the game ends there
        places = dict(parts.places) | {"gain_messages": (left + by, top, width, height)}
        readings, areas, _, lost = read(only(pixels, places.values()), Parts(None, False, places))
        assert lost == {"gain_messages"} and "gain_lines" not in areas and readings["gain_lines"].value is None


def test_gain_messages_that_two_right_edges_put_in_their_place_are_lost():
    """Never guessed: a place wide enough for two says nothing."""
    pixels = messages_at(1280)
    _, parts = part_of(pixels)
    left, top, width, height = parts.places["gain_messages"]
    places = dict(parts.places) | {"gain_messages": (left - 64, top, width + 64, height)}  # that of a 16:10 picture too
    assert read(only(pixels, places.values()), Parts(None, False, places))[3] == {"gain_messages"}


# --- Extensions

class Corner(PanelDefinition):
    def __init__(self, name, areas):
        self.name, self.areas = name, areas

    def locate(self, pixels):
        return PanelPlace(4, 4)


class Told(Reader):
    """Gives how bright the picture is that it is handed, and all of the picture it was cut from."""

    def __init__(self, name, panel, produces, area="all"):
        self.name, self.panel, self.produces, self.area = name, panel, produces, area

    def read(self, area):
        beyond = analysis.extend._frame().pixels
        return {name: Reading.of((self.name, int(area.max()), int(beyond.max()))) for name in self.produces}


BOX = {"all": AreaSpec(0, 0, 10, 10)}


def test_a_value_that_two_panels_give_is_looked_for_when_one_of_them_is_named():
    """Whichever of the two readers comes first."""
    for order in (1, -1):
        readers = [Told("one", "first", ("value",)), Told("two", "second", ("value", "other"))][::order]
        extension = Extension("both", (Corner("first", BOX), Corner("second", BOX)), readers)
        unseen = set()
        readings = analyse(np.full((40, 40, 3), 7, np.uint8), [extension], None, False, "crossover", Parts(None, False, {"first": (0, 0, 20, 20)}), unseen)
        assert readings["value"].value == ("one", 7, 7) and unseen == {"other"}


def test_a_reader_whose_area_is_missing_fails_alone():
    extension = Extension("wrong", (Corner("first", BOX),), (Told("one", "first", ("value",), area="nowhere"), Told("two", "first", ("other",))))
    readings = analyse(np.full((40, 40, 3), 7, np.uint8), [extension], {}, False, "crossover", Parts(None, False, {"first": (0, 0, 20, 20)}))
    assert readings["value"].reason == "failed" and readings["other"].value is not None


def test_a_name_that_no_panel_has_is_passed_over():
    given, parts = part_of(scene(WITH_A_PLAYER_SHOP), nobody=(0, 0, 10, 10))
    assert read(given, parts)[3] == set()
