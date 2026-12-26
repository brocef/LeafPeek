"""Tracks EXP, mesos and items in sessions, which the player starts, pauses and ends."""

from __future__ import annotations

import contextlib
import json
import math
import os
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from leafpeek.helpers.presence import Presence, Silence
from leafpeek.helpers.rates import SHORTEST, RateTracker
from leafpeek.helpers.stretches import Stretches
from leafpeek.host.ui_parts import short_price
from leafpeek.platform import in_a_web_page
from leafpeek.plugin import Button, Cell, Event, Plugin, Row, Stat, State, Value, set_aside
from leafpeek.plugins.progression_tracker.bag import END, TOP, WHOLE, Bag
from leafpeek.plugins.progression_tracker.looks import ALL, NOT_ITS_END, NOTHING, PART, Looks

SAVE_EVERY = 10  # seconds
LATE = 2  # seconds for which events from before the click on End may still arrive
ASK_FOR = 300  # seconds for which the panel asks for the inventory
WAIT_FOR = 60  # seconds after End in which the inventory can be shown once more
RED = "#ff5050"
# EXP is counted from the EXP and its percentage, without the level (design 7.2). While the level is not read, the EXP still
# waits at times: below 0.5% at the start of a stint or after a level-up, and while a change is held or the character is
# checked. The panel says so once the EXP has read without being counted for WAIT seconds, since the mouse pointer can rest
# on the level for a moment. The EXP may go unread for EXP_GAP seconds meanwhile.
WAIT, EXP_GAP = 5, 1  # seconds
LEVEL_AREA, EXP_AREA = "level_badge", "exp_text"  # the readers' names (status_bar.Level and status_bar.Exp), as in state.areas
WAITS = "EXP waits: level not read"  # it is counted, in one lump if need be, once it can be told again
DEFAULTS = {"pause_when_away": True, "away_after_minutes": 2}  # as in plugin.yaml
WORTH_A_LINE = 30  # seconds without a sign of the player from which on the log tells of it
TABS = ("equip", "use", "etc")  # the inventory's tabs in which drops are counted, as the inventory's value names them
# The card on the web pages' Overview. Its numbers per hour are made anew at most every NEW_NUMBERS seconds, all at once: at every drawing they changed several times a
# second. The time to the next level is left out from FAR on: in town it rises to days, which tells nothing.
NEW_NUMBERS = 10  # seconds
FAR = 10 * 3600  # seconds
NOTHING_BELOW = "\u00a0"  # a figure on the card always has a line below it, so that nothing moves when one comes or goes


def duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    return f"{minutes // 60} h {minutes % 60:02} min" if minutes >= 60 else f"{minutes} min {int(seconds % 60):02} s"


def in_minutes(seconds: float) -> str:
    """The same without the seconds, which on the card would change all the time in the first hour."""
    return duration(seconds) if seconds >= 3600 else f"{int(seconds // 60)} min"


class Count(NamedTuple):
    """How many of one thing were gained."""

    name: str
    tab: str  # "" when it is not known
    gained: int
    used: int = 0  # or gone; only for the use tab
    checked: bool = False  # whether the bag itself says so
    by_messages: int = 0


