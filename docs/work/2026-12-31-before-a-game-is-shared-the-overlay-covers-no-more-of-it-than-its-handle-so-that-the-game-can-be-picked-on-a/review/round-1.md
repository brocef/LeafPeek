---
verdict: accepted
judges: 1
---

# Review, round 1

**Who reviewed.** Codex, which only read, reviewed eee996272, and the session that leads the work read it too. That session then wrote the mend of Codex' two points (1571aeb37), so the mend was read by its author alone; the tests below cover it.

## Checks

- Whole Rust run: on a Mac 1,905 passed, 0 failed, 28 left out (552419122); on Windows 1,874 passed, 0 failed, 26 left out (a6d13ee77, the same code).
- Just now at a6d13ee77 on a Mac: the repository's tests 71 passed, fmt, clippy for all packages and check-rules clean.

## Criteria

1. **Met.** `Drawing::place` and `place_view` give `Shapes` without a view and for a picture that does not fit, else `Game`; tests in `rust/overlay-program`.
2. **Met.** `over_the_game.rs` compares the cover along with the shapes; its test changes the cover alone.
3. **Met.** `a_part_holds_all` compares the pixels of each kind of shape, at three scales.
4. **Met.** `while_nothing_is_read_the_drawing_takes_a_small_part_of_the_game_wherever_the_dock_is`.
5. **Not checkable here.** It needs a Mac, the game and a person. It is the first scenario of the QA plan, and the item waits at qa for the owner; the two tests that open real windows are for the same occasion.

## Findings

- The height of a text in a line was measured in another way than it is drawn: mended, both use one calculation.
- The test of a kept window did not look at where it stood: mended.
- As before this change, a window of the same size as the game's is taken for the game. That belongs to no change here.

## Records

`tools/overlay-program` says what the code does, and that it holds for a Mac. The ledger's gate was passed with a reason, since its starting point was taken after the change; `git diff main -- docs/capabilities` shows the change.
