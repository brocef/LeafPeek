"""The engine that programs embed (design sections 6.1 and 12.2)."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

from leafpeek.builtin import descriptions, gain_messages, inventory, minimap, player_shop, shop, status_bar
from leafpeek.engine.analysis import ReadArea, analyse, panels_by_name
from leafpeek.engine.glyphs import choose_set
from leafpeek.engine.helping import Running
from leafpeek.engine.inputs import FrameInput, LocalCapture, Observation
from leafpeek.engine.learning import Learner
from leafpeek.engine.state import Accepted, Event, GameState
from leafpeek.engine.subscriptions import Subscription, Subscriptions
from leafpeek.extend import Extension
from leafpeek.helpers import Helper
from leafpeek.platform.base import CaptureReason
from leafpeek.tables.seen import SeenItems

log = logging.getLogger("leafpeek")
BUILT_IN_EXTENSIONS = (status_bar.EXTENSION, gain_messages.EXTENSION, shop.EXTENSION, player_shop.EXTENSION, inventory.EXTENSION, descriptions.EXTENSION,
                       minimap.EXTENSION)
FAILING = 3.0  # seconds without pictures, for no visible reason, before saying so


class StateView:
    """The current values, for any thread."""

    def __init__(self) -> None:
        self._values: Mapping[str, Accepted] = MappingProxyType({})
        self._areas: Mapping[str, ReadArea] = MappingProxyType({})
        self.picture: tuple[int, int] | None = None  # the width and height of the last picture

    def snapshot(self) -> Mapping[str, Accepted]:
        return self._values

    def areas(self) -> Mapping[str, ReadArea]:
        """Where each reader looked in the last picture. Empty when there was none."""
        return self._areas


class Engine:
    def __init__(self, frames: FrameInput | None = None, extensions: Iterable[Extension] = (),
                 helpers: Iterable[str | type[Helper]] = (), learn: str | Path | None = None, browser: bool = False,
                 font_set: str = "auto") -> None:
        """`learn` is a folder for the new items that are seen, which are then recognised. Without it, nothing is learned or written.
        `browser` says that the pictures come through a browser's screen sharing (`leafpeek.extend.from_browser`). `font_set` is the
        core's setting: `auto` reads with the letters of the computer the pictures come from, or forces `crossover` or `windows`."""
        self._browser, self._font_set = browser, font_set
        self.state = StateView()
        self._frames = frames or LocalCapture()
        self._extensions = [*BUILT_IN_EXTENSIONS, *extensions]
        panels_by_name(self._extensions)  # refuses two panels with one name now, not at the first picture
        self._game = GameState(self._extensions)
        self._helpers = Running(self._game, helpers)
        self._learner: Learner | None = None
        self._learning_failed = False
        if learn is not None:
            try:
                self._learner = Learner(SeenItems(Path(learn)))
            except OSError:  # the file is left as it is
                log.exception("new items cannot be learned, since those learned before cannot be read")
        self._subscriptions = Subscriptions()
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run, name="leafpeek engine", daemon=True)
        self._error = ""
        self._failing: float | None = None  # since when
        self._explained = False

    def start(self) -> None:
        """Runs in the background and returns at once. Raises an error when something the input needs is missing."""
        if self._thread.ident is not None or self._stopped.is_set():
            raise RuntimeError("an engine runs only once; make a new one")
        self._frames.open()
        self._thread.start()

    def wait(self, seconds: float | None = None) -> bool:
        """Waits for the end of a recording; whether it was reached."""
        self._thread.join(seconds)
        return not self._thread.is_alive()

    def stop(self) -> None:
        self._stopped.set()
        self._frames.close()
        if self._thread.is_alive():
            self._thread.join(0.8)
        self._subscriptions.close(0.8)

    def subscribe(self, kinds: Iterable[str]) -> Subscription:
        """Events to fetch with `poll()`, on the program's own thread."""
        return self._subscriptions.subscribe(kinds)

    def on(self, kind: str, function: Callable[[Event], object] | None = None) -> Callable:
        """Calls a function with each event of a kind, on a thread of its own. Also works as a decorator."""
        if function is None:
            return lambda f: self.on(kind, f)
        self._subscriptions.on(kind, function)
        return function

    def font_set(self) -> str:
        """The font set the pictures are read with now (design section 9)."""
        return choose_set(self._font_set, self._frames.pictures_from)

    def process(self, seen: Observation, font_set: str | None = None) -> list[Event]:
        """The events of one observation, after passing them on. `start()` does this for every observation. `font_set` says which
        letters to read it with, for a program that follows pictures from another input (`leafpeek events`); by default the
        engine's own (`font_set()`)."""
        areas: dict[str, ReadArea] = {}
        new: list[dict] = []
        if seen.pixels is None:
            events = self._game.no_picture(seen.time, seen.reason)
        else:
            readings_seen = analyse(seen.pixels, self._extensions, areas, self._browser, font_set or self.font_set())
            readings, new = self._learn(lambda learner: learner.complete(seen.pixels, readings_seen, areas)) or (readings_seen, [])
            events = self._game.observe(seen.time, seen.window, readings)
        events += self._explain(seen)
        events += self._helpers.run(seen.time, events)
        new += self._learn(lambda learner: learner.gained(events)) or []
        self._learn(lambda learner: learner.seen.save())
        events += [self._game.make("new_item", seen.time, False, item) for item in new]
        self.state._values, self.state._areas = self._game.snapshot(), MappingProxyType(areas)
        if seen.pixels is not None:
            self.state.picture = (seen.pixels.shape[1], seen.pixels.shape[0])
        self._subscriptions.publish(events)
        return events

    def _learn(self, step: Callable[[Learner], Any]) -> Any:
        """What a step of learning answers, or None when nothing is learned. An error, such as a full disk, must not stop the reading."""
        if self._learner is None:
            return None
        try:
            return step(self._learner)
        except Exception:
            if not self._learning_failed:
                log.exception("new items could not be learned")
            self._learning_failed = True
            return None

    def _explain(self, seen: Observation) -> list[Event]:
        """Says once why there are no pictures of a window that could be seen. On Mac, only one program at a time can take them."""
        if seen.reason not in (CaptureReason.TIMED_OUT, CaptureReason.FAILED):
            self._failing, self._explained = None, False
            return []
        self._failing = seen.time if self._failing is None else self._failing
        if self._explained or seen.time - self._failing < FAILING:
            return []
        self._explained = True
        return self._game.report(seen.time, "No pictures of the game are arriving. Perhaps another program, such as a second LeafPeek, "
                                            "is taking pictures of it; only one can at a time.")

    def _run(self) -> None:
        last = 0.0
        while not self._stopped.is_set():
            try:
                seen = self._frames.next(self._stopped)
                if seen is None or self._stopped.is_set():  # stopping ends a waiting capture with a failure that means nothing
                    return
                last = seen.time
                self.process(seen)
                self._error = ""
            except Exception as error:  # one bad picture must not end the engine
                text = f"{type(error).__name__}: {error}"
                if text != self._error:  # say it once, not four times a second
                    log.exception("the engine could not handle a picture")
                    self._subscriptions.publish(self._game.report(last, text))
                self._error = text
                self._stopped.wait(0.1)
