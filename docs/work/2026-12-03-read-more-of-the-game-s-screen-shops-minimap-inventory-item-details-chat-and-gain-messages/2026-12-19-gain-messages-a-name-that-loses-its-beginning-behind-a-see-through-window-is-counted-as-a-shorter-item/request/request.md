# Gain messages: a name that loses its beginning behind a see-through window is counted as a shorter item

In LeafPeek's own capture, a window over the beginning of an item message can leave a shorter name that is another item. "Maple Leaf" is read "Leaf", "Turkey Egg" is read "Egg" and "Green Apple" is read "Apple". The
wrong item is then counted.

**Wanted:** behind a window that lets 30% show through, no wrong name is read, and nearly every right one still is.

## What is known

Measured on 43,432 made lines over ground cut from recordings, whole and with a window over the beginning of the name:

| | Wrong names, see-through window | Wrong names, solid window | Right whole lines lost, of 11,160 |
|---|---|---|---|
| main | 21 | 23 | |
| refuse a name that ends a longer one, always | 0 | 0 | 298 |
| refuse it when half the longer name's letters show faintly (15% of full contrast) | 0 | 23 | 7 |

- The second check cures the see-through window for almost nothing. It is proposed, not built.
- A solid window shows nothing of the letters, so only the strict rule would help there, at the price of 298 right lines. The capability names this as a gap.
- No recording was searched for the fault yet. Whether it happened in play is not known.

## Origin

Found by the work on 2026-12-12-gain-messages-over-bright-ground-find-out-why-fresh-lines-go-unread-there-on-the-mac-and-on-windows (its spec, "A fault found on the way"). That item leaves the first try as it is.
Start this one after it is merged, since both change `leafpeek/builtin/gain_messages.py`.

## References

- `leafpeek/builtin/gain_messages.py`: `_item` (the first try), `_longer` and `_doubtful`.
- `docs/capabilities/helpers/gain-messages/`, its gaps.
