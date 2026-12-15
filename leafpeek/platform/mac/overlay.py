"""The see-through window over the game on Mac (design section 12.8). Use it on the main thread only."""

from __future__ import annotations

import os
import time

import AppKit
import objc

from leafpeek.overlay import Box, Button, Dialog, Line, Text
from leafpeek.platform.base import Canvas, GameWindow, canvas_scale
from leafpeek.platform.mac import windows


def _colour(text: str, alpha: float = 1.0):
    red, green, blue = (int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(red, green, blue, alpha)


def _draw(shape, s: float, dx: float = 0.0, dy: float = 0.0) -> None:
    """Draws a box, line or text, at `s` screen units per pixel of the game's picture, moved by (dx, dy) in those pixels."""
    if isinstance(shape, Text):
        attributes = {AppKit.NSForegroundColorAttributeName: _colour(shape.colour),
                      AppKit.NSBackgroundColorAttributeName: _colour(shape.background) if shape.background else _colour("#000000", 0.65),
                      AppKit.NSFontAttributeName: AppKit.NSFont.monospacedSystemFontOfSize_weight_(shape.size * s, AppKit.NSFontWeightMedium)}
        text = AppKit.NSString.stringWithString_(shape.text)
        left = (shape.x + dx) * s - (text.sizeWithAttributes_(attributes).width if shape.right else 0)
        text.drawAtPoint_withAttributes_((left, (shape.y + dy) * s), attributes)
        return
    _colour(shape.colour).set()
    path = AppKit.NSBezierPath.bezierPath()
    if isinstance(shape, Box):
        path.appendBezierPathWithRect_((((shape.x + dx) * s - 0.5, (shape.y + dy) * s - 0.5), (shape.width * s + 1, shape.height * s + 1)))
    elif isinstance(shape, Line):
        path.moveToPoint_(((shape.x1 + dx) * s, (shape.y1 + dy) * s))
        path.lineToPoint_(((shape.x2 + dx) * s, (shape.y2 + dy) * s))
    path.stroke()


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
        area = self.bounds()
        _colour("#202830", 0.85).set()
        AppKit.NSRectFill(area)
        _colour("#a0b0c0").set()
        AppKit.NSFrameRect(area)
        if self.button is None:
            return
        attributes = {AppKit.NSForegroundColorAttributeName: _colour("#ffffff"),
                      AppKit.NSFontAttributeName: AppKit.NSFont.systemFontOfSize_weight_(self.button.size * self.scale, AppKit.NSFontWeightMedium)}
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
        area = self.bounds()
        _colour("#202830", 0.92).set()
        AppKit.NSRectFill(area)
        _colour("#a0b0c0").set()
        AppKit.NSFrameRect(area)
        if self.dialog is None:
            return
        for shape in self.dialog.contents:
            if not isinstance(shape, Button):
                _draw(shape, self.scale, -self.dialog.x, -self.dialog.y)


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
    def __init__(self) -> None:
        self._app = AppKit.NSApplication.sharedApplication()
        self._app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)  # no icon in the Dock, and never active
        self._view = OverlayView.alloc().initWithFrame_(((0, 0), (1, 1)))
        self._panel = _panel(self._view, clicks=False)
        self._buttons: list = []  # a small window for each button, so that all other clicks go to the game
        self._dialog = None  # the settings window's own window, made when first needed
        self._dialog_buttons: list = []  # and one for each of its buttons, above it

    def show(self, window: GameWindow, shapes) -> None:
        info = windows.window_info(window.id)
        if info is None or not info.get("kCGWindowIsOnscreen"):  # closed, minimised, or on another desktop
            self.hide()
            return
        area = window.screen
        main_height = AppKit.NSScreen.screens()[0].frame().size.height  # AppKit counts y upwards from the bottom of the main screen
        self._panel.setFrame_display_(((area.x, main_height - area.y - area.height), (area.width, area.height)), False)
        self._view.scale = canvas_scale(window)
        shapes = tuple(shapes)
        self._view.shapes = tuple(s for s in shapes if not isinstance(s, (Button, Dialog)))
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
        buttons = [s for s in shapes if isinstance(s, Button)]
        self._show_buttons(self._buttons, buttons, area, main_height, self._panel)
        self._show_dialog(next((s for s in shapes if isinstance(s, Dialog)), None), self._buttons[0] if buttons else self._panel, area, main_height)

    def _place(self, panel, shape, area, main_height: float) -> None:
        """Puts a shape's window on the screen, where the shape is in the game's picture."""
        s, top = self._view.scale, area.y + shape.y * self._view.scale
        panel.setFrame_display_(((area.x + shape.x * s, main_height - top - shape.height * s), (shape.width * s, shape.height * s)), False)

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
        return (self._panel, *self._buttons, *([self._dialog] if self._dialog is not None else []), *self._dialog_buttons)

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
