"""Deaths (design section 8.3)."""

from __future__ import annotations

from leafpeek.helpers import Helper
from leafpeek.helpers.exp import ExpProgress

PATIENCE = 3  # observations with no HP for which a death waits for the EXP loss


class Deaths(Helper):
    name = "deaths"
    requires = (ExpProgress,)
    produces = {"died": False, "death_updated": False, "revived": False}

    def __init__(self) -> None:
        self._start()

    def _start(self) -> None:
        self._state = "alive"  # or "possibly dead", or "dead"
        self._announced = False  # whether this death was
        self._waited = 0
        self._lost = 0
        self._loss_to_come = False  # the last death was announced without its EXP loss
        self._hp_unseen = False  # HP was out of sight at some time since the EXP last changed

    def on_observation(self, events, state, emit) -> None:
        for e in events:
            if e.kind == "session_started":
                self._start()
            elif e.kind == "value_changed" and e.data["first"] and e.data["new"].get("hp") == 0:
                self._state = "dead"  # it died before the session started
        hp = state.get("hp")
        seen = hp.value if hp is not None and hp.visible else None
        self._hp_unseen = self._hp_unseen or seen is None
        self._follow_hp(seen, emit)
        for e in events:
            if e.kind == "exp_progress":
                if (e.data["amount"] or 0) < 0:
                    self._fall(e, emit)
                self._loss_to_come = self._hp_unseen = False
        if self._state == "possibly dead" and self._waited > PATIENCE:
            self._die(emit, exp_lost=None, across_gap=False)

    def _follow_hp(self, hp, emit) -> None:
        if hp == 0 and self._state == "alive":
            self._state, self._waited, self._lost = "possibly dead", 0, 0
        if hp == 0:
            self._waited += 1
        elif hp is not None and self._state != "alive":
            if self._announced:
                emit("revived")
            self._loss_to_come = self._announced and not self._lost
            self._state, self._announced = "alive", False

    def _fall(self, e, emit) -> None:
        loss = -e.data["amount"]
        if self._state == "dead":
            if self._announced:
                self._lost += loss
                emit("death_updated", exp_lost=self._lost)
        elif self._loss_to_come:
            emit("death_updated", exp_lost=loss)
        elif self._state == "possibly dead" or self._hp_unseen:
            self._lost = loss
            self._die(emit, exp_lost=loss, across_gap=e.data["across_gap"])
        # Otherwise HP was above 0 all the time, so the EXP had been misread.

    def _die(self, emit, **data) -> None:
        self._state, self._announced = "dead", True
        emit("died", **data)
