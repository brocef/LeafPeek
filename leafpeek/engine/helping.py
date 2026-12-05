"""Runs helpers after each observation's events (design section 8)."""

from __future__ import annotations

import logging
from collections.abc import Iterable

from leafpeek.engine.state import Event, GameState
from leafpeek.helpers import BUILT_IN, Helper

log = logging.getLogger("leafpeek")


class Running:
    def __init__(self, game: GameState, asked: Iterable[str | type[Helper]]) -> None:
        self._game = game
        self._helpers = [kind() for kind in _in_order(asked)]
        self._failed: set[str] = set()

    def run(self, time: float, events: list[Event]) -> list[Event]:
        """The helpers' events for an observation with these events."""
        made: dict[type[Helper], list[Event]] = {}
        everything: list[Event] = []
        state = self._game.snapshot()
        for helper in self._helpers:
            own = made[type(helper)] = []

            def emit(kind: str, **data) -> None:
                own.append(self._game.make(kind, time, helper.produces[kind], data))

            seen = [*events, *(e for required in helper.requires for e in made[required])]
            try:
                helper.on_observation(seen, state, emit)
            except Exception as error:  # a helper's mistake must not stop the others
                if helper.name not in self._failed:
                    self._failed.add(helper.name)
                    log.exception("the helper %s failed", helper.name)
                    own += self._game.report(time, f"The helper {helper.name} failed: {type(error).__name__}: {error}")
            everything += own
        return everything


def _in_order(asked: Iterable[str | type[Helper]]) -> list[type[Helper]]:
    """The helpers asked for and those they require, each after the ones it requires."""
    names = {h.name: h for h in BUILT_IN}
    wanted: set[type[Helper]] = set()
    own: list[type[Helper]] = []

    def want(helper: type[Helper]) -> None:
        if helper not in wanted:
            wanted.add(helper)
            for required in helper.requires:
                want(required)
            own.append(helper)

    for each in asked:
        if isinstance(each, str) and each not in names:
            raise ValueError(f"there is no helper {each!r}; there are {', '.join(names)}")
        want(names[each] if isinstance(each, str) else each)
    return [h for h in BUILT_IN if h in wanted] + [h for h in own if h not in BUILT_IN]
