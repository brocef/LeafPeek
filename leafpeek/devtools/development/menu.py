"""The Development plugin's Report menu (docs/recordings.md, "Reports"): Report, then Unrecognized element, then what was not
recognized; after a countdown the host saves the game's picture with everything LeafPeek read from it."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from leafpeek.plugin import Button, Row

# Each kind: its id (sent as `about`), its button's text, and the readers it concerns (sent as `readers`). Every reader that
# comes with LeafPeek is named by some kind; a test fails when a new one is not.
KINDS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("item", "Item", ("inventory", "shop", "player_shop", "descriptions")),
    ("map", "Map", ("minimap",)),
    ("level", "Level", ("level_badge",)),
    ("hp-mp", "HP or MP", ("hp_text", "mp_text")),
    ("exp", "EXP", ("exp_text",)),
    ("mesos", "Mesos", ("inventory", "shop")),
    ("job", "Job", ("job_text",)),
    ("name", "Name", ("name_text", "name_folded_text")),
    ("gain", "Gain message", ("gain_lines",)),
    ("other", "Something else", ()),
)
REPORT_DELAY = 5  # seconds to put the mouse where it should be before the picture is taken
PER_ROW = 4  # kind buttons in one row


class Menu:
    """The menu's levels: closed, report, kinds, counting (down to the picture) and saving (until the host answers). `send`
    passes a `collect` to the host; `blocked` says that a task capture counts down, so the menu waits. `now` is the newest
    state's time, on the clock of `state.time`, as for a task capture's countdown."""

    def __init__(self, send: Callable[[dict[str, Any]], object], blocked: Callable[[], bool] = lambda: False) -> None:
        self.send, self.blocked = send, blocked
        self.level = "closed"
        self.due: float | None = None  # when the counted-down report is asked for
        self.chosen: tuple[str, str, tuple[str, ...]] | None = None  # the kind being reported
        self.now = 0.0

    @property
    def busy(self) -> bool:
        """A report counts down or is being saved: the task's Capture and Start Recording wait."""
        return self.level in ("counting", "saving")

    def rows(self, now: float) -> list[Row]:
        if self.blocked() and not self.busy:
            self.level = "closed"  # a task capture counts down: one countdown at a time
            return [Row(Button("Report", lambda: None))]
        if self.level == "report":
            return [Row("Report:", Button("Unrecognized element", self.unrecognized), Button("Back", self.back))]
        if self.level == "kinds":
            buttons = [Button(kind[1], lambda kind=kind: self.choose(kind)) for kind in KINDS]
            return [Row("What was not recognized?", Button("Back", self.back)),
                    *(Row(*buttons[n:n + PER_ROW]) for n in range(0, len(buttons), PER_ROW))]
        if self.level == "counting" and self.due is not None and self.chosen is not None:
            return [Row(f"Report ({self.chosen[1]}) in {max(1, math.ceil(self.due - now))}", Button("Cancel", self.cancel))]
        if self.level == "saving":
            return [Row("Saving the report…")]
        return [Row(Button("Report", self.open))]

    def open(self) -> None:
        if self.level == "closed" and not self.blocked():
            self.level = "report"

    def unrecognized(self) -> None:
        if self.level == "report":
            self.level = "kinds"

    def back(self) -> None:
        self.level = {"report": "closed", "kinds": "report"}.get(self.level, self.level)

    def choose(self, kind: tuple[str, str, tuple[str, ...]]) -> None:
        if self.level == "kinds" and not self.blocked():
            self.level, self.chosen, self.due = "counting", kind, self.now + REPORT_DELAY

    def cancel(self) -> None:
        if self.level == "counting":
            self.level, self.chosen, self.due = "closed", None, None

    def tick(self, now: float) -> None:
        """Asks for the report once its countdown ends. Called with each new state."""
        self.now = now
        if self.level == "counting" and self.due is not None and self.chosen is not None and now >= self.due:
            self.level, self.due = "saving", None
            self.send({"type": "collect", "kind": "report", "about": self.chosen[0], "readers": list(self.chosen[2])})

    def answered(self) -> None:
        """The host's `collected` for the report: the menu closes."""
        self.level, self.chosen, self.due = "closed", None, None
