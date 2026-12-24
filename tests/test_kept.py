"""Slow steps that keep their answers (`leafpeek.engine.kept`, design section 6.4)."""

from __future__ import annotations

import threading
import tracemalloc
from dataclasses import dataclass

import numpy as np
import pytest

import leafpeek
from leafpeek import extend
from leafpeek.engine import analysis
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.engine.kept import MOST_BYTES, Kept, _bytes_of, kept, remembering, while_alike
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading
from leafpeek.platform.base import GameWindow, Rect, Size

worked: list[object] = []  # what the steps below were worked out for


@kept(most=3)
def brightest(pixels, more=0):
    worked.append((pixels.shape, more))
    return int(pixels.max()) + more


@kept(most=3)
def doubled(pixels):
    return pixels * 2


@kept(most=3)
def asks_for_the_picture(pixels):
    return extend._frame()


@kept(most=3)
def fails(pixels):
    worked.append("failed")
    raise ValueError


@kept(most=1000)
def told(pixels):
    worked.append("told")
    return int(pixels[0, 0, 0])


@dataclass(frozen=True)
class Found:
    table: np.ndarray


@kept(most=1000)
def tables(number):
    """Each answer 40,000 bytes, inside a tuple and an object; its key is a few."""
    worked.append(number)
    return (Found(np.full(10_000, number, np.int32)), "text")


@pytest.fixture(autouse=True)
def nothing_worked_out():
    worked.clear()


def picture(value=7, size=(4, 6)):
    return np.full((*size, 3), value, np.uint8)


def test_without_a_memory_a_step_is_worked_out_each_time():
    assert [brightest(picture()), brightest(picture())] == [7, 7] and len(worked) == 2


def test_the_same_pixels_are_worked_out_once_and_a_single_other_pixel_again():
    other = picture()
    other[3, 5, 2] = 8
    with remembering(Kept()):
        assert [brightest(p) for p in (picture(), picture(), other, picture(), other)] == [7, 7, 8, 7, 8]
    assert len(worked) == 2


def test_the_shape_the_kind_and_every_other_argument_count():
    same_bytes = np.zeros((2, 6, 3), np.uint8), np.zeros((6, 2, 3), np.uint8), np.zeros((2, 6, 3), np.int8)
    with remembering(Kept()):
        for pixels in same_bytes:
            brightest(pixels)
        assert len(worked) == 3
        assert type(brightest(picture(), 1)) is int and type(brightest(picture(), 1.0)) is float
        assert len(worked) == 5


def test_a_browser_s_picture_and_the_font_set_count():
    with remembering(Kept()):
        for browser, font_set in ((False, "crossover"), (True, "crossover"), (True, "windows"), (False, "crossover")):
            with extend._reading_as(browser, font_set):
                brightest(picture())
    assert len(worked) == 3


def test_a_piece_of_a_picture_counts_by_its_own_pixels():
    whole = np.arange(20 * 20 * 3, dtype=np.uint8).reshape(20, 20, 3)
    with remembering(Kept()):
        assert brightest(whole[2:6, 3:9]) == brightest(whole[2:6, 3:9].copy())
    assert len(worked) == 1


def test_pixels_changed_in_place_later_are_other_pixels():
    pixels = picture()
    with remembering(Kept()):
        brightest(pixels)
        pixels[0, 0, 0] = 9
        assert brightest(pixels) == 9


def test_only_the_latest_answers_are_kept():
    memory = Kept()
    with remembering(memory):
        for value in (1, 2, 3, 1, 4):  # 2 is then the one asked for longest ago
            brightest(picture(value))
        worked.clear()
        brightest(picture(1)), brightest(picture(3)), brightest(picture(4))
        assert not worked
        brightest(picture(2))
        assert len(worked) == 1
    assert len(memory) == 3


