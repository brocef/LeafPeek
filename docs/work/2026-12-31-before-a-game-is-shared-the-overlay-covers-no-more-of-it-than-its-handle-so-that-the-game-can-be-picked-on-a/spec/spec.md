# Spec

## Capability changes

`tools/overlay-program` changes: while no game is read, the overlay on a Mac covers only what it shows.

## Problem

The window that the overlay draws in always had the size of the whole game (`rust/mac/src/canvas.rs`, `show_now`). Clicks go through it, but macOS lets the player pick the topmost window under the mouse, and that is the overlay's. That it is this window which stands in the way
follows from the code and from what the owner saw; it was not measured.

## Goals

While the overlay draws no view of the game, its windows cover no more than what they show. While it draws one, nothing changes.

## Non-goals

- Windows: its browsers show pictures of the windows to choose from. Both windows there stay as large as the game.
- `leafpeek run --overlay`, for developers, which needs no share from a browser.
- Picking another window while the game is being read. The player ends that share first.

## Design

- **The program says how much may be covered** (`system::Cover`), together with the place of the picture. `Shapes`, where the page says nothing, shares nothing or is gone, and where what it shares is not the game's window. `Game`, where a view is drawn at its place.
- **Not always as small as the shapes,** though then nobody would have to say anything. In play drawings come and go at every look. A window that changes its size each time can show its old picture at a wrong place for a moment, and that cannot be ruled out without the game.
- **The canvas computes the part** from the shapes (`covering::part`): with the thickness of lines, the real size of each text, 2 points round all, on whole points, and never beyond the game. So every shape lies on the same pixels as before. LeafPeek draws no shadows.
- **One window for the dock and the notice.** The notice is always placed beside the dock. Buttons, the settings window and scroll areas have small windows of their own already.
- **A change of size is drawn at once,** together with the window's new place. A drag moves the window and leaves its size.
- **`keep` needs no change:** it compares each window with the place that was asked for, whatever its size.

## Acceptance criteria

1. The program says `Shapes` while it waits for the page, before a share, after one, with the wrong thing shared and with the page gone, and `Game` with a view that fits.
2. A change from one to the other alone is shown, with the same shapes too.
3. No shape is cut: each kind, drawn by AppKit in its part alone, has the same pixels as over the whole game, and nothing is drawn beside the part.
4. With the dock and a notice alone, the part is less than 6% of a game of 1366 × 768 wherever the dock is dragged, and less than 30% with the settings window open.
5. A person can pick the game in Chrome on a Mac while the overlay runs, and sees no flicker when the drawings come and go.

## Risks

- Criterion 5 needs the game and a person. If macOS still offers the overlay, the cause is another one than the code shows.
- For a moment while the game's window is resized during a share, the picture does not fit, and the drawing window becomes small and large again.
