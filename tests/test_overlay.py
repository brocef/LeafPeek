"""Drawing over the game, with a made window and a canvas that only remembers."""

from __future__ import annotations

import traceback
from dataclasses import replace

import pytest

import leafpeek
from leafpeek import look
from fakes import FakeGame, fake_platform
from leafpeek.overlay import Box, Button, Overlay, Text
from leafpeek.platform.base import Canvas, Size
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
    assert engine.wait(10)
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
    """Plan step 1, criterion 15; since the UI parts item, through the conversion: a text with a backing becomes a `chip` label
    keeping both its colours and no mark, and `read` gives what the overlay draws."""
    from leafpeek.host import plugins as host
    from leafpeek.host.screen import drawn
    from leafpeek.host.ui_parts import read
    from leafpeek.plugin import shape_message
    text = {"shape": "text", "x": 1, "y": 2, "text": "+8%", "colour": "#d00000", "size": 12, "right": False}
    message = {"shapes": [{**text, "background": "#ffffff"}, {**text, "background": None}, text], "panel": []}  # the last as a plugin in another language may send it
    view = host.Drawing.of(message).to_json()
    assert view["shapes"][0] == {"shape": "label", "x": 1, "y": 2, "text": "+8%", "style": "chip", "colour": "#d00000", "background": "#ffffff",
                                 "mark": "none", "size": 12}
    assert view["shapes"][1] == view["shapes"][2] == {"shape": "label", "x": 1, "y": 2, "text": "+8%", "colour": "#d00000", "mark": "none", "size": 12}
    # The new overlay layout draws a label as a surface and its text: the chip keeps both its colours, and neither has a mark.
    chip, plain, again = (drawn(shape) for shape in read(view)["shapes"])
    assert chip[0].fill == "#ffffff" and chip[1].text == "+8%" and chip[1].colour == "#d00000" and (chip[0].x, chip[0].y) == (1, 2)
    assert plain[0].fill == leafpeek.look.colour("glass").hex and plain[1].colour == "#d00000" and plain[1].text == "+8%" and plain == again
    assert shape_message(Text(1, 2, "a")) == {"shape": "text", "x": 1, "y": 2, "text": "a", "colour": "#ffffff", "size": 12, "right": False}
    with pytest.raises(host.Wrong, match="shape 1, text: background does not look like #00ff00"):  # through the same path as a bad colour
        host.Drawing.of({"shapes": [{**text, "background": "white"}], "panel": []})
    with pytest.raises(host.Wrong):
        host.Drawing.of({"shapes": [{**text, "size": None}], "panel": []})  # nothing is still refused for every other part


def test_a_dialog_holds_only_boxes_lines_texts_and_buttons():
    """Settings window plan step 2, criterion 17."""
    from leafpeek.overlay import Dialog, Line
    inside = (Box(1, 1, 2, 2), Line(0, 0, 1, 1), Text(1, 1, "a"), Button(1, 1, 5, 5, "b", lambda: None))
    assert Dialog(0, 0, 10, 10, list(inside)).contents == inside  # always a tuple
    assert Dialog(0, 0, 10, 10).contents == ()
    with pytest.raises(ValueError, match="a Dialog cannot hold another Dialog"):
        Dialog(0, 0, 10, 10, (Dialog(1, 1, 2, 2),))
    with pytest.raises(TypeError):
        Dialog(0, 0, 10, 10, ("text",))
    with pytest.raises(TypeError):
        Dialog(0, None, 10, 10)


def test_only_one_dialog_is_drawn_at_a_time(caplog):
    from leafpeek.overlay import Dialog
    overlay, canvas, _ = make(lambda: [Dialog(0, 0, 10, 10), Box(1, 1, 1, 1), Dialog(5, 5, 10, 10)])
    overlay.step(0)
    overlay.step(1)
    (line,) = canvas.shown[1]
    assert line.colour == look.tone("bad").colour.hex and "only one Dialog can be drawn at a time" in line.text
    assert caplog.text.count("the overlay's shapes could not be made") == 1  # logged once over two steps
    overlay, canvas, _ = make(lambda: [Dialog(0, 0, 10, 10), Box(1, 1, 1, 1)])
    overlay.step(0)
    assert canvas.shown[1] == [Dialog(0, 0, 10, 10), Box(1, 1, 1, 1)]


def test_a_shape_of_another_kind_is_named_with_every_kind():
    overlay, canvas, _ = make(lambda: [object()])
    overlay.step(0)
    assert "is not a Box, Line, Text, Button, Dialog, RoundedBox, Dot, Picture or ScrollArea" in canvas.shown[1][0].text