class Session:
    """What was gained while it ran. Times are the host's, as in `event.time`."""

    def __init__(self) -> None:
        self.started = _date()
        self.seconds = 0.0  # kept from before LeafPeek was started again
        self._first: float | None = None  # when it was first resumed since then
        # All that does not count since then: pauses by hand, the time without the game and the time without the player. The length and both rates rest on it.
        self.left_out = Stretches()
        self.net = self.mesos = 0  # EXP gained less lost; a misread that is corrected later adds nothing
        self.lost = 0  # EXP lost in deaths
        self._fall: tuple[float | None, int] = (None, 0)  # when the EXP last fell, and by how much
        self.bags = {tab: Bag(tab) for tab in TABS}
        self.looks = Looks(self.bags)
        # What no tab above holds, counted from the messages alone, by tab and name. The tab is "" where nobody told it, as in sessions
        # that were kept before the tabs were.
        self._others: Counter[tuple[str, str]] = Counter()
        self._order: dict[str, None] = {}  # the names as they came, for things with equal counts
        self._counted: tuple[object, list[Count]] = None, []  # the last answer of `counts`, and what it was made from
        self._kept_looks = False  # whether the inventory was seen before the session was kept
        self.ids: dict[str, int] = {}  # the game's IDs (docs/game-data.md)
        self.exp_rate, self.meso_rate = RateTracker(left_out=self.left_out), RateTracker(left_out=self.left_out)
        self.running_since: float | None = None
        self._resumed_at: float | None = None
        self._paused_at: float | None = None
        self._waits_for_a_picture = False  # since it was resumed without one
        self.presence: Presence | None = None  # looks for signs of the player while the session runs, unless that is turned off
        # The accepted EXP when it was resumed, if it was not up to date, until it is known from when the next gain counts
        self._old_exp: Value | None = None

    @property
    def exp(self) -> int:
        return self.net + self.lost

    def resume(self, now: float, old_exp: Value | None = None, pictures: bool = True) -> None:
        """`pictures`: whether the game is in sight; no time counts before it is. `old_exp`: the accepted EXP when it is not up to date. The next gain is counted from it, so it began before the click."""
        if not pictures:
            self.left_out.begin("game", now)
        self.left_out.end("pause", now)
        self._first = now if self._first is None else self._first
        for bag in self.bags.values():
            bag.start = now
        self.running_since, self._resumed_at, self._paused_at, self._old_exp = now, now, None, old_exp
        self.presence, self._waits_for_a_picture = Presence(now), not pictures

    def forget(self, another: bool = False) -> None:
        """What happens to the inventory from now on, until it is seen again, is no gain and no loss. Not part of `pause`: End pauses too,
        and the inventory shown just after it still counts. `another`: it can be another character's."""
        for bag in self.bags.values():
            bag.forget(another)

    def pause(self, now: float) -> None:
        if self.running_since is not None:
            self.left_out.begin("pause", now)
            self.left_out.end("away", now)  # nobody looks for signs in a pause
            self.running_since, self._paused_at, self.presence = None, now, None

    def length(self, now: float) -> float:
        """How long it ran: all the time since it began, but for what is left out."""
        return self.seconds if self._first is None or now <= self._first else self.seconds + now - self._first - self.left_out.seconds(self._first, now)

    def watch(self, state: State, after: float | None) -> bool:
        """Looks for signs of the player in what was just drawn. `after`: the seconds without one from which on they are away, or None for never. Gives whether they were
        just found to be away."""
        if self.running_since is None:
            return False
        if after is None:
            self.left_out.end("away", state.time)
            self.presence = None
            return False
        if self.presence is None:
            self.presence = Presence(state.time)  # it was just turned on
        self.presence.away_after = after
        self._heard(self.presence.see(state))
        if self.presence.away_since is None or self.waits:
            return False
        self.left_out.begin("away", self.presence.away_since)
        return True

    def clicked(self, now: float) -> None:
        """A click on a button of the session: the player is there."""
        if self.presence is not None:
            self._heard(self.presence.sign(now, "a click"))

    def _heard(self, silence: Silence | None) -> None:
        if silence is None:
            return
        if silence.away:
            self.left_out.begin("away", silence.start)
            self.left_out.end("away", silence.end)
        else:
            self.left_out.cancel("away")
        if silence.end - silence.start > WORTH_A_LINE:
            print(f"no sign of the player for {silence.end - silence.start:.0f} s, then {silence.sign}")  # to the plugin's log

    @property
    def waits(self) -> bool:
        """Whether the session waits for the player to come back."""
        return self.left_out.goes_on("away")

    def _follow_the_game(self, event: Event) -> None:
        """Time without the game does not count."""
        if event.kind in ("capture_paused", "game_window_lost"):
            self.left_out.begin("game", event.time)
        elif event.kind in ("capture_resumed", "game_window_found"):
            self.left_out.end("game", event.time)

    def picture(self, time: float) -> None:
        """A picture taken then: the game is in sight. An event says so too, but a click can come between it and the picture's state."""
        if (since := self.left_out.begun("game")) is not None and time > since:
            self.left_out.end("game", time)
        if self._waits_for_a_picture and time > self._resumed_at:
            self._waits_for_a_picture = False
            self.presence = self.presence and Presence(time)  # nobody could give a sign before it

    def no_picture(self, now: float) -> None:
        """The same the other way round, for a session that began after the event, or that no event reached."""
        self.left_out.begin("game", now)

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
        if self.presence is not None:
            self._heard(self.presence.hear(event))  # before its gain is counted, so that this counts in full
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
            self._gained(event.time, d["item"], d["count"], (d.get("category") or "").lower())
            if d["id"] is not None:
                self.ids[d["item"]] = d["id"]
        if self.exp != before:
            self.exp_rate.add(event.time, self.exp - before)

    # The items

    def _gained(self, time: float, name: str, count: int, tab: str) -> None:
        self._order.setdefault(name)
        if tab and ("", name) in self._others:
            self._give(name, tab)
        if tab in self.bags:
            self.bags[tab].told(time, name, count)
        else:
            self._others[tab, name] += count

    def _give(self, name: str, tab: str) -> None:
        """An item that was kept without its tab gets it."""
        count = self._others.pop(("", name))
        if tab in self.bags:
            self.bags[tab].keep(name, count, 0, count)
        else:
            self._others[tab, name] += count

    def see(self, state: State, counts: bool) -> None:
        """What the picture shows of the inventory. `counts`: whether the session runs."""
        self.looks.see(state, counts)
        loose = [name for tab, name in self._others if not tab]
        if loose and self.looked:
            from leafpeek.tables import items  # here, since few sessions need it and it takes 50 ms

            for name in loose:
                if len(tabs := {item.category.lower() for item in items.all_named(name)}) == 1:
                    self._give(name, *tabs)

    @property
    def looked(self) -> bool:
        """Whether a tab of the inventory was seen in this session."""
        return self._kept_looks or any(bag.was_seen() for bag in self.bags.values())

    def counts(self) -> list[Count]:
        """What was gained or used, the most first. A name that is a thing in two tabs is there twice. Worked out only after something
        changed, since a drawing asks several times and comes several times a second."""
        now = [bag.changes for bag in self.bags.values()], dict(self._others)
        if self._counted[0] != now:
            self._counted = now, self._count()
        return self._counted[1]

    def _count(self) -> list[Count]:
        found = [Count(name, tab, count, by_messages=count) for (tab, name), count in self._others.items()]
        for tab, bag in self.bags.items():
            for name in bag.names():
                gained, used = bag.count(name)
                if gained > 0 or used > 0:
                    found.append(Count(name, tab, max(0, gained), used, bag.checked(name), bag.told_of(name)))
        for count in sorted(found):  # those that only the inventory told of
            self._order.setdefault(count.name)
        place = {name: n for n, name in enumerate(self._order)}
        return sorted(found, key=lambda count: (-count.gained, place[count.name], count.tab))

    @property
    def items(self) -> Counter[str]:
        """How many of each name were gained."""
        gained: Counter[str] = Counter()
        for count in self.counts():
            gained[count.name] += count.gained
        return Counter({name: gained[name] for name in self._order if gained[name]})

    def _saved_items(self) -> list[dict]:
        """Each name once, with its whole count, as the versions before read it. A name that is a thing in two tabs has both under `tabs`."""
        found, totals, looked = [], self.items, self.looked
        parts_of: dict[str, list[dict]] = {name: [] for name, _ in totals.most_common()}
        for count in self.counts():
            parts_of.setdefault(count.name, []).append({"count": count.gained} | ({"tab": count.tab} if count.tab else {})
                                                       | ({"used": count.used, "by_messages": count.by_messages} if looked and count.tab in self.bags else {}))
        for name, parts in parts_of.items():
            saved = {"name": name, "game_id": self.ids.get(name), "count": totals[name]}
            found.append(saved | parts[0] if len(parts) == 1 else saved | {"tabs": parts})
        return found

    def _keep_items(self, saved: list[dict]) -> None:
        for item in saved:
            name = item["name"]
            self._order.setdefault(name)
            for part in item.get("tabs", [item]):
                tab, count, told = part.get("tab", ""), part["count"], part.get("by_messages")
                self._kept_looks = self._kept_looks or told is not None
                if tab in self.bags:
                    self.bags[tab].keep(name, count, part.get("used", 0), count if told is None else told)
                else:
                    self._others[tab, name] += count

    def to_json(self, now: float) -> dict:
        return {"started": self.started, "seconds": round(self.length(now)), "exp": self.exp, "exp_lost": self.lost, "mesos": self.mesos,
                "items": self._saved_items()}

    @classmethod
    def of_json(cls, saved: dict) -> Session:
        """A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between."""
        _check(saved)
        session = cls()
        session.started, session.seconds, session.mesos = saved["started"], max(0, saved["seconds"]), saved["mesos"]
        session.net, session.lost = saved["exp"] - saved["exp_lost"], saved["exp_lost"]
        session._keep_items(saved["items"])
        # Sessions saved before the game's IDs were used kept another site's numbers under "id"; those are left out.
        session.ids = {i["name"]: i["game_id"] for i in saved["items"] if i.get("game_id") is not None}
        return session


