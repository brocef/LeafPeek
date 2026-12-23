"""Deaths (design section 8.3)."""

from __future__ import annotations

from leafpeek.builtin.exp_need import LOWER, NEED_FELL, relation
from leafpeek.engine.state import GAP, IN_A_ROW
from leafpeek.helpers import Helper
from leafpeek.helpers.exp import ExpProgress

PATIENCE = 3  # looks at an HP of 0 for which a death waits for the EXP loss
# Seconds. An identity check this short that finds the same character hid no death: a death and its revival take longer (HP
# stays 0 until the death dialog is answered, then the move to town). Twice `state.GAP` on purpose (design 8.3).
SHORT_CHECK = 2.0
# At 1 picture a second, the fewest a player can choose, a check of this many pictures lasts a little more than SHORT_CHECK and is as short.
SHORT_LOOKS = 2


class Deaths(Helper):
    name = "deaths"
    requires = (ExpProgress,)
    produces = {"died": False, "death_updated": False, "revived": False}

    def __init__(self) -> None:
        self._check_began: tuple[float, bool] | None = None  # when an identity check began, and whether HP was out of sight then
        self._check_looks = 0  # the pictures of the check so far
        self._check_slow = False  # whether pictures came more than `GAP` apart when it began, as they do at 1 a second
        self._start()

    def _start(self) -> None:
        self._state = "alive"  # or "possibly dead", or "dead"
        self._announced = False  # whether this death was
        self._waited = 0
        self._lost = 0
        self._loss_to_come = False  # the last death was announced without its EXP loss
        self._hp_unseen = False  # HP was out of sight at some time since the EXP last changed
        self._check_began = None
        self._hp_seen_at: float | None = None  # when HP was last read (its `read_at`), in the last observation that showed it

    def on_observation(self, events, state, emit) -> None:
        for e in events:
            if e.kind == "stint_started":
                self._start()
            elif e.kind == "identity_check_started":
                # Measured from the check's first frame, as at the usual rate the frame before it showed HP (8.3); after frames
                # far apart, from the last frame that showed HP, since nothing was seen in between either.
                seen_at = self._hp_seen_at
                self._check_began = (e.time if seen_at is None or e.time - seen_at <= IN_A_ROW else seen_at, self._hp_unseen)
                self._check_looks, self._check_slow = 0, seen_at is not None and GAP < e.time - seen_at <= IN_A_ROW
            elif e.kind == "identity_check_ended":
                began = self._check_began
                if e.data["outcome"] == "same_character" and began is not None and self._short(e.time - began[0], state.get("hp")):
                    # A short check held HP back, but a death in it would still show HP 0 now, so its frames count for nothing.
                    self._hp_unseen = began[1]
                self._check_began = None
            elif e.kind == "value_changed" and e.data["first"] and e.data["new"].get("hp") == 0:
                self._state = "dead"  # it died before the stint started
        self._check_looks += self._check_began is not None
        hp = state.get("hp")
        seen = hp.value if hp is not None and hp.visible else None
        new = seen is not None and hp.read_at != self._hp_seen_at  # False when this picture was not searched for the status bar (7.3)
        self._hp_unseen = self._hp_unseen or seen is None
        if seen is not None:
            # Frames that arrive far apart with nothing between: a death and its revival take more than SHORT_CHECK (8.3),
            # so a longer time between two frames showing HP may hide one. A check that ended in this observation has
            # already decided for its own frames.
            ended = any(e.kind == "identity_check_ended" for e in events)
            if self._hp_seen_at is not None and hp.read_at - self._hp_seen_at > SHORT_CHECK and not ended:
                self._hp_unseen = True
            self._hp_seen_at = hp.read_at
        self._follow_hp(seen, new, emit)
        # A death never lowers the level: a fall that comes with a lower level, or a need that fell, takes back EXP counted for
        # a level-up that gave way (7.2). It is no death, and leaves a death that still waits for its loss waiting.
        undone = any(e.kind == "value_changed" and "level" in e.data["new"] and not e.data["first"]
                     and relation(e.data["old"], e.data["new"]) in (LOWER, NEED_FELL) for e in events)
        for e in events:
            if e.kind == "exp_progress" and not undone:
                if (e.data["amount"] or 0) < 0:
                    self._fall(e, emit)
                self._loss_to_come = self._hp_unseen = False
        if self._state == "possibly dead" and self._waited > PATIENCE:
            self._die(emit, exp_lost=None, across_gap=False)

    def _short(self, length: float, hp) -> bool:
        if length <= SHORT_CHECK:
            return True
        # A longer check with an HP of 0 before it or at its end is no misread name: the character died about then.
        alive = self._state == "alive" and not (hp is not None and hp.visible and hp.value == 0)
        return alive and self._check_slow and self._check_looks <= SHORT_LOOKS and length <= SHORT_LOOKS * IN_A_ROW

    def _follow_hp(self, hp, new, emit) -> None:
        if hp == 0 and self._state == "alive":
            self._state, self._waited, self._lost = "possibly dead", 0, 0
        if hp == 0:
            self._waited += new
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
