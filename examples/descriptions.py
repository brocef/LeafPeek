"""Prints the description of the item under the mouse, whenever it changes. Run it with the game open, or give it a recording's name; Ctrl+C stops it."""

from __future__ import annotations

import sys

import leafpeek


def describe(item):
    lines = [item.name + (f" (+{item.improved})" if item.improved else "")]
    if item.equipment:
        e = item.equipment
        lines.append(f"  {e.type}, for {', '.join(e.jobs)}; needs " + ", ".join(f"{name} {value}" for name, value in e.requirements if value))
        lines += [f"  {s.name}: {s.total}" + (f" ({s.added:+})" if s.added else "") for s in e.stats]
        lines.append(f"  {e.enhancements} enhancements left")
    return "\n".join(lines)


def main():
    engine = leafpeek.Engine(frames=leafpeek.Replay(sys.argv[1]) if len(sys.argv) > 1 else None)
    engine.start()
    last = None
    try:
        while not engine.wait(0.25):
            found = engine.state.snapshot().get("descriptions")
            text = "\nYou wear: ".join(describe(item) for item in found.value) if found and found.visible else "No description can be seen"
            if text != last:
                print(text, end="\n\n", flush=True)
                last = text
    except KeyboardInterrupt:
        pass
    engine.stop()


if __name__ == "__main__":
    main()
