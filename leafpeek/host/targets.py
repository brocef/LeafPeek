"""What each button of the settings window opens: a place on this computer, or a sentence saying where the thing is.

`LocalTargets` is for the overlay in the same program as the core (`leafpeek run`); `RemoteTargets` for one whose core runs
somewhere else (`leafpeek overlay`), which never sees that computer's paths; `AppTargets` for one that reads `browser-app` on another
computer (`leafpeek overlay --app`), whose settings page it can open. The paired overlay of part C will add one for the server.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from leafpeek.desktop import Target
from leafpeek.host import logs

ISSUES = "https://github.com/brocef/LeafPeek/issues"  # every Report issue, for the core and for every plugin
WHAT = ("configure", "logs", "screenshots", "report")
SETTINGS_ELSEWHERE = "The settings are on the computer that runs LeafPeek's core."
CAPTURES_ELSEWHERE = "The captures are on the computer that runs LeafPeek's core."


class Targets:
    local = False

    def where(self, what: str, owner: str) -> Target | str:
        """For `what` ("configure", "logs", "screenshots" or "report") of `owner` ("core" or a plugin's name): what to open, or a
        sentence to show instead."""
        if what not in WHAT:
            raise ValueError(f"there is no button {what!r}")
        return Target("web", ISSUES) if what == "report" else self._where(what, owner)

    def _where(self, what: str, owner: str) -> Target | str:
        raise NotImplementedError


class LocalTargets(Targets):
    """The core runs in this program: its host gives the settings files, the logs and the data folder."""

    local = True

    def __init__(self, host: Any) -> None:
        self._host = host

    def _where(self, what: str, owner: str) -> Target | str:
        if what == "configure":
            file = self._host.settings_file(owner)
            return Target("edit", str(file), f"{logs.shown(file)} does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot")
        if what == "logs":
            path, text = logs.where(owner, self._host)
            if path is None:
                return text
            return Target("show" if path.is_file() else "folder", str(path))
        return Target("folder", str(self._host.folder / "recordings"), make=True)  # captures are recordings named capture-… there


class RemoteTargets(Targets):
    """The core runs somewhere else: only the web address opens; the rest say where the things are."""

    def _where(self, what: str, owner: str) -> Target | str:
        return {"configure": SETTINGS_ELSEWHERE, "logs": logs.where(owner)[1], "screenshots": CAPTURES_ELSEWHERE}[what]


ENCODE_URI_COMPONENT_KEEPS = "!'()*-._~"  # besides letters and digits: what the page's encodeURIComponent leaves as it is


class AppTargets(RemoteTargets):
    """The core is `browser-app` on another computer, at `address` (host, port), which lets this computer in: Configure opens its
    settings page in this computer's browser, at the web app's route for the owner; the rest say where the things are."""

    def __init__(self, address: tuple[str, int]) -> None:
        self._address = address

    def _where(self, what: str, owner: str) -> Target | str:
        if what == "configure":
            host, port = self._address
            return Target("web", f"http://{host}:{port}/#/settings/{quote(owner, safe=ENCODE_URI_COMPONENT_KEEPS)}")
        return super()._where(what, owner)
