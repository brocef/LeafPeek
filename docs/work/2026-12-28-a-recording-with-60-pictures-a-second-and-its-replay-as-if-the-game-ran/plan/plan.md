# Plan: a recording with 60 pictures a second, and its replay as if the game ran

All of it is for developers. No step touches how LeafPeek itself captures or reads.

## Order

1. **What a recording can hold.** `rust/frames/src/recording.rs`, `pictures.rs`: a picture that is already packed, with `age`, and the entry `unchanged`. Tests in `rust/frames/tests/`.
2. **The Mac's side.** `rust/mac/src/stream.rs`: how many pictures may wait, and whether the window is still as at the start. `rust/mac/src/memory.rs`: the free memory.
3. **The command.** `rust/dev/src/record_fast.rs`, with a trait for the capture, which the tests fulfil on a made clock. `rust/dev/src/making/words.rs`: its words.
4. **The other commands at 60 a second.** A made recording through `info`, `moments`, `cut`, `read` and `events`.
5. **The owner's steps,** in `resources/record-the-game.md`. The branch is pushed, and the recording can be made.
6. **The replay's game.** `rust/dev/src/replay_live/`: which picture the screen shows, and when it is handed over. Tests on a made clock.
7. **The replay's run, its numbers and the comparison.**
8. **Planted faults,** each found by a test.
9. **Windows' side.** `rust/windows/src/lasting.rs`, and the free disk, processor time and memory there. Built and tried in the Windows session.
10. **The missed messages.** `rust/dev/src/messages.rs`: the reference by all pictures (`reference.rs`), and what the engine tells of it (`lost.rs`).

## Documentation Sync

- `docs/recordings.md` [Recordings]: the three commands, and what such a recording is for.
- `docs/design.md` [Design-Decision], section 14.2: the entry `unchanged`, and `age`.
- `CONTRIBUTING.md` [Development-Workflow]: only if it lists the commands of `cargo dev`.
- The three capabilities.

## Verification

An agent never runs `record-fast`. The owner makes one recording by the steps in `resources/record-the-game.md`; the numbers that it prints, and `leafpeek recording info`, show whether macOS gives 60 a second and tells the times.
