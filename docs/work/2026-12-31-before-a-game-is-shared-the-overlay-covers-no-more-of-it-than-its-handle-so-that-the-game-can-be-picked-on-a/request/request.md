# Before a game is shared, the overlay covers no more of it than its handle, so that the game can be picked on a Mac

While the overlay runs, the owner could not share the game's window from the browser on a Mac: "the overlay is always on top of it. We could shrink the overlay to just the handle which works fine as well" (31 December 2026).

**Cause, as far as the code shows:** the window that the overlay draws in has the size of the whole game and lies above it (`rust/mac/src/canvas.rs`), also while the page reads nothing and only the handle and a notice are drawn. The clicks go through it, but macOS lets the player pick the topmost window under the mouse, and that is the overlay's.

**What should change:** as long as the page reads no game, also after a share has ended, the overlay's windows cover only what they show: the handle, and a notice. Once the game is read, it draws as before.

**Until then:** share the game first, and start the overlay after it.

## References

- leafpeek.work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer, whose QA found it