def test_a_button_has_an_empty_detail_unless_given_one():
    assert Button(1, 1, 10, 10, "x", lambda: None).detail == ""
    assert Button(1, 1, 10, 10, "Debugger", lambda: None, detail="on").detail == "on"
    with pytest.raises(TypeError):
        Button(1, 1, 10, 10, "x", lambda: None, detail=5)


# The canvases' new shapes and the measure (overlay canvases item, plan step 1)


def test_old_calls_build_the_same_shapes_with_the_new_fields_at_today_s_drawing():
    from leafpeek.overlay import Dialog, Line
    box, line = Box(1, 2, 3, 4, "#ff0000"), Line(1, 2, 3, 4, "#ff0000")
    assert (box.thickness, box.dash, box.opacity) == (None, 0, 1) and (line.thickness, line.dash, line.opacity) == (None, 0, 1)
    text = Text(1, 2, "a", "#ffffff", 12, False, None)
    assert (text.face, text.weight, text.backed, text.line, text.opacity) == ("mono", 500, True, 0, 1)
    button = Button(1, 2, 3, 4, "b", print, 12, None, "")
    assert (button.face, button.weight, button.drawn) == ("system", 500, ())
    assert Dialog(0, 0, 10, 10, ()).framed is True


def test_the_new_shapes_check_their_fields_where_they_are_made():
    from leafpeek.overlay import Dialog, Dot, Line, RoundedBox
    surface = RoundedBox(0, 0, 100, 40, "#102030", 0.9, 10, 2, "#405060", 1, 0.5)
    assert (surface.large, surface.small, surface.border_opacity) == (10, 2, 0.5)
    assert RoundedBox(0, 0, 10, 10).fill is None and Dot(5, 5, 7).ring is None
    for wrong in (lambda: RoundedBox(0, 0, 10, 10, "red"), lambda: RoundedBox(0, 0, 10, 10, opacity=1.5),
                  lambda: RoundedBox(0, 0, -1, 10), lambda: RoundedBox(0, 0, 10, 10, large=-2),
                  lambda: RoundedBox(0, 0, 10, 10, border="#000000", border_width=-1), lambda: Dot(0, 0, -7),
                  lambda: Dot(0, 0, 7, ring="#00000"), lambda: Dot(0, 0, 7, opacity=-0.1),
                  lambda: Box(0, 0, 1, 1, thickness=-1), lambda: Box(0, 0, 1, 1, dash=-3), lambda: Line(0, 0, 1, 1, opacity=2),
                  lambda: Text(0, 0, "a", face="serif"), lambda: Text(0, 0, "a", weight=950), lambda: Text(0, 0, "a", weight=99),
                  lambda: Text(0, 0, "a", line=-1), lambda: Text(0, 0, "a", opacity=1.01), lambda: Button(0, 0, 1, 1, "b", print, face="x"),
                  lambda: Button(0, 0, 1, 1, "b", print, weight=450.5)):
        with pytest.raises((TypeError, ValueError)):
            wrong()
    with pytest.raises(TypeError):
        RoundedBox(0, None, 10, 10)
    with pytest.raises(TypeError):
        Text(0, 0, "a", weight=True)


def test_a_button_draws_only_drawing_shapes_and_a_dialog_may_hold_the_new_ones():
    from leafpeek.overlay import Dialog, Dot, Line, RoundedBox
    drawn = [RoundedBox(0, 0, 10, 10, "#000000"), Dot(5, 5, 7, "#ffffff"), Box(0, 0, 1, 1), Line(0, 0, 1, 1), Text(0, 0, "a")]
    assert Button(0, 0, 10, 10, "", print, drawn=drawn).drawn == tuple(drawn)  # always a tuple
    for wrong in (Button(0, 0, 1, 1, "", print), Dialog(0, 0, 1, 1), "text"):
        with pytest.raises(TypeError):
            Button(0, 0, 10, 10, "", print, drawn=(wrong,))
    inside = (RoundedBox(0, 0, 10, 10), Dot(1, 1, 2), Button(0, 0, 5, 5, "", print, drawn=drawn[:1]))
    assert Dialog(0, 0, 10, 10, inside, framed=False).contents == inside


