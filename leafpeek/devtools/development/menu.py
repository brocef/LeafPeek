"""The Development plugin's Report menu (docs/recordings.md, "Reports"): Report, then Unrecognized element and what was not
recognized, or Hover not counted; after a countdown the host saves the game's picture with everything LeafPeek read from it."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from leafpeek.plugin import Button, Row

# Each kind: its id (sent as `about`), its button's text, and the readers it concerns (sent as `readers`). Every reader that
# comes with LeafPeek is named by some kind; a test fails when a new one is not.
KINDS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("item", "Item", ("inventory", "inventory_part", "shop", "player_shop", "descriptions")),
    ("map", "Map", ("minimap", "change_channel")),
    ("level", "Level", ("level_badge",)),
    ("hp-mp", "HP or MP", ("hp_text", "mp_text")),
    ("exp", "EXP", ("exp_text",)),
    ("mesos", "Mesos", ("inventory", "shop")),
    ("job", "Job", ("job_text",)),
    ("name", "Name", ("name_text", "name_folded_text")),
    ("gain", "Gain message", ("gain_lines",)),
    ("other", "Something else", ()),
)
# A piece in a player's shop that the Market Analyzer still marks after its row was hovered (the owner, 2026-12-22)
HOVER = ("hover", "Hover not counted", ("player_shop", "descriptions"))
REPORT_DELAY = 5  # seconds to put the mouse where it should be before the picture is taken
REPORT_ANSWER_WAIT = 60.0  # seconds a report's answer is waited for (not collecting.py's REPORT_WAIT, LeafPeek's own stop)
PER_ROW = 4  # kind buttons in one row


def _row(*parts: str | Button) -> Row:
    """A row of the menu: neutral, and wrapped by the overlay when it is too long for one line, so a button that does not fit
    starts the next line instead of being cut."""
    return Row(*parts, tone="neutral", wrap=True)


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
        self.saving_until: float | None = None  # when the wait for the report's answer is given up

    @property
    def busy(self) -> bool:
        """A report counts down or is being saved: the task's Capture and Start Recording wait."""
        return self.level in ("counting", "saving")

    def rows(self, now: float) -> list[Row]:
        if self.blocked() and not self.busy:
            self.level = "closed"  # a task capture counts down: one countdown at a time
            return [_row(Button("Report", lambda: None))]
        if self.level == "report":
            return [_row("Report:", Button("Unrecognized element", self.unrecognized), Button(HOVER[1], lambda: self.choose(HOVER)),
                         Button("Back", self.back))]
        if self.level == "kinds":
            buttons = [Button(kind[1], lambda kind=kind: self.choose(kind)) for kind in KINDS]
            return [_row("What was not recognized?", Button("Back", self.back)),
                    *(_row(*buttons[n:n + PER_ROW]) for n in range(0, len(buttons), PER_ROW))]
        if self.level == "counting" and self.due is not None and self.chosen is not None:
            return [_row(f"Report ({self.chosen[1]}) in {max(1, math.ceil(self.due - now))}", Button("Cancel", self.cancel))]
        if self.level == "saving":
            return [_row("Saving the report…")]
        return [_row(Button("Report", self.open))]

    def open(self) -> None:
        if self.level == "closed" and not self.blocked():
            self.level = "report"

    def unrecognized(self) -> None:
        if self.level == "report":
            self.level = "kinds"

    def back(self) -> None:
        self.level = {"report": "closed", "kinds": "report"}.get(self.level, self.level)

    def choose(self, kind: tuple[str, str, tuple[str, ...]]) -> None:
        if self.level == ("report" if kind is HOVER else "kinds") and not self.blocked():
            self.level, self.chosen, self.due = "counting", kind, self.now + REPORT_DELAY

    def cancel(self) -> None:
        if self.level == "counting":
            self.level, self.chosen, self.due, self.saving_until = "closed", None, None, None

    def tick(self, now: float) -> str | None:
        """Asks for the report once its countdown ends. Called with each new state. When the report's answer has not come
        within `REPORT_ANSWER_WAIT`, the menu closes and this returns the red line that says so; otherwise None."""
        self.now = now
        if self.level == "counting" and self.due is not None and self.chosen is not None and now >= self.due:
            self.level, self.due, self.saving_until = "saving", None, now + REPORT_ANSWER_WAIT
            self.send({"type": "collect", "kind": "report", "about": self.chosen[0], "readers": list(self.chosen[2])})
        elif self.level == "saving" and self.saving_until is not None and now >= self.saving_until:
            self.level, self.chosen, self.due, self.saving_until = "closed", None, None, None
            return (f"No answer from LeafPeek about the report after {REPORT_ANSWER_WAIT:g} seconds; check the core's log and "
                    "reports/ in the data folder, then try again")
        return None

    def answered(self) -> None:
        """The host's `collected` for the report: the menu closes. Called only while saving: an answer for a report of an earlier
        run of the plugin leaves an open menu as it is."""
        self.level, self.chosen, self.due, self.saving_until = "closed", None, None, None
