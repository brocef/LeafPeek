"""Prints every EXP, meso and item message. Run it with the game open, or give it a recording's name; Ctrl+C stops it."""

from __future__ import annotations

import sys

import leafpeek


def main():
    source = leafpeek.Replay(sys.argv[1]) if len(sys.argv) > 1 else None
    engine = leafpeek.Engine(frames=source, helpers=["gains"])

    @engine.on("exp_received")
    def exp(event):
        print(f"+{event.data['amount']} EXP{' (party bonus)' if event.data['party_bonus'] else ''}")

    @engine.on("mesos_gained")
    def mesos(event):
        print(f"+{event.data['amount']} mesos")

    @engine.on("item_gained")
    def item(event):
        print(f"{event.data['item']} x{event.data['count']} ({event.data['category']})")

    engine.start()
    try:
        while not engine.wait(1):
            pass
    except KeyboardInterrupt:
        pass
    engine.stop()


if __name__ == "__main__":
    main()
