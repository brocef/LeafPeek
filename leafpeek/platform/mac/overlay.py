"""The see-through window over the game on Mac (design section 12.8). Use it on the main thread only.

Shapes are AppKit paths at `scale` points per pixel of the game's picture, not rounded: AppKit smooths their edges itself. Where a
new shape has a pixel grid of its own on Windows (a thicker or dashed line, a dashed box), its path runs along the same pixels
here, so both canvases draw the same geometry (canvases item, spec "The Mac canvas")."""

from __future__ import annotations

import math
import os
import time
from functools import cache

import AppKit
import objc
import Quartz

from leafpeek import look
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, ScrollArea, Text
from leafpeek.platform.base import Canvas, GameWindow, canvas_scale
from leafpeek.platform.mac import windows


# The canvas's own colours, from the shared look: a backed text's backing and a framed window on glass, a plain button on
# Understory with a Bark border and Vellum text. Nothing LeafPeek draws for plugins uses them; today's settings window does.
GLASS, UNDERSTORY, BARK, VELLUM = (look.colour(name) for name in ("glass", "understory", "bark", "vellum"))


def _colour(text: str, alpha: float = 1.0):
    red, green, blue = (int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(red, green, blue, alpha)


WEIGHTS = {"regular": "NSFontWeightRegular", "medium": "NSFontWeightMedium", "semibold": "NSFontWeightSemibold",
           "bold": "NSFontWeightBold"}


@cache
def font(face: str, weight: int, points: float):
    """`system`: the system font with equal-width digits; `mono`: the fixed-width system font, each at the named weight. Letters
    missing from it come from macOS's own fallback.

    Each font is made once and held. macOS sometimes gives nothing for a font that was freed and is asked for again, which happens as soon as a pool
    closes round each use (found 2026-12-25: after some hundred texts). There are few: one for each face, weight and size shown."""
    named = getattr(AppKit, WEIGHTS[look.weight_name(weight)])
    if face == "system":
        return AppKit.NSFont.monospacedDigitSystemFontOfSize_weight_(points, named)
    return AppKit.NSFont.monospacedSystemFontOfSize_weight_(points, named)


def measure(text: str, face: str, weight: int, points: float) -> float:
    """The width AppKit draws `text` at, in points. A pool of its own frees what macOS hands out for it, about 900 bytes for each text
    (`leafpeek.platform.mac.windows._window_list`); only the number leaves it."""
    with objc.autorelease_pool():
        return float(AppKit.NSString.stringWithString_(text).sizeWithAttributes_({AppKit.NSFontAttributeName: font(face, weight, points)}).width)


def text_widths(texts) -> list[float]:
    """Each (text, face, weight, size)'s width at one point per pixel of the game's picture."""
    return [measure(text, face, weight, size) for text, face, weight, size in texts]


def sample_picture(shapes, size: tuple[int, int], scale: float):
    """The shapes drawn by `OverlayView` into a picture in memory, no window: (height, width, 4) blue, green, red, alpha."""
    import numpy as np

    width, height = size
    view = OverlayView.alloc().initWithFrame_(((0, 0), (width, height)))
    view.shapes, view.scale = tuple(shapes), scale
    bitmap = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, width, height, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)  # the view is flipped: rows come out top to bottom
    rows = np.frombuffer(bytes(bitmap.bitmapData()), np.uint8).reshape(height, bitmap.bytesPerRow())[:, :width * 4]
    return rows.reshape(height, width, 4)[..., [2, 1, 0, 3]].copy()


def _whole(length: float) -> int:
    return max(1, math.floor(length + 0.5))  # as Windows rounds a line's width: halves up, at least 1


def _stroke(path, shape: Box | Line, s: float) -> None:
    """Strokes a thicker or dashed line's path: one point wide without a thickness; dashes counted from the path's start, so a
    whole pixel along it is on or off as on Windows (each pixel's middle lies on the path, so the pattern is moved half a pixel)."""
    path.setLineWidth_(1.0 if shape.thickness is None else shape.thickness * s)
    if shape.dash:
        dash = shape.dash * s
        path.setLineDash_count_phase_([dash, dash], 2, 0.5)
    _colour(shape.colour, shape.opacity).set()
    path.stroke()


def _centre(shape: Box | Line, s: float) -> float:
    """Where a thicker or dashed line runs, from a pixel's edge: through the middle of a pixel when its width in whole pixels is
    odd, along the pixels' edges when even, as Windows lays its squares (`drawing._laid`)."""
    width = 1 if shape.thickness is None else _whole(shape.thickness * s)
    return 0.5 if width % 2 else 0.0


