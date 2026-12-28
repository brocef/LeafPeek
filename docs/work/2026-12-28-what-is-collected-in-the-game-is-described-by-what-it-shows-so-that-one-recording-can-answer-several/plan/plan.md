# Plan: what is collected is described by what it shows

Written 2026-12-28. It starts when 0.4.0 is out. Paths are under `rust/` unless they begin with `docs/`, `tasks/` or a file of the repository's top. No new dependency.

Tests pass after each step. Near tests while building, the full run once before the merge. No test reads the owner's data folder.

## 1. The words and the moments

- **New** `tasks/words.txt`: the 13 words of the spec, one line each: word, `read` or `added`, meaning.
- **New** `frames/src/shown.rs`, named in `frames/src/lib.rs`:
  - `Shown`: for each word its stretches of seconds, LeafPeek's own and the added ones apart; to and from the field `shows` of `about.json`.
  - `moments(words)`: the stretches in which all the words are true together.
  - `part(start, end)`: what a part keeps, counted from its start.
  - `keep(files, recording, shown)`: writes `about.json` through a file beside it, as `describe` does (`frames/src/cutting.rs:240`), and leaves its other fields alone.
- **Changed** `frames/src/cutting.rs`: `cut` puts `part(start, end)` in place of the original's `shows`, which it would copy unchanged today (line 183).
- **Tests** in new `frames/tests/shown.rs` and in `frames/tests/cutting.rs`: criteria 6 and 7; overlapping stretches; a word without a stretch; a damaged `shows` is told as a damaged recording.

## 2. What a task needs

- **Changed** `leafpeek/src/development/tasks.rs`: the fields `shows`, `besides` and `size`, with a plain reason for each wrong value; words are checked against `words.txt` beside the task files. `Task::covers(&other)` and `Task::more_words(&other)` say what the panel's rows need. The module becomes visible to the rest of the crate.
- **Changed** the task files in `tasks/`, each with `shows`, `besides` or both. Of the nine open on 2026-12-28:

  | Task | `shows` | `besides` |
  |---|---|---|
  | `coupon-picked-up` | `inventory minimap` | Kerning City's first stage, right after a Coupon |
  | `dust-picked-up` | `minimap` | The Dimlit Path, right after a Glowing Dust |
  | `pass-in-bag` | `inventory` | a Pass in the Etc tab, the mouse off the inventory |
  | `minimap-moved` | `minimap` | the minimap dragged and covered |
  | `win-minimap-letters` | `minimap` | the maps that the instructions name |
  | `shop-hovers-browser-windows`, `shop-selected-row-browser` | | a browser's pictures of the same minutes |
  | `ui-size-default-windows` | | UI Size Default |
  | `win-player-away` | | nobody at the computer for 3 minutes |

- **Tests** in `tasks.rs`: criterion 9, its first two parts; `covers` for the example, for a capture against a recording, for another computer or size, and for `besides`.

## 3. LeafPeek finds the words

- **New** `leafpeek/src/sights.rs`: from one picture's readings to its `read` words, by `analyse_in_steps` (`reader/src/analysis.rs:94`) with the letters of the computer in the recording's header.
  - `own-shop`: `own_open` is known, or the seller is the character; and a row is read.
  - `player-shop`: a shop whose seller is read and is not the character.
  - `equipment`: the first description's item is equipment.
  - `bundles`: a row with `count` and `per_bundle` above 1.
  - `long-list`: the first or the last row is surely not in sight.
  - `minimap`: the panel is found, also when its title does not read.
  - `before-play`: `before_play::book_at` finds the book, and no status bar is there.
  - The other words: their panel reads.
- **Tests** in the same file: each `read` word on a picture that the repository holds already, and one picture on which it must not be found; the last part of criterion 9. Where the repository has no picture of a sight, the test gives readings made by hand, and says so.

## 4. The three commands