def test_an_answer_that_holds_while_its_pixels_are_nearly_the_same():
    memory, asked, off = Kept(), [], 24

    def ask(value, at=(1, 2), side=4):
        search = lambda: asked.append(value) or value  # noqa: E731
        return while_alike(ask, search, at, np.full((side, side, 3), value, np.uint8), most=2, off=off)

    with remembering(memory):
        assert [ask(value) for value in (100, 124, 76, 125, 101, 100)] == [100, 100, 100, 125, 125, 100]  # each is compared with the one that was searched
        assert (len(memory), asked) == (1, [100, 125, 100])
        assert ask(100, side=5) == 100 and len(asked) == 4  # other pixels, however alike
        size = memory.size
        assert size == sum(held[2] for answers in memory._answers.values() for held in answers.values())
        ask(100, (3, 4)), ask(100, (5, 6)), ask(100, (7, 8))
        assert len(memory) == 2 and memory.size < 2 * size + 100  # what left it is not counted any more
        with extend._reading_as(True, "crossover"):
            ask(100, (7, 8))
        assert len(asked) == 8

        def fails():
            raise RuntimeError("a mistake")

        with pytest.raises(RuntimeError):
            while_alike(ask, fails, (7, 8), picture(9), most=2, off=off)
        assert len(memory) == 2
    asked.clear()
    ask(1), ask(1)
    assert len(asked) == 2  # without a memory


def test_a_search_can_push_out_the_answer_that_it_replaces():
    """The search keeps answers of its own, and with a full memory the one held for its place can be the oldest."""
    memory = Kept(limit=40_000)
    with remembering(memory):
        assert while_alike(numbered, lambda: 1, (1, 2), picture(10), most=4, off=0) == 1

        def search():
            brightest(numbered(1))
            assert len(memory) == 1  # its own
            return 2

        memory.limit = 32_000
        assert while_alike(numbered, search, (1, 2), picture(90), most=4, off=0) == 2
        assert while_alike(numbered, search, (1, 2), picture(90), most=4, off=0) == 2
    assert 0 < memory.size == sum(held[2] for answers in memory._answers.values() for held in answers.values()) <= memory.limit


def test_a_loose_answer_makes_room_as_the_others_do():
    memory = Kept(limit=3000)
    with remembering(memory):
        for n in range(5):
            while_alike(numbered, lambda: n, (n,), np.zeros((20, 20, 3), np.uint8), most=9, off=0)
            assert 0 < memory.size <= 3000
        while_alike(numbered, lambda: 1, (9,), np.zeros((100, 100, 3), np.uint8), most=9, off=0)
        assert 0 < memory.size <= 3000


def numbered(number, side=100):
    """A picture of 30,000 bytes (with side 100) that is unlike every other number's."""
    pixels = np.zeros((side, side, 3), np.uint8)
    pixels[0, 0] = number % 256, number // 256, 1
    return pixels


def test_all_steps_together_never_take_more_than_the_limit_in_bytes():
    memory = Kept(limit=500_000)
    with remembering(memory):
        for number in range(60):
            told(numbered(number)), tables(number)
            assert 0 < memory.size <= 500_000
    assert memory.size > 400_000  # and it is used


def test_the_memory_s_own_count_is_not_less_than_what_it_takes():
    memory = Kept(limit=2_000_000)
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        with remembering(memory):
            for number in range(200):
                told(numbered(number)), tables(number), brightest(numbered(number, side=2)), told(numbered(number, side=2))
        worked.clear()
        taken = tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()
    assert 1_500_000 < taken <= memory.size <= 2_000_000


def test_an_array_over_the_bytes_of_something_else_counts_with_them():
    for held in (bytes(100_000), bytearray(100_000)):
        assert _bytes_of(np.frombuffer(memoryview(held), np.uint8), set()) >= 100_000


def test_past_the_limit_the_answer_asked_for_longest_ago_goes_first_whatever_its_step():
    memory = Kept(limit=125_000)
    with remembering(memory):
        told(numbered(1)), tables(1), told(numbered(2)), told(numbered(1))  # tables(1) is now the oldest
        told(numbered(3))
        worked.clear()
        told(numbered(1)), told(numbered(2)), told(numbered(3))
        assert not worked
        tables(1)
        assert worked == [1]


def test_an_answer_larger_than_the_whole_limit_is_given_but_not_kept_and_puts_nothing_out():
    memory = Kept(limit=50_000)
    with remembering(memory):
        told(numbered(1))
        held = memory.size
        assert told(numbered(7, side=200)) == 7 and memory.size == held
        worked.clear()
        told(numbered(1))
        assert not worked


