"""What `leafpeek run` keeps by itself: recordings of some moments, and pictures of reading that fails."""

from __future__ import annotations

import logging
import math
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

from leafpeek.engine.analysis import NOT_NEEDED, ReadArea
from leafpeek.engine.inputs import Observation
from leafpeek.engine.loop import Engine
from leafpeek.engine.state import Event
from leafpeek.frames import data, debug, keeping
from leafpeek.frames.clips import Clips, capture_state

log = logging.getLogger("leafpeek")
UNREAD = 5  # seconds for which the level must be unreadable; the mouse pointer can rest on it for a while
APART = 600  # seconds between two recordings of an unreadable level
CAPTURE_SHOWN = 5  # seconds for which the overlay says what the Capture button did
MESSAGES_APART = 60  # seconds between two pictures of the message area
FAILING, PICTURES_APART = 5, 60  # seconds for which reading must fail before a debug picture is saved, and between two pictures of the same failure


class Moments:
    """Notices what is worth a recording."""

    def __init__(self) -> None:
        self._since: float | None = None  # since when the level cannot be read
        self._told = False
        self._last = -math.inf  # when one was last found

    def of(self, events: list[Event], areas, now: float) -> list[str]:
        found = [e.kind.replace("_", "-") for e in events if e.kind in ("level_up", "died")]
        badge, exp = areas.get("level_badge"), areas.get("exp_text")
        if badge is None or exp is None or exp.reason:  # the status bar is away or covered, which says nothing about the level
            self._since = None
        elif not badge.reason:
            self._since, self._told = None, False
        else:
            self._since = now if self._since is None else self._since
            if not self._told and now - self._since >= UNREAD and now - self._last >= APART:
                self._told, self._last = True, now
                found.append("new-level-digit")
        return found


class Failures:
    """Notices when something could not be read for several seconds without a break. The time in which a panel is closed is left out."""

    def __init__(self) -> None:
        self._since: dict[str, float] = {}  # when it began to fail; it has not been read since, but it can have been closed
        self._closed: dict[str, float] = {}  # of those, the panels that are closed now, and since when
        self._left_out: dict[str, float] = {}  # for how many seconds each of those was closed before, which do not count
        self._saved: dict[str, float] = {}

    def of(self, areas: Mapping[str, ReadArea] | None, now: float) -> dict[str, str]:
        """What fails now and why, if that is worth a picture. `areas` is None when there is no picture of the game, or none that may be
        saved: one from before play, or from before the window's first status bar. What fails then would count as saved without a picture."""
        if areas is None:
            self._since, self._closed, self._left_out = {}, {}, {}
            return {}
        # What nobody needs was not read, which is no failure, and it ends the time of an earlier one: it counts as nothing wrong
        reasons = {name: "" if area.reason == NOT_NEEDED else area.reason for name, area in areas.items()} | {"status_bar": "" if "exp_text" in areas else "not found"}
        failed = {name: reason for name, reason in reasons.items() if reason and reason not in ("ambiguous", "off_screen")}  # some names can never be read for sure, and the player can move windows over the edge
        for name in self._since:
            if name in reasons:
                self._left_out[name] = self._left_out.get(name, 0.0) + now - self._closed.pop(name, now)
            elif "exp_text" in areas:  # the status bar is there, so the panel is closed
                self._closed.setdefault(name, now)
        # What has no place in this picture, because the status bar is away, keeps its time: it has not been read since.
        self._since = {name: since for name, since in self._since.items() if reasons.get(name, "away")}
        self._left_out = {name: seconds for name, seconds in self._left_out.items() if name in self._since}
        for name in failed:
            since, saved = self._since.setdefault(name, now), self._saved.get(name, -math.inf)
            if now - since - self._left_out.get(name, 0.0) >= FAILING and saved < since and now - saved >= PICTURES_APART:
                self._saved.update(dict.fromkeys(failed, now))
                return failed
        return {}


