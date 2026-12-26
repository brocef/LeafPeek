"""Made-up evenings before the game and in it, to ask `Whereabouts` whether it ever names a wrong world: a simple truth of what the screen shows and
where the player really is, and pictures of it taken at any pace, with gaps, repeats, parts, other sizes and a window that is minimized."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from random import Random

import numpy as np

from leafpeek.builtin.world_channel import Seen
from leafpeek.engine.inputs import Observation
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason

PIXELS = np.zeros((1, 1, 3), np.uint8)  # the reader's answer is given beside it
SOME = Parts(None, False, {})
COVERED = {3, 4, 5, 6}
LAST = {"Windia": 40, "Zenith": 10}


@dataclass(frozen=True)
class Moment:
    """What the screen shows from this time on."""

    since: float
    shown: Seen | None  # None: no screen before play
    game: bool
    world: str | None  # where the player is; None while nothing is chosen
    channel: int | None
    switched: bool = False  # in play, or on the way there, after a change of character


class Evening:
    """What the player does. The shortest times are about as short as in the recordings, or shorter."""

    def __init__(self, random: Random) -> None:
        self.random, self.now, self.moments = random, 0.0, []
        self.slow = random.choice([0.1, 1.0])  # a player in a hurry takes hardly more than the shortest time for everything
        self.world, self.channel, self.switched = random.choice(list(LAST)), 1, False
        after = random.choice([self.login, self.play])
        for _ in range(random.randint(4, 12)):
            after = after()

    def shows(self, shown, least, most, game=False, chosen=True) -> None:
        where = (self.world, self.channel) if chosen else (None, None)
        self.moments.append(Moment(self.now, shown, game, *where, self.switched))
        self.now += self.random.uniform(least, least + self.slow * (most - least))

    def login(self):
        self.shows(Seen("login"), 1.0, 5.0, chosen=False)
        return self.channels

    def channels(self):
        chance, self.switched = self.random.random, False
        rolled = Seen("channels", True)
        self.shows(Seen("channels", False), 0.2, 0.5, chosen=False)
        self.shows(rolled, 0.75, 1.25, chosen=False)
        ring = None

        def grid(least, most, box=False):
            hidden = box and ring in COVERED
            self.shows(Seen("channels", True, self.world, box, True, None if hidden else ring), least, most, chosen=False)

        grid(0.2, 3.0)
        while chance() < 0.4:  # another world, or a look at the same one
            grid(0.05, 0.3, box=True)
            self.world, ring = self.random.choice(list(LAST)), None
            self.shows(rolled, 1.0, 1.3, chosen=False)
            grid(0.2, 2.0)
        while True:
            for _ in range(self.random.randint(0, 2)):
                ring = self.random.randint(1, LAST[self.world])
                grid(0.3, 3.0)
            if ring is None or chance() < 0.5:  # a double click, at once or on another channel
                ring = self.random.randint(1, LAST[self.world])
                grid(0.05, 0.3)
            grid(0.3, 1.5, box=True)
            if chance() < 0.75:
                break
            grid(0.4, 3.0)  # refused
        if chance() < 0.3:
            grid(0.05, 0.25)
        self.channel = ring
        self.shows(Seen("channels", False), 0.05, 0.3)  # the sign lags
        return self.characters

    def characters(self):
        self.shows(Seen("characters"), 0.3, 6.0)
        if self.random.random() < 0.2:  # the hand over the sign
            self.shows(Seen(None, False), 0.3, 3.0)
        does = self.random.random()
        if does < 0.3:  # "Back"
            return self.channels
        if does < 0.35:
            return self.login
        if self.switched:
            self.channel = self.random.randint(1, LAST[self.world])  # nobody saw whether it is another
        self.shows(Seen(None, False), 0.0, 0.25)
        return self.play

    def play(self):
        self.shows(None, 0.25, 3.0)
        for _ in range(self.random.randint(1, 4)):
            self.shows(None, 1.0, 10.0, game=True)
            if self.random.random() < 0.1:
                self.shows(None, 1.0, 30.0)  # something lies over the status bar
                self.shows(None, 0.5, 3.0, game=True)
            self.shows(None, 0.25, 1.0)  # another map
        self.shows(None, 0.5, 10.0, game=True)
        self.shows(None, 1.0, 1.5)
        if self.random.random() < 0.3:
            return self.login
        self.switched = True
        return self.characters


def pictures(evening: Evening, random: Random, stalls: bool):
    """Each observation, what the reader says of it, whether it has the status bar, whether its size is known, and what is true then. `stalls`: a
    browser's share gives nothing new for a while, and its page sends the last picture again each second."""
    a_second, gaps, less = random.uniform(1, 10), random.choice([0, 0.02, 0.1]), random.random() < 0.2
    sizes = random.random() < 0.1
    now, extra, at, whole, last, known, until = random.random(), 0.0, 0, None, None, True, 0.0
    while now < evening.now:
        while at + 1 < len(evening.moments) and evening.moments[at + 1].since <= now:
            at += 1
        true, time = evening.moments[at], 100.0 + now + extra
        if sizes and now >= until:
            known, until = random.random() < 0.7, now + random.uniform(1, 15)
        in_part = less and whole is not None and now - whole < 2.0
        if not in_part:
            whole = now
        shown = true.shown
        if shown is not None and shown.screen != "channels" and random.random() < 0.03:
            shown = Seen(None, False)
        again = last == at and random.random() < 0.3
        yield Observation(time, None, PIXELS, None, again, SOME if in_part else None), None if in_part or not known else shown, true.game, known, true
        last = at
        now += random.uniform(0.8, 1.2) / a_second
        if random.random() < gaps:
            if random.random() < 0.3:  # minimized: the player can do nothing meanwhile
                begun, moving = time, 1 / a_second
                for step in range(int(random.uniform(0.2, 0.8) / moving)):  # as on a Mac, the window shrinks and has odd sizes
                    time += moving
                    yield Observation(time, None, PIXELS, None), None, False, False, true
                for _ in range(random.randint(1, 40)):
                    time += 0.25
                    yield Observation(time, None, None, CaptureReason.MINIMIZED), None, False, True, None
                for step in range(int(random.uniform(0.2, 0.8) / moving)):
                    time += moving
                    yield Observation(time, None, PIXELS, None), None, False, False, true
                extra += time - begun
            elif stalls and not in_part and random.random() < 0.5:
                for step in range(1, random.randint(2, 15)):
                    yield Observation(time + step, None, PIXELS, None, True), shown if known else None, true.game, known, None
                now += step
            else:
                gap = random.uniform(0.2, 8.0)
                if random.random() < 0.5:
                    for step in range(1, int(gap / 0.25)):
                        yield Observation(time + 0.25 * step, None, None, CaptureReason.TIMED_OUT), None, False, True, None
                now += gap


