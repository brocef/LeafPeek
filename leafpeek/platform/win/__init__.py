"""The Windows platform layer (design section 5.3a).

Nothing here touches Windows when imported: every module imports `winrt` and builds its ctypes declarations inside the
functions that only Windows calls, so the pure logic imports and is tested on any computer.

The rules of design section 2 hold throughout: the game is known only by its window (class name, title, rectangles, state)
and by pictures of it. Nothing here asks which process owns a window, and nothing is ever sent to the game's window.
"""

from __future__ import annotations


def _canvas():
    from leafpeek.platform.win.overlay import WinCanvas

    return WinCanvas()


def platform():
    """The Windows `Platform`. It does not set the process's display-scaling awareness: only LeafPeek's own commands do
    that (`leafpeek.platform.prepare_process`, called by `leafpeek.cli.main`); an embedding program keeps its own."""
    from leafpeek.platform import Platform
    from leafpeek.platform.win.capture import WinFrameSource
    from leafpeek.platform.win.permissions import WinPermissions
    from leafpeek.platform.win.windows import WinWindowFinder

    return Platform(windows=WinWindowFinder(), frames=WinFrameSource(), permissions=WinPermissions(), overlay=_canvas)
