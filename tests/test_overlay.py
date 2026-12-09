"""Drawing over the game, with a made window and a canvas that only remembers."""

from dataclasses import replace

import pytest

import leafpeek
from fakes import FakeGame, fake_platform
from leafpeek.overlay import Box, Button, Overlay, Text
from leafpeek.platform.base import Canvas
from test_engine import record


class Remembering(Canvas):
    shown = None

    def show(self, window, shapes):
        self.shown = (window, list(shapes))

    def hide(self):
        self.shown = None

    def wait(self, seconds):
        pass

    def close(self):
        self.closed = True


def make(draw):
    canvas, game = Remembering(), FakeGame()
    return Overlay(draw, platform=replace(fake_platform(game), overlay=lambda: canvas)), canvas, game


def test_a_mistake_in_the_drawing_is_shown_and_does_not_end_the_overlay():
    answers = iter([[Box(1, 2, 3, 4)], None, [Box(5, 6, 7, 8)]])
    overlay, canvas, _ = make(lambda: next(answers))
    overlay.step(0)
    assert canvas.shown[1] == [Box(1, 2, 3, 4)]
    overlay.step(1)
    assert "TypeError" in canvas.shown[1][0].text
    overlay.step(2)
    assert canvas.shown[1] == [Box(5, 6, 7, 8)]


def test_the_overlay_ends_and_closes_its_window():
    overlay, canvas, _ = make(list)
    answers = iter([False, False, True])
    overlay.run(until=lambda: next(answers))
    assert canvas.closed


def test_a_system_without_overlays_says_so():
    with pytest.raises(RuntimeError, match="not supported"):
        Overlay(list, platform=fake_platform(FakeGame()))


def test_the_engine_says_where_it_looked(tmp_path):
    engine = leafpeek.Engine(frames=leafpeek.Replay(record(tmp_path / "rec", "level-41", "level-41", "level-41")))
    assert engine.state.areas() == {}
    engine.start()
    assert engine.wait(5)
    areas = engine.state.areas()
    engine.stop()
    assert {"exp_text", "hp_text", "level_badge", "gain_lines"} <= set(areas)
    assert areas["exp_text"].reason == "" and areas["exp_text"].width == 106


@pytest.mark.parametrize("shape", [lambda: Text(1, 1, 5), lambda: Text(1, 1, "x", "green"), lambda: Box(1, None, 3, 4), lambda: "text"])
def test_a_wrong_shape_is_a_mistake_in_the_drawing(shape):
    overlay, canvas, _ = make(lambda: [shape()])
    overlay.step(0)
    assert "Error" in canvas.shown[1][0].text


def test_a_mistake_in_a_button_does_not_end_the_overlay(caplog):
    Button(1, 1, 10, 10, "x", lambda: 1 / 0).press()
    assert "ZeroDivisionError" in caplog.text


def test_text_can_have_a_solid_backing_of_a_colour_checked_like_its_own():
    assert Text(0, 0, "a").background is None  # the usual dark see-through backing
    assert Text(0, 0, "a", background="#ffffff").background == "#ffffff"
    with pytest.raises(ValueError):
        Text(0, 0, "a", background="white")


def test_a_backing_passes_through_the_host_and_the_overlay_s_side_unchanged():
    """Plan step 1, criterion 15 (placed here rather than in tests/test_plugins.py, which another item is changing)."""
    from leafpeek.host import plugins as host
    from leafpeek.plugin import shape_message
    text = {"shape": "text", "x": 1, "y": 2, "text": "+8%", "colour": "#d00000", "size": 12, "right": False}
    message = {"shapes": [{**text, "background": "#ffffff"}, {**text, "background": None}, text], "panel": []}  # the last as a plugin in another language may send it
    drawing = host.Drawing.of(message)
    assert drawing.shapes == (Text(1, 2, "+8%", "#d00000", 12, background="#ffffff"), Text(1, 2, "+8%", "#d00000", 12), Text(1, 2, "+8%", "#d00000", 12))
    again = host.Drawing.of(drawing.to_json())  # as the overlay's side rebuilds it from the view (leafpeek/host/screen.py)
    assert again == drawing and "background" not in again.to_json()["shapes"][1]  # left out, so a text's message is as before
    assert again.to_json()["shapes"][0]["background"] == "#ffffff"
    assert shape_message(Text(1, 2, "a")) == {"shape": "text", "x": 1, "y": 2, "text": "a", "colour": "#ffffff", "size": 12, "right": False}
    with pytest.raises(host.Wrong, match="a text has wrong parts"):  # through the same path as a bad colour
        host.Drawing.of({"shapes": [{**text, "background": "white"}], "panel": []})
    with pytest.raises(host.Wrong):
        host.Drawing.of({"shapes": [{**text, "size": None}], "panel": []})  # nothing is still refused for every other part
