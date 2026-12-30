# Plan

Each step leaves the tests passing.

1. **The near search.** `rust/picture/src/find.rs`: `gathered` tests pieces of 32 places by `can_be_near`. Proof: a unit test compares it with a plain search, place by place, over made-up pictures, limits at 0 and 255 included; `cargo dev test leafpeek-picture`, `leafpeek-reader`.
2. **The program's side.** Proof: unit tests in `rust/web/src/page.rs`.
   - `rust/host/src/in_browser.rs`: `picture` takes the order of the bytes (`Bytes::Rgba`, `Bytes::Bgrx`); `last_picture` gives the last picture's pixels.
   - `rust/web/src/page.rs`, `page_exports.rs`: `page_picture_room`, `page_picture_copied`, `page_forget_room`, `page_last_picture`.
3. **The ways and the choice.** New file `web/library/src/reader/pixels.ts`, with `web/library/test/reader/pixels.test.ts`: every row of the spec's table, and the choice by time and by colour.
4. **The look waits.** `web/library/src/reader/reading.ts`: `Core.picture` answers later; one look at a time. `reading.test.ts`: the share's end, a click, a fault and the reader's end during a copy; each frame closed once.
5. **Joined.** `rust.ts` (the new calls), `work.ts` (`coreOf` uses `pixels.ts`), `rust.test.ts`. Then `npm run build:reader`, `npm run build:app`.
6. **In a real browser.** New `tests/browser/pixels.test.mjs` with a page and a worker in `tests/reader_page/`: criterion 1, through the worker's own code. `npm run test:browser`.
7. **Readings and time**, old and new next to each other, with programs outside the repository: criteria 4, 6 and 7. The trial of the pointer (`rust/reader/src/pointer.rs`), at the real pace, six rounds in turns; built or left out by its result.
8. **Planted faults:** a value left out in `can_be_near`, blue and red changed in `Bgrx`, a frame not closed, a room used after the memory grew, the comparison of colours turned off.

## Documentation Sync

- `docs/design.md`: how the reader in a page gets its pixels, and where the picture for somebody else comes from.
- `docs/browser-reader.md`: the ways, the choice, and what the console says.
- `docs/release-notes/upcoming/2026-12-30-the-browser-reads-a-shared-picture-with-less-time-and-memory.md`.
- `docs/compatibility.md`, `docs/privacy.md`: checked; nothing they claim changes.

## Verification

Not checked by any test: a real shared window, on a Mac and on Windows; the game running beside it; Edge; a slower computer. The console's line each minute says which way was chosen and how long a look took, so that one real share answers the first.
