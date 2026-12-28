# Implement, round 1 (2026-12-28)

Built on the branch `next-collected`, worktree `.claude/worktrees/next-collected`, on top of `rust-next-prepare-040-b`. Merging is left to others.

## What was done

1. **Words and tasks:** `tasks/words.txt`, the fields `shows` and `besides`, and the nine open task files (`development/tasks.rs`, `sights.rs`).
2. **Panel:** order, rows, and the task files read again every 10 seconds (`development/panel.rs`).
3. **Recordings:** `shows` and `needed_by` in `about.json` (`frames/src/shown.rs`, `cutting.rs`).
4. **Reading the words** (`sights.rs`).
5. **Commands:** `recording shows`, `find` and `describe --needed-by` (`showing.rs`, `words.rs`, `recording.rs`).
6. **The Mac's recordings:** all `about.json` were copied first. The 91 recordings with a category were read; 4 without one were left alone.
7. **Documents and records**, but for the two files below.

## Criteria

- **Met, each with a test:** 1 to 10. For 3, 4 and 5 a test says `own-shop` by hand, since the repository has no whole picture of an own shop; its reading is tested on readings made by hand.
- **Met on the Mac:** 11.
- **Half met:** 12. The Windows computer waits for the merge.
- **Not met:** 13. The text is ready as a patch (below).

## Tests, run just now

- `cargo test -p leafpeek-frames -p leafpeek`: 199 passed, 0 failed, 1 ignored. Eight faults put in by hand in the commands and three in the panel each made a test fail.
- Comparisons with Python's answers: development 8,537 equal, commands 247, recordings 266, words 290. In the first, the error text that lists a task's fields is expected with two more. In the last, 18 cases differ on purpose, since `recording` has new actions.
- Clippy: no warnings. `check-rules` and `tcw validate`: clean.
- **`tests/test_tasks.py` fails for all nine task files.** Python's loader refuses the two new fields, and no Python was to change. A Python LeafPeek lists the tasks in red for the same reason. So this is to be merged with or after the switch that removes Python.

## What the Mac's recordings gave

- Read by LeafPeek: own shop 10 recordings, other players' shops 8, inventory 22, description 21, equipment 13, bundles 5, long list 14, before play 3. 53 show none of the words.
- Added after looking: the window To sell in 3, equipment beside it in 2, the own shop in `own-shop-open`. "Not seen" for To sell in 8 others with an own shop. The window was searched by comparing every picture with a known one; the found spans were looked at in their first and last pictures, the others in samples.
- `needed_by`: 367 references on 87 recordings. They come from a search for the names in `tests/`, `tools/` and the unfinished work items, so some only mention the recording. That errs on the side of keeping.

## What the plan or spec got wrong

- **`AGENTS.md` and the agent's file were not changed.** `CLAUDE.md` is a link to `AGENTS.md`, and rules for agents are changed only with the owner's leave, which a message from another agent does not give. Both changes are in `plan/rules-for-agents.patch`; `git apply` puts them in.
- The spec's picture range 49-84 was a safe part of it: the window is open in 45-88, and again in 141-159, both times with equipment.
- `describe` without `--category` now ends with a shorter message, since the category is required only without `--needed-by`.

## Records

New: `tools/find-recordings`, `frame/recording/sight`. Changed: `tools/development-tasks`, `tools/cut-recordings`, `frame/recording/collection-task`.