def test_a_scroll_area_is_a_shape_the_overlay_draws_and_hands_on_wheel_turns_safely(caplog):
    from leafpeek.overlay import ScrollArea
    turns = []
    area = ScrollArea(8, 160, 200, 300, turns.append)
    overlay, canvas, _ = make(lambda: [Box(1, 1, 1, 1), area])
    overlay.step(0)
    assert canvas.shown[1] == [Box(1, 1, 1, 1), area]
    area.turned(1.5)
    area.turned(-1)
    assert turns == [1.5, -1]
    ScrollArea(0, 0, 10, 10, lambda steps: 1 / 0).turned(1)  # a mistake in it does not end the overlay
    assert "ZeroDivisionError" in caplog.text
    with pytest.raises(TypeError):
        ScrollArea(0, None, 10, 10, print)


def test_the_new_shapes_are_shapes_the_overlay_draws():
    from leafpeek.overlay import Dot, RoundedBox
    shapes = [RoundedBox(1, 1, 10, 10, "#000000"), Dot(5, 5, 7, "#ffffff")]
    overlay, canvas, _ = make(lambda: shapes)
    overlay.step(0)
    assert canvas.shown[1] == shapes


class Measuring(Remembering):
    def __init__(self):
        self.asked = []

    def measure(self, text, size, face, weight, scale):
        self.asked.append((text, size, face, weight, scale))
        return 6.0 * len(text)


def test_the_measure_during_a_drawing_is_given_the_scale_that_drawing_is_shown_at():
    from leafpeek.platform.base import canvas_scale
    canvas, game, scales = Measuring(), FakeGame(), []

    def draw():
        scales.append(overlay.measure("abc", 12, face="system", weight=600))
        return []

    overlay = Overlay(draw, platform=replace(fake_platform(game), overlay=lambda: canvas), place=lambda window, scale: replace(window, drawing=Size(533, 300)))
    assert overlay.measure("ab", 11, face="mono", weight=400) == 12.0
    assert canvas.asked == [("ab", 11, "mono", 400, 1.0)]  # before a game window is found: scale 1
    overlay.step(0)
    shown = canvas.shown[0]
    assert canvas.asked[-1] == ("abc", 12, "system", 600, canvas_scale(shown)) and scales == [18.0]
    assert canvas_scale(shown) == shown.screen.width / 533 and canvas_scale(shown) != 1.0


def test_the_measure_needs_its_face_and_weight_and_a_canvas_that_measures():
    overlay, canvas, _ = make(list)
    with pytest.raises(TypeError):
        overlay.measure("a", 12)
    with pytest.raises(TypeError):
        overlay.measure("a", 12, "mono", 500)
    with pytest.raises(NotImplementedError):
        overlay.measure("a", 12, face="mono", weight=500)


def test_the_canvas_scale_is_the_drawing_area_s_width_over_the_picture_s():
    from leafpeek.platform.base import GameWindow, Rect, Size, canvas_scale
    window = GameWindow(id=1, owner="o", title="t", screen=Rect(0, 0, 1200, 900), drawing=Size(800, 600))
    assert canvas_scale(window) == 1.5
    assert canvas_scale(replace(window, drawing=Size(0, 0))) == 1.0