def _date() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _whole(value: object) -> bool:
    return type(value) is int  # not True or False, which Python counts as 1 and 0


def _check(saved: object) -> None:
    """Raises ValueError, naming the first wrong value, unless a kept session holds only values of the right kind, so that
    one that cannot be used is refused when it is read rather than failing at a later drawing. A negative number of seconds
    is allowed: sessions saved by older versions could have one."""
    if not isinstance(saved, dict):
        raise ValueError("it is not a list of names and values")
    if not isinstance(saved.get("started"), str):
        raise ValueError("its started must be text")
    if not isinstance(saved.get("ended", ""), str):
        raise ValueError("its ended must be text")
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
        parts = item.get("tabs", [item])
        if not isinstance(parts, list) or not parts:
            raise ValueError("an item's tabs must be a list")
        for part in parts:
            if not isinstance(part, dict) or not isinstance(part.get("tab", ""), str) or not all(_whole(part.get(name, 0)) for name in ("used", "by_messages")) or not _whole(part.get("count")):
                raise ValueError("an item's tab must be text, and its count, used and by_messages whole numbers")


def _named(tabs: Sequence[str]) -> str:
    return " and ".join(part for part in (", ".join(tabs[:-1]), tabs[-1]) if part)


ASKS = f"Open your inventory and show {_named(TABS)}. Scroll each to its end, and show it again before you sell."
ASKS_AGAIN = f"Show {_named(TABS)} again, so that new drops are checked"
# On the card each stands on one line with its button, also in a window of 1,280 pixels and with Windows' own letters.
ASKS_SHORT = f"Show your {_named(TABS)} tabs, each to its end "
ASKS_AGAIN_SHORT = f"Show {_named(TABS)} again, to check new drops "
SEEN = {ALL: "", NOT_ITS_END: " (not its end)", PART: " (only a part)"}  # what is said after a tab's name