- **New** `leafpeek/src/showing.rs`: `shows`, `find` and `answer`. They look in `recordings/` and in the results of `tasks/`, without `discarded/`.
- **Changed** `leafpeek/src/words.rs` (the arguments), `leafpeek/src/recording.rs` (the actions) and `leafpeek/src/lib.rs`.
- **Changed** `host/src/collecting/mod.rs`: a function `answer` of `TaskCollector`, which is given the task, its amount and what makes the result at a path. It uses what exists for numbers, `.last`, putting back after a refusal, and the lines of `events.jsonl`, with the `kind` `answer`. `KINDS`, what a plugin may ask for, does not get it (criterion 15, with a test there).
- The command `answer` makes the result with `cut`. All checks of criterion 4 come before.
- `shows` writes `tasks/shown-<computer>.txt` when it runs in a copy of the repository, sorted, so that the same recordings give the same file. `--task-files` names another folder, as for `task-folders`.
- **Tests** in new `leafpeek/tests/showing.rs`, with recordings that the test makes in a folder of its own: criteria 1 to 5 and 13; `answer` twice gives `-1` and `-2`; an answer whose name is taken meanwhile changes nothing. A test for criterion 10 beside the one for the task files.

This is the step with the most risk, since it writes into the task folders. It comes after the parts it uses are tested.

## 5. The panel

- **Changed** `leafpeek/src/development/panel.rs`: the rows of the spec; every 10 seconds the task files are read again and the results of the task shown are counted, and counted on Previous and Next too, but not while something is under way. The task shown is kept by its id, not by its place in the list.
- **Tests** in the same file: criteria 8 and 14; the row on a covered task before and after the other has a result; the count goes up when a result appears on the disk.
- The comparison with the Python plugin's answers (`dev/src/development.rs`) stays as it is, if the switch kept it: its tasks have no `shows`, so their panel does not change, except that counts are taken more often. If that changes an answer in the book, the difference is named there.

## 6. The recordings there are

On each computer, by the session there:

1. Run `leafpeek recording shows`.
2. Look at the recordings without a word, and at those with a shop. Add what is missing, `to-sell` above all.
3. Commit the computer's list after reading it whole.

On the Mac, check criterion 11. Heavy runs take their turn as usual.

## 7. Documentation Sync

- `docs/recordings.md` **[Recordings]**: a short section "What a recording shows" with the three commands and what the public lists may hold; the three fields in the table of a task; `find` as the first step of "Adding a task"; `shows` and `answer` in "On each line" for `saved`, and what a line of the `kind` `answer` means; in "Finishing", that a closed task's results stay until the merge; that the panel reads the task files again by itself; the sentence on categories.
- `.claude/agents/collected-data-processor.md`: the changes that the spec lists (criterion 16). Read the file as it is then, since others may have changed it.
- `docs/design.md` **[Design-Decision]**: the field `shows` in 14.2, the panel's rows in 12.5.
- `README.md` **[Public-CLI-API]**: the new actions in the row for `leafpeek recording`.
- `AGENTS.md` **[Agent-Rules]**: in the line on collection tasks, run `leafpeek recording find` before adding one.
- Records: the capabilities and taxonomy terms that `capabilities.yaml` declares.
- No other entry fires. Players see none of this, so there is no release note.

## Verification

What the tests cannot show:

- **The owner's example in the running panel.** An agent puts the three example task files into a copy of the repository, answers B and C from `to-sell-equipment` in a data folder made for it, and looks at the panel on the web page. The owner's own data folder is not used.
- **Both computers.** The Windows session runs steps 3 to 6 there.
- **The lists hold nothing private.** An agent reads both before they are committed.

## Which step meets which criterion

| Criterion | Step |
|---|---|
| 1 to 5, 10, 13, 15 | 4 |
| 6, 7 | 1 |
| 8, 14 | 5 |
| 9 | 2 and 3 |
| 11, 12 | 6 |
| 16 | 7 |
