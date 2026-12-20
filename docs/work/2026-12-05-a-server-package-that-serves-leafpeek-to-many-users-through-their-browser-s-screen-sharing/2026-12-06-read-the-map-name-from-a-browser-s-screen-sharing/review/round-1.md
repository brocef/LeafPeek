---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at e63ae932, with main merged in: 7838 passed, 151 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

### The reading time

Measured on the Mac with the old and the new code in turns, three rounds, which agreed within 0.1 ms. One other process was running (18 cores). Medians, finding and reading together, for the minimap alone:

| Pictures | Before | Now |
|---|---|---|
| Browser, full title | 0.31 ms | 6.1 ms |
| Browser, bar | 0.31 ms | 3.4 ms |
| Browser, compact minimap | 0.30 ms | 2.3 ms |
| Browser, no minimap | 0.31 ms | 0.7 ms |
| Own capture, full title | 1.2 ms | 1.2 ms |

Before, nothing was found in a browser's pictures, so nothing was read. The spec sets no limit. At the few pictures a second that a browser sends, this was accepted.

## Findings

None to fix. **Accepted:**

- **A cover of the panel's or the bar's own colour** over the last letters can leave a shorter name that is another map. LeafPeek's own capture does the same, and did before.
- **A cover within about 2 of the panel's colour** does it only from a browser, in 86 of 363 tries. No such even area was found in 120 own captures. A tighter limit would leave real titles unread.
- **No title from Chrome on Windows has been seen.** The compatibility page says "Untested" there, and `tasks/minimap-browser-windows.yaml` asks for the pictures.

## Acceptance criteria

All met, by the builder's figures: 34 of 34 real pictures give the map checked by eye (none before), the 495 from Windows give "no_name_shown", nothing else that is read changed, and no wrong map was read in 9,112 drawn
pictures or under the nine forms of the hand. The committed crops were looked at: they hold map titles only.

## Autonomous decisions

- **Three kinds of pixel for the full title** (ink, not ink, either), since the letters are stored without shades. Learning them again with shades would need new pictures of every letter on both systems.
- **Merged without real titles from Windows,** as what is not certain is not given. The owner's check at qa, or the task, can show it.
