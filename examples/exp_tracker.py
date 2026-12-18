"""Shows your level, EXP per hour and time to the next level in a small window. Run it with the game open, or give it a recording's name."""

from __future__ import annotations

import sys

import leafpeek
from leafpeek.helpers import RateTracker

KINDS = ["exp_progress", "level_up", "died", "stint_started", "problem"]


class Tracker:
    def __init__(self):
        self.start()

    def start(self):
        self.rate = RateTracker(window_minutes=10)
        self.last = None
        self.gained = self.lost = self.levels = self.deaths = 0
        self.problem = ""

    def handle(self, event):
        if event.kind == "stint_started":
            self.start()
        elif event.kind == "exp_progress":
            self.gained, self.lost = event.data["gained"], event.data["lost"]
            amount = max(event.data["amount"] or 0, 0)
            if event.data["across_gap"] and self.last is not None:  # when it was gained is not known, so neither it nor the time counts
                self.rate.skip(self.last, event.time)
                amount = 0
            self.rate.add(event.time, amount)
            self.last = event.time
            self.problem = ""
        elif event.kind == "level_up":
            self.levels += 1
        elif event.kind == "died":
            self.deaths += 1
        elif event.kind == "problem":
            self.problem = event.data["text"]

    def text(self, state):
        """What to show, from the engine's current values."""
        if "exp" not in state:
            return self.problem or "Waiting for the status bar"
        exp, percent = state["exp"].value, state["exp_percent"].value
        level = state["level"].value if "level" in state else "?"  # the EXP is counted even while the level cannot be read
        lines = [f"Level {level}   {exp:,} EXP ({percent}%)"]
        per_hour = self.rate.per_hour(state["exp"].read_at)
        if per_hour:
            line = f"{per_hour:,.0f} EXP per hour"
            if percent:
                minutes = (exp * 100 / percent - exp) / per_hour * 60
                line += f"   next level in {int(minutes // 60)} h {int(minutes % 60):02} min"
            lines.append(line)
        lines.append(f"Gained {self.gained:,}   lost {self.lost:,}   level-ups {self.levels}   deaths {self.deaths}")
        return "\n".join([*lines, self.problem]).strip()


def main():
    import tkinter

    source = leafpeek.Replay(sys.argv[1], paced=True) if len(sys.argv) > 1 else None
    engine = leafpeek.Engine(frames=source, helpers=["exp_progress", "level_ups", "deaths"])
    events, tracker = engine.subscribe(KINDS), Tracker()
    engine.start()
    window = tkinter.Tk()
    window.title("EXP tracker")
    window.attributes("-topmost", True)
    label = tkinter.Label(window, font=("Helvetica", 14), justify="left", padx=12, pady=8, wraplength=460)
    label.pack()

    def refresh():
        for event in events.poll():
            tracker.handle(event)
        label["text"] = tracker.text(engine.state.snapshot())
        window.after(250, refresh)

    refresh()
    window.mainloop()
    engine.stop()


if __name__ == "__main__":
    main()
