"""Which of the game's worlds a visit counts for. Each world has its own market, and a player cannot buy in another one. Nothing here knows the
database, and nothing draws.

A visit can lack its world: all those from before LeafPeek read it do, and those of a day on which LeafPeek was started after the game. Such a visit
counts for the only world in which its seller was ever seen. Where the seller was seen in none, or in two, it stays unknown. Work item
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session, section 7 of its spec."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable


def counts_for(server: str | None, known: Collection[str]) -> str | None:
    """The world a visit counts for: its own, `server`, or else the only one of those in which its seller is `known`. None: nobody knows."""
    return next(iter(known)) if server is None and len(known) == 1 else server


class Worlds:
    """In which worlds each seller was seen, from the visits that have one."""

    def __init__(self, visits: Iterable[tuple[str, str, int]]) -> None:
        """`visits`: each seller with a world, and the number of a visit of theirs in it, the last one at least."""
        self._known: defaultdict[str, set[str]] = defaultdict(set)
        self._last = 0
        self.newest: str | None = None  # the world of the last visit that has one, by its number
        self.every: set[str] = set()  # all worlds that a visit has
        for seller, server, number in visits:
            self.add(seller, server, number)

    def add(self, seller: str, server: str, number: int) -> None:
        self._known[seller].add(server)
        self.every.add(server)
        if number >= self._last:
            self._last, self.newest = number, server

    def of(self, seller: str) -> frozenset[str]:
        return frozenset(self._known.get(seller, ()))

    def within(self, world: str | None, seller: str, server: str | None) -> bool:
        """Whether a visit counts for the prices of a world: it does too where its seller was never seen in a known one. No `world`: every visit does."""
        if world is None:
            return True
        known = self._known.get(seller, ())
        return counts_for(server, known) == world or (server is None and not known)
