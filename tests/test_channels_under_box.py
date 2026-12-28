"""The channels 11 to 14 while the box "Connecting to server" lies over a part of their ring, and whether reading them can ever name a wrong channel:
made-up logins against a simple truth of the screen (work item 2026-12-06-detect-the-server-and-channel-..., the spec's section 9 and criterion 6)."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from functools import cache
from random import Random

import cv2
import login_screens as screens
import numpy as np
import pytest
from chrome_like import chrome_like, windows_like
from test_before_play import doubled, real

from leafpeek.builtin import before_play, world_channel
from leafpeek.builtin.world_channel import Seen
from leafpeek.engine.inputs import Observation
from leafpeek.engine.whereabouts import Whereabouts
from leafpeek.platform.base import CaptureReason

NEW, OLD = "login-channel-2026-12-25", "auto-new-level-digit-20261216-130102"
PARTLY, HIDDEN = range(11, 15), range(3, 7)
HAND = (46, 6)  # over the ring's right side
SENT = pytest.mark.parametrize("send", [lambda p: p, chrome_like, lambda p: chrome_like(doubled(p)), windows_like], ids=["exact", "browser", "double size", "browser on Windows"])


def read(pixels):
    return world_channel.read(before_play.book_at(pixels))


# Reading

def around(channel):
    """The place of a channel's ring in the picture, with its soft edge."""
    (x, y), (height, width) = world_channel.cell(channel), world_channel.ring().shape
    x, y = x + world_channel.RING[0] - 2, y + world_channel.RING[1] - 2
    return np.s_[y:y + height + 4, x:x + width + 4]


