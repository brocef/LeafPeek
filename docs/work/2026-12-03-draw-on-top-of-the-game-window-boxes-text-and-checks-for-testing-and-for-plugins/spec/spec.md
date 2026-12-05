# Spec: draw on top of the game window

## Capability changes

- `apps/overlay` (new, Partial): a program can draw boxes, lines and text over the game. Mac only, and only on the game's computer.
- `tools/overlay` (new, Partial): `leafpeek overlay` shows what is being read and how it compares.

## Design

- **Shapes** (`leafpeek/overlay.py`): `Box`, `Line` and `Text`, placed in frame positions (pixels of the game's picture), so programs never deal with the screen.
- **`Overlay(draw)`**: `run()` calls `draw()` several times a second on the main thread, and shows the shapes it returns over the game. It follows the game's window, and hides when the game is
  closed, minimised or on another desktop.
- **The Mac window** (`leafpeek/platform/mac/overlay.py`): see-through, ordered directly above the game's window and below anything above it, lets clicks through, never becomes active.
- **Where things were found**: the engine says where each reader's area was in the last picture (`engine.state.areas()`).
- **`leafpeek overlay`**: a box around each area, green when its values were read and red with the reason when not; and a corner with the EXP from the messages, the EXP gained in the status
  bar, the share missed, and the mesos and items counted.

## Acceptance criteria

1. Over a stand-in window, the overlay is on screen, directly above the window, lets clicks through, cannot take the keyboard, and is missing from a picture of the window alone.
2. It moves with the window, and hides when the window is gone or not on screen.
3. `leafpeek overlay` shows, for the running game, boxes at the right places and the totals. (The project owner checks this.)
4. The totals are right on `gains-bright-2` (1,012 and 1,012, nothing missed) and `gameplay-2026-12-03` (4,679 of 4,730).
5. A mistake in `draw()` is reported and does not end the overlay.

## Risks

- The game's window has been seen on a higher layer, so the overlay takes the game's layer before it is ordered above it.
- Only one program at a time can take pictures of the game on a Mac, so `leafpeek overlay` and another LeafPeek program cannot run together yet.
