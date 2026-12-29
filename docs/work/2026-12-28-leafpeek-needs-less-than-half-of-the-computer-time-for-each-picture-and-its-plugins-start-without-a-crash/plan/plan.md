# Plan

1. **The search**: `rust/picture/src/find.rs`; the test against a plain search in `rust/picture/tests/plain_searches.rs`. Done when that and the package's other tests pass.
2. **Copying by whole rows**: `View::copied` in `rust/picture/src/pixels.rs`.
3. **Taking over in one pass**: `rust/mac/src/grab.rs` with its tests, `capture.rs`, `probe.rs`, and the book's comparison in `rust/dev/src/mac.rs`, which now makes a shot for each of its cases. Done when the Mac's book passes unchanged.
4. **Starting programs without a copy**: `rust/mac/src/posix.rs`, `rust/mac/tests/processes.rs`.
5. **Proof of sameness**: a program outside the repository that runs old and new side by side over all stored recordings and pictures, and prints counts only. Planted faults in the new code.
6. **Measuring**: cycles for a picture in the whole loop, three rounds, both kinds of screen; pictures a second with no limit; memory; WebAssembly in Node.
7. **Checks**: Clippy, `check-rules rust/`, `tcw validate`, `cargo dev test` in full.

## Documentation Sync

- `docs/design.md`: section 5 (a program's group, a detached program), the Mac's way of taking pictures.
- `docs/release-notes/upcoming/`: one file for this item.
- No other entry fires: no command, setting, value or limit changes.

## Verification

Not covered by tests: macOS' own time for a picture, and a run in the game on both kinds of screen. Windows has to run its tests of the package `picture`, whose search it shares, and can measure it.
