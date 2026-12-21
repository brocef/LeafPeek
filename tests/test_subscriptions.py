"""How programs receive events: their own queue, limits, and delivery to functions."""

from __future__ import annotations

import threading
import time

from leafpeek.engine.state import Event
from leafpeek.engine.subscriptions import Subscription, Subscriptions
import waiting


def event(number, kind="value_changed", frequent=True, **new):
    return Event(kind, 1, float(number), number, {"new": new or {"hp": number}}, frequent)


def wait_until(condition, seconds=10.0):
    waiting.until(condition, seconds, "the subscribers' threads reached the state waited for")


def test_a_subscription_to_an_old_event_name_is_told_the_new_one(caplog):
    Subscription(["session_ended", "level_up"])
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1 and "session_ended" in warnings[0] and "stint_ended" in warnings[0]


def test_each_subscription_gets_every_matching_event_in_order():
    subs = Subscriptions()
    first, second, hp, other = (subs.subscribe(k) for k in (["value_changed"], ["value_changed"], ["value_changed:hp"], ["stint_started"]))
    sent = [event(1), event(2, mp=5), event(3, "stint_started", False)]
    subs.publish(sent)
    assert first.poll() == second.poll() == sent[:2]
    assert hp.poll() == sent[:1] and other.poll() == sent[2:]
    assert first.poll() == []


def test_too_many_frequent_events_drop_the_oldest_and_say_so():
    subs = Subscriptions()
    sub = subs.subscribe(["value_changed", "level_up"])
    subs.publish([event(1, "level_up", False)])
    subs.publish([event(n) for n in range(2, 1004)])
    dropped, level_up, *rest = sorted(sub.poll(), key=lambda e: e.kind != "events_dropped")
    assert dropped.data["kinds"] == {"value_changed": 2}
    assert level_up.kind == "level_up"
    assert [e.sequence for e in rest] == list(range(4, 1004))
    assert sub.poll() == []


def test_a_stuck_subscription_is_closed_and_told_why():
    subs = Subscriptions()
    stuck, fine = subs.subscribe(["level_up"]), subs.subscribe(["level_up"])
    for n in range(10_001):
        subs.publish([event(n, "level_up", False)])
        if n % 1000 == 0:
            fine.poll()
    closed, = stuck.poll()
    assert closed.kind == "subscription_closed" and "10000" in closed.data["reason"]
    subs.publish([event(20_000, "level_up", False)])
    assert stuck.poll() == []
    assert fine.poll()[-1].sequence == 20_000


def test_a_function_that_never_returns_or_fails_affects_only_itself():
    subs, seen, calls, release = Subscriptions(), [], [], threading.Event()

    def fails(e):
        calls.append(e.sequence)
        raise RuntimeError("a mistake in a program")

    subs.on("value_changed", lambda e: release.wait())
    subs.on("value_changed", fails)
    subs.on("value_changed", lambda e: seen.append(e.sequence))
    subs.publish([event(1), event(2)])  # returning at all, while the first function is held, shows publishing does not wait for it
    wait_until(lambda: seen == [1, 2] and calls == [1, 2])
    started = time.monotonic()
    subs.close(0.5)
    assert time.monotonic() - started < 5  # the first function is held until after this, however long that takes
    release.set()


def test_closing_first_delivers_what_is_waiting(monkeypatch):
    """The first event is held until closing has begun, so that the other nine are still waiting when it does."""
    subs, seen, closing = Subscriptions(), [], threading.Event()
    end = Subscription.end

    def ending(sub):
        closing.set()
        end(sub)

    def slow(e):
        if e.sequence == 0:
            waiting.held(closing, 10, "closing began")
        seen.append(e.sequence)

    monkeypatch.setattr(Subscription, "end", ending)
    subs.on("value_changed", slow)
    subs.publish([event(n) for n in range(10)])
    subs.close(2.0)
    assert seen == list(range(10))
