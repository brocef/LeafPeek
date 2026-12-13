"""Prints what an open NPC shop shows, whenever it changes. Run it with the game open, or give it a recording's name; Ctrl+C stops it."""

from __future__ import annotations

import sys

import leafpeek


def describe(shop):
    lines = [f"You have {'?' if shop.mesos is None else f'{shop.mesos:,}'} mesos"]
    for title, rows in (({True: "You can buy back", False: "You can buy", None: "On the left"}[shop.buy_back], shop.stock), ("You can sell", shop.own)):
        lines.append(title + ":")
        lines += [f"  {'' if item.count is None else f'{item.count} × '}{item.name}: {item.price:,}" if item else "  (covered)" for item in rows]
    return "\n".join(lines)


def main():
    source = leafpeek.Replay(sys.argv[1]) if len(sys.argv) > 1 else None
    engine = leafpeek.Engine(frames=source)
    engine.start()
    last = None
    try:
        while not engine.wait(0.25):
            shop = engine.state.snapshot().get("shop")
            text = describe(shop.value) if shop and shop.visible else "No shop can be seen"
            if text != last:
                print(text, end="\n\n", flush=True)
                last = text
    except KeyboardInterrupt:
        pass
    engine.stop()


if __name__ == "__main__":
    main()
