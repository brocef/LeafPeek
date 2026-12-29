# Plan

The tests pass after each step. Steps 4 and 5 depend on nothing before them. For Rust: `export PATH=$HOME/.cargo/bin:$PATH RUSTUP_TOOLCHAIN=1.101.0`, in `rust/`, and `lockf -k /tmp/mac-heavy-tests.lock` before heavy runs.

## 1. The question to the canvas

- `rust/system/src/canvas.rs`: `Canvas::keep`, whose own answer is false, with the words of the spec.
- `rust/overlay/src/over_the_game.rs`: `Overlay::step` calls `show` for anything new, and after `SAME` first `keep`, then `show` if that says false. Either way the time of the last look is set anew. The comments of `SAME` and `step` say so.
- Tests in the same file:
  - the model test: two overlays, one sequence by chance from a fixed seed, one canvas that always draws and one with a `keep`. Whether the game is there, what fails while something new is drawn, and what the system spoils between two looks come from the sequence, the same for both;
  - each field of each kind of shape and of `GameWindow`, changed alone. The list is written with each struct taken apart whole, so that a new field does not compile until it is in the test;
  - how often `show` is called when `keep` says true and when it says false. The test that stands there (`the_canvas_is_handed_what_is_new_at_once…`) stays as it is.

Proof: `cargo test -p leafpeek-overlay`; the overlay's answer book unchanged. Criteria 1 to 3. Nothing changes for a player yet.

## 2. The Mac's decision, without a window

- `rust/mac/src/keeping.rs` (new) and `rust/mac/src/lib.rs`: `Stood` holds the main screen's height and, for each window in use, the place that was asked for, its place, its pixels to a point and whether it is visible. `again(then, now, drawing)` gives the reason to show again (`Why`), or none; `drawing` is the age of the last `show`, whether something was not given, and whether every marked view drew. `LASTS` is 2 seconds. No call of the system stands there, as in `choose.rs`.
- `rust/mac/src/draw.rs`: a note for this thread that something was not given, set where `font` gives none, in `picture` where there is no context or no bitmap, and where `drawInRect…` answers that it did not draw. `lacked()` gives and clears it. A picture without size or opacity is no lack.
- Tests in `keeping.rs`: each reason alone, and none.

Proof: `cargo test -p leafpeek-mac`. Criterion 4.

## 3. The Mac's `keep`

The riskiest step. It comes after its decision and its model are tested.

- `rust/mac/src/canvas.rs`:
  - what `show_now` does to the order goes into one function, `order`, that both use: first the drawing (`order_drawing`), then the scroll areas, the buttons, the dialog and its buttons, with the same calls as now;
  - `MacCanvas` remembers after each `show` how many windows of each kind are in use, when it was, and `Stood` as macOS gives it back. `hide` and `close` forget it;
  - `show` clears the note of `draw.rs` before it marks the windows for drawing. The drawing itself comes later, in `wait`, so `keep` reads the note at the next look;
  - `keep` in the four parts of the spec, in an `autoreleasepool` of its own. It hides through `hide`;
  - for tests alone: `drawings`, `nudge` (moves one window), `bring_to_front` and `why` (why the last `keep` said false).
- `rust/mac/src/views.rs`: a view knows whether it was marked and has not drawn yet, and counts its drawings for the tests.
- `rust/mac/tests/on_main_thread.rs`: four tests that put windows on the desktop for a moment, for criterion 5. For drawings to happen they call `wait` for a few milliseconds of the system's own events and look at the count, without a fixed sleep. Places have fractions.
  `by_hand`, over the real game, asks `keep` first as the loop does, and prints how often `show` and `keep` were called and why `keep` said false. A person starts it.

Proof: `cargo test -p leafpeek-mac`, then the tests with windows by their names: `cargo test -p leafpeek-mac --test on_main_thread -- --ignored <name>`, not the one that needs the game. Criterion 5. Those tests also print the time of a `show` and of a `keep` with real windows, for the numbers.

## 4. Windows: on top only when needed

One commit of its own, so that it can be taken back alone.

