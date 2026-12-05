"""Screen Recording permission on Mac (design section 5.3)."""

from __future__ import annotations

import os
import sys

from leafpeek.platform.base import Permissions


def _host_application() -> str:
    """The application macOS gives the permission to: the terminal when running from source."""
    names = {"iTerm.app": "iTerm", "Apple_Terminal": "Terminal", "vscode": "Visual Studio Code", "WarpTerminal": "Warp"}
    program = os.environ.get("TERM_PROGRAM", "")
    return names.get(program, program or os.path.basename(sys.executable))


class MacPermissions(Permissions):
    def missing(self) -> str | None:
        import Quartz

        if Quartz.CGPreflightScreenCaptureAccess():
            return None
        app = _host_application()
        return (f"LeafPeek needs Screen Recording permission to take pictures of the game window. Open System "
                f"Settings › Privacy & Security › Screen & System Audio Recording and turn it on for {app} (the "
                f"application running LeafPeek), then quit and reopen {app}.")

    def request(self) -> None:
        import Quartz

        Quartz.CGRequestScreenCaptureAccess()
