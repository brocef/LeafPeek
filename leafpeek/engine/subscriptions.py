"""How programs receive events (design section 7.6).

Every subscription has its own queue, so a program that is slow, stuck or failing affects only itself.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import Counter, deque
from collections.abc import Callable, Iterable

from leafpeek.engine.state import Event

MOST_FREQUENT = 1_000  # frequent events that can wait
MOST = 10_000  # events of any kind that can wait
log = logging.getLogger("leafpeek")
# Event kinds renamed on 2026-12-10, when the core's session became a stint. Asking for an old name gets a warning in the
# log, not silence; the warnings are removed at the 1.0 freeze (design 12.5).
RENAMED = {"session_started": "stint_started", "session_ended": "stint_ended"}


class Subscription:
    def __init__(self, kinds: Iterable[str]) -> None:
        self.kinds = frozenset([kinds] if isinstance(kinds, str) else kinds)
        for kind in sorted(self.kinds & RENAMED.keys()):
            log.warning("a subscription asks for %s, which is now called %s", kind, RENAMED[kind])
        self._frequent: deque[Event] = deque()
        self._others: deque[Event] = deque()
        self._dropped: Counter[str] = Counter()
        self._last_dropped: Event | None = None
        self._closing: Event | None = None
        self._ended = False
        self._changed = threading.Condition()

    def _wants(self, event: Event) -> bool:
        return event.kind in self.kinds or (event.kind == "value_changed" and any(f"value_changed:{n}" in self.kinds for n in event.data["new"]))

    def offer(self, event: Event) -> None:
        with self._changed:
            if self._ended or not self._wants(event):
                return
            (self._frequent if event.frequent else self._others).append(event)
            if len(self._frequent) > MOST_FREQUENT:
                self._last_dropped = self._frequent.popleft()
                self._dropped[self._last_dropped.kind] += 1
            if len(self._frequent) + len(self._others) > MOST:
                reason = f"more than {MOST} events were waiting"
                log.warning("a subscription to %s was closed: %s", ", ".join(sorted(self.kinds)), reason)
                self._closing = Event("subscription_closed", event.stint, event.time, event.sequence, {"reason": reason})
                self._frequent.clear()
                self._others.clear()
                self._dropped.clear()
                self._ended = True
            self._changed.notify()

    def poll(self) -> list[Event]:
        """The events that arrived since the last call, in order."""
        with self._changed:
            events = sorted([*self._frequent, *self._others], key=lambda e: e.sequence)
            self._frequent.clear()
            self._others.clear()
            if self._dropped:
                last = self._last_dropped
                events.insert(0, Event("events_dropped", last.stint, last.time, last.sequence, {"kinds": dict(self._dropped)}))
                self._dropped.clear()
            if self._closing is not None:
                events.append(self._closing)
                self._closing = None
            return events

    def end(self) -> None:
        """No more events; those waiting can still be polled."""
        with self._changed:
            self._ended = True
            self._changed.notify()

    def deliver(self, function: Callable[[Event], object]) -> None:
        """Calls the function with each event until the subscription ends."""
        while True:
            with self._changed:
                self._changed.wait_for(lambda: self._frequent or self._others or self._closing or self._ended)
            events = self.poll()
            if not events:
                return
            for event in events:
                try:
                    function(event)
                except Exception:  # a program's mistake must not stop delivery
                    log.exception("a function subscribed to %s failed", event.kind)


class Subscriptions:
    def __init__(self) -> None:
        self._all: list[Subscription] = []
        self._threads: list[threading.Thread] = []
        self._lock = threading.Lock()

    def subscribe(self, kinds: Iterable[str]) -> Subscription:
        sub = Subscription(kinds)
        with self._lock:
            self._all.append(sub)
        return sub

    def on(self, kind: str, function: Callable[[Event], object]) -> None:
        sub = self.subscribe([kind])
        thread = threading.Thread(target=sub.deliver, args=(function,), name=f"leafpeek on {kind}", daemon=True)
        with self._lock:
            self._threads.append(thread)
        thread.start()

    def publish(self, events: Iterable[Event]) -> None:
        with self._lock:
            subs = list(self._all)
        for event in events:
            for sub in subs:
                sub.offer(event)

    def close(self, patience: float) -> None:
        """Ends every subscription, giving functions `patience` seconds in all to handle what is waiting."""
        with self._lock:
            subs, threads = list(self._all), list(self._threads)
        for sub in subs:
            sub.end()
        end = time.monotonic() + patience
        for thread in threads:
            if thread is threading.current_thread():
                continue  # the program is closing it from inside its own function
            thread.join(max(0.0, end - time.monotonic()))