def _rounded_path(left: float, top: float, width: float, height: float, large: float, small: float):
    """A rectangle with `large` corners at the top-left and bottom-right, `small` at the other two, built from its top edge clockwise."""
    right, bottom = left + width, top + height
    path = AppKit.NSBezierPath.bezierPath()
    path.moveToPoint_((left + large, top))
    for corner, towards, radius in (((right, top), (right, bottom), small), ((right, bottom), (left, bottom), large),
                                    ((left, bottom), (left, top), small), ((left, top), (right, top), large)):
        if radius > 0:
            path.appendBezierPathWithArcFromPoint_toPoint_radius_(corner, towards, radius)
        else:
            path.lineToPoint_(corner)
    path.closePath()
    return path


def _surface(shape: RoundedBox, s: float, dx: float, dy: float) -> None:
    """Its fill, then its border inside its edge: the border's path lies half its width inside, with radii less that half."""
    left, top, width, height = (shape.x + dx) * s, (shape.y + dy) * s, shape.width * s, shape.height * s
    if width <= 0 or height <= 0:
        return
    most = min(width, height) / 2
    large, small = min(shape.large * s, most), min(shape.small * s, most)
    if shape.fill is not None and shape.opacity > 0:
        _colour(shape.fill, shape.opacity).set()
        _rounded_path(left, top, width, height, large, small).fill()
    if shape.border is not None and shape.border_width > 0 and shape.border_opacity > 0:
        border = min(shape.border_width * s, most)
        half = border / 2
        path = _rounded_path(left + half, top + half, width - border, height - border, max(large - half, 0), max(small - half, 0))
        path.setLineWidth_(border)
        _colour(shape.border, shape.border_opacity).set()
        path.stroke()


def _dot(shape: Dot, s: float, dx: float, dy: float) -> None:
    x, y, radius = (shape.x + dx) * s, (shape.y + dy) * s, shape.diameter * s / 2
    if radius <= 0 or shape.opacity <= 0:
        return
    if shape.fill is not None:
        _colour(shape.fill, shape.opacity).set()
        AppKit.NSBezierPath.bezierPathWithOvalInRect_(((x - radius, y - radius), (2 * radius, 2 * radius))).fill()
    if shape.ring is not None and shape.ring_width > 0:
        width = min(shape.ring_width * s, radius)
        inner = radius - width / 2
        path = AppKit.NSBezierPath.bezierPathWithOvalInRect_(((x - inner, y - inner), (2 * inner, 2 * inner)))
        path.setLineWidth_(width)
        _colour(shape.ring, shape.opacity).set()
        path.stroke()


def _picture(shape: Picture, s: float, dx: float, dy: float) -> None:
    """Lays its pixels, made for the screen's own (two to a point on Retina), on whole ones: nothing is left for AppKit to smooth."""
    context = AppKit.NSGraphicsContext.currentContext().CGContext()
    place = Quartz.CGContextConvertRectToDeviceSpace(context, (((shape.x + dx) * s, (shape.y + dy) * s), (shape.width * s, shape.height * s)))
    left, top = math.floor(place.origin.x + 0.5), math.floor(place.origin.y + 0.5)
    columns, rows = math.floor(place.origin.x + place.size.width + 0.5) - left, math.floor(place.origin.y + place.size.height + 0.5) - top
    if columns <= 0 or rows <= 0 or shape.opacity <= 0:
        return
    image = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, columns, rows, 8, 4, True, False, AppKit.NSCalibratedRGBColorSpace, 4 * columns, 32)
    image.bitmapData()[:] = shape.at(columns, rows)[..., [2, 1, 0, 3]].tobytes()
    image = image.bitmapImageRepByRetaggingWithColorSpace_(AppKit.NSColorSpace.sRGBColorSpace())  # as `_colour`
    image.drawInRect_fromRect_operation_fraction_respectFlipped_hints_(
        Quartz.CGContextConvertRectToUserSpace(context, ((left, top), (columns, rows))), AppKit.NSZeroRect,
        AppKit.NSCompositingOperationSourceOver, shape.opacity, True, {AppKit.NSImageHintInterpolation: AppKit.NSImageInterpolationNone})


