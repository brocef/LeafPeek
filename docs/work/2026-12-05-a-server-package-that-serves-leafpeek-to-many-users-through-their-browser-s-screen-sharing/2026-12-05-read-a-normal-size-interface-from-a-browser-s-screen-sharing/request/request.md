# Read a normal-size interface from a browser's screen sharing

Requested by the project owner on 2026-12-05, after QA of the double-size item.

## What and why

When the game's interface is at its normal size and the game window is shared through a browser, LeafPeek reads
nothing on the status bar. In the owner's run (Chrome, the game in a 1366 × 768 window), the status bar was found in
all 30 pictures, but level, EXP, HP, MP, name and job were never read. The Mac's own capture of the same window read
all of them.

Browsers send shared windows as video pictures. These keep brightness for every pixel but colour only once per
2 × 2 block, so the one- and two-pixel-wide digits and letters take on some of the colour of the bar behind them. At
double size, halving the picture undoes this. At normal size nothing does.

Most players are likely to play with the interface at normal size. The server epic depends on reading pictures that
players send from their browsers, and the owner's choice of how pictures are taken depends on whether this case can
be read at all. So it matters more than the double-size case did.

## Product changes

- With a normal-size interface shared through a browser, the status bar's values are read: level, EXP and its
  percentage, HP, MP, character name and job. `leafpeek browser-check` will show them.
- Reading the Mac's own capture, and reading a double-size interface from a browser, stay as they are.

## Out of scope

- The inventory, shops, item names and gain messages in browser pictures. These are the item "Read the inventory and
  shops from a browser's screen sharing".
- Browsers other than Chrome, and Windows. Measured if available, not promised.
- Pictures that the browser has shrunk below the window's own size.
- Halving each double-size picture only once: the item "Remember where a browser picture's doubled blocks start".

## Constraints

- The rules in CLAUDE.md: work only from pictures of the screen; never touch the game's memory, input, files or
  network traffic.
- Whole pictures from the game stay out of the repository. Tests must use generated pictures, such as
  `tests/browser_like.py` applied to test frames.
- Must not loosen the reading of exact pictures so far that it reads wrong values from the Mac's capture.
- It is acceptable for the answer to be "this cannot be read reliably"; if so, that is recorded as the finding,
  since it decides how the server takes pictures.

## References

- `docs/work/2026-12-05-a-server-package-…/spec/browser-capture-findings.md`, sections from 2026-12-05 21:06 and
  21:11: the measurement that found this.
- This item's comment of 2026-12-06: the diagnosis and how to reproduce it without the game.
- The completed item "Read double-size interface pictures from a browser's screen sharing": the same problem at double
  size and how it was solved, including the limits already loosened in `leafpeek/builtin/status_bar.py`.
- `tests/browser_like.py`: the simulation of a browser's pictures that reproduces the failure.
- `docs/design.md`, "Near copies from a browser" and section 18: how browser pictures are described today.
- The owner's pictures in `~/LeafPeekData/browser-check/20261205-210557` (local only): the real case to check against.
- Asked the owner for other reference material; none provided beyond the above.

## Added 2026-12-05

After the spec review, the owner narrowed this item: read level, EXP and its percentage, HP and MP from a browser's
pictures of a normal-size interface now. Name and job stay reported as covered there until a separate item finds a
check for covers that is safe in browser pictures. Loosening today's check let a grey cover make a name read wrong
("hana" read as "nana"), and a wrong name is worse than none.
