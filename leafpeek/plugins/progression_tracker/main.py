"""Tracks EXP, mesos and items in sessions, which the player starts, pauses and ends."""

from __future__ import annotations

import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from leafpeek.helpers.rates import RateTracker
from leafpeek.plugin import Button, Event, Plugin, Row, State

SAVE_EVERY = 10  # seconds
LATE = 2  # seconds for which events from before the click on End may still arrive
RED = "#ff5050"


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
        self._exp_unseen = False  # whether the EXP could not be read when it was resumed

    @property
    def exp(self) -> int:
        return self.net + self.lost

    def _leave_out(self, start: float, end: float) -> None:
        for rate in (self.exp_rate, self.meso_rate):
            rate.skip(start, end)

    def resume(self, now: float, exp_visible: bool) -> None:
        if self._paused_at is not None:
            self._leave_out(self._paused_at, now)
        self.running_since, self._resumed_at, self._paused_at, self._exp_unseen = now, now, None, not exp_visible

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

    def add(self, event: Event) -> None:
        d = event.data
        self._follow_the_game(event)
        if self._resumed_at is None or event.time < self._resumed_at or self.running_since is None and event.time > self._paused_at:
            return  # events can arrive a moment after the button was clicked
        before = self.exp
        if event.kind == "exp_progress":
            unseen, self._exp_unseen = self._exp_unseen, False
            if d["amount"] is None or unseen and d["across_gap"]:  # the second was partly gained before the session was resumed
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
        return {"started": self.started, "seconds": round(self.length(now)), "exp": self.exp, "exp_lost": self.lost, "mesos": self.mesos,
                "items": [{"name": name, "game_id": self.ids.get(name), "count": count} for name, count in self.items.most_common()]}

    @classmethod
    def of_json(cls, saved: dict) -> Session:
        """A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between."""
        session = cls()
        session.started, session.seconds, session.mesos = saved["started"], saved["seconds"], saved["mesos"]
        session.net, session.lost = saved["exp"] - saved["exp_lost"], saved["exp_lost"]
        session.items = Counter({i["name"]: i["count"] for i in saved["items"]})
        # Sessions saved before the game's IDs were used kept meowdb's numbers under "id"; those are left out.
        session.ids = {i["name"]: i["game_id"] for i in saved["items"] if i.get("game_id") is not None}
        return session


class Tracker:
    def __init__(self) -> None:
        self.session: Session | None = None
        self.ended = True
        self.folder: Path | None = None
        self.now = time.monotonic()
        self._exp_visible = False
        self._saved_at = 0.0
        self._write_at: float | None = None  # when an ended session is added to the file
        self.notice = ""

    def open(self, folder: Path) -> None:
        self.folder = folder
        try:
            self.session, self.ended = Session.of_json(json.loads((folder / "current.json").read_text(encoding="utf-8"))), False
            self.notice = "kept from before; click Resume to go on"
        except (OSError, ValueError, KeyError, TypeError, RecursionError):  # there is none, or it is damaged (RecursionError: nested too deep to read)
            pass

    def start(self) -> None:
        self._write()
        if self._write_at is not None:
            return  # the last session could not be saved yet, and would be lost
        self.session, self.ended = Session(), False
        self.session.resume(self.now, self._exp_visible)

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
        self.session.resume(self.now, self._exp_visible)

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
        self._exp_visible = "exp" in state.values and state.values["exp"].visible
        session = self.session
        if session is None:
            return [Row(Button("Start session", self.start))]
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
        return [buttons,
                *([Row(self.notice, colour=RED)] if self.notice else []),
                Row(f"session {self._status():8}        {duration(session.length(self.now))}"),
                Row(f"EXP gained              {session.exp:,}" + (f"   lost {session.lost:,}" if session.lost else "")),
                Row(f"EXP per hour            {exp:,.0f}" if exp else "EXP per hour            -"),
                Row(f"time to level           {self._to_level(state, exp)}"),
                Row(f"mesos                   {session.mesos:,}"),
                Row(f"mesos per hour          {mesos:,.0f}" if mesos else "mesos per hour          -"),
                Row(f"items                   {session.items.total():,}"),
                *(Row(f"{count:5,} × {name}") for name, count in session.items.most_common())]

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
for kind in ("exp_progress", "died", "death_updated", "mesos_gained", "item_gained", "capture_paused", "capture_resumed", "game_window_lost", "game_window_found"):
    plugin.on(kind)(tracker.add)
plugin.on_start(lambda: tracker.open(plugin.data_folder))
plugin.on_end(tracker.close)
plugin.draw(tracker.rows)
plugin.data(tracker.data)

if __name__ == "__main__":
    plugin.run()
