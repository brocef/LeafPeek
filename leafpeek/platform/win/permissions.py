"""What the user must allow for capture on Windows (spec decision 4).

Windows asks no permission for Windows.Graphics.Capture. It needs Windows 10 version 2004 or newer, the first with the
setting that leaves the mouse pointer out of the picture (`IsCursorCaptureEnabled`). Newer builds have a privacy setting
that can block capture by desktop programs; the frame source reports that as `permission_missing` when it happens.
"""

from __future__ import annotations

from collections.abc import Callable

from leafpeek.platform.base import Permissions

SESSION_TYPE = "Windows.Graphics.Capture.GraphicsCaptureSession"
NEEDED = "capturing the game on Windows needs Windows 10 version 2004 or newer, with Windows.Graphics.Capture available"


def _supported() -> bool:
    from winrt.windows.foundation.metadata import ApiInformation
    from winrt.windows.graphics.capture import GraphicsCaptureSession

    return bool(GraphicsCaptureSession.is_supported()) and \
        bool(ApiInformation.is_property_present(SESSION_TYPE, "IsCursorCaptureEnabled"))


class WinPermissions(Permissions):
    """`supported` says whether Windows can capture as LeafPeek needs; a test gives its own."""

    def __init__(self, supported: Callable[[], bool] | None = None) -> None:
        self._supported = supported or _supported

    def missing(self) -> str | None:
        try:
            return None if self._supported() else NEEDED
        except Exception as error:  # noqa: BLE001 - an old Windows may lack the classes altogether
            return f"{NEEDED} ({error})"

    def request(self) -> None:
        """Windows has no permission prompt for capture."""
