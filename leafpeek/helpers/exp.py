"""Level-ups and EXP progress (design sections 8.1 and 8.2)."""

from __future__ import annotations

from leafpeek.helpers import Helper


def _changes(events):
    """The accepted changes of level and EXP. First values are not changes."""
    return [e for e in events if e.kind == "value_changed" and "level" in e.data["new"] and not e.data["first"]]


class LevelUps(Helper):
    name = "level_ups"
    produces = {"level_up": False}

    def on_observation(self, events, state, emit) -> None:
        for e in _changes(events):
            old, new = e.data["old"]["level"], e.data["new"]["level"]
            if new > old:
                emit("level_up", old=old, new=new, across_gap=e.data["across_gap"])


class ExpProgress(Helper):
    name = "exp_progress"
    produces = {"exp_progress": True}

    def __init__(self) -> None:
        self._gained = self._lost = 0

    def on_observation(self, events, state, emit) -> None:
        if any(e.kind == "session_started" for e in events):
            self._gained = self._lost = 0
        for e in _changes(events):
            amount, estimated = self._amount(e.data["old"], e.data["new"])
            if amount == 0:
                continue
            if amount is not None:
                self._gained += max(amount, 0)
                self._lost += max(-amount, 0)
            emit("exp_progress", amount=amount, estimated=estimated, reason="table_missing" if amount is None else None,
                 across_gap=e.data["across_gap"], gained=self._gained, lost=self._lost, net=self._gained - self._lost)

    @staticmethod
    def _amount(old, new) -> tuple[int | None, bool]:
        """The EXP between two readings, and whether it is an estimate."""
        if new["level"] == old["level"]:
            return new["exp"] - old["exp"], False
        if new["level"] != old["level"] + 1 or not old["exp_percent"]:
            return None, False
        # Without a table, the EXP and its percentage tell how much the old level needed.
        needed = old["exp"] * 100 / old["exp_percent"]
        return max(0, round(needed - old["exp"])) + new["exp"], True
