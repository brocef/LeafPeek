# Descriptions: a long name is not read when something white stands right behind the box's edge

A name that nearly fills its description's box is left unread when something white, such as a shop's window, begins right behind the box's right edge. The white is taken for ink of the name
line, so the line no longer fits the letters. It should be read: all of the name is in view.

## What is known

- **7 of 338 descriptions** in the pictures from Chrome on Windows (2026-12-19): "Gloves Crit. Rate Scroll: Intermediate" (4) and "Overall Armor LUK Scroll: Intermediate" (3). They are 7 of the
  35 names still unread there.
- All seven read once what stands to the right of the box is blanked out, so no letter is missing.
- Whether LeafPeek's own capture loses names in the same way was not looked at. The name line is cut by the same rule there, so it may.

## Limits

- A name is read whole or not at all. A name whose end is hidden, by the pointer's hand or the picture's edge, must not become a shorter name that is also in the table.
- Names that read today read as before.

## Origin

Implement round 2 of `2026-12-19-windows-read-the-n-behind-an-improved-item-s-name-so-that-scrolled-pieces-get-their-name`, on 2026-12-19, which sorted the names still unread.

## References

- `leafpeek/builtin/descriptions.py`: the name line, and `_box_touches_edge`, which finds where the box ends on the right.
- `2026-12-19-descriptions-at-edge-can-say-that-a-box-is-free-of-the-picture-s-edge-when-the-pointer-s-hand-lies-over-it`: changes how that end is measured. Better done after it.

No blockers.
