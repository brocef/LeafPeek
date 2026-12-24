"""What each button of the settings window opens: a place on this computer, or a sentence saying where the thing is.

`LocalTargets` is for the overlay in the same program as the core (`leafpeek run`); `RemoteTargets` for one whose core runs
somewhere else (`leafpeek overlay`), which never sees that computer's paths; `PageTargets` for one whose core runs in a page of the
player's browser (`leafpeek overlay --page`).
"""

from __future__ import annotations

from typing import Any

from leafpeek.desktop import Target
from leafpeek.host import logs

ISSUES = "https://github.com/brocef/LeafPeek/issues"  # every Report issue, for the core and for every plugin
WHAT = ("configure", "logs", "screenshots", "report", "page")
SETTINGS_ELSEWHERE = "The settings are on the computer that runs LeafPeek's core."
CAPTURES_ELSEWHERE = "The captures are on the computer that runs LeafPeek's core."
SETTINGS_ON_PAGE = "The settings are on LeafPeek's page in your browser, under Settings."
LOG_ON_PAGE = "LeafPeek's log is on its page in your browser: Save the log."
NO_CAPTURES = "LeafPeek's page in your browser keeps no captures."  # said only if asked: without pictures the window has no button for it
NO_PAGE = "LeafPeek's web page is not on this computer."  # said only if asked: without an address the window has no button for it


class Targets:
    local = False
    page = ""  # the address of LeafPeek's web page on this computer, where there is one

    def where(self, what: str, owner: str) -> Target | str:
        """For `what` ("configure", "logs", "screenshots", "report" or "page") of `owner` ("core" or a plugin's name): what to open, or a
        sentence to show instead."""
        if what not in WHAT:
            raise ValueError(f"there is no button {what!r}")
        if what == "page":
            return Target("web", self.page) if self.page else NO_PAGE
        return Target("web", ISSUES) if what == "report" else self._where(what, owner)

    def _where(self, what: str, owner: str) -> Target | str:
        raise NotImplementedError


class LocalTargets(Targets):
    """The core runs in this program: its host gives the settings files, the logs and the data folder. `page` is the address its
    web page is served at, when it is."""

    local = True

    def __init__(self, host: Any, page: str = "") -> None:
        self._host, self.page = host, page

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


class PageTargets(Targets):
    """The core runs in a page of the player's browser. The page is named and not opened: that would make a second tab, in which no game is
    shared and so no setting shows."""

    def _where(self, what: str, owner: str) -> Target | str:
        return {"configure": SETTINGS_ON_PAGE, "logs": LOG_ON_PAGE, "screenshots": NO_CAPTURES}[what]