def count(seed: int, sessions: int, make, stalls: bool = False, large: bool = False, anywhere: bool = False) -> Counter:
    """Of so many evenings: those with a wrong world or a wrong channel (the engine logs it once, on entering), how many pictures of play had the world, and
    how often it was lost without need: the player was still in it, or on the way to another character. `large`: pictures of 2560 x 1440, which never show a ring; and at some moment of play the
    game takes another size inside them, so that no screen before play is recognised from then on. `anywhere`: at any moment, not only in play."""
    found: Counter = Counter()
    for number in range(sessions):
        random = Random(f"{seed} {number}")
        where, wrong, before = make(), set(), None
        elsewhere, moment = False, random.uniform(0, 200)
        for seen, shown, game, known, true in pictures(Evening(random), random, stalls):
            if large:
                elsewhere = elsewhere or (game or anywhere) and seen.pixels is not None and seen.time > moment
                shown = None if elsewhere or shown is None else replace(shown, grid=False, ring=None)
            entered = where.see(seen, shown, game, known, not large)
            if before is not None and where.server is None and (true is None or true.world is not None):
                found["world lost without need"] += 1
                wrong.add("world lost")
            before = where.server
            if true is None or true.world is None:
                continue
            if where.server not in (None, true.world):
                wrong.add("wrong world")
                if true.game:
                    wrong.add("wrong world in play")
            if where.channel not in (None, true.channel):
                wrong.add("wrong channel in the log" if entered else "wrong channel kept")
            if true.game:
                after = "play after a switch" if true.switched else "play"
                found[after] += 1
                found[f"{after}, world known"] += where.server is not None
        found.update(wrong)
    return found
