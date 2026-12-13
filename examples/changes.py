"""Prints your EXP whenever it changes, and your HP every 5 seconds. Run it with the game open; Ctrl+C stops it."""

from __future__ import annotations

import time

import leafpeek

engine = leafpeek.Engine()


@engine.on("value_changed:exp")
def exp_changed(event):
    print(f"EXP {event.data['new']['exp']:,} ({event.data['new']['exp_percent']}%)")


@engine.on("problem")
def problem(event):
    print(event.data["text"])


engine.start()
try:
    while True:
        time.sleep(5)
        hp = engine.state.snapshot().get("hp")
        print("HP not read yet" if hp is None else f"HP {hp.value}")
except KeyboardInterrupt:
    engine.stop()
