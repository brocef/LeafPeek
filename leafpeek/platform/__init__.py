"""The platform layer: everything that differs between operating systems (design section 5)."""

from __future__ import annotations

import platform as _platform
from collections.abc import Callable
from dataclasses import dataclass

from leafpeek.platform.base import Canvas, FrameSource, Permissions, WindowFinder


class UnsupportedPlatform(RuntimeError):
    pass


@dataclass(frozen=True)
class Platform:
    windows: WindowFinder
    frames: FrameSource
    permissions: Permissions
    overlay: Callable[[], Canvas] | None = None


def here(system: str | None = None) -> str | None:
    """The computer this is running on, as a collection task's `platform` names it: "mac" or "windows", or None for any other
    operating system. `system` is what `platform.system()` says; a test gives it."""
    return {"Darwin": "mac", "Windows": "windows"}.get(system or _platform.system())


def current(system: str | None = None) -> Platform:
    """The implementation for the operating system this is running on."""
    system = system or _platform.system()
    if system == "Darwin":
        try:
            from leafpeek.platform import mac
        except ImportError as error:
            raise UnsupportedPlatform(
                f"capture on Mac needs the optional Mac packages: pip install 'leafpeek[mac]' ({error})"
            ) from error
        return mac.platform()
    if system == "Windows":
        try:
            import winrt  # noqa: F401 - only to know now, not at the first grab, that the Windows packages are missing
            from leafpeek.platform import win
        except ImportError as error:
            raise UnsupportedPlatform(
                f'capture on Windows needs the optional Windows packages: pip install -e ".[windows]" ({error})'
            ) from error
        return win.platform()
    raise UnsupportedPlatform(f"capturing the game window on {system} is not supported yet; only macOS and Windows are")


def prepare_process(system: str | None = None, setter: Callable[[], bool] | None = None) -> None:
    """What LeafPeek's own commands set for the whole process before anything else (spec decision 3): on Windows, that every
    size and position it is told is in physical pixels, so that frames have the game's own size. Called only by
    `leafpeek.cli.main()`; a program that embeds LeafPeek keeps its own setting. `setter` is for tests."""
    if (system or _platform.system()) == "Windows":
        from leafpeek.platform.win import dpi

        dpi.set_process_awareness(setter)
