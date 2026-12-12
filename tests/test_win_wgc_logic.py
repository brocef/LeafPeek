"""What the Windows capture session does with each picture (spec decision 1, review 1), with a fake frame pool and fake
pictures, so it runs on any computer."""

import threading
import time
from types import SimpleNamespace

import pytest

from leafpeek.platform.base import Size
from leafpeek.platform.win.session import Replaced
from leafpeek.platform.win.wgc import Held, Newest


class FakeFrame:
    def __init__(self, width, height):
        self.content_size = SimpleNamespace(width=width, height=height)
        self.closed = 0

    def close(self):
        self.closed += 1


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        self.now += 1.0
        return self.now


def newest(size=Size(1016, 739)):
    recreated = []
    return Newest(size, recreated.append, clock=Clock()), recreated


def test_the_newest_picture_is_kept_and_the_one_it_replaces_is_closed():
    keeper, recreated = newest()
    first, second = FakeFrame(1016, 739), FakeFrame(1016, 739)
    keeper.arrived(first)
    assert keeper.newest.frame is first and first.closed == 0
    keeper.arrived(second)
    assert keeper.newest.frame is second and first.closed == 1 and second.closed == 0 and recreated == []
    assert keeper.last_arrival == keeper.newest.arrived


def test_a_picture_of_another_size_makes_the_pool_again_at_that_size_and_is_not_kept():
    keeper, recreated = newest()
    keeper.arrived(FakeFrame(1016, 739))
    before = keeper.newest
    larger = FakeFrame(1216, 839)
    keeper.arrived(larger)
    assert recreated == [Size(1216, 839)] and larger.closed == 1 and keeper.newest is before
    following = FakeFrame(1216, 839)
    keeper.arrived(following)
    assert keeper.newest.frame is following and recreated == [Size(1216, 839)] and before.frame.closed == 1


def test_newest_after_waits_for_a_picture_later_than_the_one_asked_after():
    keeper, _ = newest()
    keeper.arrived(FakeFrame(1016, 739))
    seen = keeper.newest
    assert keeper.newest_after(0.0, 0.0) is seen
    assert keeper.newest_after(seen.arrived, 0.05) is None
    threading.Timer(0.05, lambda: keeper.arrived(FakeFrame(1016, 739))).start()
    later = keeper.newest_after(seen.arrived, 1.0)
    assert later is not None and later.arrived > seen.arrived


def test_dropping_closes_the_held_picture():
    keeper, _ = newest()
    frame = FakeFrame(1016, 739)
    keeper.arrived(frame)
    keeper.drop()
    assert keeper.newest is None and frame.closed == 1


def test_a_picture_replaced_while_it_is_read_is_closed_only_when_the_read_ends(monkeypatch):
    from leafpeek.platform.win import wgc

    frame = FakeFrame(4, 2)
    held = Held(frame, Size(4, 2), time.monotonic())
    during = []

    def copy_out(f, use):
        held.close()  # a newer picture arrives during the read
        during.append(frame.closed)
        return use(b"\0" * 32, 16)

    monkeypatch.setattr(wgc, "copy_out", copy_out)
    held.read(lambda buffer, row_length: None)
    assert during == [0] and frame.closed == 1


def test_a_picture_replaced_before_its_read_starts_says_so():
    frame = FakeFrame(4, 2)
    held = Held(frame, Size(4, 2), time.monotonic())
    held.close()
    with pytest.raises(Replaced):
        held.read(lambda buffer, row_length: None)
    assert frame.closed == 1