def _said(count: Count, in_two_tabs: bool) -> str:
    """A thing's row, once a tab of the inventory was seen. `in_two_tabs`: another row has the same name."""
    name = f"{count.name} ({count.tab})" if in_two_tabs and count.tab else count.name
    if count.checked:
        return f"{name}: {count.gained:,} (checked in your bag)"
    if not count.used:
        return f"{name}: at least {count.gained:,}"
    gained = f"at least {count.gained:,} gained, " if count.gained else ""
    return f"{name}: {gained}at least {count.used:,} used or gone"


def _nameless(session: Session) -> list[Row]:
    """How many things in the inventory have no name, so that nobody can tell how many came."""
    found = {tab: count for tab, bag in session.bags.items() if (count := bag.unnamed())}
    if not found:
        return []
    if len(found) > 1:
        said = ", ".join(f"{tab} {count}" for tab, count in found.items())
        return [Row(f"Things without a name here: {said}. Their drops count only from messages", wrap=True)]
    (tab, count), = found.items()
    said = "1 thing has no name here, so its drops" if count == 1 else f"{count} things have no name here, so their drops"
    return [Row(f"{tab}: {said} count only from messages", wrap=True)]


def _an_hour(rate: float | None, average: float | None) -> Cell:
    """A figure per hour in a session: large the rate of the last 10 minutes, below it the average, both to three figures, and exact when pointed at."""
    exact = [f"{number:,.0f} {of}" for number, of in ((rate, "in the last 10 minutes"), (average, "over the session")) if number is not None]
    return Cell("–" if rate is None else short_price(rate), unit="last 10 min", note=NOTHING_BELOW if average is None else f"{short_price(average)} over the session",
                hint="Per hour: " + ", ".join(exact) if exact else None)


