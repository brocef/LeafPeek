"""Level-ups and EXP progress (design sections 8.1 and 8.2)."""

from __future__ import annotations

from leafpeek.builtin.exp_need import JUMP, LOWER, NEXT, SAME, need, relation
from leafpeek.helpers import Helper


def _changes(events):
    """The accepted changes of level and EXP. First values are not changes."""
    return [e for e in events if e.kind == "value_changed" and "level" in e.data["new"] and not e.data["first"]]


class LevelUps(Helper):
    name = "level_ups"
    produces = {"level_up": False}

    def on_observation(self, events, state, emit) -> None:
        for e in _changes(events):
            old, new = e.data["old"], e.data["new"]
            told = relation(old, new)
            if told not in (NEXT, JUMP):
                continue
            # The levels where known. Told by the need alone, the level-up is one level: with one level known, the other is
            # one apart, and with neither known, both are None.
            before, after = old["level"], new["level"]
            if before is None and after is not None:
                before = after - 1
            elif after is None and before is not None:
                after = before + 1
            emit("level_up", old=before, new=after, across_gap=e.data["across_gap"])


class ExpProgress(Helper):
    name = "exp_progress"
    produces = {"exp_progress": True}

    def __init__(self) -> None:
        self._gained = self._lost = 0

    def on_observation(self, events, state, emit) -> None:
        if any(e.kind == "stint_started" for e in events):
            self._gained = self._lost = 0
        for e in _changes(events):
            amount, estimated, reason = self._amount(e.data["old"], e.data["new"])
            if amount == 0:
                continue
            if amount is not None:
                self._gained += max(amount, 0)
                self._lost += max(-amount, 0)
            emit("exp_progress", amount=amount, estimated=estimated, reason=reason,
                 across_gap=e.data["across_gap"], gained=self._gained, lost=self._lost, net=self._gained - self._lost)

    @staticmethod
    def _amount(old, new) -> tuple[int | None, bool, str | None]:
        """The EXP between two readings, whether it is an estimate, and why it is None when it is. The levels decide when both
        are known; otherwise how much EXP each reading's level needs (exp_need.relation)."""
        told = relation(old, new)
        if told == SAME:
            return new["exp"] - old["exp"], False, None
        if told == NEXT:
            if not old["exp_percent"]:
                return None, False, "table_missing"
            # Without a table, the EXP and its percentage tell how much the old level needed.
            return max(0, round((need(old) or 0) - old["exp"])) + new["exp"], True, None  # need is None only for an EXP of 0
        if told in (JUMP, LOWER):
            return None, False, "table_missing"
        return None, False, "level_unknown"  # the change cannot be told without the level
