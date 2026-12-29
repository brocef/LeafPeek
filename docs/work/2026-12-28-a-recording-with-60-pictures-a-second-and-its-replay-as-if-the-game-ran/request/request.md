The owner, 2026-12-28: "Wouldn't it make sense to have at least one high FPS recording (even if it's slow) of gameplay so that we can see how fast LeafPeek can run? Ideally the recording FPS would far exceed that of LeafPeek so that we can also test how it behaves in a way that resembles how it will when the game is actually running".

Today's recordings hold 4 to 8 pictures a second, fewer than LeafPeek reads. Two commands for developers are wanted, both in Rust:

1. `cargo dev record-fast`: a short recording of the game's window with up to 60 pictures a second, each exactly as macOS gave it, in the form that LeafPeek's other commands understand.
2. `cargo dev replay-live`: plays such a recording at its own speed to the same engine, host and plugins as `leafpeek run`, where LeafPeek gets the newest picture whenever it asks, after the time that the system takes to hand one over. It tells how fast LeafPeek was, what it missed, and whether it counted the same as a run that sees every look at leisure.

It is no part of 0.4.0. The owner makes the recording; no agent captures the screen.