def test_an_engine_s_memory_takes_at_most_ten_megabytes():
    assert MOST_BYTES == 10_000_000 and Kept().limit == MOST_BYTES


def test_two_memories_share_nothing():
    for _ in range(2):
        with remembering(Kept()):
            brightest(picture())
    assert len(worked) == 2


@pytest.mark.parametrize("memory", [None, Kept()], ids=["without", "with"])
def test_a_step_cannot_ask_for_the_picture(memory):
    token = extend._FRAME.set(extend.Frame(picture()))
    try:
        with remembering(memory), pytest.raises(RuntimeError, match="give it what it needs"):
            asks_for_the_picture(picture())
        assert extend._frame().pixels.shape == (4, 6, 3)  # the reader itself still can
    finally:
        extend._FRAME.reset(token)


def test_an_error_is_not_kept():
    with remembering(Kept()):
        for _ in range(2):
            with pytest.raises(ValueError):
                fails(picture())
    assert worked == ["failed"] * 2


def test_an_array_given_out_again_cannot_be_changed():
    with remembering(Kept()):
        with pytest.raises(ValueError):
            doubled(picture())[0, 0, 0] = 1
        assert doubled(picture()).max() == 14


class Corner(PanelDefinition):
    name, areas = "corner", {"all": AreaSpec(0, 0, 4, 4)}

    def locate(self, pixels):
        return PanelPlace(0, 0)


class Plain(Reader):
    """A reader that marks nothing."""

    name, panel, area, produces = "plain", "corner", "all", ("plain",)

    def __init__(self):
        self.reads = 0

    def read(self, area):
        self.reads += 1
        return {"plain": Reading.of(brightest(area))}


def test_every_reader_runs_on_every_picture_and_only_marked_steps_are_kept():
    reader, memory = Plain(), Kept()
    extensions = [Extension("plain", panels=[Corner()], readers=[reader])]
    for _ in range(3):
        assert analysis.analyse(picture(size=(8, 8)), extensions, kept=memory)["plain"].value == 7
    assert reader.reads == 3 and len(worked) == 1
    analysis.analyse(picture(size=(8, 8)), extensions)  # no memory was given: none is used
    assert len(worked) == 2


def test_an_engine_works_a_step_out_once_for_the_same_picture():
    """Without its memory every answer would still be right, only as slow as before."""
    reader, other = Plain(), picture(8, size=(8, 8))
    engine = leafpeek.Engine(frames=leafpeek.Replay("unused"), extensions=[Extension("plain", panels=[Corner()], readers=[reader])])
    for time, pixels in enumerate((picture(size=(8, 8)), picture(size=(8, 8)), other, picture(size=(8, 8)))):
        engine.process(Observation(float(time), GameWindow(1, "MapleStory Worlds", "MapleStory Worlds", Rect(0, 0, 8, 8), Size(8, 8)), pixels, None))
    assert reader.reads == 4 and len(worked) == 2


class Held(Plain):
    """Its reading lasts until it is let go."""

    def __init__(self):
        super().__init__()
        self.reading, self.go = threading.Event(), threading.Event()

    def read(self, area):
        found = super().read(area)
        self.reading.set()
        assert self.go.wait(10)
        return found


@pytest.mark.parametrize("started", [True, False], ids=["with its thread", "without a thread"])
def test_a_stopped_engine_holds_no_answers_once_its_last_picture_is_read(started):
    reader, frames = Held(), PushInput()
    engine = leafpeek.Engine(frames=frames, extensions=[Extension("plain", panels=[Corner()], readers=[reader])])
    frames.submit(picture(size=(8, 8)))
    try:
        if started:
            engine.start()
            assert reader.reading.wait(10)
            engine.stop()  # returns although the picture is still being read
            assert len(engine._steps) == 1
        else:
            reader.go.set()
            engine.process(frames.next(threading.Event()))
            assert len(engine._steps) == 1
            engine.stop()
    finally:
        reader.go.set()
    assert not started or engine.wait(10)
    assert len(engine._steps) == engine._steps.size == 0
