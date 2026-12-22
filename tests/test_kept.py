"""Slow steps that keep their answers (`leafpeek.engine.kept`, design section 6.4)."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.engine import analysis
from leafpeek.engine.kept import Kept, kept, remembering
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading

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
    assert [len(answers) for answers in memory._answers.values()] == [3]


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
