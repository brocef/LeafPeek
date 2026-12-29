# Implement, round 1

The work is on the branch `next-fast-recording`, in the worktree `.claude/worktrees/fast-recording`. It is merged into nothing.

## What was done

- **Steps 1 to 10 of the plan.** Step 9 was built in the Windows session, and its last part (free disk, processor time and memory there) came with 7d830abb3.
- **The findings of two code reviews of 592e5be51,** each answered in the comment of 2026-12-29T04:08:08Z, with the check by eye of the message area and the message numbers.

## Tests

- `cargo dev test` on the Mac, after the mending: 1194 passed, 0 failed, 16 left out, 39 books equal, Clippy without a warning.
- The tests for the mended findings were seen to fail with the old behaviour, or with the mended line taken out.
- `check-rules rust/` and `tcw validate` find nothing.
- **Not run:** anything on Windows since the mending. `record-fast` was not run against a real screen here, and a stop of the Mac's capture that fails was only tried on a made listener.

## What the plan and the spec got wrong

- The spec left Windows out as a non-goal. It was built after all, and the owner's first fast recording was made there.
- `messages` and `--to` were in neither. Both are written down now.
- The replay's time was called the time "to the view". It ends at the engine's state.
- The reference for the messages was called the truth, which it is for EXP alone, since only that has a second source.

## Records

`tools/record-fast`, `tools/replay-live` and `tools/missed-messages` say what the commands do now. `docs/recordings.md` too. Nothing that a player sees changed, so there is no release note.