def save_picture(seen: Observation, failed: Mapping[str, str], area: ReadArea | None = None, said: str = "",
                 kept: Callable[[], int] | None = None) -> threading.Thread:
    """Saves a debug picture, of the whole game or of one area, on a thread of its own, since writing takes longer than the overlay may wait,
    and then keeps at most `kept()` debug pictures (`debug_pictures_kept`; its default when None). Returns the thread.
    The core's log names it and what failed: `said` when given, since `failed` may hold text read from the game, which no log may keep."""
    folder = data.data_folder() / "debug"  # worked out here, not on the thread, so that it cannot change under it

    def save() -> None:
        path = None
        try:
            path = debug.save(seen, failed, folder) if area is None else debug.save_area(seen, area, failed, folder)
            log.info("a debug picture was saved: %s (%s)", path.name, said or ", ".join(f"{name} {reason}" for name, reason in failed.items()))
        except Exception:  # a full disk must not end the program
            log.exception("a debug picture could not be saved")
        if path is not None:  # outside the try above, and only once the picture is saved
            try:
                keeping.debug_pictures(folder, keeping.current(kept, "debug_pictures_kept"), just=path.stem)
            except Exception:
                log.exception("the debug picture limit could not be applied")

    thread = threading.Thread(target=save, name="leafpeek debug picture")
    thread.start()
    return thread


class Watcher:
    def __init__(self, engine: Engine, clips: Clips, record: bool = False, settings: Callable[[], Mapping[str, Any]] = dict) -> None:
        """With `record`, everything is recorded. `settings` gives the core's settings, read at each step: moments are recorded only
        while `record_moments` is true, and debug pictures saved only while `debug_pictures` is (a missing one counts as true)."""
        self._engine, self._clips, self._record, self._settings = engine, clips, record, settings
        self._pictures = True
        self._events = engine.subscribe(("new_item", "item_not_in_table", "level_up", "died"))
        self._moments, self._failures = Moments(), Failures()
        self._message_saved = -math.inf  # when the message area was last saved

    @property
    def notice(self) -> tuple[str, str]:
        """What the overlay shows of what is saved, and its tone: a capture saved, or a recording being saved, is `info`; a save
        that failed is `bad`. Empty text when there is nothing to show."""
        told, at = self._clips.captured
        if told and time.monotonic() - at < CAPTURE_SHOWN:  # "saved …" or "saving …", or what went wrong (leafpeek/frames/clips.py)
            return told, "bad" if capture_state(told) == "failed" else "info"
        if self._clips.saving:
            return f"saving {self._clips.saving}", "info"
        return (self._clips.failed, "bad") if self._clips.failed else ("", "info")

    def step(self) -> None:
        now, looked, new = time.monotonic(), self._engine.state._looked, self._events.poll()  # `_looked` once, so that all of it is of one picture
        areas = looked.areas
        settings = self._settings()
        self._pictures = settings.get("debug_pictures", True) is not False
        moments = settings.get("record_moments", True) is not False
        for event in new:
            if event.kind == "new_item" and event.data["seen_in"] == "message" and event.data["item"].endswith("..."):
                self._picture({"item": event.data["item"]})  # the monsters in it help to find out what dropped
            elif event.kind == "item_not_in_table":
                self._messages(now, {"item_not_in_table": event.data["item"]}, force=True)
        unread = self._engine.state.snapshot().get("gain_unread")
        if unread is not None and unread.visible and unread.value:
            self._messages(now, {"gain_unread": ", ".join(map(str, unread.value))}, said=f"gain_unread: {len(unread.value)} lines could not be read")
        if self._record and not (self._clips.saving or self._clips.failed):
            self._clips.save("run", until_closed=True)
        for what in self._moments.of(new, areas, now):  # asked even when nothing is recorded, so that it knows what was seen
            if moments:
                self._clips.save(what)
        seen = self._clips.latest
        shown = seen is not None and seen.pixels is not None and looked.played and not looked.before_play
        if failed := self._failures.of(areas if shown else None, now):
            self._picture(failed)

    def _messages(self, now: float, failed: Mapping[str, str], force: bool = False, said: str = "") -> None:
        """A picture of the message area alone: an item the table does not have (always), or a line that could not be read (at most once a
        minute, since on busy backgrounds about one item line in ten cannot be read)."""
        area, seen = self._engine.state.areas().get("gain_lines"), self._clips.latest_in_play
        if not self._pictures or area is None or seen is None or not force and now - self._message_saved < MESSAGES_APART:
            return
        self._message_saved = now
        save_picture(seen, failed, area, said, kept=self._kept)

    def _picture(self, failed: Mapping[str, str]) -> None:
        """Of the newest picture that was read and shows play: the newest of all can be the first of the login."""
        if self._pictures and (seen := self._clips.latest_in_play) is not None:
            save_picture(seen, failed, kept=self._kept)

    def _kept(self) -> int:
        """The current `debug_pictures_kept`, asked after each debug picture."""
        return self._settings().get("debug_pictures_kept", keeping.default("debug_pictures_kept"))
