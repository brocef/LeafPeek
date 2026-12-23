# Implement round 1

Branch `picture-rate`, worktree `.claude/worktrees/picture-rate`. It answers no rejection.

## Done, by the plan's steps

1. **The low end.** Two pictures in a row that both show a value are no gap up to 1.25 seconds apart (`state.IN_A_ROW`), and the deaths helper uses the same limit.
2. **The input's pace.** `FrameInput.usual_rate` and `set_rate`; `LocalCapture` and `Clips` have them.
3. **The setting** `pictures_per_second`, 1 to 5. Its default is the host's own number, and it is left out where something else sets the pace.
4. **Records:** `host/settings`, `frames/local-capture` and `apps/drive-host`.

The documents of the plan's Documentation Sync are changed, and there is a release note.

## Checks

- `tests/test_picture_rate.py` and the other test files for what changed: 1819 passed, 4 skipped. The skipped ones need a picture or a system that is not here. The full suite and the
  timing tests were not run, since the owner was playing.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- **Seen failing:** each part was taken out in turn (the gap limit, the deaths limit, the reset after a failed capture, passing on the start value and a change, the default for each host,
  leaving the setting out, the program's own rate, the input's new pace), and one or more of the new tests failed each time.
- **The kept recording of busy hunting at 1 picture a second:** 154 changes were marked as across a gap before, none after. Everything else told is the same, at 4, 2 and 1.

## What the plan or the spec got wrong

- **The lead's upper limit of 10 became 5.** The spec says why.
- `IN_A_ROW` was 1.5 seconds at first. An existing test of the deaths helper says that a check after 1.5 seconds without a picture counts as hidden, so it became 1.25.

## Left open

- The trial on `wasm-trial` does not read the number yet. Until it does, its settings page shows a setting that does nothing there.
- 5 pictures a second in the real game is not measured.
- The QA plan stands in the spec. It was not posted as a comment, since agents here do not comment on items.
