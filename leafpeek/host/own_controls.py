"""LeafPeek's own controls on its web page (docs/displays.md, "LeafPeek's own controls"): capturing the game's picture, opening
its captures, settings files and logs, and shutting it down.

They belong to the program (`leafpeek run`, `leafpeek browser-app`) and not to the `Host`, so a host inside another program has none of
them. The page's server hands each `control` message to `ask`, on a thread of the server's, with whether the connection came from this
computer. `ask` checks it and only notes what was asked; the program's own loop does it at its next `step`. A refusal is a ValueError
with the sentence to answer.

A message never names a path: the place is looked up here (`Targets`), as the overlay's settings window does. Nothing here touches the
game.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

import leafpeek
from leafpeek import desktop
from leafpeek.frames import keeping
from leafpeek.frames.clips import Clips, capture_state
from leafpeek.host import logs
from leafpeek.host.overlay_settings import MOST_DELAY
from leafpeek.host.targets import ISSUES, Targets

log = logging.getLogger("leafpeek")
Opener = Callable[[desktop.Target, Callable[[str], object]], object]

ELSEWHERE = "Only a page on the computer that runs LeafPeek can do this."
CANNOT = "This LeafPeek cannot do that."
NOT_UNDERSTOOD = "Not a message LeafPeek understands."
STOPPING = "LeafPeek is shutting down."
BUSY = "A capture is already under way."
NONE_WAITING = "No capture is waiting."
NOT_OPENED = "A place could not be opened; LeafPeek's log says why."
NOT_CAPTURED = "The picture could not be captured; LeafPeek's log says why."
CAPTURING = "saving the picture"  # while a capture is due, until `Clips` names it

CORE = "core"
TOLD = 10.0  # seconds for which the view holds what opening a place reported
KEYS = {"capture": {"type", "do", "delay"}, "cancel_capture": {"type", "do"}, "open": {"type", "do", "what", "owner"},
        "shut_down": {"type", "do"}}  # each message's keys, all of them and no others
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
        self._clips: Clips | None = None
        self._due: float | None = None  # when the capture that waits is taken
        self._wait = 0  # the seconds it was asked to wait, and after it the last ones asked for, which the page's field begins with
        self._taking = False  # `step` is handing a capture to `Clips`
        self._over: float | None = None  # when the capture was asked for that is no longer told of: a later one was asked on the page
        self._failed = ""  # why the last capture asked on the page came to nothing, when `Clips` could not say it
        self._stopping = False

    def attach(self, host: Any, targets: Targets, clips: Clips | None = None, opener: Opener | None = None) -> None:
        """Gives it what it works on, before the page's server starts. Without `clips`, the pictures are not at hand: neither Capture
        nor View screenshots is offered. `opener` opens a place (default: `desktop.open`)."""
        self._host, self._targets, self._clips, self._opener = host, targets, clips, opener

    @property
    def stopping(self) -> bool:
        """Whether LeafPeek is ending, whoever asked for it."""
        return self._stopping

    def stop(self) -> None:
        """The program is ending: from now on nothing is taken. The program calls it before `Host.stop`, which still handles every
        message taken until then."""
        with self._lock:
            self._end()

    def _end(self) -> None:
        self._stopping, self._due = True, None  # a capture still counted down is not taken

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
        if do == "capture":
            return self._note_capture(message["delay"])
        if do == "cancel_capture":
            self._need("capture")
            if self._due is None:
                raise ValueError(NONE_WAITING)
            self._due = None
            return "cancel the capture"
        self._need("shut_down")
        self._end()
        return "shut down"

    def _need(self, what: str) -> None:
        if what not in self._can():
            raise ValueError(CANNOT)

    def _note_capture(self, delay: Any) -> str:
        if type(delay) is not int or not 0 <= delay <= MOST_DELAY:  # the overlay's own limits, so that they are written once
            raise ValueError(NOT_UNDERSTOOD)
        self._need("capture")
        if self._due is not None or self._taking or capture_state(self._last_told()) == "saving":
            raise ValueError(BUSY)
        self._due, self._wait = self._clock() + delay, delay
        self._over, self._failed = self._clips.captured[1], ""  # what the one before did is not told again, even if this one is cancelled
        return f"capture in {delay} seconds" if delay else "capture"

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
        if self._host is None:
            return []
        return [*(["capture", "screenshots"] if self._clips is not None else []), "configure", "logs", "shut_down"]

    def _last_told(self) -> str:
        """What the last capture did, the overlay's own included; "" once a later one was asked for on the page. A capture is known by
        when it was asked for, which stays the same while it is written."""
        text, asked = self._clips.captured
        return "" if asked == self._over else text

    def _capture_now(self) -> dict[str, Any] | None:
        """How the capture that waits or was last asked for goes, the overlay's own included. A cancelled one leaves nothing to tell."""
        if self._clips is None:
            return None
        if self._due is not None and (left := self._due - self._clock()) > 0:
            return {"state": "counting", "left": min(self._wait, math.ceil(left))}  # a sum of two floats can be a hair too large
        if self._due is not None or self._taking:
            return {"state": "saving", "text": CAPTURING}
        if told := self._last_told():
            return {"state": capture_state(told), "text": told}
        return {"state": "failed", "text": self._failed} if self._failed else None

    def view(self, here: bool) -> dict[str, Any]:
        """The view's `controls`. For a page on another computer it offers nothing and holds no path of this one."""
        with self._lock:
            now = self._clock()
            self._told = [told for told in self._told if now < told[2]]
            return {"here": here, "can": self._can() if here else [], "started_with": self._started_with, "version": leafpeek.__version__,
                    "report": ISSUES,
                    "captures_in": logs.shown(self._host.folder / "recordings") if here and self._clips is not None else None,
                    "capture": self._capture_now() if here else None,
                    "wait": {"last": self._wait, "most": MOST_DELAY} if here and self._clips is not None else None,
                    "told": [{"text": text, "tone": tone} for text, tone, _ in self._told] if here else [], "stopping": self._stopping}

    # on the program's loop

    def step(self) -> None:
        """Does what was asked since the last step. Never raises: nothing asked on a page may end the program."""
        with self._lock:
            to_open, self._to_open = self._to_open, []
            if self._due is not None and self._clock() >= self._due:
                self._due, self._taking = None, True
        if self._taking:  # changed only here, on the loop's own thread
            self._capture()
        for what, owner in to_open:
            self._open(what, owner)

    def _capture(self) -> None:
        failed = ""
        try:
            self._clips.capture(keeping.PAGE_CAPTURE_NOTE)
        except Exception:
            log.exception("a capture asked on the web page failed")
            failed = NOT_CAPTURED
        with self._lock:
            self._taking = False
            if failed:  # `Clips` may still tell of the capture before, or say for ever that this one is being saved
                self._over, self._failed = self._clips.captured[1], failed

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
