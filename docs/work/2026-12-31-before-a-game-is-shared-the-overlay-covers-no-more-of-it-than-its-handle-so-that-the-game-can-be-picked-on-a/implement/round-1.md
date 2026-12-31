# Implement, round 1

Branch `next-overlay-handle`, worktree `.claude/worktrees/overlay-handle`.

## What was done

1. **`system::Cover`** says how much of the game the overlay's drawing covers: the whole game, or its shapes alone. The program that draws tells the canvas, before the drawing that it belongs to.
2. **On a Mac** the drawing's window is as large as the dock and the notice, with 2 points round them, while no picture of the game is read: nothing shared yet, the share ended, the page gone, or a picture that does not fit the game's window. With a picture that is read it covers the whole game, as before (`rust/mac/src/covering.rs`, `canvas.rs`).
3. **On Windows** nothing changes: both windows still cover the game.
4. After Codex' review: the small window is measured by the same calculation that places a text's letters in their line, and the test of a kept window checks where it stands, at another place and after the game has moved.

## Tests

- Whole Rust run on a Mac at 552419122, with `main` of 31 December: 1,905 passed, 0 failed, 28 left out.
- The faults planted for the new tests each made one fail (12 of them, before the review).
- **Not run:** the two new tests that open real windows on a Mac, which need the owner's word, and the overlay over the real game. No test tries macOS' own window picker. Windows' run is under way when this is written.

## What the plan or spec got wrong

- The height of a text in a line was measured in another way than it is drawn. The 2 points round the shapes hid it; nothing was seen to be cut.

## Records and documents

`docs/design.md`, `docs/compatibility.md` (a row, untested), the overlay's capability and a release note. It answers no rejection.
