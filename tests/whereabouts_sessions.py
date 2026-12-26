"""Made-up evenings before the game and in it, to ask `Whereabouts` whether it ever names a wrong world or channel: a simple truth of what the screen shows and
where the player really is, and pictures of it taken at any pace, with gaps, repeats, parts, other sizes and a window that is minimized."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from random import Random

import numpy as np

from leafpeek.builtin.world_channel import Seen
from leafpeek.builtin.change_channel import ChannelWindow
from leafpeek.engine.inputs import Observation
from leafpeek.engine.whereabouts import Look
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason

PIXELS = np.zeros((1, 1, 3), np.uint8)  # the reader's answer is given beside it
SOME, WITH_BAR = Parts(None, False, {}), Parts(None, False, {"status_bar": (0, 0, 1, 1)})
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
    bright: bool = False  # in play and not dark
    map: str | None = None  # the name on the minimap, if it reads
    window: int | None = None  # the channel that the window "Change Channel" shows, if it reads
    shop: bool = False  # the Cash Shop is open
    away: float = 0.0  # how long the player minimizes the game from here on, while it goes on


class Evening:
    """What the player does. The shortest times are about as short as in the recordings, or shorter."""

    def __init__(self, random: Random) -> None:
        self.random, self.now, self.moments = random, 0.0, []
        self.slow = random.choice([0.1, 1.0])  # a player in a hurry takes hardly more than the shortest time for everything
        self.world, self.channel, self.switched = random.choice(list(LAST)), 1, False
        self.map = 1
        after = random.choice([self.login, self.play])
        for _ in range(random.randint(4, 12)):
            after = after()

    def shows(self, shown, least, most, game=False, chosen=True, **more) -> None:
        where = (self.world, self.channel) if chosen else (None, None)
        self.moments.append(Moment(self.now, shown, game, *where, self.switched, **more))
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
        for _ in range(self.random.randint(1, 6)):
            self.bright(1.0, 10.0)
            does = self.random.random()
            if does < 0.1:
                self.shows(None, 1.0, 30.0, bright=True)  # something lies over the status bar
                self.bright(0.5, 3.0)
            elif does < 0.5:
                self.portal()
            elif does < 0.75:
                self.change()
            elif does < 0.85:  # with Up held beside a portal, or a change right after one
                self.change()
                self.bright(0.0, 0.5)
                self.portal()
            elif does < 0.92:
                self.portal()
                self.change(at_once=True)
            else:  # the Cash Shop
                self.dark(0.5, 1.0)
                self.shows(None, 0.5, 40.0, bright=True, shop=True)
                if self.random.random() < 0.3:  # the connection is lost there
                    self.shows(None, 1.0, 1.5)
                    return self.login
                self.dark(0.5, 1.0)
        self.bright(0.5, 10.0)
        self.shows(None, 1.0, 1.5)  # as short as a way out can be, so without a fading picture of the game in it
        if self.random.random() < 0.3:
            return self.login
        self.switched = True
        return self.characters

    def bright(self, least, most, window=None, **more) -> None:
        """The game, sometimes with something over the map's name."""
        self.shows(None, least, most, game=True, bright=True, map=None if self.random.random() < 0.1 else str(self.map), window=window, **more)

    def dark(self, least, most) -> None:
        """The screen fades out and in again, with the status bar still found at both ends."""
        self.shows(None, 0.1, 0.25, game=self.random.random() < 0.5)
        self.shows(None, least - 0.2, most - 0.2)
        self.shows(None, 0.1, 0.25, game=self.random.random() < 0.5)

    def portal(self) -> None:
        """As in the recordings: 1.00 to 1.37 seconds from bright to bright at 4 pictures a second."""
        self.dark(0.75, 1.25)
        self.map += self.random.random() < 0.9  # some maps have one title

    def change(self, at_once=False) -> None:
        """The window, perhaps a refusal, and another channel on the same map: 1.52 seconds dark or more. The new one counts from the first bright picture."""
        reads = None if at_once or self.random.random() < 0.3 else self.channel
        self.bright(0.3, 3.0, reads)
        while self.random.random() < 0.3:
            self.bright(0.5, 2.0, reads)
        away = self.random.uniform(0.5, 6.0) if self.random.random() < 0.15 else 0.0
        self.bright(0.05, 0.3, reads, away=away)
        self.dark(1.52, 2.5)
        self.channel = self.random.randint(1, LAST[self.world])
        if self.random.random() < 0.4:  # opened again, at once or later
            self.bright(0.0, 3.0)
            self.bright(0.3, 3.0, self.channel)