def _text(shape: Text, s: float, dx: float, dy: float) -> None:
    """Its letters in its face and weight, on its backing unless it is not `backed`. With a `line`, the backing fills the line and
    the letters' ascent and descent are centred in it."""
    used = font(shape.face, shape.weight, shape.size * s)
    backing = (_colour(shape.background, shape.opacity) if shape.background else _colour(GLASS.hex, GLASS.opacity * shape.opacity)) if shape.backed else None
    attributes = {AppKit.NSForegroundColorAttributeName: _colour(shape.colour, shape.opacity), AppKit.NSFontAttributeName: used}
    if backing is not None and shape.line <= 0:
        attributes[AppKit.NSBackgroundColorAttributeName] = backing
    text = AppKit.NSString.stringWithString_(shape.text)
    width = text.sizeWithAttributes_(attributes).width
    left, top = (shape.x + dx) * s - (width if shape.right else 0), (shape.y + dy) * s
    if shape.line > 0:
        line = shape.line * s
        if backing is not None:
            backing.set()
            AppKit.NSBezierPath.fillRect_(((left, top), (width, line)))
        top += (line - (used.ascender() - used.descender())) / 2
    text.drawAtPoint_withAttributes_((left, top), attributes)


def _draw(shape, s: float, dx: float = 0.0, dy: float = 0.0) -> None:
    """Draws a box, line, text, surface, dot or picture, at `s` screen units per pixel of the game's picture, moved by (dx, dy) in those pixels."""
    if isinstance(shape, Text):
        if shape.face == "mono" and shape.weight == 500 and shape.backed and shape.line <= 0 and shape.opacity == 1:
            _today_text(shape, s, dx, dy)
        else:
            _text(shape, s, dx, dy)
        return
    if isinstance(shape, RoundedBox):
        _surface(shape, s, dx, dy)
        return
    if isinstance(shape, Dot):
        _dot(shape, s, dx, dy)
        return
    if isinstance(shape, Picture):
        _picture(shape, s, dx, dy)
        return
    if shape.thickness is not None or shape.dash:
        offset = _centre(shape, s)
        path = AppKit.NSBezierPath.bezierPath()
        if isinstance(shape, Box):  # from its top-left corner, clockwise, along the pixels Windows' outline lies on
            left, top = (shape.x + dx) * s + offset, (shape.y + dy) * s + offset
            right, bottom = left + shape.width * s, top + shape.height * s
            path.moveToPoint_((left, top))
            for corner in ((right, top), (right, bottom), (left, bottom)):
                path.lineToPoint_(corner)
            path.closePath()
        else:
            path.moveToPoint_(((shape.x1 + dx) * s + offset, (shape.y1 + dy) * s + offset))
            path.lineToPoint_(((shape.x2 + dx) * s + offset, (shape.y2 + dy) * s + offset))
        _stroke(path, shape, s)
        return
    _colour(shape.colour, shape.opacity).set()
    path = AppKit.NSBezierPath.bezierPath()
    if isinstance(shape, Box):
        path.appendBezierPathWithRect_((((shape.x + dx) * s - 0.5, (shape.y + dy) * s - 0.5), (shape.width * s + 1, shape.height * s + 1)))
    elif isinstance(shape, Line):
        path.moveToPoint_(((shape.x1 + dx) * s, (shape.y1 + dy) * s))
        path.lineToPoint_(((shape.x2 + dx) * s, (shape.y2 + dy) * s))
    path.stroke()


def _today_text(shape: Text, s: float, dx: float, dy: float) -> None:
    """A text as it was always drawn: fixed-width, medium, on its backing."""
    attributes = {AppKit.NSForegroundColorAttributeName: _colour(shape.colour),
                  AppKit.NSBackgroundColorAttributeName: _colour(shape.background) if shape.background else _colour(GLASS.hex, GLASS.opacity),
                  AppKit.NSFontAttributeName: font("mono", 500, shape.size * s)}
    text = AppKit.NSString.stringWithString_(shape.text)
    left = (shape.x + dx) * s - (text.sizeWithAttributes_(attributes).width if shape.right else 0)
    text.drawAtPoint_withAttributes_((left, (shape.y + dy) * s), attributes)


class OverlayView(AppKit.NSView):
    shapes = ()  # boxes, lines and texts: buttons and the dialog have windows of their own
    scale = 1.0  # screen units per pixel of the game's picture

    def isFlipped(self) -> bool:  # y counts down from the top, as in frames
        return True

    def drawRect_(self, _) -> None:
        for shape in self.shapes:
            _draw(shape, self.scale)


