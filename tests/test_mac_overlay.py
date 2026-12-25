"""The Mac overlay's drawing, into a picture in memory, and the order of its windows. The game's window is never looked at: the
canvas is told about a made-up one. The tests of the canvas put its windows on the screen for a moment, and close them."""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")

if sys.platform == "darwin":
    import AppKit

    from leafpeek.overlay import Button, Dialog, Text
    from leafpeek.platform.mac.overlay import ButtonView, DialogView, OverlayView, ScrollView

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


def test_a_dialog_is_drawn_on_glass_with_a_bark_border_and_its_texts_moved_to_its_own_corner():
    view = DialogView.alloc().initWithFrame_(((0, 0), (100, 60)))
    view.dialog = Dialog(300, 200, 100, 60, (Text(305, 240, "ab", "#ffffff", 12),))
    pixels = _pixels(view, 100, 60)
    middle, edge = pixels[30][50], pixels[30][0]
    assert middle[3] > 200 and max(middle[:3]) < 60  # the look's glass, nearly solid
    assert edge[3] > 200 and all(abs(a - b) <= 16 for a, b in zip(edge[:3], (0x34, 0x46, 0x3F)))  # the look's Bark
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


def test_what_the_system_hands_out_for_a_drawing_is_freed_at_once(canvas, monkeypatch):
    """Without a pool of its own each drawing left memory behind for as long as LeafPeek ran."""
    from leafpeek.platform.mac import windows
    from test_mac_windows import handed_out
    kept, info = [], windows.window_info(0)
    monkeypatch.setattr(windows, "window_info", lambda id: handed_out(kept) or info)
    canvas.show(canvas.game, _settings())
    assert len(kept) == 1 and kept[0]() is None
    _check_order(canvas)


def test_what_macos_hands_out_for_a_text_s_width_is_freed_at_once(monkeypatch):
    """Without a pool of its own each new text left memory behind for as long as LeafPeek ran. No window is made."""
    from leafpeek.platform.mac import overlay
    from test_mac_windows import handed_out
    kept, font = [], overlay.font
    monkeypatch.setattr(overlay, "font", lambda *given: handed_out(kept) or font(*given))
    width = overlay.measure("12,345 EXP", "system", 500, 12.0)
    assert type(width) is float and width > 0
    assert len(kept) == 1 and kept[0]() is None


def test_a_font_is_held_so_that_it_is_there_when_it_is_asked_for_again():
    """macOS sometimes gives nothing for a font that was freed before. Without holding them this fails after some hundred texts. No window is made."""
    from leafpeek.platform.mac import overlay
    assert overlay.font("mono", 500, 12.0) is overlay.font("mono", 500, 12.0)
    sizes = [8 + step * 1.25 for step in range(20)]
    first = [overlay.measure("0", "mono", 400, size) for size in sizes]
    for number in range(100):
        assert [overlay.measure(f"{number:02}", "mono", 400, size) for size in sizes] == pytest.approx([2 * width for width in first])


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


# A scrolling card's body (the Development panel item, plan step 9)


class _Turn:
    def __init__(self, delta_y):
        self._delta_y = delta_y

    def deltaY(self):  # noqa: N802  (AppKit's name)
        return self._delta_y


def test_the_scroll_view_takes_clicks_and_drags_and_hands_the_wheel_to_its_area():
    from leafpeek.overlay import ScrollArea
    turns = []
    view = ScrollView.alloc().initWithFrame_(((0, 0), (100, 60)))
    view.area = ScrollArea(0, 0, 100, 60, turns.append)
    assert view.acceptsFirstMouse_(None) and view.isFlipped()
    for handle in (view.mouseDown_, view.mouseDragged_, view.mouseUp_):
        assert handle(None) is None
    view.scrollWheel_(_Turn(1.0))
    view.scrollWheel_(_Turn(-0.25))
    assert turns == [-1.0, 0.25]


def _scrolling(with_area=True):
    """A card's surface, a scroll area over its body, two buttons inside it, and the settings window."""
    from leafpeek.overlay import RoundedBox, ScrollArea
    inside = [Button(110 + 40 * i, 140, 30, 20, f"b{i}", lambda: None) for i in range(2)]
    area = [ScrollArea(100, 124, 200, 200, lambda steps: None)] if with_area else []
    dialog = Dialog(400, 100, 200, 100, (Button(410, 110, 60, 20, "Stop", lambda: None),))
    return [RoundedBox(100, 100, 200, 224, "#203040"), *area, *inside, dialog]


