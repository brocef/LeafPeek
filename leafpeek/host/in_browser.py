"""LeafPeek's reader in a web page (docs/displays.md, "LeafPeek's reader in a page of your own"): what the worker in web/library/src/reader/ calls.

Everything goes in and out as plain values and JSON text, so that nothing of Python has to be freed by the page. It runs the same in regular Python."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import cv2
import numpy as np

from leafpeek.engine.inputs import PushInput, system_of
from leafpeek.host import early, logs, showable
from leafpeek.host.driven import DrivenHost
from leafpeek.host.host import RATE_SETTING


# The number of what lies in `folder` once a browser keeps it (web/library/src/reader/keeping.ts). A LeafPeek that finds a higher one than its own changes nothing there. Raise it when an older
# LeafPeek could no longer read what this one writes, in the host or in a plugin that comes with it. Something added that an older one passes over does not count.
KEPT_FORMAT = 1

log = logging.getLogger("leafpeek")


class ToConsole(logs.ToStandardError):
    """Every line of the core, from information up, for a browser's console: `say` gets the name of the console's function and the line. It counts
    as printing on standard error, so that LeafPeek prints none of them a second time (`logs.attach`)."""

    def __init__(self, say: Callable[[str, str], object]) -> None:
        super().__init__()
        self.setLevel(logging.INFO)
        self.setFormatter(logs.Lines())
        self._say = say

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._say("error" if record.levelno >= logging.ERROR else "warn" if record.levelno >= logging.WARNING else "log", self.format(record))
        except Exception:
            self.handleError(record)


class BrowserReader:
    """The host with LeafPeek's plugins, one step at a time. Each step answers as JSON text: `view`, the new view as JSON text of its own, or null
    when nothing changed; `refused`, why a picture was not taken, or null; `error`, with which reading it ended, or null; and `per_second`, the most
    pictures a second that the player wants now."""

    def __init__(self, folder: str, say: Callable[[str, str], object], checking: bool = False) -> None:
        """Everything it writes goes in `folder`. No plugin has started before the first step, and with `checking` none does before `begin`."""
        self._console = ToConsole(say)
        logging.getLogger().addHandler(self._console)
        early.hold(echo=False)  # what is logged while the host is made reaches its log too
        self._frames = PushInput()  # none ever waits: each is read by the call that brings it
        self.host = DrivenHost(self._frames, folder, browser=True, checking=checking, reads=())
        self.host.start()
        self._last: np.ndarray | None = None  # the share's last picture, for while its window does not change
        self._read_well = False  # the last step that read it ended without an error
        self._told = ""

    def shared_from(self, browser: str, surface: str | None = None) -> None:
        """A share begins. `browser` is what the page says of its browser, ending with its system, whose letters the game then has. `surface`
        is the kind of share in the browser's word (`PushInput.surface`)."""
        self._last, self._frames.pictures_from, self._frames.surface = None, system_of(browser), surface

    def picture(self, pixels: Any, width: int, height: int) -> str:
        """A step with a new picture: its red, green, blue and alpha bytes, row by row."""
        self._last = None
        try:
            self._last = self._frames.submit(cv2.cvtColor(np.frombuffer(pixels, np.uint8).reshape(height, width, 4), cv2.COLOR_RGBA2BGR))
        except ValueError as error:
            self.host.step()
            return self._news(refused=f"LeafPeek did not take a picture of {width} × {height}: {error}")
        return self._read()

    def again(self) -> str:
        """A step for a window that did not change: its last picture still holds. Without one, a step alone."""
        if self._last is None:
            return self.step()
        self._frames.submit(self._last, again=True)
        return self._read()

    def share_over(self) -> None:
        """The last picture is forgotten. The values stand, and grow old."""
        self._last = None

    def step(self) -> str:
        """A step without a picture: messages, ages, notices. When none came for some seconds, the host now says that they stopped."""
        self.host.step()
        return self._news()

    def handle(self) -> str:
        """What was sent is handled at once, without looking for a picture: after a long reading that would find none, though the share goes on."""
        self.host.step(look=False)
        return self._news()

    def begin(self) -> str:
        """Ends the checking: the plugins start now. ValueError when it is not checking, or no longer."""
        self.host.begin()
        return self.handle()

    def _read(self) -> str:
        """The step that reads the picture just handed over. The engine catches an error in it and logs it, and goes on with the next picture."""
        self._read_well = False
        self.host.step()
        error = self.host.engine._error or None
        self._read_well = error is None
        return self._news(error=error)

    def showable(self) -> str:
        """Which parts of the last picture may be shown to somebody else, as JSON text: `shown` and `hidden`, lists of places in its own pixels (x, y, width, height), and `cover`, the red, green
        and blue of what is covered (`leafpeek.host.showable`). Null when there is no picture, when the step that read it ended with an error, or when it cannot be said."""
        if self._last is None or not self._read_well:
            return "null"
        try:
            found = showable.showable(self._last, self.host.engine._letters or self.host.engine.font_set())
        except Exception:  # then nothing is known of the picture, and nobody gets it
            log.exception("LeafPeek could not tell which parts of the picture may be shown")
            return "null"
        return "null" if found is None else json.dumps({"shown": found.shown, "hidden": found.hidden, "cover": showable.COVER[::-1]})

    def _news(self, refused: str | None = None, error: str | None = None) -> str:
        view = json.dumps(self.host.view(), ensure_ascii=False, allow_nan=False)
        new, self._told = view != self._told, view
        return json.dumps({"view": view if new else None, "refused": refused, "error": error, "per_second": self.host.core_settings[RATE_SETTING]})

    def send(self, message: str) -> str:
        """What was clicked or typed on the page. The answer as JSON text: null, or why the host refused it. What it does shows after `handle()`, or the next step."""
        try:
            self.host.send(json.loads(message))
        except ValueError as error:
            return json.dumps(str(error))
        return "null"

    def hand(self, plugin: str, data: str) -> bool:
        """What the page hands a plugin to show (`DrivenHost.hand`). It shows after `handle()`, or the next step."""
        return self.host.hand(plugin, data)

    def close(self) -> None:
        """Each plugin saves, and nothing goes to the console any more."""
        self.host.stop()
        logging.getLogger().removeHandler(self._console)
