# Plan

1. `rust/system/src/canvas.rs`, `lib.rs`: `Cover`, and `Canvas::cover`, which does nothing where a canvas does not care.
2. `rust/overlay/src/over_the_game.rs`: a place comes with its `Cover`, and a change of it is shown. Test beside it. `rust/web/src/proof/overlay/program.rs` follows. Criterion 2.
3. `rust/overlay-program/src/drawing.rs`: says it for each state. Tests there and in `tests/overlay.rs`, `tests/made/mod.rs`. Criteria 1 and 4.
4. `rust/mac/src/covering.rs`: the part, with its tests. `views.rs` and `draw.rs`: a view of a part, and the size of a text; `rust/dev/src/mac.rs` and `making/readme/on_the_game.rs` follow. Test in `rust/mac/tests/on_main_thread.rs`, in memory. Criterion 3.
5. `rust/mac/src/canvas.rs`: the drawing window takes the part. Two tests with real windows in `on_main_thread.rs`, left out unless asked for.

Each new test is seen to fail with its fault planted.

## Documentation Sync

`docs/design.md` (5, 12.8), `docs/compatibility.md`, the record `tools/overlay-program`, and the release note. `README.md` needs nothing: it does not say in which order to start.

## Verification

By a person, with the game on a Mac: criterion 5. The tests with windows: `cargo test -p leafpeek-mac --test on_main_thread -- --ignored`, once the owner allows it.