def test_a_plugin_s_shapes_keep_the_protocol_s_fields_only():
    """The new fields are the core's own (spec, Non-goals): a plugin's message holds only the protocol's fields, a plugin that sets
    another on the overlay's own shapes gets an error rather than a shape drawn otherwise, and the host refuses such a field sent
    in JSON, by place."""
    from leafpeek.host import plugins as host
    from leafpeek.overlay import Line
    from leafpeek.plugin import NAMES, Plugin, shape_message
    assert NAMES == {Box: "box", Line: "line", Text: "text"}
    assert shape_message(Box(1, 2, 3, 4)) == {"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#00ff00"}
    assert shape_message(Line(1, 2, 3, 4)) == {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "colour": "#00ff00"}
    assert shape_message(Text(1, 2, "a")) == {"shape": "text", "x": 1, "y": 2, "text": "a", "colour": "#ffffff", "size": 12, "right": False}
    assert shape_message(Box(1, 2, 3, 4, thickness=None, dash=0, opacity=1)) == shape_message(Box(1, 2, 3, 4))  # the defaults, given
    for shape, field in ((Box(1, 2, 3, 4, dash=3), "dash"), (Line(1, 2, 3, 4, thickness=2), "thickness"), (Text(1, 2, "a", face="system"), "face"),
                         (Text(1, 2, "a", weight=700, opacity=0.5), "weight, opacity")):
        with pytest.raises(ValueError, match=f"a plugin's {type(shape).__name__} cannot have {field}: those fields are for LeafPeek"):
            shape_message(shape)
    # a plugin yielding the overlay's own Line still draws it, as before UI parts; one with a field beyond the protocol shows the error
    plugin = Plugin()
    plugin.draw(lambda state: [Line(1, 2, 3, 4)])
    drawing = plugin.drawing(None)
    assert drawing["shapes"] == [{"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "colour": "#00ff00"}]
    assert host.Drawing.of(drawing).shapes == ({"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "tone": "good"},)
    plugin.draw(lambda state: [Box(1, 2, 3, 4, dash=3)])
    assert plugin.drawing(None)["panel"][0]["parts"][0]["text"].startswith("ValueError: a plugin's Box cannot have dash")
    for key, value in (("face", "system"), ("weight", 700), ("backed", False), ("line", 16), ("opacity", 0.5)):
        with pytest.raises(host.Wrong, match="^shape 1, text: a field LeafPeek does not know$"):
            host.Drawing.of({"shapes": [{"shape": "text", "x": 1, "y": 2, "text": "a", key: value}], "panel": []})
    for shape in ({"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "dash": 3}, {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "opacity": 0.5}):
        with pytest.raises(host.Wrong, match=f"^shape 1, {shape['shape']}: a field LeafPeek does not know$"):
            host.Drawing.of({"shapes": [shape], "panel": []})


def test_the_place_is_asked_for_before_each_drawing_with_the_screen_s_scale():
    canvas, game, asked = Remembering(), FakeGame(), []
    game.backing_scale = lambda window: 2.0

    def place(window, scale):
        asked.append((window, scale))
        return replace(window, drawing=Size(64, 48))

    overlay = Overlay(lambda: [Box(len(asked), 0, 1, 1)], platform=replace(fake_platform(game), overlay=lambda: canvas), place=place)
    overlay.step(0)
    overlay.step(1)  # it is given the game's own window again, and not the one it made of it
    assert [(window.drawing, scale) for window, scale in asked] == [(Size(32, 24), 2.0)] * 2
    assert canvas.shown[0].drawing == Size(64, 48) and canvas.shown[1] == [Box(2, 0, 1, 1)]


class Pointing(Remembering):
    """A canvas whose mouse is at a screen point the test sets."""

    point = None

    def pointer(self):
        return self.point


def test_the_pointer_is_mapped_into_the_picture_and_none_without_a_window():
    """The new overlay layout's criterion 16: the screen point less the drawing area's corner, over the canvas's scale."""
    canvas, game = Pointing(), FakeGame()
    placings = iter([lambda window: window, lambda window: replace(window, drawing=Size(16, 12))])  # the game's own picture, then one shared at half its size (scale 2)
    overlay = Overlay(list, platform=replace(fake_platform(game), overlay=lambda: canvas), place=lambda window, scale: next(placings)(window))
    canvas.point = (500.0, 500.0)
    assert overlay.pointer() is None  # no window found yet
    overlay.step(0)
    area = canvas.shown[0].screen
    canvas.point = (area.x + 10, area.y + 6)
    assert overlay.pointer() == (10, 6)
    overlay.step(1)
    assert canvas.shown[0].drawing == Size(16, 12) and overlay.pointer() == (5, 3)
    canvas.point = None
    assert overlay.pointer() is None
    game.present = False
    overlay._window, overlay._search_at = None, 0
    overlay.step(10)
    canvas.point = (1, 1)
    assert overlay.pointer() is None


def test_of_an_error_deep_inside_many_calls_only_the_last_five_places_are_read(monkeypatch, caplog):
    """An error can come back at every drawing, so no more of it is read than is said."""
    def deep(left):
        if left:
            deep(left - 1)
        raise ValueError("a word of the view")

    class Counted(traceback.FrameSummary):
        lines = []

        @property
        def line(self):
            self.lines.append(self.lineno)
            return super().line

    monkeypatch.setattr(traceback, "FrameSummary", Counted)
    canvas = Remembering()
    overlay = Overlay(lambda: deep(200), platform=replace(fake_platform(FakeGame()), overlay=lambda: canvas), log_words=False)
    overlay.step(0)
    said = [r.getMessage() for r in caplog.records if r.name == "leafpeek"]
    assert len(said) == 1 and said[0].count("test_overlay.py:") == 5 and "a word of the view" not in said[0]
    assert len(Counted.lines) == 5


def test_a_canvas_that_does_not_read_the_pointer_gives_none():
    assert Remembering().pointer() is None


# LeafPeek's own pictures: items' icons (the item-icons item, plan step 8)


def _pixels(*rows):
    import numpy as np

    return np.array(rows, np.uint8)


RED, GREEN, CLEAR = (0, 0, 255, 255), (0, 255, 0, 255), (0, 0, 0, 0)  # blue, green, red and opacity


def test_a_picture_is_checked_where_it_is_made_and_a_canvas_takes_one():
    import numpy as np

    from leafpeek.overlay import Dialog, Picture

    pixels = _pixels([RED, GREEN])
    icon = Picture(1, 2, 20, 10, pixels)
    assert icon.opacity == 1 and Button(0, 0, 30, 30, "", print, drawn=(icon,)).drawn == (icon,)
    assert Dialog(0, 0, 30, 30, (icon,)).contents == (icon,)
    overlay, canvas, _ = make(lambda: [icon])
    overlay.step(0)
    assert canvas.shown[1] == [icon]
    for wrong in (pixels[..., :3], pixels[0], pixels.astype(float), np.zeros((0, 2, 4), np.uint8), b"\0" * 8, None):
        with pytest.raises((TypeError, ValueError), match="pixels"):
            Picture(0, 0, 1, 1, wrong)
    for given in (dict(width=-1), dict(height=-1), dict(opacity=1.1)):
        with pytest.raises(ValueError):
            Picture(**{"x": 0, "y": 0, "width": 1, "height": 1, "pixels": pixels, **given})


def test_two_pictures_are_the_same_when_their_place_and_their_pixels_are():
    """Windows' canvas compares the shapes of two drawings, and draws again only what differs."""
    from leafpeek.overlay import Picture

    pixels = _pixels([RED, GREEN])
    icon = Picture(1, 2, 20, 10, pixels)
    assert icon == Picture(1, 2, 20, 10, pixels) == Picture(1, 2, 20, 10, pixels.copy())
    assert hash(icon) == hash(Picture(1, 2, 20, 10, pixels.copy()))
    for other in (Picture(1, 3, 20, 10, pixels), Picture(1, 2, 20, 10, pixels, 0.5), Picture(1, 2, 20, 10, _pixels([RED, RED])),
                  Picture(1, 2, 20, 10, _pixels([RED])), Box(1, 2, 20, 10)):
        assert icon != other


def test_a_picture_at_its_own_size_and_twice_it_keeps_every_pixel():
    from leafpeek.overlay import Picture

    pixels = _pixels([RED, GREEN], [CLEAR, (10, 20, 40, 128)])
    icon = Picture(0, 0, 2, 2, pixels)
    own = icon.at(2, 2)
    assert own.dtype == pixels.dtype and own[0].tolist() == [list(RED), list(GREEN)] and own[1, 0].tolist() == [0, 0, 0, 0]
    assert own[1, 1].tolist() == [5, 10, 20, 128]  # each colour multiplied by the opacity
    assert (icon.at(4, 4) == own.repeat(2, 0).repeat(2, 1)).all()


def test_a_picture_at_another_size_blends_only_where_two_of_its_pixels_meet_and_a_clear_one_darkens_nothing():
    from leafpeek.overlay import Picture

    larger = Picture(0, 0, 2, 1, _pixels([RED, GREEN])).at(3, 1)[0].tolist()
    assert larger[0] == list(RED) and larger[2] == list(GREEN) and larger[1] == [0, 128, 128, 255]
    smaller = Picture(0, 0, 4, 1, _pixels([RED, RED, RED, CLEAR])).at(2, 1)[0].tolist()
    assert smaller[0] == list(RED) and smaller[1] == [0, 0, 128, 128]  # half as much of the same red: no dark edge
    assert (Picture(0, 0, 1, 1, _pixels(*[[(255, 255, 255, 255)] * 46] * 48)).at(19, 20) == 255).all()  # and none is lost to rounding


def test_a_plugin_cannot_send_a_picture():
    """The item-icons item, "No file and no address": a plugin only names an item."""
    import io

    from leafpeek.overlay import Picture
    from leafpeek.plugin import Plugin

    plugin = Plugin()
    plugin.draw(lambda state: [Picture(0, 0, 1, 1, _pixels([RED]))])
    message = plugin.drawing(None)
    assert message["shapes"] == [] and "Picture is neither a part of the panel nor a shape" in message["panel"][0]["parts"][0]["text"]
