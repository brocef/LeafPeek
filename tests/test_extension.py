"""The extension interface on one frame: the same way for a test extension as for the built-in status bar."""

from __future__ import annotations

import threading

import numpy as np
import pytest

import waiting
from conftest import make_frame
from leafpeek.engine.analysis import analyse
from leafpeek.extend import AreaSpec, Extension, GroupCheck, PanelDefinition, PanelPlace, Reader, Reading, from_browser


class Corner(PanelDefinition):
    name = "test.corner"
    areas = {"patch": AreaSpec(2, 3, 4, 4)}

    def locate(self, pixels):
        return PanelPlace(1, 1)


class Hidden(PanelDefinition):
    name = "test.hidden"
    areas = {"patch": AreaSpec(0, 0, 2, 2)}

    def locate(self, pixels):
        return Reading.none("covered")


class Brightness(Reader):
    name, panel, area, produces = "test.brightness", "test.corner", "patch", ("test.sum", "test.limit")

    def read(self, area):
        return {"test.sum": Reading.of(int(area.sum())), "test.limit": Reading.of(1)}


class Unseen(Reader):
    name, panel, area, produces = "test.unseen", "test.hidden", "patch", ("test.unseen",)

    def read(self, area):
        raise AssertionError("a reader of a panel that is not there must not run")


class Broken(Reader):
    name, panel, area, produces = "test.broken", "test.corner", "patch", ("test.broken",)

    def read(self, area):
        area[0, 0] = 0  # areas are read-only


class Limit(GroupCheck):
    values = ("test.sum", "test.limit")

    def agrees(self, values):
        return values["test.sum"] <= values["test.limit"]


def test_an_extension_reads_its_own_areas_and_its_failures_stay_its_own():
    frame = make_frame(seed=3)
    readings = analyse(frame.pixels, [Extension("test", panels=[Corner(), Hidden()], readers=[Brightness(), Unseen(), Broken()])])
    assert readings["test.sum"].value == int(frame.pixels[4:8, 3:7].sum())
    assert readings["test.unseen"] == Reading.none("covered")
    assert readings["test.broken"].value is None and readings["test.broken"].reason == "failed"


def test_values_that_disagree_are_all_none():
    frame = make_frame(seed=3)
    readings = analyse(frame.pixels, [Extension("test", panels=[Corner()], readers=[Brightness()], checks=[Limit()])])
    assert readings["test.sum"] == readings["test.limit"] == Reading.none("disagree")


def test_an_area_outside_the_frame_is_not_read():
    frame = make_frame(width=5, height=5)
    readings = analyse(frame.pixels, [Extension("test", panels=[Corner()], readers=[Brightness()])])
    assert readings["test.sum"] == Reading.none("off_screen")
    assert isinstance(frame.pixels, np.ndarray)


def test_a_faulty_panel_or_check_does_not_stop_the_others():
    class FaultyPanel(Corner):
        name = "test.faulty"

        def locate(self, pixels):
            raise RuntimeError("a mistake in an extension")

    class OnFaulty(Unseen):
        name, panel, produces = "test.on_faulty", "test.faulty", ("test.on_faulty",)

    class FaultyCheck(Limit):
        def agrees(self, values):
            raise RuntimeError("a mistake in an extension")

    class UnknownValue(Limit):
        values = ("test.limit", "test.nobody_reads_this")

    faulty = Extension("faulty", panels=[FaultyPanel()], readers=[OnFaulty()])
    good = Extension("test", panels=[Corner()], readers=[Brightness()])
    assert analyse(make_frame().pixels, [faulty, good])["test.limit"].value == 1
    assert analyse(make_frame().pixels, [faulty, good])["test.on_faulty"].reason == "failed"
    for check, expected in ((FaultyCheck(), None), (UnknownValue(), 1)):
        assert analyse(make_frame().pixels, [good, Extension("checks", checks=[check])])["test.limit"].value == expected


@pytest.mark.parametrize("change", [{"panel": "test.no_such_panel"}, {"area": "no_such_area"}, {"read": lambda self, area: None},
                                    {"read": lambda self, area: {"test.bad": 5}}])
def test_a_reader_with_a_mistake_does_not_stop_the_others(change):
    bad = type("Bad", (Brightness,), {"name": "test.bad", "produces": ("test.bad",), **change})()
    readings = analyse(make_frame().pixels, [Extension("bad", readers=[bad]), Extension("test", panels=[Corner()], readers=[Brightness()])])
    assert readings["test.bad"].reason == "failed"
    assert readings["test.limit"].value == 1


def test_a_panel_that_returns_nothing_does_not_stop_the_others():
    lost = type("Lost", (Corner,), {"name": "test.lost", "locate": lambda self, pixels: None})()
    reader = type("OnLost", (Brightness,), {"name": "test.on_lost", "panel": "test.lost", "produces": ("test.on_lost",)})()
    readings = analyse(make_frame().pixels, [Extension("lost", panels=[lost], readers=[reader]),
                                             Extension("test", panels=[Corner()], readers=[Brightness()])])
    assert readings["test.on_lost"].reason == "failed"
    assert readings["test.limit"].value == 1


