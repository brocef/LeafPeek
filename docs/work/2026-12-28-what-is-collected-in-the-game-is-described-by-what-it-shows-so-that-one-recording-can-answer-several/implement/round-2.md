# Implement, round 2 (2026-12-28)

Answers the code review of round 1 (an agent and Codex). Same branch and worktree.

## What was mended

1. **Words added while a recording is read stay.** What is kept is taken as it is in the file at the moment of writing, and only LeafPeek's own part is replaced. Unknown fields stay.
2. **Two programs take turns.** Whoever changes an `about.json` holds `.about.lock` in the folder of the recordings. The new file has a name of its own, is on the disk before it takes the old one's place, and leftovers are removed. A recording whose `about.json` does not read is named in `list` and `find`.
3. **A damaged `needed_by`** is told in `list`, `find` and `describe`, is never overwritten, and says to keep the recording.
4. **The panel stays on its task** while that task's file exists but does not load.
5. **`--not-seen` counts for more** than what LeafPeek read.
6. **The panel promises less:** each line of the wider task must have what the other one asks for. The rows say "in the same picture".
7. **`equipment` beside To sell** is "not looked for" until somebody says it.
8. **Recordings kept as cut-outs** are refused, with the reason.
9. **The test over the repository's tasks** fails for a file that does not load and for a wrong folder. With no open task it passes and prints that none was checked.
10. **`--needed-by ""` is refused.** `--not-needed` removes all and prints them.
11. **A test** that nothing is read again while the answer to a capture is awaited.

## Tests, run just now

- The packages `leafpeek`, `leafpeek-frames`, `leafpeek-files` and `leafpeek-dev`: 335 passed, 0 failed, 1 ignored.
- Each of the eleven faults was put back into the code, and a test failed for each. The tests were not run on the old code, since its functions are called otherwise.
- Comparisons with Python's answers: development 8,537, commands 247, recordings 266, cutting 59 and words 290 equal. They pass over `.about.lock`, which Python did not have. New on purpose: six steps in which a recording with a broken `about.json` is now named.
- Clippy, `check-rules`, `tcw validate`: clean. `tests/test_tasks.py` still fails, as told in round 1.

## The Mac's recordings

Nothing was written: point 7 changes how the words are understood, not what is kept. The checksums of all `about.json` are the same before and after the searches. `to-sell-bundle` is now under "Nobody has looked" for equipment beside To sell. It shows an Etc item there, so `--not-seen equipment` would settle it.
