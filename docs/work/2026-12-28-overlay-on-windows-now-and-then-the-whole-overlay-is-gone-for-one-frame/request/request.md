# Overlay on Windows: now and then the whole overlay is gone for one frame

The owner, playing with 0.4.0 on Windows: "the overlay flickers often", then "unrelated to shops", and "it flickers randomly where, for one frame, the overlay disappears". The game itself felt very smooth. The owner put this in the backlog: no priority for 0.4.0.

It should stay in sight without a gap. The cause is not known.

## What is known

Windows 11, the game at 2560 x 1440 over the whole screen and drawing about 460 pictures a second, LeafPeek at 10 pictures a second, 28 December 2026.

- **The overlay's two windows** were asked about every 2.5 ms for 25 seconds: neither was hidden, moved or below the game. Whether the overlay blinked in that time was not noted. A second run of about 85 seconds, every 3 ms, until the owner closed the game: the same. A gap shorter than that could be missed.
- **By reading the code:** the canvas is hidden only when the game's window is not found, is minimized or off the screen, when a drawing fails, and at the end. The toolbar is always among the drawings, so a drawing is never empty. Each picture is handed to Windows whole.
- **A guess without proof:** Windows can change how a game that fills the screen reaches the screen, and what lies over it is then missing for a frame. LeafPeek's own code would show nothing of that.

- **A candidate from reading, not proven:** `moved` in `stacking.rs` answers `Topmost` at every drawing when nothing covers the game, also when both windows lie right already. So Windows is asked to put both on top again at each drawing, up to 20 times a second. That would fit the guess above. Against it: the version before the faster pace did the same 10 times a second, and the owner named no fault then.

## Not known

- How often it happens, and whether also with the mouse and the game's windows left alone.
- Whether the overlay of 0.3 and earlier, in Python, did it too.
- Whether it also happens at 5 pictures a second, and in a game window smaller than the screen. The second would speak for or against the guess.

## Origin

The owner's report from the game, in the Windows session on 28 December 2026.

## References

- `rust/windows/src/canvas.rs`, `own.rs`, `stacking.rs`; `rust/overlay/src/over_the_game.rs`: how the overlay is drawn, placed and hidden.
- Another matter: labels beside a shop's rows that go for less than 0.1 s when a page is turned. They were found while looking for this and are not what the owner sees.

No blockers.