def pictures(evening: Evening, random: Random, stalls: bool, longest: int = 15):
    """Each observation, what the reader says of it, whether it has the status bar, whether its size is known, what is true then, what the picture shows of play, and whether it is a
    whole one of the Cash Shop. `stalls`: a browser's share gives nothing new for a while, and its page sends the last picture again each second, also each black one like the last,
    for `longest` seconds at most. When those are more than 15, many stalls begin in the Cash Shop."""
    a_second, gaps, less = random.uniform(1, 10), random.choice([0, 0.02, 0.1]), random.random() < 0.2
    sizes = random.random() < 0.1
    now, extra, at, whole, last, known, until = random.random(), 0.0, 0, None, None, True, 0.0
    left: set[int] = set()
    while now < evening.now:
        while at + 1 < len(evening.moments) and evening.moments[at + 1].since <= now:
            at += 1
        true, time = evening.moments[at], 100.0 + now + extra
        if true.away and at not in left:  # minimized right after the click, while the game goes on
            left.add(at)
            for step in range(int(true.away / 0.25)):
                yield Observation(time + 0.25 * step, None, None, CaptureReason.MINIMIZED), None, False, True, None, None, False
            now += true.away
            continue
        if sizes and now >= until:
            known, until = random.random() < 0.7, now + random.uniform(1, 15)
        in_part = less and whole is not None and now - whole < 2.0
        if not in_part:
            whole = now
        shown = true.shown
        if shown is not None and shown.screen != "channels" and random.random() < 0.03:
            shown = Seen(None, False)
        black = stalls and true.shown is None and not true.game and not true.bright  # one black picture is like another
        again = last == at and (black or random.random() < 0.3)
        with_bar = not in_part or random.random() < 0.7
        window = None if in_part or true.window is None or true.world is None else ChannelWindow(true.world, true.window)
        look = Look(true.bright, true.map if not in_part or random.random() < 0.7 else None, window) if with_bar and known and not again and true.shown is None else None
        parts = None if not in_part else WITH_BAR if with_bar else SOME
        yield Observation(time, None, PIXELS, None, again, parts), None if in_part or not known else shown, true.game and with_bar, known, true, look, true.shop and known and not in_part
        last = at
        now += random.uniform(0.8, 1.2) / a_second
        in_shop = stalls and longest > 15 and true.shop and not in_part and random.random() < 0.2
        if in_shop or random.random() < gaps:
            if not in_shop and random.random() < 0.3:  # minimized: the player can do nothing meanwhile
                begun, moving = time, 1 / a_second
                for step in range(int(random.uniform(0.2, 0.8) / moving)):  # as on a Mac, the window shrinks and has odd sizes
                    time += moving
                    yield Observation(time, None, PIXELS, None), None, False, False, true, None, False
                for _ in range(random.randint(1, 40)):
                    time += 0.25
                    yield Observation(time, None, None, CaptureReason.MINIMIZED), None, False, True, None, None, False
                for step in range(int(random.uniform(0.2, 0.8) / moving)):
                    time += moving
                    yield Observation(time, None, PIXELS, None), None, False, False, true, None, False
                extra += time - begun
            elif in_shop or stalls and not in_part and random.random() < 0.5:
                for step in range(1, random.randint(2, longest)):
                    yield Observation(time + step, None, PIXELS, None, True), shown if known else None, true.game, known, None, None, true.shop and known
                now += step
            else:
                gap = random.uniform(0.2, 8.0)
                if random.random() < 0.5:
                    for step in range(1, int(gap / 0.25)):
                        yield Observation(time + 0.25 * step, None, None, CaptureReason.TIMED_OUT), None, False, True, None, None, False
                now += gap


def count(seed: int, sessions: int, make, stalls: bool = False, large: bool = False, anywhere: bool = False, resizes: float = 0.0,
          longest: int = 15) -> Counter:
    """Of so many evenings: those with a wrong world or a wrong channel (the engine logs it once, on entering), how many pictures of play had the world, and
    how often it was lost without need: the player was still in it, or on the way to another character. `large`: pictures of 2560 x 1440, which never show a ring; and at some moment of play the
    game takes another size inside them, so that no screen before play is recognised from then on. `anywhere`: at any moment, not only in play.
    `resizes`: the size changes again and again instead, there and back, each time after so many seconds on average and also in the Cash Shop."""
    found: Counter = Counter()
    for number in range(sessions):
        random = Random(f"{seed} {number}")
        where, wrong, before = make(), set(), None
        elsewhere, moment, change = False, random.uniform(0, 200), Random(f"size {seed} {number}")
        size_until = 100.0
        for seen, shown, game, known, true, look, shop in pictures(Evening(random), random, stalls, longest):
            if large:
                if not resizes:
                    elsewhere = elsewhere or (game or anywhere) and seen.pixels is not None and seen.time > moment
                elif seen.time > size_until:
                    elsewhere, size_until = change.random() < 0.5, seen.time + change.expovariate(1 / resizes)
                shown = None if elsewhere or shown is None else replace(shown, grid=False, ring=None)
            entered = where.see(seen, shown, game, known, not large, look, shop and not elsewhere)
            if before is not None and where.server is None and (true is None or true.world is not None):
                found["world lost without need"] += 1
                found["world lost in the Cash Shop"] += shop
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
            if true.shop:
                found["the Cash Shop"] += 1
                found["the Cash Shop, world known"] += where.server is not None
            if true.game:
                after = "play after a switch" if true.switched else "play"
                found[after] += 1
                found[f"{after}, world known"] += where.server is not None
                found["play, channel known"] += where.channel is not None
                found["channel wrong in a picture of play"] += true.bright and where.channel not in (None, true.channel)
        found.update(wrong)
    return found
