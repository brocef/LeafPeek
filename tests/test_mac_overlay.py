"""The Mac overlay's drawing, into a picture in memory: no window is opened, and the game's window is never looked at."""

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")

if sys.platform == "darwin":
    import AppKit

    from leafpeek.overlay import Text
    from leafpeek.platform.mac.overlay import OverlayView

WIDTH, HEIGHT = 200, 40


def _drawn(*shapes):
    """The view's drawing as rows of (red, green, blue, alpha) pixels, at one pixel per unit."""
    picture = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, WIDTH, HEIGHT, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    view = OverlayView.alloc().initWithFrame_(((0, 0), (WIDTH, HEIGHT)))
    view.shapes = shapes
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
