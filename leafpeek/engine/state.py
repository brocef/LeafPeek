"""The running state of the game: accepted values, gaps, stints and events (design sections 7.1 to 7.5).

`GameState` is given one observation at a time, either a frame's readings or the reason there was no picture, and returns the events.
It has no clock, thread or picture of its own.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from leafpeek.extend import Extension, GroupCheck, Reading, ValueDefinition
from leafpeek.platform.base import CaptureReason, GameWindow

GAP = 1.0  # seconds without a reading after which a change counts as crossing a gap
# The same between two pictures in a row that both show the value: nothing was out of sight, the pictures are only far apart. At 1 picture a
# second, the fewest a player can choose, they come a little more than 1 second apart.
IN_A_ROW = 1.25
AWAY = 10.0  # seconds without any identifying panel after which the character may be a different one
NAME_WAIT = 30.0  # seconds an identity check waits for the name
UNDECIDED = 3  # observations after which a held change is thrown away


@dataclass(frozen=True)
class Event:
    kind: str
    stint: int
    time: float
    sequence: int
    data: Mapping[str, Any]
    frequent: bool = False  # it happens many times a minute, which affects how many can wait (design section 7.6)


@dataclass(frozen=True)
class Accepted:
    value: Any
    read_at: float
    visible: bool


@dataclass
class _Held:
    values: dict[str, Any]
    time: float
    undecided: int = 0
    worked_out: bool = False  # some of its values were not read but worked out by the group's `complete` rule


@dataclass
class _Unit:
    """Values that are accepted together: a group's, or a single one."""

    names: tuple[str, ...]
    rules: GroupCheck | ValueDefinition
    accepted: dict[str, Any] | None = None
    read_at: float = 0.0  # when the accepted values were last read
    seen_at: float | None = None  # when the values were last read at all
    gap: bool = False  # they were not seen for a while, and nothing has been accepted since
    held: _Held | None = None
    # A change whose values were partly worked out, not read, was accepted (design 7.2, "A value only worked out gives way"):
    # the values before it, while no reading has read them all since, and a reading that takes the change back, waiting for
    # a second one that agrees.
    before: dict[str, Any] | None = None
    undoing: _Held | None = None

    def ask(self, rule: str, default: Any, *values: dict[str, Any]) -> Any:
        """A rule's answer, or a default that accepts nothing new when the rule fails (design section 12.6)."""
        given = [dict(v) for v in values] if isinstance(self.rules, GroupCheck) else [v[self.names[0]] for v in values]
        try:
            answer = getattr(self.rules, rule)(*given)
            return answer if rule == "resolve" or answer is None else bool(answer)
        except Exception:  # an extension's mistake must not stop the others
            return default

    def complete(self, read: dict[str, Any]) -> dict[str, Any] | None:
        """This unit's values in a frame, or None when they are not known."""
        found = {n: read[n] for n in self.names if n in read}
        if len(found) == len(self.names):
            return found
        if not found or not isinstance(self.rules, GroupCheck):
            return None
        try:  # old is None when nothing of the group is accepted yet; a value of None in the answer is not known
            answer = self.rules.complete(None if self.accepted is None else dict(self.accepted), found)
            return dict(answer) if answer is not None and set(answer) == set(self.names) else None
        except Exception:  # an extension's mistake must not stop the others
            return None

    def forget(self) -> None:
        self.accepted = self.seen_at = self.held = self.before = self.undoing = None
        self.gap = False


@dataclass
class _Check:
    """An identity check in progress."""

    name: Any = None  # a different name, read once
    same: bool | None = None  # whether the level and EXP look like the same character, when they last could tell
    visible: float = 0.0  # seconds with a visible status bar
    seen_at: float | None = None  # the last frame, if it showed one


@dataclass
class _Events:
    """One observation's events, put in the order of design section 7.5."""

    stint: list = field(default_factory=list)
    other: list = field(default_factory=list)
    values: list = field(default_factory=list)