class ButtonView(AppKit.NSView):
    button = None
    scale = 1.0
    held = None  # the button that was pressed, and where; this view can show another one before it is let go
    pressed_at = None

    def isFlipped(self) -> bool:
        return True

    def acceptsFirstMouse_(self, _) -> bool:  # the first click counts, although the program is never active
        return True

    def mouseDown_(self, _) -> None:
        self.held, self.pressed_at = self.button, AppKit.NSEvent.mouseLocation()
        if self.held is not None:
            self.held.press()

    def mouseDragged_(self, _) -> None:
        self._drag(False)

    def mouseUp_(self, _) -> None:
        self._drag(True)
        self.held = None

    @objc.python_method
    def _drag(self, done: bool) -> None:
        if self.held is not None:
            now = AppKit.NSEvent.mouseLocation()  # on the screen, with y upwards, since this view moves along
            self.held.dragged((now.x - self.pressed_at.x) / self.scale, (self.pressed_at.y - now.y) / self.scale, done)

    def drawRect_(self, _) -> None:
        """Its background, border and text; or, with `drawn`, those shapes moved to its own corner (cut to it by its window) alone."""
        if self.button is not None and self.button.drawn:
            for shape in self.button.drawn:
                _draw(shape, self.scale, -self.button.x, -self.button.y)
            return
        area = self.bounds()
        _colour(UNDERSTORY.hex, UNDERSTORY.opacity).set()
        AppKit.NSRectFill(area)
        _colour(BARK.hex).set()
        AppKit.NSFrameRect(area)
        if self.button is None:
            return
        attributes = {AppKit.NSForegroundColorAttributeName: _colour(VELLUM.hex),
                      AppKit.NSFontAttributeName: font(self.button.face, self.button.weight, self.button.size * self.scale)}
        text = AppKit.NSString.stringWithString_(self.button.text)
        size = text.sizeWithAttributes_(attributes)
        if not self.button.detail:
            text.drawAtPoint_withAttributes_(((area.size.width - size.width) / 2, (area.size.height - size.height) / 2), attributes)
            return
        margin = 4 * self.scale  # text at the left, detail at the right
        text.drawAtPoint_withAttributes_((margin, (area.size.height - size.height) / 2), attributes)
        detail = AppKit.NSString.stringWithString_(self.button.detail)
        size = detail.sizeWithAttributes_(attributes)
        detail.drawAtPoint_withAttributes_((area.size.width - margin - size.width, (area.size.height - size.height) / 2), attributes)


class DialogView(AppKit.NSView):
    """The settings window's background, boxes, lines and texts; its buttons have windows of their own above it. Its window takes
    every click, drag and wheel turn inside it and drops them, so none reaches the game or a button beneath."""

    dialog = None
    scale = 1.0

    def isFlipped(self) -> bool:
        return True

    def acceptsFirstMouse_(self, _) -> bool:
        return True

    def mouseDown_(self, _) -> None:
        pass

    def mouseDragged_(self, _) -> None:
        pass

    def mouseUp_(self, _) -> None:
        pass

    def scrollWheel_(self, _) -> None:
        pass

    def drawRect_(self, _) -> None:
        if self.dialog is None or self.dialog.framed:
            area = self.bounds()
            _colour(GLASS.hex, GLASS.opacity).set()
            AppKit.NSRectFill(area)
            _colour(BARK.hex).set()
            AppKit.NSFrameRect(area)
        if self.dialog is None:
            return
        for shape in self.dialog.contents:
            if not isinstance(shape, Button):
                _draw(shape, self.scale, -self.dialog.x, -self.dialog.y)


class ScrollView(AppKit.NSView):
    """A scrolling card's body: its window takes every click and drag on it and drops them, so none reaches the game, and hands
    each wheel turn to the card's scroll area. The card's buttons have windows of their own above it. It draws nothing."""

    area = None

    def isFlipped(self) -> bool:
        return True

    def acceptsFirstMouse_(self, _) -> bool:
        return True

    def mouseDown_(self, _) -> None:
        pass

    def mouseDragged_(self, _) -> None:
        pass

    def mouseUp_(self, _) -> None:
        pass

    def scrollWheel_(self, event) -> None:
        # AppKit's deltaY is in lines, fractional from a trackpad, and follows the player's scrolling direction setting;
        # positive steps show later lines.
        if self.area is not None:
            self.area.turned(-float(event.deltaY()))


