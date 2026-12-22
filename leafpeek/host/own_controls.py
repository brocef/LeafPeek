"""LeafPeek's own controls on its web page (docs/displays.md, "LeafPeek's own controls"): opening its settings files and logs, and
shutting it down.

They belong to the program (`leafpeek run`, `leafpeek browser-app`) and not to the `Host`, so a host inside another program has none of
them. The page's server hands each `control` message to `ask`, on a thread of the server's, with whether the connection came from this
computer. `ask` checks it and only notes what was asked; the program's own loop does it at its next `step`. A refusal is a ValueError
with the sentence to answer.

A message never names a path: the place is looked up here (`Targets`), as the overlay's settings window does. Nothing here touches the
game.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

import leafpeek
from leafpeek import desktop
from leafpeek.host.targets import ISSUES, Targets

log = logging.getLogger("leafpeek")
Opener = Callable[[desktop.Target, Callable[[str], object]], object]

ELSEWHERE = "Only a page on the computer that runs LeafPeek can do this."
CANNOT = "This LeafPeek cannot do that."
NOT_UNDERSTOOD = "Not a message LeafPeek understands."
STOPPING = "LeafPeek is shutting down."
NOT_OPENED = "A place could not be opened; LeafPeek's log says why."

CORE = "core"
TOLD = 10.0  # seconds for which the view holds what opening a place reported
KEYS = {"open": {"type", "do", "what", "owner"}, "shut_down": {"type", "do"}}  # each message's keys, all of them and no others
PLACES = {"logs": "the log", "configure": "the settings file", "screenshots": "the captures"}  # `what`, and how the log names it


class OwnControls:
    def __init__(self, started_with: str, clock: Callable[[], float] = time.monotonic) -> None:
        """`started_with` is the command the player started LeafPeek with, which the page names when it says how to start it again."""
        self._started_with, self._clock = started_with, clock
        self._lock = threading.Lock()  # over everything below that both the server's threads and the program's loop use
        self._host: Any = None
        self._targets: Targets | None = None
        self._opener: Opener | None = None
        self._to_open: list[tuple[str, str]] = []  # what was asked to be opened since the last step, each once
        self._told: list[tuple[str, str, float]] = []  # (text, tone, until when)
        self._stopping = False

    def attach(self, host: Any, targets: Targets, opener: Opener | None = None) -> None:
        """Gives it what it works on, before the page's server starts. `opener` opens a place (default: `desktop.open`)."""
        self._host, self._targets, self._opener = host, targets, opener

    @property
    def stopping(self) -> bool:
        """Whether LeafPeek is ending, whoever asked for it."""
        return self._stopping

    def stop(self) -> None:
        """The program is ending: from now on nothing is taken. The program calls it before `Host.stop`, which still handles every
        message taken until then."""
        with self._lock:
            self._stopping = True

    # on the server's threads

    def pass_on(self, send: Callable[[Any], object], message: Any) -> None:
        """Gives any other message to the host's `send`, unless LeafPeek is ending. Both under the lock that `stop` takes, so that no
        message is taken after the host's last look at them."""
        with self._lock:
            if self._stopping:
                raise ValueError(STOPPING)
            send(message)

    def ask(self, message: Mapping[str, Any], here: bool) -> None:
        """Checks a `control` message and notes what it asks. `here`: whether it came from this computer, told from the connection
        itself. That is asked first, so that another computer learns nothing from the answers."""
        if not here:
            raise ValueError(ELSEWHERE)
        with self._lock:
            if self._stopping:
                raise ValueError(STOPPING)
            do = message.get("do")
            if not isinstance(do, str) or do not in KEYS or set(message) != KEYS[do]:
                raise ValueError(NOT_UNDERSTOOD)
            log.info("asked on the web page: %s", self._note(do, message))

    def _note(self, do: str, message: Mapping[str, Any]) -> str:
        """Notes a message whose keys are right, and gives the log's words for it. Called under the lock."""
        if do == "open":
            return self._note_place(message["what"], message["owner"])
        self._need("shut_down")
        self._stopping = True
        return "shut down"

    def _need(self, what: str) -> None:
        if what not in self._can():
            raise ValueError(CANNOT)

    def _note_place(self, what: Any, owner: Any) -> str:
        if not isinstance(what, str) or what not in PLACES or not isinstance(owner, str) or what == "screenshots" and owner != CORE:
            raise ValueError(NOT_UNDERSTOOD)
        self._need(what)
        try:
            self._host.settings_file(owner)  # has exactly the core and the host's plugins; asked before `owner` is part of any path
        except KeyError:
            raise ValueError(f"There is no plugin {owner!r}.") from None
        if (what, owner) not in self._to_open:
            self._to_open.append((what, owner))
        return f"open {PLACES[what]} of {owner}"

    def _can(self) -> list[str]:
        return [] if self._host is None else ["configure", "logs", "shut_down"]

    def view(self, here: bool) -> dict[str, Any]:
        """The view's `controls`. For a page on another computer it offers nothing and holds no path of this one."""
        with self._lock:
            now = self._clock()
            self._told = [told for told in self._told if now < told[2]]
            return {"here": here, "can": self._can() if here else [], "started_with": self._started_with, "version": leafpeek.__version__,
                    "report": ISSUES, "captures_in": None, "capture": None,
                    "told": [{"text": text, "tone": tone} for text, tone, _ in self._told] if here else [], "stopping": self._stopping}

    # on the program's loop

    def step(self) -> None:
        """Does what was asked since the last step. Never raises: nothing asked on a page may end the program."""
        with self._lock:
            to_open, self._to_open = self._to_open, []
        for what, owner in to_open:
            self._open(what, owner)

    def _open(self, what: str, owner: str) -> None:
        try:
            target = self._targets.where(what, owner)
            if isinstance(target, str):  # a sentence saying where the thing is
                self._tell(target, "info")
            else:
                (self._opener or desktop.open)(target, lambda text: self._tell(text, "warning"))
        except Exception:
            log.exception("opening %s of %s failed", PLACES[what], owner)
            self._tell(NOT_OPENED, "warning")

    def _tell(self, text: str, tone: str) -> None:
        """From any thread: the opener reports from one of its own."""
        with self._lock:
            self._told = [told for told in self._told if told[0] != text] + [(text, tone, self._clock() + TOLD)]
