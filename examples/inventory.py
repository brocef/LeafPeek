"""Prints what the open inventory shows, whenever it changes. Run it with the game open, or give it a recording's name; Ctrl+C stops it."""

from __future__ import annotations

import sys

import leafpeek


UNNAMED = {True: "covered", False: "unknown", None: "unknown or covered"}  # a slot without a name, by its `covered`


def describe(inventory):
    lines = [f"{inventory.tab or '?'}, {'?' if inventory.mesos is None else f'{inventory.mesos:,}'} mesos"]
    for slot in inventory.slots:
        if not slot.empty:
            lines.append(f"  {'?' if slot.count is None else slot.count} × {slot.name}" if slot.name else f"  ({UNNAMED[slot.covered]})")
    return "\n".join(lines)


def main():
    engine = leafpeek.Engine(frames=leafpeek.Replay(sys.argv[1]) if len(sys.argv) > 1 else None)
    engine.start()
    last = None
    try:
        while not engine.wait(0.25):
            found = engine.state.snapshot().get("inventory")
            text = describe(found.value) if found and found.visible else "No inventory can be seen"
            if text != last:
                print(text, end="\n\n", flush=True)
                last = text
    except KeyboardInterrupt:
        pass
    engine.stop()


if __name__ == "__main__":
    main()
