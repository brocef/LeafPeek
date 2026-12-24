"""Stretches of time that do not count: each second once."""

from __future__ import annotations

import math
import random

from leafpeek.helpers.stretches import Stretches


def test_stretches_that_touch_or_overlap_are_one():
    left_out = Stretches()
    for one in ((10, 20), (30, 40), (20, 25), (38, 50), (5, 5), (9, 8)):
        left_out.add(*one)
    assert left_out.all() == [(10, 25), (30, 50)] and left_out.seconds(0, 100) == 35 and left_out.seconds(22, 33) == 6
    left_out.forget(25)
    assert left_out.all() == [(30, 50)]


def test_one_that_goes_on():
    left_out = Stretches()
    left_out.begin("pause", 10)
    left_out.begin("pause", 15)
    left_out.begin("game", 5)
    assert left_out.since == 5 and left_out.all() == [(5, math.inf)] and left_out.seconds(0, 30) == 25
    left_out.end("game", 20)
    assert left_out.since == 10 and left_out.all() == [(5, math.inf)]  # the pause goes on
    left_out.cancel("pause")
    left_out.end("pause", 40)
    assert left_out.since is None and left_out.all() == [(5, 20)]


def test_against_a_count_of_each_second():
    chance = random.Random(7)
    for _ in range(300):
        left_out, seconds, begun = Stretches(), set(), {}
        for now in range(0, 200, 5):
            what, reason, start = chance.choice(("begin", "end", "cancel", "add", "")), chance.choice("abc"), now - chance.randrange(30)
            if what == "begin" and reason not in begun:
                begun[reason] = start
                left_out.begin(reason, start)
            elif what == "end" and reason in begun:
                seconds |= set(range(begun.pop(reason), now))
                left_out.end(reason, now)
            elif what == "cancel":
                begun.pop(reason, None)
                left_out.cancel(reason)
            elif what == "add":
                seconds |= set(range(start, now))
                left_out.add(start, now)
            whole = seconds.union(*(range(start, now + 50) for start in begun.values()))
            first, last = now - chance.randrange(100), now + chance.randrange(50)
            assert left_out.seconds(first, last) == len(whole & set(range(first, last)))
