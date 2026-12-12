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


def test_a_picture_of_another_size_makes_the_pool_again_at_that_size_and_the_old_size_is_no_longer_offered():
    keeper, recreated = newest()
    keeper.arrived(FakeFrame(1016, 739))
    before = keeper.newest
    larger = FakeFrame(1216, 839)
    keeper.arrived(larger)
    # Review round 1, fix 6: the picture of the old size is given back at once, not offered to a later grab.
    assert recreated == [Size(1216, 839)] and larger.closed == 1 and keeper.newest is None and before.frame.closed == 1
    late = FakeFrame(1016, 739)  # from a buffer of the old size, still on its way: the pool is made again for it, not published
    keeper.arrived(late)
    assert keeper.newest is None and late.closed == 1 and recreated == [Size(1216, 839), Size(1016, 739)]
    following = FakeFrame(1016, 739)
    keeper.arrived(following)
    assert keeper.newest.frame is following and following.closed == 0


def test_nothing_is_published_after_a_drop():
    keeper, _ = newest()
    keeper.drop()
    frame = FakeFrame(1016, 739)
    keeper.arrived(frame)
    assert keeper.newest is None and frame.closed == 1 and keeper.newest_after(0.0, 0.0) is None


def test_stopping_a_session_releases_everything_even_when_one_step_fails():
    from leafpeek.platform.win.wgc import WgcSession

    closed = []

    class Part:
        def __init__(self, name, fails=False):
            self.name, self.fails = name, fails

        def close(self):
            closed.append(self.name)
            if self.fails:
                raise OSError(f"{self.name} could not be closed")

        def remove_frame_arrived(self, token):
            closed.append("handler")

        def remove_closed(self, token):
            closed.append("closed handler")

    session = WgcSession.__new__(WgcSession)  # its parts made up, without Windows
    session._stopped, session._stop_lock = False, threading.Lock()
    session._item, session._device, session._pool = Part("item"), Part("device"), Part("pool")
    session._session = Part("session", fails=True)
    session._arrived_token = session._closed_token = 1
    keeper, _ = newest()
    held = FakeFrame(1016, 739)
    keeper.arrived(held)
    session._newest = keeper
    with pytest.raises(OSError, match="session could not be closed"):
        session.stop()
    assert closed == ["handler", "closed handler", "session", "pool", "device"] and held.closed == 1
    session.stop()  # a second stop does nothing
    assert closed == ["handler", "closed handler", "session", "pool", "device"]


def test_a_session_that_fails_part_way_through_starting_releases_what_it_made():
    from leafpeek.platform.win.wgc import WgcSession

    session = WgcSession.__new__(WgcSession)
    session._stopped, session._stop_lock = False, threading.Lock()
    session._item = session._session = session._newest = None
    session._arrived_token = session._closed_token = None
    released = []
    session._device = SimpleNamespace(close=lambda: released.append("device"))
    session._pool = SimpleNamespace(close=lambda: released.append("pool"))
    session.stop()  # what __init__ calls when a step after the pool fails
    assert released == ["pool", "device"]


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