def test_a_scroll_area_s_window_takes_the_mouse_above_the_drawing_and_below_every_button(canvas):
    for _ in range(2):  # every drawing puts the windows back in order
        canvas.show(canvas.game, _scrolling())
        (scroll,) = [p for p in canvas._scrolls if p.isVisible()]
        assert not scroll.ignoresMouseEvents() and canvas._panel.ignoresMouseEvents()
        frame = scroll.frame()
        main_height = AppKit.NSScreen.screens()[0].frame().size.height
        assert (frame.origin.x, main_height - frame.origin.y - frame.size.height, frame.size.width, frame.size.height) == (200, 224, 200, 200)
        buttons = [_front(p) for p in canvas._buttons[:2]]
        assert all(index < _front(scroll) for index in buttons) and _front(scroll) < _front(canvas._panel)
        assert _front(canvas._dialog) < min(buttons)


def test_without_a_scroll_area_its_window_is_put_away_and_hide_and_close_leave_none(canvas):
    canvas.show(canvas.game, _scrolling())
    canvas.show(canvas.game, _scrolling(with_area=False))
    assert not any(p.isVisible() for p in canvas._scrolls) and all(p.isVisible() for p in canvas._buttons[:2])
    canvas.show(canvas.game, _scrolling())
    canvas.hide()
    assert not any(p.isVisible() for p in canvas._all()) and canvas._scrolls[0] in canvas._all()
    canvas.show(canvas.game, _scrolling())
    canvas.close()
    assert not any(p.isVisible() for p in canvas._all())


# The new shapes, checked against Windows' drawing of them (overlay canvases item, plan step 4)


def _alpha(shapes, width, height, scale):
    """The Mac's drawing of the shapes, as alpha from 0 to 1, rows from the top: the bitmap is drawn without flipping, so its
    rows run bottom to top and are reversed here. Only alpha is compared: colours are drawn in the device's colours."""
    import numpy as np

    view = OverlayView.alloc().initWithFrame_(((0, 0), (width, height)))
    view.shapes, view.scale = tuple(shapes), scale
    return np.array([[p[3] for p in row] for row in _pixels(view, width, height)], float)[::-1] / 255


def _windows_alpha(shapes, width, height, scale):
    import numpy as np

    from leafpeek.platform.win import drawing

    def measure(text, font, size):
        return 8 * len(text), size

    def coverage(text, font, size):
        return np.zeros((size, 8 * len(text) + 2 * drawing.overhang(size)), np.uint8)

    return drawing.picture(list(shapes), (width, height), scale, measure, coverage)[..., 3].astype(float) / 255


def _cross_check(shapes, width, height, scale, regions):
    """Spec, "How each canvas is tested": every pixel more than one pixel from an edge agrees within 2 of 255 (wholly drawn, or
    wholly clear), and the summed alpha of each region (a corner, a dot) within 5% or half a pixel, whichever is larger."""
    import numpy as np

    def inner(wholly):
        """The pixels whose every neighbour within one pixel is in `wholly` too."""
        padded = np.pad(wholly, 1, constant_values=True)
        return np.logical_and.reduce([padded[1 + dy:1 + dy + height, 1 + dx:1 + dx + width] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])

    mac, windows = _alpha(shapes, width, height, scale), _windows_alpha(shapes, width, height, scale)
    for wholly in (windows == 1, windows == 0):
        inside = inner(wholly)
        assert not inside.any() or np.abs(mac[inside] - windows[inside]).max() <= 2 / 255, np.argwhere(inside & (np.abs(mac - windows) > 2 / 255))[:5]
    for x0, y0, x1, y1 in regions:
        ours, theirs = mac[y0:y1, x0:x1], windows[y0:y1, x0:x1]
        assert abs(ours.sum() - theirs.sum()) <= max(0.05 * theirs.sum(), 0.5), ((x0, y0, x1, y1), ours.sum(), theirs.sum())
        # Beyond the spec's tolerances, which a shape moved by one whole pixel would pass: each region's middle agrees too.
        rows, columns = np.mgrid[y0:y1, x0:x1]
        if theirs.sum() > 1:
            for at in (rows, columns):
                assert abs((at * ours).sum() / ours.sum() - (at * theirs).sum() / theirs.sum()) < 0.25, (x0, y0, x1, y1)
    return mac, windows


