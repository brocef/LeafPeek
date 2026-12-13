"""The Mac overlay's drawing, into a picture in memory, and the order of its windows. The game's window is never looked at: the
canvas is told about a made-up one. The tests of the canvas put its windows on the screen for a moment, and close them."""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")

if sys.platform == "darwin":
    import AppKit

    from leafpeek.overlay import Button, Dialog, Text
    from leafpeek.platform.mac.overlay import ButtonView, DialogView, OverlayView

WIDTH, HEIGHT = 200, 40


def _drawn(*shapes):
    """The view's drawing as rows of (red, green, blue, alpha) pixels, at one pixel per unit."""
    view = OverlayView.alloc().initWithFrame_(((0, 0), (WIDTH, HEIGHT)))
    view.shapes = shapes
    return _pixels(view, WIDTH, HEIGHT)


def _pixels(view, WIDTH, HEIGHT):  # noqa: N803 - the same names as the module's, which the drawing below was written with
    picture = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, WIDTH, HEIGHT, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    context = AppKit.NSGraphicsContext.graphicsContextWithBitmapImageRep_(picture)
    AppKit.NSGraphicsContext.saveGraphicsState()
    AppKit.NSGraphicsContext.setCurrentContext_(context)  # not flipped, so the text may come out upside down: the tests find its box
    try:
        AppKit.NSColor.clearColor().set()
        AppKit.NSRectFill(((0, 0), (WIDTH, HEIGHT)))
        view.drawRect_(view.bounds())
    finally:
        AppKit.NSGraphicsContext.restoreGraphicsState()
    data = bytes(picture.bitmapData())
    row = picture.bytesPerRow()
    return [[tuple(data[y * row + x * 4:y * row + x * 4 + 4]) for x in range(WIDTH)] for y in range(HEIGHT)]


def _backing(pixels):
    """Pixels of the text's box (wherever the drawing put it) that lie above its letters: rows 2 to 4 of the box, without
    its first and last columns, since the box's edges fall between pixels and are blended."""
    rows = [y for y, line in enumerate(pixels) if any(p[3] for p in line)]
    columns = [x for x in range(WIDTH) if any(line[x][3] for line in pixels)]
    assert rows and columns, "nothing was drawn"
    return [pixels[y][x] for y in rows[1:4] for x in range(columns[1], columns[-1])]


def test_a_text_with_a_background_is_drawn_on_that_colour_solid():
    pixels = _drawn(Text(4, 4, "0%", "#000000", 20, background="#ffffff"))
    assert all(p == (255, 255, 255, 255) for p in _backing(pixels))
    assert pixels[HEIGHT - 2][WIDTH - 2][3] == 0  # outside the box, nothing


def test_a_text_without_one_is_on_the_usual_dark_see_through_backing():
    pixels = _drawn(Text(4, 4, "0%", "#000000", 20))
    backing = _backing(pixels)
    assert not any(p[:3] == (255, 255, 255) for p in backing)
    assert all(0 < p[3] < 255 for p in backing)  # see-through


# The settings window (its plan's step 3).

def _white(pixel):
    return min(pixel[:3]) > 200 and pixel[3] > 200


def _button(**given):
    view = ButtonView.alloc().initWithFrame_(((0, 0), (200, 20)))
    view.button = Button(0, 0, 200, 20, "Debugger", lambda: None, 12, **given)
    return _pixels(view, 200, 20)


def test_a_button_with_a_detail_has_its_text_at_the_left_and_the_detail_at_the_right():
    pixels = _button(detail="on")
    assert any(_white(p) for row in pixels for p in row[160:])  # the detail, in the right-hand fifth
    assert not any(_white(p) for row in pixels for p in row[90:110])  # nothing in the middle tenth
    assert any(_white(p) for row in pixels for p in row[:40])  # the text, at the left
    assert any(_white(p) for row in _button() for p in row[90:110])  # without one, the text is in the middle, as before


def test_a_dialog_is_drawn_dark_with_a_light_border_and_its_texts_moved_to_its_own_corner():
    view = DialogView.alloc().initWithFrame_(((0, 0), (100, 60)))
    view.dialog = Dialog(300, 200, 100, 60, (Text(305, 240, "ab", "#ffffff", 12),))
    pixels = _pixels(view, 100, 60)
    middle, edge = pixels[30][50], pixels[30][0]
    assert middle[3] > 200 and max(middle[:3]) < 60  # #202830, nearly solid
    assert edge[3] > 200 and min(edge[:3]) > 140  # #a0b0c0
    assert any(_white(p) for row in pixels for p in row[4:30])  # the text, at (5, 40) inside the dialog


