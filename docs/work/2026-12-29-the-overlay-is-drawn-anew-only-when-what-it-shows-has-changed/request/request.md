# The overlay is drawn anew only when what it shows has changed

LeafPeek draws the whole overlay anew at each step, also when nothing on it has changed. That costs about 1.4 ms of processor time a picture. It should draw only after a change, and what the player sees must stay the same.

## What is wanted

- Where nothing changed in what is shown, its place or its size, nothing is drawn and no new drawing is handed to the system.
- The overlay still stays above the game, follows it when it moves or changes size, hides and comes back as before.
- The contents of the overlay are not prepared anew without a change either, where that is simple (about 0.4 ms).
- On Windows, both windows are put on top again only when they do not lie right. Today `moved` in `rust/windows/src/stacking.rs` asks for it at each drawing. This may be the reason for the overlay's flicker there. That is a guess, and is to be written as one.
- Numbers before and after.

## Origin

The measuring of 28 December 2026, and the owner's yes to this step on 29 December 2026.

## References

- 2026-12-28-leafpeek-needs-less-than-half-of-the-computer-time-for-each-picture-and-its-plugins-start-without-a-crash: the first two steps, which left this out
- 2026-12-28-overlay-on-windows-now-and-then-the-whole-overlay-is-gone-for-one-frame: the flicker, whose cause is not known

No blockers.
