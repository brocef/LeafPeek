"""EXP, mesos and items from the game's messages, each told once.

The same message often appears several times in a row, so what counts is how far the stack of lines moved since the last observation: that many lines are new.
"""

from __future__ import annotations

from statistics import median

from leafpeek.builtin.gain_messages import alike
from leafpeek.helpers import Helper
from leafpeek.tables.items import identify, known

FASTEST = 1.3  # the share of its strength a line can lose in a second (measured: up to 1.24, where the status bar confirms the messages)
SLOWEST = 0.1  # the share it loses at least (measured: 0.15)
USUAL = 0.2  # the share it normally loses at most
SHAKE = 0.02  # how far a measured strength can be off
GONE = 0.25
CLEAR = 0.6  # a line this strong is normally read

# All lines fade at one speed, which differs between recordings (0.1 to 1.2 a second) and hardly changes from one picture to the next. The numbers
# below were measured on the 86 recordings (work item 2026-12-19 on messages counted again). Where a range is given, every value in it counts the
# same messages when every picture is used.
START = 0.2  # the speed taken before any was seen: that of slow play, so that a line which hardly fades is not taken for a new one
LEAST = 0.15  # a speed counts as at least this: below it, the fading in one picture is no more than SHAKE
LIKELY = 1.5  # a new line has seldom faded by more than this many times the speed since the last picture (range: 1.2 to 2)
BRIGHTER = 0.06  # how much brighter than before something behind it can make a line look (measured: up to 0.055; range: 0.06 to 0.08)
HARDLY = 0.2  # lines that lost less than this share of what the speed says hardly faded (delicate: from 0.25 up, messages are told again)
STILL = 1.8  # what it costs to say that lines stayed which hardly faded (range: 1.6 to 2.5)


class Gains(Helper):
    name = "gains"
    produces = {"exp_received": True, "mesos_gained": True, "item_gained": True, "item_not_in_table": False}

    def __init__(self) -> None:
        self._start()

    def _start(self) -> None:
        self._lines: list | None = None  # what was last read in each place and when, newest first
        self._told: list[bool] = []
        self._item: list = []  # an item the table lacks, read once
        self._time = -1.0
        self._seen: tuple | None = None  # the lines last read, to tell a picture that stands still
        self._speed = START  # the share of their strength that the lines lost in a second when last seen

    def on_observation(self, events, state, emit) -> None:
        if any(e.kind == "stint_started" for e in events):
            self._start()
        now = state.get("gain_lines")
        if now is None:  # not read yet, or not any more, since nobody needs them: lines from before are not compared with later ones
            self._start()
            return
        if not now.visible:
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
            moved, self._speed = _moved(self._lines, lines, time, self._time, self._speed)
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
            # One message in six is read in one picture only, so a name the table has is told at its first reading: the reader leaves out
            # a line that could really say something else (`gain_messages._doubtful`). A name the table lacks is often a misreading, such
            # as the end of a name whose beginning was not found, and is told when it is read twice.
            if not known(line.item, line.category):
                if self._item[place] != name:
                    self._item[place] = name
                    return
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


def _moved(old: list, new: list, time: float, since: float, speed: float) -> tuple[int, float]:
    """How many lines are new: the number of places the old ones moved up that explains best what is seen now. `since` is the time of the last
    observation, and `speed` how fast the lines faded then. Also gives how fast they fade now."""
    if not any(new):
        return 0, speed
    expected = max(speed, LEAST)
    youngest = 1 - FASTEST * (time - since) - SHAKE  # a new line is at least this strong
    likely = 1 - min(FASTEST, LIKELY * expected) * (time - since) - SHAKE  # at the speed of the moment, it is at least this strong
    fresh = 1 - USUAL * (time - since) - SHAKE  # and normally this strong
    scores, stayed = [], []
    for moved in range(len(new) + 1):
        score = -0.02 * moved
        lines = []  # of each line that stayed: what it lost, in how many seconds, and its strength now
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
            elif _same(before, line) and _can_lose(lost := before.strength - line.strength, seconds, weak=line.strength < likely):
                # A line as strong as before is probably a new one, but only if it is strong: something bright behind a weaker one can hide the fading.
                score += 0.3 if lost < SLOWEST * seconds and line.strength >= fresh else 1
                lines.append((lost, seconds, line.strength))
            else:
                score -= 2
        # Lines that stop fading while play goes on are new ones with the same text. This is asked once for all lines and not for each, because they
        # fade together: when the game stands still for a moment, six different lines stop at once and are still the same six.
        if lines and lines[0][2] >= likely and median(lost - HARDLY * expected * seconds for lost, seconds, _ in lines) < -SHAKE:
            score -= STILL
        scores.append(score)
        stayed.append(lines)
    best = scores.index(max(scores))
    return best, median(lost / seconds for lost, seconds, _ in stayed[best]) if stayed[best] else speed


def _can_lose(lost: float, seconds: float, weak: bool) -> bool:
    """Whether one line can have lost this much strength. Only a line too weak to be a new one may look clearly brighter than before: a strong one
    that does is a new message with the same text."""
    return -(BRIGHTER if weak else SHAKE) <= lost <= FASTEST * seconds + 2 * SHAKE
