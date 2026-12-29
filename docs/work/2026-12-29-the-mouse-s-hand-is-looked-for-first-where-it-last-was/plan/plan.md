# Plan

1. **A plain search to compare with.** In the tests of `rust/reader/src/pointer.rs`: a plain `search` and a plain `finds`, each form at each place, pixel by pixel. They use none of `Form::over`, `seen`, `whole`, `Shape::inside` and `places_holding`. The cases are those of criterion 4. Done when today's code passes.
2. **Counting at a part of the places.** `rust/picture/src/counting.rs`: a function with a loop of its own for some rows and columns of places. `places_holding` stays untouched. `rust/picture/tests/like_opencv.rs` compares it with the full list, cut to the same places. Done when that passes.
3. **The shared square.** `pointer.rs`: worked out once from the forms, only from squares that stand exactly once in every form, with each form's place of it. Tests: it stands once in every form at the place noted; forms that share no square give none, and so do forms whose only shared square stands twice in one. Done when these pass. Nothing uses it yet.
4. **`search`.** `searched_exactly` joins the hands wholly inside and those over the four edges, sorted by form, row and column. Without a shared square it works as today. Done when the tests of step 1 pass.
5. **`finds`.** `pointer.rs`, in the order that the spec gives: a browser's picture or an empty area; the known pointer; the quick pass; `search` with today's check. Tests: a whole hand over an area's edge, two whole hands, a whole hand and a part of another, none; two different whole hands in two windows, where the known one stays; and the way without a shared square. The two tests there today stay as they are.
6. **Comments.** The head of `pointer.rs` and the comments of `finds` and `searched_exactly` say how it works now.
7. **Proof of sameness.** A program outside the repository runs old and new side by side for criteria 1 to 3, the stored pointer included, and prints numbers alone. The trial's program is a start: `/private/tmp/claude-501/s/693349900278/scratchpad/hand-near/tree/rust/hand` (it can be gone after a restart of the Mac).
8. **Planted faults**, each of which a test must catch: a strip of 30 pixels, one strip left out, a corner given twice, the wider part not widened, a second whole hand ignored, the least of 8 pixels left out, the wrong order of the list, the quick pass before the known pointer, a square that stands twice in a form, and no check without a shared square.
9. **Measuring** for criteria 7 to 9, in the terms that they give: three rounds or more on the Mac, WebAssembly in Node, a browser's pictures on both, and the picture tiled with the shared square.
10. **Checks.** Clippy, `check-rules rust/`, `tcw validate`, `tests/test_reader_in_browser.py` and `tests/test_rust_reader_in_browser.py` run and not skipped, and `cargo dev test` in full once. On Windows the tests of `picture` and `reader`.

## Documentation Sync

- `docs/design.md`: a short paragraph beside "The second round of 2026-12-22" on how the hand is found in the game's own pictures, and why its last place is not used.
- `docs/release-notes/upcoming/2026-12-29-the-mouse-s-hand-is-looked-for-first-where-it-last-was.md`: less computer time while a player's shop is open.
- No other entry fires: no command, setting, value, limit or record of the capabilities changes.

## Verification

The tests cannot show the time in the running game, on a Retina screen or on Windows. The search itself is the same there, since the picture is halved before it.
