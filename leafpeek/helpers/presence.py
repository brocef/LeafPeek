"""Whether the player is there, from what the game shows and from nothing else (design section 2: never from the keys or the mouse).

A sign is something that seldom happens unless somebody plays: EXP that rises, a gain message, HP or MP that falls, another map, a window that opens or closes, another
page of a shop, another item under the pointer, the game coming back. HP and MP that rise are none, nor is EXP that falls, nor the rows of a shop, which change by
themselves when somebody buys. In doubt the player is there."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    from leafpeek.plugin import Event, State

AWAY_AFTER = 120.0  # seconds without a sign; while grinding the longest silence was 41 s (work item 2026-12-24)
GAP = 5.0  # seconds between two pictures after which nothing is known of the time between them
WINDOWS = {"shop": "a shop", "player_shop": "a shop", "inventory": "the inventory", "descriptions": "an item's details"}  # by their readers, as in `state.areas`
MESSAGES = "exp_received", "mesos_gained", "item_gained", "item_not_in_table"


class Silence(NamedTuple):
    """A time without a sign, that a sign ended."""

    start: float
    end: float
    sign: str  # what ended it, in fixed words: nothing read from the game
    away: bool  # whether it was long enough to be away


class Presence:
    """Give it each state and each event, in the order in which they come. Each of `see`, `hear` and `sign` gives the silence that a sign just ended, or None. Times are
    those of the pictures, so that a state which comes before its event makes no difference."""

    def __init__(self, time: float, away_after: float = AWAY_AFTER) -> None:
        self.away_after = away_after
        self._quiet_since = self._last_picture = time
        self._found_at: float | None = None  # the picture that made the time long enough; None while the player is there
        self._values: dict[str, Any] = {}  # what was last read of each
        self._windows: frozenset[str] | None = None

    @property
    def away_since(self) -> float | None:
        """The last sign, once the player is away."""
        return None if self._found_at is None else self._quiet_since

    def sign(self, time: float, name: str) -> Silence | None:
        if time <= self._quiet_since:
            return None  # told late, after a newer one
        ended = Silence(self._quiet_since, time, name, self._found_at is not None)
        self._quiet_since, self._found_at = time, None
        return ended

    def hear(self, event: Event) -> Silence | None:
        kind, data = event.kind, event.data
        if kind == "exp_progress":
            name = "EXP" if (data["amount"] or 0) > 0 else ""
        elif kind in MESSAGES:
            name = "a gain message"
        elif kind == "stint_started":
            name = "a new character"
        elif kind == "game_window_found" or kind == "capture_resumed" and data.get("reason") == "minimized":
            name = "the game is back"
        else:
            name = ""
        if not name:
            return None
        if self._found_at is not None and self._quiet_since < event.time <= self._found_at:
            self._found_at = None  # it was in the very picture that made the time long enough, or in one before it, and is told only now: they were not away
        return self.sign(event.time, name)

    def see(self, state: State) -> Silence | None:
        """Nothing without a picture. A picture handed in again, as a browser's share does while the game's window stands still, counts as one: that is time without a sign."""
        time = state.picture_time
        if time is None or time < self._last_picture:
            return None
        # Nothing is known of a gap, so the time begins again after it. One as long as the whole time, such as the computer's sleep, is judged by the first picture after it:
        # with a sign in it somebody played meanwhile, and without one they were away.
        if GAP < time - self._last_picture < self.away_after and self._found_at is None:
            self._quiet_since = max(self._quiet_since, time)
        self._last_picture = time
        if name := self._found(state):
            return self.sign(time, name)
        if self._found_at is None and time - self._quiet_since >= self.away_after:
            self._found_at = time
        return None

    def _found(self, state: State) -> str:
        """The first sign in this state against the one before, or "". Takes in all of it."""
        found = []
        for name, area in state.areas.items():
            if area.reason == "not_needed":  # what it showed before is long past when a plugin that needs it is turned on again
                self._values.pop(name, None)
        for name, value in self._read(state).items():
            before = self._values.get(name)
            self._values[name] = value
            if before is not None and _is_sign(name, before, value):
                found.append(NAMES[name])
        if state.areas:  # with none at all nothing was looked at, as while a capture fails for a moment, and that closes no window
            windows = frozenset(name for name in WINDOWS if name in state.areas)
            if self._windows is not None:
                found += [WINDOWS[name] for name in sorted(windows ^ self._windows)]
            self._windows = windows
        return found[0] if found else ""

    @staticmethod
    def _read(state: State) -> dict[str, Any]:
        """What reads in this picture of the values that can hold a sign."""
        now = {name: value.value for name, value in state.values.items() if name in NAMES and value.visible and value.value is not None}
        if "player_shop" in now and (now["player_shop"].get("scroll_position") if isinstance(now["player_shop"], Mapping) else None) is None:
            del now["player_shop"]
        if not now.get("descriptions"):
            now.pop("descriptions", None)
        return now


NAMES = {"exp": "EXP", "hp": "HP", "mp": "MP", "map": "another map", "player_shop": "another page of a shop", "descriptions": "another item"}


def _is_sign(name: str, before: Any, now: Any) -> bool:
    if name == "exp":
        return now > before
    if name in ("hp", "mp"):
        return now < before
    if name == "player_shop":
        return now["scroll_position"] != before["scroll_position"]
    if name == "descriptions":  # of the item under the pointer. Its stats may not read in one picture, so they say something only when both are there
        one, other = before[0], now[0]
        return one["name"] != other["name"] or None not in (one["equipment"], other["equipment"]) and one["equipment"] != other["equipment"]
    return now != before
