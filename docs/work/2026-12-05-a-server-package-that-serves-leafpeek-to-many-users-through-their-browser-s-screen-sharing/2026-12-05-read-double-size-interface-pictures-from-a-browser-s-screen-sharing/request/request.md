# Read double-size interface pictures from a browser's screen sharing

## What and why

The owner ran `leafpeek browser-check` with the real game in Chrome on their Mac (2026-12-05, 17:07; the epic's
comment of that time). The game was full screen at 2560 x 1440 with its interface at double size. The check read
nothing, and said the display setting was not supported. The owner reported: "Doesn't appear to be working".

Looking into it showed that Chrome's pictures are close to the Mac's own capture, and that the core gives up on them
for reasons in the core, not because the pictures are unusable. With each 2 x 2 block averaged by hand, EXP, HP, MP
and the name were read correctly from most pictures. The owner asked for this to be fixed (answer "Yes" to the
proposal):

1. Recognise the double-size interface in pictures whose pixels are not exact copies, and shrink such pictures by
   averaging.
2. Find out why the level and the job are still not read, and fix that.
3. Run the check again with the inventory and a shop open.

This matters because it decides the epic's open question (players' browsers or a capture program): if a browser's
pictures can be read, players need to install nothing.

## Product changes

- `leafpeek browser-check` reads the status bar from a browser's screen sharing of the game when the interface is
  drawn at double size.
- Anything else that is given such pictures (the host process, recordings made from them) reads them too.
- Nothing changes for pictures from the Mac's own capture.

## Out of scope

- The interface at normal size in a browser's pictures (nothing to average; a separate question).
- Making the inventory, shops, item names and gain messages tolerate browser pictures. Step 3 only finds out how
  they do; fixing them would be its own item.
- The rest of the server (the held part).
- Chrome on Windows, Safari, Firefox.

## Constraints

- The game's rules (design section 2) as always: pictures only.
- Pictures from the Mac's own capture must read exactly as before; the tests and recordings must not change.
- Whole frames stay out of the repository; any test pictures are generated or cropped and blurred.

## References

- The epic's comment of 2026-12-05 22:07 UTC: the owner's run, the cause, and the hand test.
- The epic's `spec/browser-capture-findings.md`: the first measurement, which also met pictures whose 2 x 2 blocks
  did not line up with the game's doubled pixels.
- `leafpeek/engine/analysis.py`, `_scale`: the double-size test.
- Pictures: `browser-check/20261205-170652` in the owner's data folder (not in the repository).
