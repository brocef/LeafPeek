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
    raise UnsupportedPlatform(f"capturing the game window on {system} is not supported yet; only macOS is")
