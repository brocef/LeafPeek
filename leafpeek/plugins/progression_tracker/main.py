"""Tracks EXP, mesos and items in sessions, which the player starts, pauses and ends."""

from __future__ import annotations

import json
import math
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from leafpeek.helpers.rates import RateTracker
from leafpeek.plugin import Button, Event, Plugin, Row, State, Value, set_aside

SAVE_EVERY = 10  # seconds
LATE = 2  # seconds for which events from before the click on End may still arrive
RED = "#ff5050"
# EXP is counted from the EXP and its percentage, without the level (design 7.2). While the level is not read, the EXP still
# waits at times: below 0.5% at the start of a stint or after a level-up, and while a change is held or the character is
# checked. The panel says so once the EXP has read without being counted for WAIT seconds, since the mouse pointer can rest
# on the level for a moment. The EXP may go unread for EXP_GAP seconds meanwhile.
WAIT, EXP_GAP = 5, 1  # seconds
LEVEL_AREA, EXP_AREA = "level_badge", "exp_text"  # the readers' names (status_bar.Level and status_bar.Exp), as in state.areas
WAITS = "EXP waits: level not read"  # it is counted, in one lump if need be, once it can be told again


def duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    return f"{minutes // 60} h {minutes % 60:02} min" if minutes >= 60 else f"{minutes} min {int(seconds % 60):02} s"


class Session:
    """What was gained while it ran. Times are the host's, as in `event.time`."""

    def __init__(self) -> None:
        self.started = datetime.now().astimezone().isoformat(timespec="seconds")
        self.seconds = 0.0  # before the last time it was resumed
        self.net = self.mesos = 0  # EXP gained less lost; a misread that is corrected later adds nothing
        self.lost = 0  # EXP lost in deaths
        self._fall: tuple[float | None, int] = (None, 0)  # when the EXP last fell, and by how much
        self.items: Counter[str] = Counter()
        self.ids: dict[str, int] = {}  # the game's IDs (docs/game-data.md)
        self.exp_rate, self.meso_rate = RateTracker(), RateTracker()
        self.running_since: float | None = None
        self._resumed_at: float | None = None
        self._paused_at: float | None = None
        self._away_since: float | None = None  # when the game was closed or minimised
        # The accepted EXP when it was resumed, if it was not up to date, until it is known from when the next gain counts
        self._old_exp: Value | None = None

    @property
    def exp(self) -> int:
        return self.net + self.lost

    def _leave_out(self, start: float, end: float) -> None:
        for rate in (self.exp_rate, self.meso_rate):
            rate.skip(start, end)

    def resume(self, now: float, old_exp: Value | None = None) -> None:
        """`old_exp`: the accepted EXP when it is not up to date. The next gain is counted from it, so it began before the click."""
        if self._paused_at is not None:
            self._leave_out(self._paused_at, now)
        self.running_since, self._resumed_at, self._paused_at, self._old_exp = now, now, None, old_exp

    def pause(self, now: float) -> None:
        if self.running_since is not None:
            self.seconds = self.length(now)
            if self._away_since is not None:
                self._leave_out(max(self._away_since, self.running_since), now)
            self.running_since, self._paused_at = None, now

    def length(self, now: float) -> float:
        if self.running_since is None:
            return self.seconds
        end = now if self._away_since is None else max(self._away_since, self.running_since)
        return self.seconds + end - self.running_since

    def _follow_the_game(self, event: Event) -> None:
        """Time without the game does not count."""
        if event.kind in ("capture_paused", "game_window_lost"):
            self._away_since = event.time if self._away_since is None else self._away_since
        elif event.kind in ("capture_resumed", "game_window_found") and self._away_since is not None:
            if self.running_since is not None:
                start = max(self._away_since, self.running_since)
                self.seconds -= event.time - start
                self._leave_out(start, event.time)
            self._away_since = None

    def exp_read(self, exp: Value) -> None:
        """The accepted EXP at each drawing. When the old one was read again unchanged, nothing was gained before that reading, so
        the next gain counts. A different EXP says nothing yet: the event of its gain can still be on its way."""
        if self._old_exp is not None and exp.value == self._old_exp.value and exp.read_at > self._old_exp.read_at:
            self._old_exp = None

    def _from_old_exp(self, event: Event) -> bool:
        """Whether this is the gain counted from the old EXP. Only the first one is. A new stint starts from an EXP of its own."""
        if self._old_exp is None or event.kind not in ("exp_progress", "stint_started") or event.time <= self._old_exp.read_at:
            return False
        self._old_exp = None
        return True

    def add(self, event: Event) -> None:
        d = event.data
        self._follow_the_game(event)
        from_old_exp = self._from_old_exp(event)  # also for an event from before the click: the next gain is counted from its EXP
        if self._resumed_at is None or event.time < self._resumed_at or self.running_since is None and event.time > self._paused_at:
            return  # events can arrive a moment after the button was clicked
        before = self.exp
        if event.kind == "exp_progress":
            if d["amount"] is None or from_old_exp:  # the second was partly gained before the session was resumed
                return
            self.net += d["amount"]
            if d["amount"] < 0:
                self._fall = event.time, -d["amount"]
                self.exp_rate.add(event.time, 0)  # starts the clock, so that what a death gives back below is not taken for a gain
        elif event.kind in ("died", "death_updated"):
            if self._fall[0] == event.time:  # the fall that was counted just now, from the same picture, was this death's
                self.lost += self._fall[1]
                self._fall = None, 0
        elif event.kind == "mesos_gained":
            self.mesos += d["amount"]
            self.meso_rate.add(event.time, d["amount"])
        elif event.kind == "item_gained":
            self.items[d["item"]] += d["count"]
            if d["id"] is not None:
                self.ids[d["item"]] = d["id"]
        if self.exp != before:
            self.exp_rate.add(event.time, self.exp - before)

    def to_json(self, now: float) -> dict:
        # At least 0: the time away from the game is taken off with the event's own time, while Pause uses the time of the
        # last drawing, which can be a moment earlier, so a healthy session can measure a little less than nothing.
        return {"started": self.started, "seconds": max(0, round(self.length(now))), "exp": self.exp, "exp_lost": self.lost, "mesos": self.mesos,
                "items": [{"name": name, "game_id": self.ids.get(name), "count": count} for name, count in self.items.most_common()]}

    @classmethod
    def of_json(cls, saved: dict) -> Session:
        """A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between."""
        _check(saved)
        session = cls()
        session.started, session.seconds, session.mesos = saved["started"], max(0, saved["seconds"]), saved["mesos"]
        session.net, session.lost = saved["exp"] - saved["exp_lost"], saved["exp_lost"]
        session.items = Counter({i["name"]: i["count"] for i in saved["items"]})
        # Sessions saved before the game's IDs were used kept meowdb's numbers under "id"; those are left out.
        session.ids = {i["name"]: i["game_id"] for i in saved["items"] if i.get("game_id") is not None}
        return session