class GameState:
    def __init__(self, extensions: Iterable[Extension]) -> None:
        extensions = list(extensions)
        produced = [n for e in extensions for r in e.readers for n in r.produces]
        definitions = {d.name: d for e in extensions for d in e.values}
        groups = [c for e in extensions for c in e.checks if set(c.values) <= set(produced)]
        grouped = {n for g in groups for n in g.values}
        self._units: list[_Unit] = []
        for e in extensions:
            self._units += [_Unit(tuple(c.values), c) for c in e.checks if c in groups]
            single = dict.fromkeys(n for r in e.readers for n in r.produces if n not in grouped)
            self._units += [_Unit((n,), definitions.get(n) or ValueDefinition(n)) for n in single]
            grouped |= single.keys()
        self._identity = next((n for n, d in definitions.items() if d.identity), None)
        # The values that share a panel with the identifying one: when none of them is read, the panel is away.
        panel = next((r.panel for e in extensions for r in e.readers if self._identity in r.produces), None)
        self._panel = {n for e in extensions for r in e.readers if r.panel == panel for n in r.produces}
        self._sequence = self._stint = 0
        self._window: GameWindow | None = None
        self._paused: tuple[float, str] | None = None
        self._panel_seen: float | None = None
        self._check: _Check | None = None
        self._visible: frozenset[str] = frozenset()
        self._again = False  # the picture being judged is the last one once more (`observe`)
        self._last_picture: float | None = None  # when the picture before it was taken; None when there was none since a failed capture

    # What programs read

    def snapshot(self) -> Mapping[str, Accepted]:
        """The accepted values. A value accepted as None, which its group could not tell, is left out, as if never accepted."""
        return MappingProxyType({n: Accepted(u.accepted[n], u.read_at, n in self._visible)
                                 for u in self._units if u.accepted is not None for n in u.names if u.accepted[n] is not None})

    # What the engine feeds

    def observe(self, time: float, window: GameWindow, readings: Mapping[str, Reading], again: bool = False,
                unseen: frozenset[str] = frozenset(), unneeded: frozenset[str] = frozenset()) -> list[Event]:
        """`again`: the picture is the last one once more, pixel for pixel (the browser share sends its last picture again while
        the game stands still). Its readings are the last ones, so they keep the values current but are no second reading: they
        neither confirm a held change or a different name, nor count against it (design 7.2). `unseen`: the values that were not looked
        for, in a picture sent in parts. They stay as they are, visible or not, and a group that has one of them is not judged (7.3).
        `unneeded`: the values that were not read since nobody needs them. They are forgotten, with the groups that have one of them, so that
        what is read later is never compared with what was read before (7.3)."""
        self._again = again
        for unit in self._units if unneeded else ():
            if not unneeded.isdisjoint(unit.names):
                unit.forget()
        out = _Events()
        if self._window is not None and self._window.id != window.id:
            self._lose_window(out, time, "another_window")
        if self._window is None:
            self._start(out, time, window)
            out.other.append(self._event("game_window_found", time, size=(window.drawing.width, window.drawing.height)))
        self._window = window
        if self._paused is not None:
            since, reason = self._paused
            out.other.append(self._event("capture_resumed", time, reason=reason, length=time - since))
            self._paused = None
        read = {n: r.value for n, r in readings.items() if r.value is not None}
        self._visible = (frozenset(read) | unseen & self._visible) - unneeded
        if self._check and not self._panel & read.keys():
            self._check.seen_at = None
        if not self._same_character(out, time, read):
            self._visible = frozenset()  # nothing read now is accepted, so no old value is current (design 7.3)
        else:
            for unit in self._units:
                if unseen.isdisjoint(unit.names) and unneeded.isdisjoint(unit.names) and (new := unit.complete(read)) is not None:
                    self._judge(out, time, unit, new, worked_out=any(n not in read for n in unit.names))
        if self._panel & read.keys():
            self._panel_seen = time
        self._last_picture = time
        return self._number(out)

    def no_picture(self, time: float, reason: CaptureReason) -> list[Event]:
        out = _Events()
        self._visible = frozenset()
        self._last_picture = None
        if self._window is None:
            return []
        if self._check:
            self._check.seen_at = None
        if reason is CaptureReason.WINDOW_GONE:
            self._lose_window(out, time, "window_gone")
        elif self._paused is None:
            self._paused = (time, reason.value)
            out.other.append(self._event("capture_paused", time, reason=reason.value))
        return self._number(out)

    def make(self, kind: str, time: float, frequent: bool, data: Mapping[str, Any]) -> Event:
        """An event of another part of the engine, with the next number."""
        self._sequence += 1
        return Event(kind, self._stint, time, self._sequence, MappingProxyType(dict(data)), frequent)

    def report(self, time: float, text: str) -> list[Event]:
        """A problem outside the game, as an event."""
        return [self.make("problem", time, False, {"text": text})]

    # Stints

    def _start(self, out: _Events, time: float, window: GameWindow) -> None:
        self._stint += 1
        for unit in self._units:
            unit.forget()
        self._check = self._panel_seen = None
        out.stint.append(self._event("stint_started", time, size=(window.drawing.width, window.drawing.height)))

    def _end(self, out: _Events, time: float, reason: str) -> None:
        out.stint.append(self._event("stint_ended", time, reason=reason, character_name=self._accepted("character_name")))

    def _lose_window(self, out: _Events, time: float, reason: str) -> None:
        self._end(out, time, reason)
        out.other.append(self._event("game_window_lost", time))
        self._window = self._paused = None

    def _accepted(self, name: str | None) -> Any:
        unit = next((u for u in self._units if name in u.names), None)
        return unit.accepted[name] if unit and unit.accepted else None

    def _same_character(self, out: _Events, time: float, read: dict[str, Any]) -> bool:
        """Whether this frame's values may be judged, which an identity check prevents (design section 7.4)."""
        known, name = self._accepted(self._identity), read.get(self._identity)
        if known is not None and name == known:
            if self._check:
                self._finish(out, time, "same_character")
            return True
        away = self._panel_seen is not None and bool(self._panel & read.keys()) and time - self._panel_seen > AWAY
        if self._check is not None and away:
            self._check = _Check()  # it may be yet another character, so what was seen before does not count
        if self._check is None:
            if not (away or (known is not None and name is not None) or any(self._signals(read))):
                return True
            self._check = _Check()
            out.other.append(self._event("identity_check_started", time))
        check = self._check
        if self._panel & read.keys():
            check.visible += 0.0 if check.seen_at is None else time - check.seen_at
            check.seen_at = time
        waited = check.visible >= NAME_WAIT
        answers = [u.ask("continuity", None, u.accepted, {n: read.get(n) for n in u.names}) for u in self._groups(read)]
        now = False not in answers if True in answers or False in answers else None
        check.same = check.same if now is None else now
        another = known is not None and name is not None
        if another:
            if name == check.name and not self._again:
                self._replace(out, time, "character_changed")
                return True
            check.name = name
        if not waited and (known is not None or name is None or now is None):
            return False
        if waited and (known is not None or name is None):
            out.other.append(self._event("problem", time, text="The character's name could not be read, so its level and EXP decided "
                                                               "whether it is the same character."))
        if check.same and not another:
            self._finish(out, time, "same_character")
        else:
            self._replace(out, time, "character_unknown")
        return True

    def _groups(self, read: dict[str, Any]) -> list[_Unit]:
        """The groups the identity rules are asked about: those with accepted values and at least one value read. A value not
        read is given to the rules as None."""
        return [u for u in self._units if isinstance(u.rules, GroupCheck) and u.accepted is not None and any(n in read for n in u.names)]

    def _signals(self, read: dict[str, Any]) -> list[bool]:
        return [u.ask("identity_signal", False, u.accepted, {n: read.get(n) for n in u.names}) for u in self._groups(read)]

    def _finish(self, out: _Events, time: float, outcome: str) -> None:
        out.other.append(self._event("identity_check_ended", time, outcome=outcome))
        self._check = None

    def _replace(self, out: _Events, time: float, reason: str) -> None:
        self._end(out, time, reason)
        self._start(out, time, self._window)
        self._finish(out, time, "different_character")

    # Values

    def _judge(self, out: _Events, time: float, unit: _Unit, new: dict[str, Any], worked_out: bool = False) -> None:
        limit = GAP if unit.seen_at != self._last_picture else IN_A_ROW
        unit.gap = unit.gap or (unit.seen_at is not None and time - unit.seen_at > limit)
        unit.seen_at = time
        if unit.accepted is None:
            self._accept(out, time, unit, new, time)
            return
        if (unit.held is not None or unit.undoing is not None) and self._again:
            return  # the same picture as the one that made it held: neither a second reading nor one against it
        if unit.before is not None and self._undo(out, time, unit, new, worked_out):
            return
        if unit.held is not None:
            held, answer = unit.held, unit.ask("resolve", "undecided", unit.accepted, unit.held.values, new)
            if answer == "undecided":
                held.undecided += 1
                if held.undecided >= UNDECIDED:
                    unit.held = None
                return
            unit.held = None
            if answer == "confirm":
                before = unit.accepted
                self._accept(out, time, unit, held.values, held.time)
                if held.worked_out and worked_out:  # confirmed by values never read: a later reading may still undo them
                    unit.before = before
        if new == unit.accepted:
            unit.read_at, unit.gap = time, False
        elif unit.ask("is_unusual", True, unit.accepted, new):
            unit.held = _Held(new, time, worked_out=worked_out)
        else:
            self._accept(out, time, unit, new, time)

    def _undo(self, out: _Events, time: float, unit: _Unit, new: dict[str, Any], worked_out: bool) -> bool:
        """Whether `new` was taken as a reading against a change whose values were partly worked out (design 7.2). The rules
        are asked as if that change were still held: a reading they would take it back with waits, and a second that agrees
        with it (the change from the values before to the first, confirmed by the second) replaces the accepted values."""
        if unit.ask("resolve", "undecided", unit.before, unit.accepted, new) != "back":
            unit.undoing = None
            if not worked_out:  # every value read, and not against the change: it holds as a read one does
                unit.before = None
            return False
        if unit.undoing is not None and unit.ask("resolve", "undecided", unit.before, unit.undoing.values, new) == "confirm":
            unit.before = unit.undoing = unit.held = None
            self._accept(out, time, unit, new, time)
        else:
            unit.undoing = _Held(new, time)
        return True

    def _accept(self, out: _Events, time: float, unit: _Unit, new: dict[str, Any], read_at: float) -> None:
        old, across_gap = unit.accepted, unit.gap
        unit.accepted, unit.read_at, unit.gap = new, read_at, False
        if not getattr(unit.rules, "announced", True):
            return
        out.values.append(self._event("value_changed", time, unit.rules.frequent, old=None if old is None else MappingProxyType(old),
                                      new=MappingProxyType(new), first=old is None, across_gap=across_gap))

    # Events

    def _event(self, kind: str, time: float, frequent: bool = False, **data: Any) -> Callable[[int], Event]:
        """An event that still needs its number, which depends on the order."""
        stint = self._stint
        return lambda sequence: Event(kind, stint, time, sequence, MappingProxyType(data), frequent)

    def _number(self, out: _Events) -> list[Event]:
        events = []
        for make in (*out.stint, *out.other, *out.values):
            self._sequence += 1
            events.append(make(self._sequence))
        return events