@pytest.mark.parametrize("scale", [1.0, 2.0])
def test_a_rounded_surface_is_drawn_as_windows_draws_it(scale):
    """Criterion 3."""
    from leafpeek.overlay import RoundedBox

    shape = RoundedBox(10, 10, 100, 40, "#336699", 1, 10, 2, "#ffffff", 1)
    left, top, right, bottom = (round(v * scale) for v in (10, 10, 110, 50))
    big, small = int(10 * scale) + 2, int(2 * scale) + 2
    corners = [(left, top, left + big, top + big), (right - small, top, right, top + small),
               (right - big, bottom - big, right, bottom), (left, bottom - small, left + small, bottom)]
    _cross_check([shape], round(130 * scale), round(70 * scale), scale, corners)
    border = RoundedBox(10, 10, 100, 40, None, 1, 10, 2, "#ffffff", 1.5)
    mac, _ = _cross_check([border], round(130 * scale), round(70 * scale), scale, corners)
    assert abs(mac[top:(top + bottom) // 2, (left + right) // 2].sum() - 1.5 * scale) < 0.1  # the border's width, not rounded


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_dots_and_rings_are_drawn_as_windows_draws_them(scale):
    """Criterion 4."""
    from leafpeek.overlay import Dot

    size = round(100 * scale)
    centre, reach = 50 * scale, 3.5 * scale + 2
    region = [(int(centre - reach), int(centre - reach), int(centre + reach) + 1, int(centre + reach) + 1)]
    for given in (dict(fill="#40ff80"), dict(ring="#ffffff", ring_width=1.5), dict(fill="#000000", ring="#ffffff", ring_width=1.5)):
        mac, _ = _cross_check([Dot(50, 50, 7, **given)], size, size, scale, region)
        if "fill" not in given:
            assert mac[int(centre), int(centre)] == 0  # a ring's middle is see-through


def _runs(row):
    found, last = [], None
    for value in row:
        if value == last:
            found[-1] += 1
        else:
            found.append(1)
        last = value
    return found


def test_a_dashed_box_has_its_dashes_where_windows_has_them_and_lines_are_as_thick_as_asked():
    """Criterion 5, the Mac half."""
    from leafpeek.overlay import Box, Line

    mac = _alpha([Box(10, 10, 40, 20, "#ffffff", dash=3)], 80, 40, 1.0)
    assert mac[10, 10] > 0.5 and _runs(list(mac[10, 10:46] > 0.5)) == [3] * 12  # drawn first, from its top-left
    assert (mac[12:29, 12:49] == 0).all()
    for scale, thickness, across in ((1.0, 2, 2), (2.0, 2, 4), (1.5, 3, 4.5)):
        drawn = _alpha([Line(10, 30, 50, 30, thickness=thickness)], round(60 * scale), round(60 * scale), scale)
        assert abs(drawn[:, int(30 * scale)].sum() - across) < 0.1, (scale, thickness, drawn[:, int(30 * scale)].sum())
    whole = _alpha([Line(10, 30, 50, 30, thickness=2)], 60, 60, 1.0)
    assert set(whole[:, 30]) == {0.0, 1.0}  # an even width lies along the pixels' edges, as on Windows: no half pixels


def test_measures_differ_by_face_and_weight_and_are_what_is_drawn():
    """Criteria 6 and 7, the Mac half."""
    import numpy as np

    from leafpeek.platform.mac import overlay

    words = "Market 12,345"
    regular, semibold = overlay.measure(words, "system", 400, 12), overlay.measure(words, "system", 600, 12)
    assert semibold > regular and overlay.measure(words, "mono", 400, 12) != regular
    for scale in (1.0, 2.0):
        for face, weight in (("system", 400), ("system", 650), ("mono", 400)):
            width = overlay.measure(words, face, weight, 12 * scale) / scale
            drawn = _alpha([Text(10, 5, words, face=face, weight=weight, backed=False)], round(140 * scale), round(30 * scale), scale)
            columns = np.flatnonzero(drawn.max(axis=0) > 0)
            assert columns.min() >= 10 * scale - 1 and columns.max() <= (10 + width) * scale + 1, (face, weight, scale)


def test_the_canvas_measure_is_kept_in_points_and_divided_by_the_scale_after():
    """Final check: size 12 at scale 1 and size 8 at scale 1.5 are one font, kept once, each in pixels of the game's picture."""
    from leafpeek.platform.mac import overlay

    canvas = overlay.MacCanvas.__new__(overlay.MacCanvas)  # no windows: only its measures
    canvas._measures = {}
    points = overlay.measure("abc", "system", 400, 12)
    assert canvas.measure("abc", 12, "system", 400, 1.0) == points
    assert canvas.measure("abc", 8, "system", 400, 1.5) == pytest.approx(points / 1.5)
    assert list(canvas._measures) == [("abc", 12.0, "system", 400)]


def test_text_without_a_backing_in_a_line_and_see_through():
    """Criterion 10, the Mac half."""
    import numpy as np

    from leafpeek.platform.mac import overlay

    bare = _alpha([Text(10, 10, "ab", "#ffffff", 20, face="system", weight=400, backed=False)], 80, 40, 1.0)
    backed = _alpha([Text(10, 10, "ab", "#ffffff", 20, face="system", weight=400)], 80, 40, 1.0)
    assert (bare > 0).sum() < (backed > 0).sum() and bare[11, 11] == 0 and backed[11, 11] > 0.5
    lined = _alpha([Text(10, 20, "ab", "#ffffff", 12, face="system", weight=400, line=16)], 80, 60, 1.0)
    rows = np.flatnonzero(lined.max(axis=1) > 0)
    assert (rows.min(), rows.max()) == (20, 35)  # the backing fills the 16-pixel line
    used = overlay.font("system", 400, 12)
    top = 20 + (16 - (used.ascender() - used.descender())) / 2  # the letters' ascent and descent, centred in the line
    centred = _alpha([Text(10, 20, "ab", "#ffffff", 12, face="system", weight=400, backed=False, line=16)], 80, 60, 1.0)
    placed = _alpha([Text(10, top, "ab", "#ffffff", 12, face="system", weight=400, backed=False)], 80, 60, 1.0)
    assert np.array_equal(centred, placed)
    dim = _alpha([Text(10, 10, "ab", "#ffffff", 20, face="system", weight=400, backed=False, opacity=0.4)], 80, 40, 1.0)
    assert abs(dim.max() - 0.4 * bare.max()) <= 2 / 255


def test_a_button_drawn_from_shapes_and_a_dialog_without_a_frame_paint_only_their_shapes():
    """Criterion 9, the Mac half: no background, border or text of their own."""
    import numpy as np

    from leafpeek.overlay import Dot, RoundedBox

    view = ButtonView.alloc().initWithFrame_(((0, 0), (60, 20)))
    view.button = Button(300, 200, 60, 20, "Debugger", lambda: None, drawn=(RoundedBox(300, 200, 60, 20, "#405060", 1, 10, 10),
                                                                            Dot(350, 210, 7, "#40ff80")))
    pixels = _pixels(view, 60, 20)
    assert pixels[10][30][3] == 255 and pixels[0][0][3] == 0  # its surface, moved to its own corner; a rounded corner clear
    assert not any(_white(p) for row in pixels for p in row)
    dialog = DialogView.alloc().initWithFrame_(((0, 0), (100, 60)))
    dialog.dialog = Dialog(300, 200, 100, 60, (Dot(350, 230, 9, "#40ff80"),), framed=False)
    drawn = np.array([[p[3] for p in row] for row in _pixels(dialog, 100, 60)])
    assert drawn[30, 50] == 255 and drawn[5, 5] == 0 and drawn[0, 50] == 0  # the dot alone: no background, no border


def test_a_button_whose_drawing_is_all_clear_still_takes_the_mouse(canvas):
    """Criterion 9: each button is a window that takes every click in its rectangle, whatever is drawn."""
    from leafpeek.overlay import RoundedBox

    canvas.show(canvas.game, [Button(110, 110, 40, 20, "", lambda: None, drawn=(RoundedBox(110, 110, 40, 20),))])
    assert canvas._buttons[0].isVisible() and not canvas._buttons[0].ignoresMouseEvents()


def test_the_pointer_is_read_on_the_screen_from_its_top_left(canvas):
    """The new overlay layout's criterion 16, on the Mac: the mouse's place, with y counted down from the main screen's top as
    `GameWindow.screen` is. Only read: nothing here moves it."""
    found = canvas.pointer()
    location = AppKit.NSEvent.mouseLocation()
    main_height = AppKit.NSScreen.screens()[0].frame().size.height
    assert found is not None and all(isinstance(v, float) for v in found)
    assert found == pytest.approx((location.x, main_height - location.y), abs=50)  # the real mouse may move between the two reads


# LeafPeek's own pictures: items' icons (the item-icons item, criterion 20)


def _icon(columns, rows):
    """An uneven generated picture: every pixel another colour, some half clear and one row wholly clear."""
    import numpy as np

    across, down = np.meshgrid(np.arange(columns), np.arange(rows))
    pixels = np.stack([across * 9 % 256, down * 11 % 256, (across + down) * 7 % 256, np.where(across % 5 == 2, 128, 255)], axis=-1).astype(np.uint8)
    pixels[1] = 0
    return pixels


def _in_memory(shapes, size, scale=1.0):
    from leafpeek.platform.mac import overlay

    return overlay.sample_picture(shapes, size, scale).astype(int)


@pytest.mark.parametrize("scale, side", [(1.0, 20), (1.25, 20), (1.5, 20), (2.0, 20), (1.0, 32), (2.0, 32)])
def test_a_picture_fills_its_rectangle_the_right_way_up_and_nothing_else(scale, side):
    import numpy as np

    from leafpeek.overlay import Picture

    icon = Picture(12, 8, side, side, _icon(32, 32))
    drawn = _in_memory([icon], (100, 90), scale)
    left, top, across = round(12 * scale), round(8 * scale), round(side * scale)
    inside = drawn[top:top + across, left:left + across]
    assert np.abs(inside - icon.at(across, across)).max() <= 2
    outside = drawn.copy()
    outside[top:top + across, left:left + across] = 0
    assert not outside.any()


@pytest.mark.parametrize("ground", ["#101820", "#f4f0e0"])
def test_a_picture_is_laid_over_what_is_beneath_as_windows_lays_it(ground):
    """A clear pixel leaves the ground as it was, a half-clear one mixes with it, and `opacity` makes the whole fainter."""
    import numpy as np

    from leafpeek.overlay import Picture, RoundedBox

    under, icon = RoundedBox(0, 0, 60, 60, ground), _icon(32, 32)
    before = _in_memory([under], (60, 60))
    for opacity in (1, 0.4):
        drawn = _in_memory([under, Picture(10, 10, 32, 32, icon, opacity)], (60, 60))[10:42, 10:42]
        over = Picture(0, 0, 32, 32, icon).at(32, 32) * opacity
        assert np.abs(drawn - (over + before[10:42, 10:42] * (1 - over[..., 3:] / 255))).max() <= 2
        assert np.abs(drawn[1] - before[11, 10:42]).max() == 0


def test_a_picture_is_drawn_in_a_button_and_on_a_screen_with_two_pixels_a_point():
    import numpy as np

    from leafpeek.overlay import Picture

    icon = _icon(32, 32)
    view = ButtonView.alloc().initWithFrame_(((0, 0), (60, 40)))
    view.button = Button(300, 200, 60, 40, "", lambda: None, drawn=(Picture(310, 204, 16, 16, icon),))
    bitmap = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, 120, 80, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    bitmap.setSize_((60, 40))
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
    drawn = np.frombuffer(bytes(bitmap.bitmapData()), np.uint8).reshape(80, bitmap.bytesPerRow())[:, :480].reshape(80, 120, 4)
    whole = Picture(0, 0, 32, 32, icon).at(32, 32)[..., [2, 1, 0, 3]]  # all 32 pixels, though it is 16 points wide
    assert np.abs(drawn[8:40, 20:52].astype(int) - whole).max() <= 2


def test_a_picture_too_small_to_see_draws_nothing():
    from leafpeek.overlay import Picture

    assert not _in_memory([Picture(5, 5, 0, 10, _icon(4, 4)), Picture(5, 5, 0.2, 10, _icon(4, 4))], (20, 20)).any()
