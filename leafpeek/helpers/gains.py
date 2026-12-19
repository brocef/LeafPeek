"""EXP, mesos and items from the game's messages, each told once.

The same message often appears several times in a row, so what counts is how far the stack of lines moved since the last observation: that many lines are new.
"""

from __future__ import annotations

from leafpeek.builtin.gain_messages import alike
from leafpeek.helpers import Helper
from leafpeek.tables.items import identify, known

FASTEST = 1.15  # the share of its strength a line can lose in a second (measured: up to 1.05)
SLOWEST = 0.1  # the share it loses at least (measured: 0.15)
USUAL = 0.2  # the share it normally loses at most
SHAKE = 0.02  # how far a measured strength can be off
SURE = 0.95  # an item's name this strong is believed at once
GONE = 0.25
CLEAR = 0.6  # a line this strong is normally read


class Gains(Helper):
    name = "gains"
    produces = {"exp_received": True, "mesos_gained": True, "item_gained": True, "item_not_in_table": False}

    def __init__(self) -> None:
        self._start()

    def _start(self) -> None:
        self._lines: list | None = None  # what was last read in each place and when, newest first
        self._told: list[bool] = []
        self._item: list = []  # an item read once
        self._time = -1.0
        self._seen: tuple | None = None  # the lines last read, to tell a picture that stands still

    def on_observation(self, events, state, emit) -> None:
        if any(e.kind == "stint_started" for e in events):
            self._start()
        now = state.get("gain_lines")
        if now is None or not now.visible:
            return
        lines, time = list(now.value), now.read_at
        if time == self._time:  # not read again, for example during an identity check
            return
        if self._lines is not None and any(lines) and tuple(lines) == self._seen:
            # Exactly the lines of the last picture: the picture stands still, as when the browser share sends its last one again
            # while the game's window does not change, so the game showed no time passing. Nothing is new, and the time kept for
            # each line moves on with the clock, so that the next picture is compared with these lines as they were just now.
            step = time - self._time
            self._lines = [old and (old[0], old[1] + step) for old in self._lines]
            self._time = time
            return
        self._seen = tuple(lines)
        if self._lines is None:
            self._lines = [line and (line, time) for line in lines]
            self._told, self._item = [line is not None for line in lines], [None] * len(lines)
        else:
            moved = _moved(self._lines, lines, time, self._time)
            size, fresh = len(lines), [None] * moved
            self._told = ([False] * moved + self._told)[:size]
            self._item = (fresh + self._item)[:size]
            before = (fresh + self._lines)[:size]
            self._lines = [(line, time) if line else _kept(old, time) for line, old in zip(lines, before)]
            for place in reversed(range(size)):  # the oldest first
                if lines[place] is not None and not self._told[place]:
                    self._tell(place, lines[place], emit)
        self._time = time

    def _tell(self, place: int, line, emit) -> None:
        if line.kind == "item":
            name = (line.item, line.amount, line.category)
            # Something bright behind a faded name can turn one letter into another, so such a name is believed when read twice. A name
            # found by drawing (from a browser's pictures) is a whole known name or nothing, and is often in one picture only.
            if line.strength < SURE and not line.drawn and self._item[place] != name:
                self._item[place] = name
                return
            if not known(line.item, line.category):  # a misreading, such as the end of a name whose beginning was not found
                emit("item_not_in_table", item=line.item, count=line.amount, category=line.category)
            else:
                found = identify(line.item, line.category)
                emit("item_gained", item=found.name if found else line.item, count=line.amount, category=line.category, id=found.id if found else None,
                     ids=list(found.ids) if found else [])
        elif line.kind == "mesos":
            emit("mesos_gained", amount=line.amount)
        else:
            emit("exp_received", amount=line.amount, party_bonus=line.kind == "party_exp")
        self._told[place] = True


def _kept(old, time: float):
    """A line that could not be read this time, until it has probably faded away."""
    return old if old and old[0].strength - (time - old[1]) / 3 > 0.08 else None


def _same(old, new) -> bool:
    """Whether two lines can be one message. Two items with the same count are two messages, unless their names are alike (`alike`)."""
    return (old.kind, old.amount) == (new.kind, new.amount) and (old.kind != "item" or alike(old, new))


def _moved(old: list, new: list, time: float, since: float) -> int:
    """How many lines are new: the number of places the old ones moved up that explains best what is seen now. `since` is the time of the last observation."""
    if not any(new):
        return 0
    youngest = 1 - FASTEST * (time - since) - SHAKE  # a new line is at least this strong
    fresh = 1 - USUAL * (time - since) - SHAKE  # and normally this strong
    scores = []
    for moved in range(len(new) + 1):
        score = -0.02 * moved
        for place, line in enumerate(new):
            if place < moved:
                score += -0.3 if line is None else 0.5 if line.strength >= youngest else -2
                continue
            before, read_at = old[place - moved] or (None, time)
            seconds = time - read_at
            if before is None:
                score -= 0.4 if line else 0
            elif line is None:
                if before.strength - FASTEST * seconds - SHAKE > CLEAR:
                    score -= 0.5  # it must still be here
                elif before.strength - USUAL * seconds > CLEAR:
                    score -= GONE  # it should still be here, unless it faded quickly
            elif _same(before, line) and -SHAKE <= (lost := before.strength - line.strength) <= FASTEST * seconds + 2 * SHAKE:
                # A line as strong as before is probably a new one, but only if it is strong: something bright behind a weaker one can hide the fading.
                score += 0.3 if lost < SLOWEST * seconds and line.strength >= fresh else 1
            else:
                score -= 2
        scores.append(score)
    return scores.index(max(scores))