- `rust/windows/src/stacking.rs`: `moved` as in the spec, with a second question of `Above`: whether it touches the game's area. That both are topmost is asked by leaving out the windows that are not before `ours` looks, as beside another LeafPeek: `ours(…, Some(true))` looks at the controls' style alone. `covers` stays as it is. The comments say why ours still rise above a window that touches.
- Tests in the same file, which run on a Mac too: the table of criterion 6.
- `rust/dev/src/windows_book.rs`: where Python says `Topmost` and Rust `Stay`, the pair counts as equal only if a form of the rule written there apart from `moved` agrees. The number of such cases is printed, and must be 417.
- `rust/windows/tests/own_overlay.rs`: a live test over the stand-in. After a second `show` the order and both windows' topmost style are the same; once the stand-in's own topmost window was laid over a corner of the game, ours are above it after the next `show`.
- `rust/books/tests-windows.md`: the line of `test_alone_they_are_made_topmost_at_every_drawing_even_in_place`.

Proof on the Mac: the tests of `stacking.rs` and the book. On the Windows computer, by its session: `cargo test -p leafpeek-windows`, the same with `LEAFPEEK_LIVE=1`, and `tests/platform_contract/test_win_overlay_rust.py`. Criteria 6 and 7.

Planted faults: `tools/rust_faults.py` for `stacking`, and each condition of `moved` taken out by hand. Each must fail a test.

## 5. A view with what is drawn

- `rust/host/src/core/view.rs`: `Host::view_to_draw` beside `Host::view`, from one body. The names left out stand in two lists there, one for the view and one for a plugin.
- `rust/host/src/plugins/drawing.rs`: `in_place` for the shapes and the panel alone.
- `rust/leafpeek/src/run.rs`: `OverTheGame::shapes` asks for it. The first view at the start, which names the plugins, stays whole.
- Tests: `rust/dev/src/host/screen.rs` plays each case of the book `rust/books/host-loop.jsonl` whose views have `earlier` (34 of 35) a second time, with the names of the two lists put in with odd values, and refuses the case if the answers differ. `rust/dev/tests/pace.rs`, where a host with the real built-in plugins stands already: with one more plugin that sends all that a plugin can, the whole view holds each name with something in it, the two views differ by those names alone, and they give equal shapes. Two hosts are needed: `silent` is filled only while a plugin does not say what it reads, and `not_needed` only while all do.

Proof: `cargo test -p leafpeek-host`, `cargo test -p leafpeek-dev --test pace`, and `leafpeek-dev host rust/books/host-loop.jsonl`. Criterion 8.

## 6. Numbers

- The parts of one look, before (0716394fe) and after, by the program of this spec's trial, two rounds each.
- The whole loop, three runs of 30 seconds for each of the four rows of the spec's table, before and after, by the program of 28 December. It calls `leafpeek run` inside itself with a stand-in for the game, which the lead has allowed for this step, with a folder of its own and no picture of the real screen.

Both programs stay outside the repository. The numbers go into `implement/round-1.md` in the item's folder. Criterion 9.

## 7. Documentation Sync

- `docs/design.md`, 12.8, "How often the overlay draws": the same shapes are not drawn again, the look at the game every 0.1 seconds, the safety drawing, and what it costs in place of "not measured yet". Section 5.3a, "Stacking": when ours are put on top. The interface of `Canvas` in section 5 (line 290), which lists the functions. A dated line in the review history, if the reviews change the design.
- `docs/release-notes/upcoming/2026-12-29-the-overlay-is-drawn-anew-only-when-what-it-shows-has-changed.md`: under "Changed", that LeafPeek with its overlay needs less of a Mac's processor. No promise about the flicker.
  On Windows: that another program's window beside the game may stay above the overlay.
- Nothing else fires: no command, setting, message, picture or limit changes.

## 8. Checks

`cargo dev test` in full once, Clippy, `check-rules rust/`, `tcw validate`; on Windows the full tests by its session. Criterion 10. The merge is told with the two system packages (`mac`, `windows`) named.

## Verification

Tests cannot show these; they are in the QA plan:

- the real game on a Mac: clicks, moving the window, another program in front, Mission Control, sleep, a second screen;
- the real game on Windows over the whole screen, and whether the flicker is seen as often as before. Fewer flickers would speak for the guess and not prove it. What is seen goes into the flicker's own item;
- macOS' own time for putting the windows together.