class Found(NamedTuple):
    """What `rows` found out in the drawing just made, for the card. Finding it out a second time would change what the tracker remembers."""

    unread: str | None = None  # the line about the level
    request: tuple[str | Button, ...] = ()  # to show the inventory, in the card's words
    exp: float | None = None  # per hour, as `RateTracker.per_hour` gives it
    mesos: float | None = None
    to_level: float | None = None  # seconds


class PerHour(NamedTuple):
    """The card's numbers per hour, which stay for NEW_NUMBERS seconds."""

    of: tuple[object, ...]  # the session, whether it runs, and since when, or since when it stands still: with another of these they are made anew at once
    made: float
    exp: float | None  # over the last 10 minutes
    mesos: float | None
    exp_average: float | None  # over the session, without its pauses
    mesos_average: float | None
    to_level: float | None


class Tracker:
    def __init__(self) -> None:
        self.session: Session | None = None
        self.ended = True
        self.folder: Path | None = None
        self.now = time.monotonic()
        self._old_exp: Value | None = None  # the accepted EXP at the last drawing, if it was not up to date
        self._pictures = True  # whether pictures of the game arrived at the last drawing. The events do not tell it to a plugin that started later than they came
        self._saved_at = 0.0
        self._write_at: float | None = None  # when an ended session is added to the file
        self._ended_at = 0.0  # the click on End
        self._ended = ""  # the same as a date, for the file
        self._waits_for: dict[str, set] = {}  # after End: the tabs to be shown once more, with their ends that were seen before
        self._looks_on = False  # after End: whether what is shown of the inventory still counts
        self._asks_since: float | None = None  # when the panel began to ask for the inventory
        self._asks_again = False  # whether some of it had been shown by then
        self._not_now = False  # whether the player clicked `Not now` in this session
        self.notice = ""
        self._keeps = True  # False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be written over
        self._unread: tuple[float, float | None] | None = None  # since when the level is not read, and the accepted EXP's read_at then
        self._exp_read: float | None = None  # the last drawing at which the EXP read
        self._found = Found()
        self._per_hour: PerHour | None = None
        self._away_after: float | None = None  # seconds, from the settings; None for never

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
            saved = json.loads(data.decode("utf-8"))
            self.session, self.ended = Session.of_json(saved), False
            self.notice = "kept from before; click Resume to go on"
        except (ValueError, KeyError, TypeError, RecursionError):  # damaged (ValueError covers bytes that are not UTF-8; RecursionError: nested too deep to read)
            try:
                moved = set_aside(folder / "current.json")
            except OSError as error:
                self._keeps = False
                self.notice = f"the kept session could not be read or moved aside ({error.strerror or error}); it is not written over this run"
            else:
                self.notice = f"the kept session could not be read; it is kept as {moved.name}"
        else:
            if saved.get("ended"):
                self._write_ended(saved)

    def _write_ended(self, saved: dict) -> None:
        """LeafPeek stopped after the click on End and before the session was in the file, or before its kept copy was gone."""
        self.ended, self._ended, self.notice = True, saved["ended"], ""
        try:
            with open(self.folder / "sessions.jsonl", "rb") as file:
                last = json.loads(file.read().splitlines()[-1])
            written = (last["started"], last["ended"]) == (saved["started"], saved["ended"])
        except (OSError, ValueError, LookupError, TypeError):  # there is none, or its last line is not one of ours
            written = False
        if written:
            with contextlib.suppress(OSError):  # it is only tried again the next time
                (self.folder / "current.json").unlink()
        else:
            self._write_at = -math.inf
            self._write()
        if self._write_at is None or written:
            self.session = None
        else:
            self._write_at = -math.inf  # at the first drawing

    def start(self) -> None:
        self._write()
        if self._write_at is not None:
            return  # the last session could not be saved yet, and would be lost
        self.session, self.ended, self._not_now = Session(), False, False
        self.session.resume(self.now, self._old_exp, self._pictures)
        self._ask()

    def clear(self) -> None:
        """Takes an ended session off the screen. It stays in the file."""
        self._write()
        if self._write_at is None:
            self.session = None

    def pause(self) -> None:
        self.session.clicked(self.now)
        self._pause()

    def _pause(self) -> None:
        self.session.pause(self.now)
        self.session.forget()
        self._keep()

    def resume(self) -> None:
        self.notice = ""
        self.session.resume(self.now, self._old_exp, self._pictures)
        self._ask()

    def _ask(self) -> None:
        """Not again in this session once the player said `Not now` and never showed a tab: they do not want to."""
        looked = self.session.looked
        self._asks_since, self._asks_again = None if self._not_now and not looked else self.now, looked

    def close(self) -> None:
        """Keeps the session for the next time, paused. One that is paused already was kept then."""
        self._write()
        if self.session is not None and not self.ended and self.session.running_since is not None:
            self._pause()

    def end(self) -> None:
        if self.session is None or self.ended:
            return
        self.session.clicked(self.now)
        self.session.pause(self.now)
        self.ended, self.notice, self._ended_at, self._ended = True, "", self.now, _date()
        # A tab that was not seen since comparing last began anew has nothing that a look at it could be compared with.
        self._waits_for = {tab: ends for tab in TABS if (ends := self.session.looks.ends(tab))}
        self._looks_on, self._write_at = bool(self._waits_for), self.now + (WAIT_FOR if self._waits_for else LATE)
        for bag in self.session.bags.values():
            bag.ending = True
        self._keep()

    def finish(self) -> None:
        """Ends the wait for the inventory after End."""
        if self._waits_for:
            self._waits_for, self._write_at = {}, max(self._ended_at + LATE, self.now)

    def not_now(self) -> None:
        self.session.clicked(self.now)
        self._asks_since, self._not_now = None, True

    def _still_waits_for(self) -> list[str]:
        """The tabs whose ends were not all seen once more. A tab that then fitted the window can need scrolling now, and the other way round."""
        found = []
        for tab, before in self._waits_for.items():
            ends = self.session.looks.ends(tab, self._ended_at)
            if not (before <= ends or WHOLE in ends or ends >= {TOP, END}):
                found.append(tab)
        return found

    def _write(self) -> None:
        """Adds an ended session to the file, or tries again later. Where a line was only half written, because the computer stopped, the new
        one begins on a line of its own, so that only the half one cannot be read."""
        if self._write_at is None:
            return
        self._waits_for, self._looks_on = {}, False
        line = json.dumps(self._to_keep(), ensure_ascii=False).encode() + b"\n"
        try:
            with open(self.folder / "sessions.jsonl", "a+b", buffering=0) as file:
                before = file.seek(0, os.SEEK_END)
                if before:
                    file.seek(-1, os.SEEK_END)
                    if file.read(1) != b"\n":
                        line = b"\n" + line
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
            if event.kind == "stint_started":  # another character's inventory, or perhaps one that was changed meanwhile
                self.session.forget(another=True)
                self._looks_on = False
                self._ask()
                self.finish()
            self.session.add(event)

    def _to_keep(self) -> dict:
        return self.session.to_json(self.now) | ({"ended": self._ended} if self.ended else {})

    def _keep(self) -> None:
        """So that a crash does not lose the session."""
        self._saved_at = self.now
        if not self._keeps:
            return
        new = self.folder / "current.json.new"
        try:
            new.write_text(json.dumps(self._to_keep(), ensure_ascii=False), encoding="utf-8")
            new.replace(self.folder / "current.json")
            if self.notice.startswith("could not save"):
                self.notice = ""
        except OSError as error:
            self._not_saved(error)

    def rows(self, state: State, settings: Mapping[str, object] = DEFAULTS) -> list[Row]:
        """`settings` are the plugin's (`plugin.settings`)."""
        self.now = state.time
        given = {**DEFAULTS, **settings}
        self._away_after = given["away_after_minutes"] * 60 if given["pause_when_away"] else None
        exp_now, session = state.values.get("exp"), self.session
        self._pictures = state.picture_time is not None or any(value.visible for value in state.values.values())  # an older LeafPeek sends no `picture_time`
        if session is not None and self._pictures:
            session.picture(state.time if state.picture_time is None else state.picture_time)
        elif session is not None:
            session.no_picture(self.now)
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
            self._found = Found()
            return [Row(Button("Start session", self.start)), *([Row(self.notice, colour=RED)] if self.notice else [])]
        running = session.running_since is not None
        if session.watch(state, self._away_after):
            self._keep()  # so that a crash loses nothing of what was just taken off
        if session.waits and self._asks_since is not None:
            self._asks_since = self.now  # the player shall have the whole time to see it once they are back
        session.see(state, running or self._looks_on)
        if session.looks.shop_open(self.now):
            self.finish()
            self._ask()  # shown once it is closed
        if self._waits_for and not self._still_waits_for():
            self.finish()
        if (not self.ended and running or self._waits_for) and self.now - self._saved_at >= SAVE_EVERY:
            self._keep()
        if self._write_at is not None and self.now >= self._write_at:
            self._write()
        exp, mesos = session.exp_rate.per_hour(self.now), session.meso_rate.per_hour(self.now)  # they stand still while no time counts
        unread, (asks, request) = self._level_unread(state, running), self._asks(running, state.scale)
        to_level = self._to_level(state, exp)
        self._found = Found(unread, request, exp, mesos, to_level)
        return [Row(*self._buttons()), *asks,
                *([Row(self.notice, colour=RED)] if self.notice else []),
                Row(f"session {self._status():8}        {duration(session.length(self.now))}"),
                *([Row(self._waiting(), tone="warning", wrap=True)] if session.waits else []),
                Row(f"EXP gained              {session.exp:,}" + (f"   lost {session.lost:,}" if session.lost else "")),
                *([Row(unread, colour=RED)] if unread else []),
                Row(f"EXP per hour            {exp:,.0f}" if exp else "EXP per hour            -"),
                Row(f"time to level           {'-' if to_level is None else duration(to_level)}"),
                Row(f"mesos                   {session.mesos:,}"),
                Row(f"mesos per hour          {mesos:,.0f}" if mesos else "mesos per hour          -"),
                *self._items(session)]

    def _buttons(self) -> list[Button]:
        """Those of the session as it is now, on the panel and on the card."""
        if self.session is None:
            return [Button("Start session", self.start)]
        if self.ended:
            return [Button("Start session", self.start), Button("Clear", self.clear)]
        return [Button("Pause", self.pause) if self.session.running_since is not None else Button("Resume", self.resume), Button("End", self.end)]

    def _waiting(self) -> str:
        """What the player reads while the session waits for them."""
        return f"You seem to be away. The last {in_minutes(self.now - self.session.left_out.since)} do not count. It goes on by itself."

    def _asks(self, running: bool, scale: int) -> tuple[list[Row], tuple[str | Button, ...]]:
        """The line that asks the player to show the inventory, if any, for the panel and in the card's shorter words."""
        if self._waits_for:
            once_more = f"Show {_named(self._still_waits_for())} once more, or click ", Button("Finish", self.finish)
            return [Row(*once_more, wrap=True)], once_more
        looks = self.session.looks
        if not running or self._asks_since is None or looks.shop_open(self.now):
            return [], ()
        # Inside a web page the pictures come from the browser, and at the interface's normal size no inventory is read there
        # (docs/compatibility.md). The scale is 1 also until it is known.
        if in_a_web_page() and scale == 1:
            return [], ()
        seen = {tab: looks.seen(tab) for tab in TABS}
        if self.now - self._asks_since >= ASK_FOR or all(what == ALL for what in seen.values()):
            self._asks_since = None
            return [], ()
        said = ", ".join(tab + SEEN[what] for tab, what in seen.items() if what != NOTHING)
        not_now = Button("Not now", self.not_now)
        return ([Row(ASKS_AGAIN if self._asks_again else ASKS, wrap=True), Row(*([f"seen: {said}   "] if said else []), not_now, wrap=True)],
                (ASKS_AGAIN_SHORT if self._asks_again else ASKS_SHORT, not_now))

    @staticmethod
    def _all_items(session: Session) -> tuple[str, int]:
        """How many items were gained, and "at least " before it where a tab of the inventory was seen and the count is not sure."""
        if not session.looked:
            return "", session.items.total()
        counts = session.counts()
        # A tab that was not seen whole at the start may have got more, whose messages were missed.
        sure = all(count.checked for count in counts) and all(session.looks.from_the_start(tab) for tab in TABS)
        return "" if sure else "at least ", sum(count.gained for count in counts)

    @classmethod
    def _items(cls, session: Session) -> list[Row]:
        """Once a tab of the inventory was seen, each count says how sure it is."""
        at_least, total = cls._all_items(session)
        if not session.looked:
            return [Row(f"items                   {total:,}"), *(Row(f"{count:5,} × {name}") for name, count in session.items.most_common())]
        counts = session.counts()
        names = Counter(count.name for count in counts)
        return [Row(f"items                   {at_least}{total:,}"),
                *(Row(_said(count, names[count.name] > 1), wrap=True) for count in counts), *_nameless(session)]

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

    def overview(self, state: State) -> list[Row | Stat]:
        """The card on the web pages' Overview, from the drawing just made: always the same six parts, so that nothing on the page moves. It changes nothing that the panel or
        the kept session shows."""
        session = self.session
        if session is None:
            none = Cell("–", note=NOTHING_BELOW)
            last = self.notice or "A session counts the EXP, mesos and items that you gain"
            return self._card("no session", (none, none, none, none), (last,))
        numbers, unread = self._numbers(session), self._found.unread
        below = unread or (f"lost {session.lost:,}" if session.lost else NOTHING_BELOW)
        figures = (Cell(number=session.exp, note=below, tone="warning" if unread else None), _an_hour(numbers.exp, numbers.exp_average),
                   Cell(number=session.mesos, note=NOTHING_BELOW), _an_hour(numbers.mesos, numbers.mesos_average))
        at_least, items = self._all_items(session)
        level = f", level in {duration(numbers.to_level)}" if numbers.to_level is not None and 0 <= numbers.to_level < FAR else ""
        last = (self.notice,) if self.notice else (self._waiting(),) if session.waits else self._found.request or (f"{at_least}{items:,} item{'' if items == 1 else 's'} gained{level}",)
        return self._card(f"{self._status()}, {in_minutes(max(0, session.length(self.now)))}", figures, last)

    def _card(self, status: str, figures: tuple[Cell, Cell, Cell, Cell], last: tuple[str | Button, ...]) -> list[Row | Stat]:
        names = "EXP gained", "EXP per hour", "Mesos gained", "Mesos per hour"
        return [Row(*self._buttons(), f"  {status}", tone="neutral", wrap=True), *map(Stat, names, figures),
                Row(*last, tone="bad" if self.notice else "neutral", mark="auto", wrap=True)]

    def _numbers(self, session: Session) -> PerHour:
        """The card's numbers per hour: those of the last drawing in which they were made, until NEW_NUMBERS seconds have passed or the session began, paused, went on or ended, or the
        game or the player went away or came back."""
        of, kept = (session, session.running_since, session.left_out.since, self.ended), self._per_hour
        if kept is None or kept.of != of or not 0 <= self.now - kept.made < NEW_NUMBERS:
            seconds, found = session.length(self.now), self._found
            exp, mesos = (gained * 3600 / seconds if seconds >= SHORTEST else None for gained in (session.exp, session.mesos))
            self._per_hour = kept = PerHour(of, self.now, found.exp, found.mesos, exp, mesos, found.to_level)
        return kept

    def data(self) -> dict | None:
        """The session for programs and web pages."""
        if self.session is None:
            return None
        return {**self.session.to_json(self.now), "status": self._status()}

    def _status(self) -> str:
        return "ended" if self.ended else "paused" if self.session.running_since is None else "waits" if self.session.waits else "running"

    @staticmethod
    def _to_level(state: State, per_hour: float | None) -> float | None:
        """How many seconds until the next level. From the EXP and its percentage, since there is no table of the EXP each level needs yet."""
        if not per_hour or "exp_percent" not in state.values or not (percent := state.values["exp_percent"].value):
            return None
        exp = state.values["exp"].value
        return (exp * 100 / percent - exp) / per_hour * 3600


plugin, tracker = Plugin(), Tracker()
for kind in ("stint_started", "exp_progress", "exp_received", "item_not_in_table", "died", "death_updated", "mesos_gained", "item_gained", "capture_paused", "capture_resumed", "game_window_lost", "game_window_found"):
    plugin.on(kind)(tracker.add)
plugin.on_start(lambda: tracker.open(plugin.data_folder))
plugin.on_end(tracker.close)
plugin.draw(lambda state: tracker.rows(state, plugin.settings))  # read at each drawing, so a change applies at the next
plugin.overview(tracker.overview)
plugin.data(tracker.data)

if __name__ == "__main__":
    plugin.run()
