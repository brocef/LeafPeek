# The browser reads a shared picture with less time and memory

## What and why

LeafPeek's worker in a web page fetches each shared picture through a canvas, and then looks for the game's windows in it. Both cost more than they need to. The readings must stay exactly the same.

1. **Copy the picture straight into the program's memory** (`VideoFrame.copyTo`) in place of the canvas. Which way is fastest depends on the computer and on where the picture lies, so LeafPeek chooses by itself. Where the straight copy is missing, fails or gives other colours, the canvas stays.
2. **Test 32 places side by side** in the search for something near (`rust/picture/src/find.rs`).
3. **Look for the pointer only where pixels changed** (`rust/reader/src/pointer.rs`), but only if a gain can be shown at the real pace in an NPC shop. Else it is left out.

## Product changes

None. The player sees the same values, at the same moments. The browser needs less of the processor and less memory.

## Out of scope

- Saving the market database in parts, not reading an identical picture again, and cheaper searches for "change channel" and descriptions: the measurement names them, and each is its own work.
- Reading a picture's video form (NV12) without the browser's conversion.

## Constraints

- The same readings from every picture, and the same colours as from the canvas.
- A picture is kept no longer than today, and each frame is closed on every way out.
- Another agent works in `web/library/src/reader/` at the same time: changes to its files stay small.

## Origin

A measurement of the reader in a browser on 30 December 2026, on commit `ae8fa100e`. Asked for by the team lead on the same day.

## References

- The measurement's numbers, middle of 40 pictures one after another, on an Apple M5 Max:

  | Scene | today, ms | near search and pointer changed | and the straight copy |
  |---|---|---|---|
  | play 1366x768 | 8.42 | 4.43 | 3.19 |
  | play 2560x1440 | 12.34 | 8.69 | 4.62 |
  | another's shop 2560x1440 | 18.5 | 14.96 | 10.43 |
  | NPC shop 2560x1440 | 19.29 | 14.19 | 9.96 |

  Fetching the pixels alone, four a second for a minute: the page's process held 640 MB with the canvas, 81 MB with the straight copy, 50 MB with neither.
- `2026-12-21-read-each-picture-faster-measure-where-the-time-goes-then-cut-the-costly-parts-for-the-server-first`: the same aim for version 0.3's server. It is no part of this.
- `2026-12-29-the-mouse-s-hand-is-looked-for-first-where-it-last-was`: also changes where the pointer is looked for.
- `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`: its step 3a changes the same folder, `web/library/src/reader/`.

No blockers.