def _whole(value: object) -> bool:
    return type(value) is int  # not True or False, which Python counts as 1 and 0


def _check(saved: object) -> None:
    """Raises ValueError, naming the first wrong value, unless a kept session holds only values of the right kind, so that
    one that cannot be used is refused when it is read rather than failing at a later drawing. A negative number of seconds
    is allowed: sessions saved before `to_json` kept it at 0 could have one."""
    if not isinstance(saved, dict):
        raise ValueError("it is not a list of names and values")
    if not isinstance(saved.get("started"), str):
        raise ValueError("its started must be text")
    seconds = saved.get("seconds")
    try:
        finite = type(seconds) in (int, float) and math.isfinite(float(seconds))
    except OverflowError:  # a whole number too large for a float
        finite = False
    if not finite:
        raise ValueError("its seconds must be a number")
    for name in ("exp", "exp_lost", "mesos"):
        if not _whole(saved.get(name)):
            raise ValueError(f"its {name} must be a whole number")
    items = saved.get("items")
    if not isinstance(items, list):
        raise ValueError("its items must be a list")
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not _whole(item.get("count")):
            raise ValueError("each of its items must have a name and a whole number")
        if item.get("game_id") is not None and not _whole(item["game_id"]):
            raise ValueError("an item's game_id must be a whole number")


