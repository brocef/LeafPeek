# Plan: what is collected is described by what it shows

Written 2026-12-28, made smaller the same day. It starts when 0.4.0 is out. Paths are under `rust/` unless they begin with `docs/`, `tasks/`, `.claude/` or a file of the repository's top. No new dependency.

Tests pass after each step. Near tests while building, the full run once before the merge. No test reads the owner's data folder.

## 1. What a task needs

- **New** `tasks/words.txt`: the 9 words of the spec.
- **Changed** `leafpeek/src/development/tasks.rs`: the fields `shows` and `besides`, checked against `words.txt` beside the task files, with a plain reason for what is wrong. `Task::answers(&other)` gives yes, no, or the one word that is missing. The module becomes visible to the rest of the crate.
- **Changed** the task files in `tasks/`. Of the nine open on 2026-12-28, `coupon-picked-up` and `pass-in-bag` get `shows: [inventory]` and a `besides`; the other seven get a `besides` only.
- **Tests** in `tasks.rs`: criterion 10 but for its last part; `answers` for the example, for a capture against a recording, another computer, `besides`, and several lines.

## 2. The panel

- **Changed** `leafpeek/src/development/panel.rs`: the order, the rows, and the task files read again every 10 seconds. The task shown is kept by its id.
- **Tests** there: criteria 1 and 2.
- If the switch kept the comparison with the Python plugin's answers (`dev/src/development.rs`): its tasks have no `shows`, so order and rows stay. A session in it that changes task files while the panel is open would now differ; such a difference is named there.

## 3. What a recording shows, and what rests on it

- **New** `frames/src/shown.rs`: the field `shows`, as ranges of picture numbers; which pictures show several words together; writing it. It begins from the header as `read_entries` gives it, not from `about.json` alone, since a cut part has the field in its header.
- **Changed** `frames/src/cutting.rs`: `describe` adds to `needed_by` and may leave the category; `cut` leaves `needed_by` out; `Listed` has it.
- **Changed** `leafpeek/src/recording.rs` and `leafpeek/src/words.rs`: `describe --needed-by`, and the line in `list`.
- **Tests** in new `frames/tests/shown.rs` and in `frames/tests/cutting.rs`: criteria 4, 8 and 9; a damaged `shows` is told as a damaged recording.

## 4. LeafPeek finds the words

- **New** `leafpeek/src/sights.rs`: from one picture's readings to its `read` words, by `analyse_in_steps` (`reader/src/analysis.rs:94`), with the letters of the computer in the header.
  - `own-shop`: `own_open` is known, or the seller is the character; and a row is read
  - `player-shop`: the seller is read and is not the character
  - `equipment`: the first description's item is equipment
  - `bundles`: a row with `count` and `per_bundle` above 1
  - `long-list`: the first or the last row is surely not in sight
  - `before-play`: `before_play::book_at` finds the book, and there is no status bar
  - `inventory`, `description`: the panel reads
- **Tests** there: each word on a picture that the repository holds, and one picture that must not have it; where there is none, on readings made by hand, and the test says so. The last part of criterion 10.

## 5. `shows` and `find`

- **New** `leafpeek/src/showing.rs`; **changed** `leafpeek/src/words.rs`, `leafpeek/src/recording.rs` and `leafpeek/src/lib.rs`. `find` only reads. `shows` writes nothing but `about.json`, and only in `recordings/` and with a category.
- `--task-files` names the folder of the task files, as for `task-folders`.
- **Tests** in new `leafpeek/tests/showing.rs`, with recordings that the test makes: criteria 3, 5, 6 and 7, the last with the limit from `frames/src/keeping.rs` applied afterwards.

## 6. The recordings there are

On each computer, by the session there, as the spec says under "The recordings there are" (criterion 12; on the Mac also 11). Heavy runs take their turn as usual.

## 7. Documentation Sync

- `docs/recordings.md` **[Recordings]**: a short section "What a recording shows"; the two fields of a task; `find` before "Adding a task"; `needed_by` in the check before deleting; that the panel reads the task files again by itself.
- `docs/design.md` **[Design-Decision]**: the two fields of a recording in 14.2, the panel's order and rows in 12.5.
- `README.md` **[Public-CLI-API]**: `shows` and `find` in the row for `leafpeek recording`.
- `AGENTS.md` **[Agent-Rules]**: run `leafpeek recording find` before adding a collection task.
- `.claude/agents/collected-data-processor.md`: the changes that the spec lists (criterion 13), made to the file as it is then.
- Records: the capabilities and taxonomy terms that `capabilities.yaml` declares.
- No other entry fires. Players see none of this, so there is no release note.

## Notes for the merge

- **A LeafPeek that was built before this change** does not know `shows` and `besides`, and lists each task that has them in red until it is built again. So whoever merges tells the owner and the Windows session to build LeafPeek again and restart it.

## Verification

What the tests cannot show: an agent puts the example's three task files into a copy of the repository, looks at the panel on the web page, deletes one while it is open, and sees it go. The data folder is one made for it, not the owner's. The Windows session does the same there.