def ringed(onto, channel, hand=None):
    """The real picture `onto` with the real ring of channel 27 moved to this one, beneath the box."""
    with_ring, without, made = real(NEW, 101)[around(27)], real(NEW, 60)[around(27)], onto.copy()
    ring = (cv2.absdiff(with_ring, without).max(2) > 12) & (cv2.dilate(world_channel.red(with_ring).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    made[around(channel)][ring] = with_ring[ring]
    left, top, width, height = world_channel.BOX
    made[top:top + height, left:left + width] = onto[top:top + height, left:left + width]
    if hand is not None:
        pointer = screens.pictures.read(screens.TEMPLATES / "pointer-hand" / "pointing.png", cv2.IMREAD_UNCHANGED)
        (x, y), solid = world_channel.cell(channel), pointer[..., 3] > 0
        made[y + hand[1]:, x + hand[0]:][:32, :32][solid] = pointer[..., :3][solid]
    return made


@pytest.mark.owner_data  # reads the owner's recordings
@SENT
@pytest.mark.parametrize("hand", [None, HAND], ids=["free", "hand"])
def test_a_real_ring_under_the_real_box_is_read_beside_it(send, hand):
    """No login into one of these channels was recorded, so the ring is another channel's."""
    for channel in (*PARTLY, *HIDDEN, 2, 7, 10, 15, 19, 20, 21, 22):
        assert read(send(ringed(real(NEW, 67), channel, hand))) == Seen("channels", True, "Windia", True, True, None if channel in HIDDEN else channel)


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording, without, number", [(NEW, 66, 67), (NEW, 83, 84), (NEW, 105, 106), (OLD, 5, 4)])
def test_where_the_box_lies(recording, without, number):
    """To the pixel: each one of it is another than in the picture beside, and the first ones around it are the same."""
    left, top, width, height = world_channel.BOX
    changed = cv2.absdiff(real(recording, without), real(recording, number)).max(2) > 0
    changed = changed[-before_play.NORMAL[1]:][top - 1:top + height + 1, left - 1:left + width + 1]
    middle = changed[20:-20, 20:-20]
    assert middle.mean() > 0.9 and changed[1, 20:-20].all() and changed[-2, 20:-20].all() and changed[20:-20, 1].all() and changed[20:-20, -2].all()
    assert not changed[0].any() and not changed[-1].any() and not changed[:, 0].any() and not changed[:, -1].any()


@pytest.mark.parametrize("channel", PARTLY)
def test_half_of_what_the_box_leaves_is_none(channel):
    made = screens.channels(ring=channel, box=True)
    x, y = world_channel.cell(channel)
    made[455:480, x + 24:x + 76] = screens.PAPER
    assert read(made).ring is None


@pytest.mark.parametrize("channel", PARTLY)
def test_without_the_box_the_whole_ring_is_asked_for(channel):
    """Something else that hides its upper part is not the box."""
    made = screens.channels(ring=channel, box=True)
    x, y, width, height = world_channel.CONNECTING
    made[y:y + height, x:x + width] = screens.BOX
    assert read(made) == Seen("channels", True, "Windia", False, True, None)


@pytest.mark.parametrize("last, read_as", [(11, None), (12, None), (14, None), (15, 11)])
def test_a_label_under_the_box_proves_no_channel(last, read_as):
    """In a world whose last channel is one of these, its own label is hidden and no later one is there. No such world is known."""
    assert read(screens.channels(ring=11, box=True, last=last)) == Seen("channels", True, "Windia", True, True, read_as)


# Made-up logins

LAST = {"Windia": 40, "Zenith": 10}
COMING, CHARACTERS, ROLLED = Seen("channels", False), Seen("characters"), Seen("channels", True)


@cache
def grid(world, ring, box):
    """What the reader says of such a picture. The hand lies over the ring, as after a click."""
    return read(screens.channels(ring, box, world, hand=None if ring is None else HAND))


def as_before(shown):
    """The same when the whole ring was asked for under the box too."""
    return replace(shown, ring=None) if shown.connecting and shown.ring in PARTLY else shown


class Login:
    """What the screen shows and what the player does until the characters come. The box takes no clicks, as the spec assumes. `quickest`: the seconds
    between two choices, at least. `box`: how long the box stays, at least. A double click and the box took 0.49 seconds in the quickest recording."""

    def __init__(self, random, quickest, box):
        self.random, self.now, self.screens = random, 0.0, []
        self.world, self.ring = random.choice(["Windia"] * 4 + ["Zenith"]), None
        self.lasts(self.at_grid(), 0.2, 2.0)
        while True:
            for _ in range(random.choice([0, 0, 1, 2])):
                self.click()
                self.lasts(self.at_grid(), quickest, 2.0)
            if self.ring is None or random.random() < 0.6:  # a double click, on the ringed channel or on another
                self.click()
                self.lasts(self.at_grid(), 0.05, 0.3)
            chosen = self.ring
            self.lasts(self.at_grid(box=True), box, 1.5)
            if random.random() < 0.15:  # it was another world that was clicked
                self.lasts(ROLLED, 0.7, 1.3)
                self.world, self.ring = random.choice(list(LAST)), None
                self.lasts(self.at_grid(), 0.2, 2.0)
            elif random.random() < 0.6:
                break
            else:  # refused
                self.lasts(self.at_grid(), quickest, 2.0)
        if random.random() < 0.3:  # the box goes before the characters come
            self.lasts(self.at_grid(), 0.02, 0.25)
        self.channel = chosen
        self.lasts(COMING, 0.02, 0.3)
        self.lasts(CHARACTERS, 1.0, 1.0)

    def click(self):
        near = [*HIDDEN, *PARTLY] if self.world == "Windia" else HIDDEN
        self.ring = self.random.choice(near) if self.random.random() < 0.5 else self.random.randint(1, LAST[self.world])

    def at_grid(self, box=False):
        return grid(self.world, self.ring, box)

    def lasts(self, shown, least, most):
        self.screens.append((self.now, shown))
        self.now += self.random.uniform(least, most)


def pictures(login, random, rate, failing):
    """What is seen of it at this pace, with the time. None for a picture that failed; `failing` is how often a run of these begins."""
    now, at, fails_until = random.uniform(0, 1 / rate), 0, 0.0
    while now < login.now:
        while at + 1 < len(login.screens) and login.screens[at + 1][0] <= now:
            at += 1
        if random.random() < failing:
            fails_until = now + random.uniform(0, 1.2)
        yield now, None if now < fails_until else login.screens[at][1]
        now += random.uniform(0.9, 1.1) / rate


def entered(looks, reader=lambda shown: shown):
    """The channel that is known when the characters are there."""
    where = Whereabouts()
    for time, shown in looks:
        if shown is None:
            where.see(Observation(100.0 + time, None, None, CaptureReason.TIMED_OUT), None, False, True)
        else:
            where.see(Observation(100.0 + time, None, screens.BOOK, None), reader(shown), False, True)
    return where.channel


def logins(rate, number, quickest=0.25, box=0.3, failing=0.0, seed=0):
    """Counts of right, wrong and unknown channels, with the whole ring asked for ("before") and as it is now ("now"), for each group of channels."""
    found = Counter()
    for one in range(number):
        random = Random(f"{seed} {rate} {quickest} {box} {failing} {one}")
        login = Login(random, quickest, box)
        looks, group = list(pictures(login, random, rate, failing)), "11 to 14" if login.channel in PARTLY else "3 to 6" if login.channel in HIDDEN else "others"
        before, now = entered(looks, as_before), entered(looks)
        for name, known in (("before", before), ("now", now)):
            found[name, group, "unknown" if known is None else "right" if known == login.channel else "wrong"] += 1
        found["newly wrong"] += now not in (before, login.channel)
        found[login.channel] += now == login.channel
    return found


@pytest.mark.parametrize("rate, failing", [(8, 0), (4, 0), (2, 0), (1, 0), (8, 0.05), (4, 0.05)])
def test_no_order_of_clicks_gives_a_wrong_channel_that_gave_none_before(rate, failing):
    """Refusals, double clicks and other worlds among them, and pictures that fail for up to 1.2 seconds."""
    found = logins(rate, 4000, failing=failing)
    assert found["newly wrong"] == 0
    for group in ("3 to 6", "others"):  # nothing but the four channels changed
        assert all(found["now", group, what] == found["before", group, what] for what in ("right", "wrong", "unknown"))
    if rate >= 4 and not failing:
        assert sum(found["now", group, "wrong"] for group in ("11 to 14", "3 to 6", "others")) == 0
        assert found["now", "11 to 14", "unknown"] == 0 < found["before", "11 to 14", "unknown"]
        assert all(found[channel] for channel in range(1, 41) if channel not in HIDDEN or rate == 8)


@pytest.mark.parametrize("channel", PARTLY)
def test_a_ring_half_hidden_gets_no_more_time_than_one_without_the_box(channel):
    """After a refusal the player could have chosen 4, whose ring the box hides, while no pictures came."""
    looks = [(0.0, grid("Windia", None, False)), (0.25, grid("Windia", channel, True))]
    assert entered([*looks, (0.6, CHARACTERS)]) == channel
    assert entered([*looks, (0.61, CHARACTERS)]) is None
    looks = [(0.0, grid("Windia", None, False)), (0.25, grid("Windia", 27, True))]
    assert entered([*looks, (0.85, CHARACTERS)]) == 27 and entered([*looks, (0.86, CHARACTERS)]) is None


def test_a_refusal_and_then_a_channel_that_the_box_hides():
    looks = [(0.0, grid("Windia", 12, True)), (0.25, grid("Windia", 12, False)), (0.5, grid("Windia", 4, True)), (0.75, COMING), (1.0, CHARACTERS)]
    assert entered(looks) is None