class Tracker:
    def __init__(self) -> None:
        self.session: Session | None = None
        self.ended = True
        self.folder: Path | None = None
        self.now = time.monotonic()
        self._old_exp: Value | None = None  # the accepted EXP at the last drawing, if it was not up to date
        self._saved_at = 0.0
        self._write_at: float | None = None  # when an ended session is added to the file
        self.notice = ""
        self._keeps = True  # False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be written over
        self._unread: tuple[float, float | None] | None = None  # since when the level is not read, and the accepted EXP's read_at then
        self._exp_read: float | None = None  # the last drawing at which the EXP read

    def open(self, folder: Path) -> None:
        self.folder = folder
        try:
            data = (folder / "current.json").read_bytes()
        except FileNotFoundError:  # there is none
            return
        except OSError as error:  # there, but it cannot be opened (no permission, say): what it holds is not known
            self._keeps = False
            self.notice = f"the kept session could not be opened ({error.strerror or error}); it is not written over this run"
            return
        try:
            self.session, self.ended = Session.of_json(json.loads(data.decode("utf-8"))), False
            self.notice = "kept from before; click Resume to go on"
        except (ValueError, KeyError, TypeError, RecursionError):  # damaged (ValueError covers bytes that are not UTF-8; RecursionError: nested too deep to read)
            try:
                moved = set_aside(folder / "current.json")
            except OSError as error:
                self._keeps = False
                self.notice = f"the kept session could not be read or moved aside ({error.strerror or error}); it is not written over this run"
            else:
                self.notice = f"the kept session could not be read; it is kept as {moved.name}"

    def start(self) -> None:
        self._write()
        if self._write_at is not None:
            return  # the last session could not be saved yet, and would be lost
        self.session, self.ended = Session(), False
        self.session.resume(self.now, self._old_exp)

    def clear(self) -> None:
        """Takes an ended session off the screen. It stays in the file."""
        self._write()
        if self._write_at is None:
            self.session = None

    def pause(self) -> None:
        self.session.pause(self.now)
        self._keep()

    def resume(self) -> None:
        self.notice = ""
        self.session.resume(self.now, self._old_exp)

    def close(self) -> None:
        """Keeps the session for the next time, paused. One that is paused already was kept then."""
        self._write()
        if self.session is not None and not self.ended and self.session.running_since is not None:
            self.pause()

    def end(self) -> None:
        if self.session is None or self.ended:
            return
        self.session.pause(self.now)
        self.ended, self.notice, self._write_at = True, "", self.now + LATE
        self._keep()

    def _write(self) -> None:
        """Adds an ended session to the file, or tries again later."""
        if self._write_at is None:
            return
        line = json.dumps({**self.session.to_json(self.now), "ended": datetime.now().astimezone().isoformat(timespec="seconds")}, ensure_ascii=False).encode() + b"\n"
        try:
            with open(self.folder / "sessions.jsonl", "ab", buffering=0) as file:
                before = file.tell()
                if file.write(line) < len(line):
                    file.truncate(before)
                    raise OSError("the disk is full")
            self._write_at, self.notice = None, ""
            if self._keeps:
                (self.folder / "current.json").unlink(missing_ok=True)
        except OSError as error:
            self._not_saved(error)

    def _not_saved(self, error: OSError) -> None:
        self.notice = f"could not save the session: {error.strerror or error}"
        if self._write_at is not None:
            self._write_at = self.now + SAVE_EVERY

    def add(self, event: Event) -> None:
        if self.session is not None and (not self.ended or self._write_at is not None):
            self.session.add(event)

    def _keep(self) -> None:
        """So that a crash does not lose the session."""
        self._saved_at = self.now
        if not self._keeps:
            return
        new = self.folder / "current.json.new"
        try:
            new.write_text(json.dumps(self.session.to_json(self.now), ensure_ascii=False), encoding="utf-8")
            new.replace(self.folder / "current.json")
            if self.notice.startswith("could not save"):
                self.notice = ""
        except OSError as error:
            self._not_saved(error)

    def rows(self, state: State) -> list[Row]:
        self.now = state.time
        exp_now, session = state.values.get("exp"), self.session
        # `visible` says only that it was read, also when the reading was not accepted (design 7.3). It is what is left without
        # `picture_time`: when no picture arrives, where nothing is visible, or with an older LeafPeek. No EXP at all is not an old one,
        # since the first one accepted is no gain.
        self._old_exp = None
        if exp_now is not None:
            if not (exp_now.visible if state.picture_time is None else exp_now.read_at >= state.picture_time):
                self._old_exp = exp_now
            if session is not None:
                session.exp_read(exp_now)
        if session is None:
            return [Row(Button("Start session", self.start)), *([Row(self.notice, colour=RED)] if self.notice else [])]
        running = session.running_since is not None
        if not self.ended and running and self.now - self._saved_at >= SAVE_EVERY:
            self._keep()
        if self._write_at is not None and self.now >= self._write_at:
            self._write()
        if self.ended:
            buttons = Row(Button("Start session", self.start), Button("Clear", self.clear))
        else:
            buttons = Row(Button("Pause", self.pause) if running else Button("Resume", self.resume), Button("End", self.end))
        at = self.now if running else session._paused_at if session._paused_at is not None else self.now
        exp, mesos = session.exp_rate.per_hour(at), session.meso_rate.per_hour(at)
        unread = self._level_unread(state, running)
        return [buttons,
                *([Row(self.notice, colour=RED)] if self.notice else []),
                Row(f"session {self._status():8}        {duration(session.length(self.now))}"),
                Row(f"EXP gained              {session.exp:,}" + (f"   lost {session.lost:,}" if session.lost else "")),
                *([Row(unread, colour=RED)] if unread else []),
                Row(f"EXP per hour            {exp:,.0f}" if exp else "EXP per hour            -"),
                Row(f"time to level           {self._to_level(state, exp)}"),
                Row(f"mesos                   {session.mesos:,}"),
                Row(f"mesos per hour          {mesos:,.0f}" if mesos else "mesos per hour          -"),
                Row(f"items                   {session.items.total():,}"),
                *(Row(f"{count:5,} × {name}") for name, count in session.items.most_common())]

    def _level_unread(self, state: State, running: bool) -> str | None:
        """What to say under EXP gained when the EXP waits because the level is not read, or None. That is so while the EXP
        reads, the level does not, and the accepted EXP is not refreshed (its read_at moves whenever a change is accepted, with
        or without a level). Called at every drawing of a session, so that it starts again."""
        exp, level = state.areas.get(EXP_AREA), state.areas.get(LEVEL_AREA)
        exp_reads = exp is not None and not exp.reason
        if exp_reads:
            self._exp_read = state.time
        # A picture without the EXP (one bad picture, or the status bar not found at all, so neither area) does not end a
        # stretch for EXP_GAP seconds; it cannot begin one.
        gap = not exp_reads and self._unread is not None and self._exp_read is not None and state.time - self._exp_read <= EXP_GAP
        level_reads = level is not None and not level.reason
        if self.ended or not running or level_reads or exp_reads and level is None or not exp_reads and not gap:
            self._unread = None
            return None
        read_at = state.values["exp"].read_at if "exp" in state.values else None
        if self._unread is None or self._unread[1] != read_at:  # a new stretch, or EXP was counted
            self._unread = (state.time, read_at) if exp_reads else None
        if self._unread is None or state.time - self._unread[0] < WAIT:
            return None
        return WAITS

    def data(self) -> dict | None:
        """The session for programs and web pages."""
        if self.session is None:
            return None
        return {**self.session.to_json(self.now), "status": self._status()}

    def _status(self) -> str:
        return "ended" if self.ended else "running" if self.session.running_since is not None else "paused"

    @staticmethod
    def _to_level(state: State, per_hour: float | None) -> str:
        """From the EXP and its percentage, since there is no table of the EXP each level needs yet."""
        if not per_hour or "exp_percent" not in state.values or not (percent := state.values["exp_percent"].value):
            return "-"
        exp = state.values["exp"].value
        return duration((exp * 100 / percent - exp) / per_hour * 3600)


plugin, tracker = Plugin(), Tracker()
for kind in ("stint_started", "exp_progress", "died", "death_updated", "mesos_gained", "item_gained", "capture_paused", "capture_resumed", "game_window_lost", "game_window_found"):
    plugin.on(kind)(tracker.add)
plugin.on_start(lambda: tracker.open(plugin.data_folder))
plugin.on_end(tracker.close)
plugin.draw(tracker.rows)
plugin.data(tracker.data)

if __name__ == "__main__":
    plugin.run()
