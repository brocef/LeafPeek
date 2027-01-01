# Under leafpeek run a plugin that is turned off and on waits until its last run has ended

When a player turns a plugin off and at once on again, its last run may still be saving. In a page the new run waits for that (`ready` in `rust/web/src/shut_in.rs`). Under `leafpeek run` it does not: `ready` asks only whether Node is known (`rust/leafpeek/src/making.rs`).

## What could follow

Tried with the Progression Tracker itself on one made-up folder: if the new run reads before the old one is done, an ended session stands in the list twice, and for a running one the last save is written over by an older one (17 EXP became 10).

It did not happen in 8 tries with the real program, with 0 to 150 ms between off and on, since Node starts more slowly than the old run saves. It could where the old run waits for a file that another program holds, up to 2 seconds, as on Windows.

## Origin

The review of the Progression Tracker's change-over, 1 January 2027, finding 9. The gap is older: the version in Rust was a program of its own too.

## References

- `rust/web/src/shut_in.rs`, `ready`: how a page waits.
- leafpeek.work/2026-12-29-nothing-in-the-core-knows-leafpeek-s-own-plugins: touches the same place.