def _panel(view, clicks: bool):
    """A see-through window that never becomes active or takes the keyboard."""
    style = AppKit.NSWindowStyleMaskBorderless | AppKit.NSWindowStyleMaskNonactivatingPanel
    panel = AppKit.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(((0, 0), (1, 1)), style, AppKit.NSBackingStoreBuffered, False)
    panel.setOpaque_(False)
    panel.setBackgroundColor_(AppKit.NSColor.clearColor())
    panel.setHasShadow_(False)
    panel.setIgnoresMouseEvents_(not clicks)  # otherwise clicks go to the game
    panel.setHidesOnDeactivate_(False)
    panel.setReleasedWhenClosed_(False)
    panel.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces | AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary
                                 | AppKit.NSWindowCollectionBehaviorIgnoresCycle)
    panel.setContentView_(view)
    return panel


GAME_LAYER = 26  # the highest layer the game's window was seen on
SMOOTH = 0.03  # seconds between two pictures of the overlay while something is dragged


class MacCanvas(Canvas):
    KEPT = 2000  # measures kept, by text, size in points, face and weight

    def __init__(self) -> None:
        self._app = AppKit.NSApplication.sharedApplication()
        self._app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)  # no icon in the Dock, and never active
        self._view = OverlayView.alloc().initWithFrame_(((0, 0), (1, 1)))
        self._panel = _panel(self._view, clicks=False)
        self._buttons: list = []  # a small window for each button, so that all other clicks go to the game
        self._dialog = None  # the settings window's own window, made when first needed
        self._dialog_buttons: list = []  # and one for each of its buttons, above it
        self._scrolls: list = []  # a window for each scroll area, between the drawing and the buttons, made when first needed
        self._measures: dict[tuple[str, float, str, int], float] = {}

    def measure(self, text: str, size: float, face: str, weight: int, scale: float) -> float:
        """AppKit's width of the text at `size × scale` points, over `scale`. Kept in points, so a kept width serves every scale
        with the same font size."""
        key = (text, size * scale, face, weight)
        width = self._measures.get(key)
        if width is None:
            if len(self._measures) >= self.KEPT:
                self._measures.clear()
            width = measure(text, face, weight, size * scale)
            self._measures[key] = width
        return width / scale

    def pointer(self) -> tuple[float, float] | None:
        """The mouse pointer's place on the screen in points, from the main screen's top-left as `GameWindow.screen` is. It only
        reads where the pointer is (NSEvent's class method): nothing is sent, and the pointer is never moved."""
        screens = AppKit.NSScreen.screens()
        if not screens:
            return None
        location = AppKit.NSEvent.mouseLocation()  # y counted upwards from the bottom of the main screen
        return float(location.x), float(screens[0].frame().size.height - location.y)

    def show(self, window: GameWindow, shapes) -> None:
        # What macOS hands out for a drawing is freed when this pool closes. Without one it stayed as long as LeafPeek ran: about 4 KB for
        # each drawing, 10 times a second (`leafpeek.platform.mac.windows._window_list`). Its own windows and views are held by this canvas.
        with objc.autorelease_pool():
            self._show(window, shapes)

    def _show(self, window: GameWindow, shapes) -> None:
        info = windows.window_info(window.id)
        if info is None or not info.get("kCGWindowIsOnscreen"):  # closed, minimised, or on another desktop
            self.hide()
            return
        area = window.screen
        main_height = AppKit.NSScreen.screens()[0].frame().size.height  # AppKit counts y upwards from the bottom of the main screen
        self._panel.setFrame_display_(((area.x, main_height - area.y - area.height), (area.width, area.height)), False)
        self._view.scale = canvas_scale(window)
        shapes = tuple(shapes)
        self._view.shapes = tuple(s for s in shapes if not isinstance(s, (Button, Dialog, ScrollArea)))
        self._view.setNeedsDisplay_(True)
        layer = int(info.get("kCGWindowLayer", 0))
        if windows.is_covered(info, windows.windows_above(window.id), os.getpid()):
            self._panel.setLevel_(layer)
            self._panel.orderWindow_relativeTo_(AppKit.NSWindowAbove, window.id)  # above the game, below whatever covers it
        else:
            # A click puts the game in front of its own layer, and can move it from layer 0 to 26. On a layer above both, the overlay does not flicker.
            level = max(layer, GAME_LAYER) + 1
            if self._panel.level() != level or not self._panel.isVisible():
                self._panel.setLevel_(level)
                self._panel.orderFrontRegardless()
        scrolls = [s for s in shapes if isinstance(s, ScrollArea)]
        self._show_scrolls(scrolls, area, main_height)
        highest = self._scrolls[0] if scrolls else self._panel
        buttons = [s for s in shapes if isinstance(s, Button)]
        self._show_buttons(self._buttons, buttons, area, main_height, highest)
        self._show_dialog(next((s for s in shapes if isinstance(s, Dialog)), None), self._buttons[0] if buttons else highest, area, main_height)

    def _place(self, panel, shape, area, main_height: float) -> None:
        """Puts a shape's window on the screen, where the shape is in the game's picture."""
        s, top = self._view.scale, area.y + shape.y * self._view.scale
        panel.setFrame_display_(((area.x + shape.x * s, main_height - top - shape.height * s), (shape.width * s, shape.height * s)), False)

    def _show_scrolls(self, scrolls: list[ScrollArea], area, main_height: float) -> None:
        """Each scroll area's window directly above the drawing, on its level, so the buttons placed after lie above them all."""
        while len(self._scrolls) < len(scrolls):
            self._scrolls.append(_panel(ScrollView.alloc().initWithFrame_(((0, 0), (1, 1))), clicks=True))
        for panel, scroll in zip(self._scrolls, scrolls):
            self._place(panel, scroll, area, main_height)
            panel.contentView().area = scroll
            panel.setLevel_(self._panel.level())
            panel.orderWindow_relativeTo_(AppKit.NSWindowAbove, self._panel.windowNumber())
        for panel in self._scrolls[len(scrolls):]:
            panel.contentView().area = None
            panel.orderOut_(None)

    def _show_buttons(self, panels: list, buttons: list[Button], area, main_height: float, below) -> None:
        """Each button's window directly above `below`'s, on its level; so the first button ends up highest."""
        while len(panels) < len(buttons):
            panels.append(_panel(ButtonView.alloc().initWithFrame_(((0, 0), (1, 1))), clicks=True))
        for panel, button in zip(panels, buttons):
            self._place(panel, button, area, main_height)
            view = panel.contentView()
            view.button, view.scale = button, self._view.scale
            view.setNeedsDisplay_(True)
            panel.setLevel_(self._panel.level())
            panel.orderWindow_relativeTo_(AppKit.NSWindowAbove, below.windowNumber())
        for panel in panels[len(buttons):]:
            panel.orderOut_(None)

    def _show_dialog(self, dialog: Dialog | None, highest, area, main_height: float) -> None:
        """The dialog's window directly above the highest button's (`highest`), and its buttons above it. Done at every drawing, since
        the other buttons are put back above the drawing each time. All on the drawing's level, so whatever covers the game covers it too."""
        if dialog is None:
            for panel in (*([self._dialog] if self._dialog is not None else []), *self._dialog_buttons):
                panel.orderOut_(None)
            return
        if self._dialog is None:
            self._dialog = _panel(DialogView.alloc().initWithFrame_(((0, 0), (1, 1))), clicks=True)
        self._place(self._dialog, dialog, area, main_height)
        view = self._dialog.contentView()
        view.dialog, view.scale = dialog, self._view.scale
        view.setNeedsDisplay_(True)
        self._dialog.setLevel_(self._panel.level())
        self._dialog.orderWindow_relativeTo_(AppKit.NSWindowAbove, highest.windowNumber())
        self._show_buttons(self._dialog_buttons, [s for s in dialog.contents if isinstance(s, Button)], area, main_height, self._dialog)

    def _all(self) -> tuple:
        return (self._panel, *self._scrolls, *self._buttons, *([self._dialog] if self._dialog is not None else []), *self._dialog_buttons)

    def hide(self) -> None:
        for panel in self._all():
            panel.orderOut_(None)

    def wait(self, seconds: float) -> None:
        start, end = time.monotonic(), AppKit.NSDate.dateWithTimeIntervalSinceNow_(seconds)
        while event := self._app.nextEventMatchingMask_untilDate_inMode_dequeue_(AppKit.NSEventMaskAny, end, AppKit.NSDefaultRunLoopMode, True):
            self._app.sendEvent_(event)
            if event.type() == AppKit.NSEventTypeLeftMouseDragged and time.monotonic() - start > SMOOTH:
                return

    def close(self) -> None:
        for panel in self._all():
            panel.close()