def test_the_dialog_s_view_takes_every_click_and_wheel_turn_and_does_nothing_with_them():
    view = DialogView.alloc().initWithFrame_(((0, 0), (100, 60)))
    assert view.acceptsFirstMouse_(None)
    for handle in (view.mouseDown_, view.mouseDragged_, view.mouseUp_, view.scrollWheel_):
        assert handle(None) is None


@pytest.fixture
def canvas(monkeypatch):
    """A Mac canvas over a made-up game window that is on screen and uncovered; its windows are closed afterwards."""
    if not AppKit.NSScreen.screens():
        pytest.skip("no window server")
    from leafpeek.platform.base import GameWindow, Rect, Size
    from leafpeek.platform.mac import overlay, windows
    monkeypatch.setattr(windows, "window_info", lambda id: {"kCGWindowIsOnscreen": True, "kCGWindowLayer": 0})
    monkeypatch.setattr(windows, "windows_above", lambda id: [])
    monkeypatch.setattr(windows, "is_covered", lambda info, above, pid: False)
    made = overlay.MacCanvas()
    made.game = GameWindow(id=987654, owner="nobody", title="made up", screen=Rect(100, 100, 800, 600), drawing=Size(800, 600))
    yield made
    made.close()


def _press(text):
    return Button(0, 0, 1, 1, text, lambda: None)


def _settings(with_dialog=True):
    """Three ordinary buttons, and a dialog lying over them with a title bar, a text and two buttons."""
    ordinary = [Button(110 + 40 * i, 110, 30, 20, f"b{i}", lambda: None) for i in range(3)]
    dialog = Dialog(100, 100, 300, 200, (Button(100, 100, 300, 20, "LeafPeek settings", lambda: None), Text(104, 130, "Plugins"),
                                         Button(110, 160, 60, 20, "Stop", lambda: None), Button(180, 160, 60, 20, "Hide", lambda: None)))
    return [*ordinary, Text(5, 5, "a notice"), *([dialog] if with_dialog else [])]


def _front(panel):
    """How near the front the window is among this program's own windows (0 is the front). `orderedIndex()` does not count these
    windows, so the list of this program's window numbers, front to back, is used; other programs' windows are not in it."""
    return list(AppKit.NSWindow.windowNumbersWithOptions_(0)).index(panel.windowNumber())


def _check_order(made):
    dialog = made._dialog
    assert dialog.isVisible() and not dialog.ignoresMouseEvents()
    frame = dialog.frame()
    main_height = AppKit.NSScreen.screens()[0].frame().size.height
    assert (frame.origin.x, main_height - frame.origin.y - frame.size.height, frame.size.width, frame.size.height) == (200, 200, 300, 200)
    ordinary = [_front(p) for p in made._buttons[:3]]
    assert all(_front(dialog) < index for index in ordinary)  # nearer the front than every ordinary button
    assert all(p.isVisible() and _front(p) < _front(dialog) for p in made._dialog_buttons[:3])  # its own, nearer still
    assert _front(made._panel) > max(ordinary)
    assert made._panel.ignoresMouseEvents()  # the drawing still lets clicks through


def test_the_dialog_s_window_takes_the_mouse_and_lies_above_every_other_button(canvas):
    canvas.show(canvas.game, _settings())
    _check_order(canvas)
    canvas.show(canvas.game, _settings())  # every drawing puts the ordinary buttons back above the drawing: the dialog stays above them
    _check_order(canvas)
    assert [p.contentView().button.text for p in canvas._dialog_buttons] == ["LeafPeek settings", "Stop", "Hide"]


def test_of_overlapping_buttons_the_first_lies_on_top(canvas):
    """The order Windows' canvas paints in (part 3, leafpeek.platform.win.drawing.TOP_FIRST): the first button in the list
    lies nearest the front, the dialog's buttons too."""
    overlapping = [Button(110 + 10 * i, 110, 30, 20, f"b{i}", lambda: None) for i in range(3)]
    canvas.show(canvas.game, overlapping)
    fronts = [_front(p) for p in canvas._buttons[:3]]
    assert fronts == sorted(fronts), fronts
    canvas.show(canvas.game, _settings())
    fronts = [_front(p) for p in canvas._dialog_buttons[:3]]
    assert fronts == sorted(fronts), fronts


def test_without_a_dialog_its_windows_are_put_away_and_hide_and_close_leave_none(canvas):
    canvas.show(canvas.game, _settings())
    canvas.show(canvas.game, _settings(with_dialog=False))
    assert not canvas._dialog.isVisible() and not any(p.isVisible() for p in canvas._dialog_buttons)
    assert all(p.isVisible() for p in canvas._buttons[:3])
    canvas.show(canvas.game, _settings())
    canvas.hide()
    assert not any(p.isVisible() for p in canvas._all())
    canvas.show(canvas.game, _settings())
    canvas.close()
    assert not any(p.isVisible() for p in canvas._all())