def test_a_part_without_its_values_is_refused_when_the_extension_is_made():
    with pytest.raises(TypeError, match="produces"):
        Extension("bad", readers=[type("NoValues", (Reader,), {"name": "x", "panel": "p", "area": "a", "read": lambda s, a: {}})()])
    with pytest.raises(TypeError, match="values"):
        Extension("bad", checks=[type("NoValues", (GroupCheck,), {"agrees": lambda s, v: True})()])


@pytest.mark.parametrize("value", [np.zeros(2), [1], {"a": 1}, (1, [2])])
def test_a_value_that_can_change_later_is_refused(value):
    with pytest.raises(TypeError):
        Reading.of(value)
    patch = type("Patch", (Brightness,), {"read": lambda self, area: {"test.sum": Reading.of(value), "test.limit": Reading.of(1)}})()
    assert analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[patch])])["test.sum"].reason == "failed"


def test_a_check_with_an_answer_that_is_not_true_or_false_does_not_stop_the_others():
    odd = type("Odd", (Limit,), {"agrees": lambda self, values: np.array([True, False])})()
    readings = analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[Brightness()], checks=[odd])])
    assert readings["test.limit"].reason == "disagree"


def test_a_panel_without_a_name_is_refused_when_the_extension_is_made():
    with pytest.raises(TypeError, match="name"):
        Extension("bad", panels=[type("NoName", (PanelDefinition,), {"areas": {}, "locate": lambda s, p: None})()])


@pytest.mark.parametrize("names", [None, 5, ([],), ("test.limit"), ()])
def test_names_that_cannot_be_used_are_refused_when_the_extension_is_made(names):
    with pytest.raises(TypeError, match="produces"):
        Extension("bad", readers=[type("Bad", (Brightness,), {"produces": names})()])
    with pytest.raises(TypeError, match="values"):
        Extension("bad", checks=[type("Bad", (Limit,), {"values": names})()])
    with pytest.raises(TypeError, match="name"):
        Extension("bad", panels=[type("Bad", (Corner,), {"name": [names]})()])


class Asks(Reader):
    """Reports whether it was told that the picture came from a browser, and fails when told to."""

    name, panel, area, produces = "test.asks", "test.corner", "patch", ("test.browser",)
    fail = False

    def read(self, area):
        if self.fail:
            raise RuntimeError("a reader with a mistake")
        return {"test.browser": Reading.of(from_browser())}


def test_a_reader_is_told_whether_the_picture_came_from_a_browser_and_only_while_it_is_read():
    asking = Extension("test", panels=[Corner()], readers=[Asks()])
    areas = {}
    assert analyse(make_frame().pixels, [asking], areas, browser=True)["test.browser"].value is True
    assert areas["test.asks"].browser is True
    assert analyse(make_frame().pixels, [asking], areas)["test.browser"].value is False
    assert areas["test.asks"].browser is False
    assert from_browser() is False
    failing = Asks()
    failing.fail = True
    analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[failing])], browser=True)
    assert from_browser() is False  # put back after a reader's mistake too


def test_another_thread_reading_at_the_same_time_is_not_told_it_came_from_a_browser():
    inside, outside = threading.Event(), threading.Event()
    seen = {}

    class Waits(Reader):
        name, panel, area, produces = "test.waits", "test.corner", "patch", ("test.browser",)

        def read(self, area):
            inside.set()
            waiting.held(outside, 30, "outside was set")
            return {"test.browser": Reading.of(from_browser())}

    reading = threading.Thread(target=lambda: seen.update(analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[Waits()])], browser=True)))
    reading.start()
    assert inside.wait(10), "inside was not set in time"
    seen["other"] = from_browser()
    seen["other read"] = analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[Asks()])])["test.browser"].value
    outside.set()
    waiting.held(reading, 10, "reading ended")
    assert seen["test.browser"].value is True and seen["other"] is False and seen["other read"] is False


def test_two_different_panels_with_the_same_name_are_refused():
    from leafpeek.builtin import shop
    from leafpeek.engine.loop import Engine
    mine = type("MyShop", (Corner,), {"name": shop.EXTENSION.panels[0].name})()  # would replace the built-in shop's panel
    with pytest.raises(ValueError, match="shop"):
        analyse(make_frame().pixels, [shop.EXTENSION, Extension("mine", panels=[mine])])
    with pytest.raises(ValueError, match="shop"):
        Engine(extensions=[Extension("mine", panels=[mine])])
    same = Extension("again", panels=[shop.EXTENSION.panels[0]])  # the very same panel twice is fine
    analyse(make_frame().pixels, [shop.EXTENSION, same])
