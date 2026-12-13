# Spec: list task result folders whose task file is gone, and let a wrong result be discarded

## Capability changes

- **Changed** `leafpeek.capabilities/tools/development-tasks`: its description gains two sentences, before its last one:
  "The newest result of a task can be discarded from the panel, after a second press to confirm: it is moved into the task's
  `discarded/` folder, no longer counts, and the move is added to `tasks/events.jsonl`. `leafpeek recording task-folders` lists
  every task's results folder with its size, and marks those whose task file is gone; the panel says how many there are."
  Status stays Supported; gaps unchanged.
- No taxonomy change. "Collection task" (`leafpeek.taxonomy/frame/recording/collection-task`) already names the thing; a
  discarded result and a leftover folder are details of it, not new terms.

## Problem

Two gaps, both found by plan review 1 of the Development plugin item (the request):

1. **Leftover result folders.** A task's results go to `<data folder>/tasks/<id>/` (leafpeek/host/collecting.py:140-147,
   `next_name`; :195-259, `ask`), and docs/recordings.md, "Collection tasks", step 3 tells the agent to delete that folder
   after deleting `tasks/<id>.yaml` in the repository. Nothing checks that this happened. The panel reads only the task files
   it finds (leafpeek/devtools/development/tasks.py:136-156) and counts results only for those (tasks.py:148), so a folder
   whose task file is gone is never seen again. Each can be up to 50 recordings (`MOST_AMOUNT`, collecting.py:29) of up to
   about 3 GB each (`LONGEST`, collecting.py:28).
2. **A wrong result counts.** `count` (collecting.py:48-66) counts every `<task>-<n>` folder whose header's notes are
   `task <task>` and which holds one frame or more. A 1-second recording from a Start Recording pressed by mistake, or a
   capture that shows the wrong thing, turns the task green (tasks.py:189-190) and can write the task's `complete` line
   (collecting.py:133-136), which tells the watching agent to go on (docs/recordings.md, "Watching for results"). The owner
   has no way to say "that one was wrong" except telling an agent in chat, which the project's rules ask to avoid
   (CLAUDE.md, "Working here").

## Goals

1. `leafpeek recording task-folders` lists every folder in `<data folder>/tasks/`, with its counted results, its discarded
   results and its size, and marks each whose task file is not in the repository's `tasks/` folder. It changes nothing.
2. The panel says, in one row, how many result folders have no task file, so the owner sees it without running anything.
3. The panel offers **Discard Last** for the task shown when that task has a result. Pressing it asks for confirmation;
   confirming asks the host to move the task's newest result into `tasks/<id>/discarded/`. LeafPeek never deletes a result.
4. Each discard (done, failed or refused) adds one line to `tasks/events.jsonl`, so the watching agent learns of it.
5. A task whose count drops below its amount by a discard, and later reaches it again, gets a new `complete` line.
6. docs/recordings.md and docs/design.md say all of this, including what an agent does with a `discard` line and that
   the leftover check is part of finishing a task.

## Non-goals

- **Deleting** anything: neither the CLI nor the panel deletes a folder. Deleting stays the agent's step 3 of "Collection
  tasks", as today (decision 6).
- **A minimum length** per task or for every recording (decision 1).
- Discarding any result but the newest, or bringing a discarded result back from the panel (decision 3; by hand it is one
  move, docs say how).
- A time limit for the panel's new "Discarding…" state: that is the waiting-state item
  (leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and),
  which gets a comment naming this new state.
- Reports (`<data folder>/reports/`): they are not task results and have their own limit (`MOST_REPORTS`, collecting.py:37).
- Sizes on the panel (decision 5).

## Design

### Decision 1: Discard, not a minimum length

The request offers "a minimum length per task, or a Discard button". Only Discard is built.

**Reason.** Discard covers both cases the request names: the accidental 1-second recording and the one that shows the wrong
thing; a minimum length covers only the first. A minimum would need a new task-file field, a new field in `collect` (the host
never reads task files, design 12.5), a change to `count` that the panel, the collector and every `count` in
`tasks/events.jsonl` share, and a third state for a result that exists but does not count, which agents would then have to
learn. A short recording is sometimes right (a single moment). Whether a minimum is still wanted once Discard exists is
listed for the owner below.

### Decision 2: the host moves the result; the plugin only asks

Discarding is a new `collect` kind, `discard`, done by `TaskCollector` (collecting.py), answered with `collected` like the
others.

**Reason.** The host is the only writer of results and of `tasks/events.jsonl`: one lock in one program keeps every line
whole and keeps a task's result line and its `complete` line together (collecting.py:96-119, docs/recordings.md, "The lines").
A plugin moving folders itself would be a second writer, could not write the line safely, and would move a result the host
may still be writing.

**The message.** Plugin to host: `{"type": "collect", "kind": "discard", "task": <id>, "name": <result>, "amount": <the
task file's>}`. `amount` is checked as for `capture` and `record` (1 to 50, refused otherwise); it is used only for the line's
`amount` field. Host to plugin: `collected` with `kind` `discard`, `status` `discarded`, `refused` or `failed`, `name` (the
result asked for; `""` when the task id was refused), `text`.

**What the host checks, in order, refusing with this text and moving nothing:**

1. `kind` is one of `KINDS` (collecting.py:31), which gains `discard`; the task id fullmatches `TASK` (collecting.py:26);
   `amount` is 1 to 50: the existing checks and texts, unchanged.
2. `name` is text that fullmatches `<task>-<digits>`: otherwise `name must be a result of <task>, <task>-<number>`. This is
   what keeps the move inside the task's folder: no `/`, `\`, `.` or `..` can pass.
3. `tasks/<task>/<name>` is a folder: otherwise `<name> is not there`.
4. `<name>` is the task's newest result (decision 3): otherwise `only the newest result, <newest>, can be discarded`.
5. `<name>` is not still being written: the collector keeps the names of the captures and recordings it started and has not
   yet heard `saved` or `failed` for. Otherwise `<name> is still being written; discard it once it is saved`.
6. `tasks/<task>/discarded/<name>` does not exist: otherwise `discarded/<name> is already there; move one of them by hand`.

**The move.** `tasks/<task>/discarded/` is made if missing, then `os.rename(tasks/<task>/<name>, tasks/<task>/discarded/<name>)`:
one step on the same volume, on both systems, so the result is either wholly in place or wholly moved. On an `OSError` it is
tried again after each of `WAITS` (collecting.py:44, about 1.5 seconds in all), as reports already do for Windows' brief
locks; if it still fails, the answer and the line are `failed` with `<name> could not be moved: <error>. Something may have
it open (a viewer, or a recording tool); close it and try again`, and the result stays where it was and still counts. A
`discarded/` folder made for a failed move is left (empty, used by the next discard). The rename and its waits run outside
the collector's lock, so a capture's or recording's answer is never held up; the checks before and the count and line after
are under it.

**Answered on the plugin's reading thread**, like a capture's refusal: the move takes milliseconds, and at most about 1.5
seconds on Windows when retried, which only delays the Development plugin's own next message.

**After a move**, under the lock: the task's count is read again (`count`); `_counted[task]` (collecting.py:80) is set to it,
so that a later result taking the count back to the amount writes `complete` again (goal 5); the line is written; then the
answer, `discarded`, with text `discarded <name>: <count> of <amount> now` .

### Decision 3: only the newest result

The newest result is the `<task>-<n>` folder directly in `tasks/<task>/` with the highest `n`, whether or not it counts (a
recording that failed before its first picture is a folder with no frame, and is worth discarding too). A new function
`newest(results: Path | None, task: str) -> str | None` in collecting.py gives it, and both the panel and the collector use it.

**Reason.** The request asks for "the last result". It is the one just taken, which the owner has just seen; offering an older
one needs a list to step through on the game's screen and makes a wrong press costlier. Pressing Discard Last again discards
the one before. An older wrong result among several right ones can be left: the agent picks which results to use
(docs/recordings.md, step 2: "taking more than `amount` is allowed, and the agent picks which to use").

### Decision 4: what the panel shows

The task's last row today is one of: `Start Recording`, `Capture`, a countdown with `Cancel`, a recording's time with
`Stop Recording`, or nothing while a report counts down or saves (tasks.py:192-204). Changes, all only when the panel has a
results folder (`self.results`, tasks.py:146):

- **Discard Last.** When the task shown has a newest result and nothing is under way (no countdown, no recording, the Report
  menu not counting or saving, no discard being confirmed or done), the row with `Start Recording` or `Capture` gains a
  second button, `Discard Last`. Example: `[Capture] [Discard Last]`.
- **Confirming.** Pressing it replaces that row with one row: `Discard market-value-item-3 (1 picture)?` or
  `Discard shop-scrolling-2 (0:01, 12 pictures)?` followed by the buttons `Yes, Discard` and `Keep`. The length is the
  recording's last entry's time (as `leafpeek recording info` gives it, leafpeek/tools/info.py:26), shown `m:ss`, left out for
  a result of one picture; a result whose `recording.jsonl` cannot be read shows `(cannot be read)`. These are read once,
  when Discard Last is pressed. Previous and Next are hidden while confirming, as during a countdown (tasks.py:188).
  `Keep` goes back with nothing sent.
- **Discarding.** `Yes, Discard` sends the `collect` (decision 2) and shows `Discarding <name>…` with no buttons, Previous
  and Next still hidden, until the `collected` with `kind` `discard` comes. Then the answer's text is shown for 10 seconds
  (`SHOWN`, tasks.py:16), in red when `refused` or `failed`, the task's count is read again, and the usual row comes back.
- A `collected` for `discard` that comes when the panel is not discarding (a run of the plugin started in between) is shown
  and recounts, and changes no state.
- **Leftovers.** One row, `Results with no task file: 2 folders in the data folder (leafpeek recording task-folders lists
  them)` (`1 folder` for one), in the usual colour, after the `Not shown` rows and before the wrong files in red. It is also
  shown with `No collection tasks.` and with `No collection tasks for pictures from …`, since a folder is most likely left
  over after the last task is finished. It is worked out when the panel is made (each start of the plugin), not on each
  drawing. Not shown when the repository's tasks folder is missing (nothing can be told then) or the count is 0.
- Every button text stays unique in every state (tests/test_development.py:391).

### Decision 5: the leftover check, and the command

A new function in collecting.py, `task_folders(results: Path, task_files: Path) -> list[TaskFolder]`, with `TaskFolder` a
small frozen dataclass: `name`, `path`, `counted` (`count`), `discarded` (folders in `discarded/`), `size` (bytes, or `None`
when a file could not be read) and `has_task_file`. It lists only the folders directly in `results` (so `events.jsonl` is
skipped), in name order. A folder **has a task file** when its exact name, plus `.yaml`, is the name of a file directly in
`task_files`, compared as text against a listing of that folder, not with `is_file`: macOS and Windows file systems ignore
case, and a folder `Shop-Scrolling` must not borrow `shop-scrolling.yaml`. A task file that exists but does not load (a wrong
field) still counts as there: it is not gone. A folder whose name is not a valid task id (made by hand) has no task file.
The size is the sum of `st_size` of every file under the folder (`os.walk`, symbolic links not followed), done only by the
command; the panel asks `task_folders(..., sizes=False)`, which leaves `size` `None` and walks nothing, so the plugin's start
stays quick however many GB are there.

`leafpeek recording task-folders [--task-files <folder>]`, an action of `leafpeek recording` (leafpeek/tools/info.py:63-79),
next to `list`. `--task-files` defaults to the repository's `tasks/` beside the package (`Path(leafpeek.__file__)` two levels
up, as `leafpeek run` finds it, leafpeek/tools/run.py:34); the data folder is `data.data_folder()`
(leafpeek/frames/data.py:41). Output, with sizes in MB below 1,000 MB and GB above:

```
Task results in /Users/x/LeafPeekData/tasks (task files from /Users/x/LeafPeek/tasks)
  market-value-item     3 counted   1 discarded     12 MB
  old-task              2 counted                 2.1 GB  no task file
1 folder has no task file (2.1 GB). Delete it as docs/recordings.md, "Collection tasks", step 3 says, once it is not needed.
```

When no folder lacks a task file the last line is `Every folder has a task file.`; when `<data folder>/tasks` does not exist
or has no folders, the only line is `No task results in <path>.` A folder whose size could not be read shows `size unknown`.
When the task-files folder does not exist (a packaged release, or a wrong `--task-files`), it prints `No task files at <path>:
run it in a copy of the repository, or name the folder with --task-files` to standard error and exits 2, listing nothing,
since every folder would look left over. Otherwise it exits 0 whatever it finds: it is a listing, not a test. Paths are
printed as the system writes them (backslashes on Windows).

**Reason for a command and a row.** The agent deletes the folder (step 3), so the agent needs the full list with sizes, from a
terminal, on whichever computer it works; the owner needs only to notice that something is left, which one row does, and the
row's text names the command. Finding sizes means touching every file (one PNG per picture, so thousands per recording), which
the command can afford and the plugin's start should not.

**Where it lives.** In collecting.py beside `count`, which it uses; the panel already imports from there (tasks.py:15), and
`leafpeek recording` imports it only for this action. Not in `leafpeek/devtools/`, which a packaged release leaves out and
which nothing outside it may import (tests/test_development.py:640).

### Decision 6: what discarded results and leftovers become

- A discarded result stays in `tasks/<id>/discarded/` until the task is finished; step 3 of "Collection tasks" then deletes
  the whole `tasks/<id>/`, discarded results with it, without asking the owner, as it does today. The owner's press is the
  owner's "yes" to its not being used; LeafPeek itself still deletes nothing (the request: "never deleting without the owner's
  yes").
- To bring one back by hand: move `tasks/<id>/discarded/<id>-<n>` back to `tasks/<id>/<id>-<n>` while `leafpeek run` is not
  collecting for that task; it counts again at the panel's next start. No line is written for that; documented as such.
- `next_name` (collecting.py:140-147) and `count` look only at folders directly in `tasks/<id>/` named `<id>-<n>`, so
  `discarded/` is never counted and a discarded result's number is never given again (`.last` holds it).
- Leftover folders are listed, never deleted by LeafPeek. Step 3 gains: after deleting the folder, run `leafpeek recording
  task-folders` and check the task is no longer listed; and the agent that finds a leftover not its own checks git (the task
  file may be on another branch or not yet pulled) before deleting it.

### Decision 7: the events file

A discard adds one line, through the same `_line` (collecting.py:96-119), so it inherits every promise there: one whole line
per write, CRLF on Windows (the file is written through `os.open` without `O_BINARY`, which on Windows translates `\n`), at
most 300 letters of text, never rewritten. Fields, exactly: `time`, `event` `discard`, `task`, `status` (`discarded`,
`failed` or `refused`), `name` (the result asked for, as sent; a request with a bad task id or kind writes no line, as
today), `folder` (the result's new absolute path, `.../tasks/<id>/discarded/<name>`, when the move happened;
otherwise `""`), `text` (what the panel was told), `count` (the task's counted results after it) and `amount` (as sent; `null`
when refused for it).

No `complete` line is written by a discard (it can only lower the count). A discard and a result for the same task never
interleave their lines, since both are written under the one lock.

What an agent does with it (docs/recordings.md, "On each line"): `discard` `discarded`: do not use that result. If it was
already used (cut into `recordings/`, or named in the work item), note in the work item (`tcw work comment`) that the owner
discarded it, and whether what was cut from it should go too (ask the owner only if that cannot be told from the parts). If
the task's file still exists and `count` is now below `amount`, the task is not finished: wait for its next `complete`.
`failed`: the result is still there and counted; nothing to do unless it repeats. `refused`: nothing changed.

The sentence "The first `complete` for a task is written once" (docs/recordings.md:162) becomes: a `complete` is written each
time a task's count goes from below its amount to its amount or more while LeafPeek runs; that happens again only after a
discard took it below; a restart does not write it again.

### Decision 8: Windows

- **Locks.** On Windows a folder cannot be renamed while a program has a file in it open without delete sharing (a picture
  viewer, Windows Defender or the search indexer for a moment, an agent's `leafpeek recording moments`). The waits in
  decision 2 cover the brief ones; a lasting one fails cleanly with the text that says so. On a Mac the rename succeeds even
  while a file is open, and a program reading it keeps its open files but finds later paths gone (Risks).
- **Paths.** The `collect` names only a task id and a result name, never a path; the host builds paths with `pathlib`. The
  line's `folder` is the absolute Windows path, escaped by JSON (`"C:\\Users\\..."`). The panel shows only names. The command
  prints native paths.
- **Case.** Decision 5's exact-name comparison.
- **Line ends.** Decision 7. Tests read lines with `splitlines()` and so pass on both.
- Tests run on the Mac; the Windows session runs the new tests on Windows (criterion 14), as with the earlier Development
  plugin items.

### Sweep

Every place that reads a task's results folder, so none counts or lists `discarded/` by mistake: `count` (collecting.py:48),
`next_name` (:140), `_keep` (:160, writes only `.last`), `Panel.__init__` and `Panel.answered` (tasks.py:148, :258), the
tests' `result` helper (tests/test_development.py:32). `grep -rn '"tasks"' leafpeek` finds the collector's folder
(leafpeek/tools/run.py:52) and the plugin's (main.py:23, :33) and nothing else reading result folders. `KINDS` in collecting.py
(:31) is the only list of `collect` kinds; plugins.py passes every `collect` through (plugins.py:323-324) without looking at
its kind.

## Acceptance criteria

All file effects are checked in a temporary data folder (`tmp_path`); no test writes in `~/LeafPeekData`.

1. `newest(results, "t")` gives `"t-10"` for folders `t-2`, `t-10`, `t-9` (numbers compared as numbers), ignores
   `discarded/`, `.last`, `t-x` and files named `t-11`, and gives `None` for an empty or missing folder or `results=None`.
2. A `collect` `discard` for the newest result of task `t` (amount 2) moves `tasks/t/t-2` to `tasks/t/discarded/t-2` with
   its contents unchanged, answers `{"type": "collected", "kind": "discard", "status": "discarded", "name": "t-2", "text": "discarded
   t-2: 1 of 2 now", "task": "t"}`, and appends exactly one line to `tasks/events.jsonl` with exactly the fields of decision 7,
   `folder` the new path. `count(results, "t")` is then 1 and the next capture is named `t-3`.
3. Each refusal of decision 2 (a name `../x`, `t-2/..`, `u-1`, `t-`, a missing `t-5`, an older `t-1`, a result still being
   written, a `discarded/t-2` already there, `amount` 0) answers `refused` with its text, moves nothing, and writes a
   `refused` line (none for a bad task id or kind, as today).
4. A rename that raises `PermissionError` twice and then succeeds is retried and answers `discarded`; one that always raises
   answers `failed` with the text of decision 2, leaves the result where it was and counted, and writes a `failed` line with
   `folder` `""`.
5. With amount 2 and results `t-1`, `t-2` (a `complete` already written), discarding `t-2` and then capturing `t-3` writes
   a second `complete` line; a collector made afresh over the same folder after the discard does not write one until the count
   reaches 2 again from below.
6. The rename runs outside the collector's lock: a test holding the rename (as `test_a_slow_report_does_not_hold_the_lock`,
   tests/test_collecting.py:614) sees another task's capture answered meanwhile.
7. The panel shows `Discard Last` beside `Capture` or `Start Recording` only when the task shown has a result and nothing is
   under way; never during a countdown, a recording, a report's countdown or saving, confirming or discarding; never without
   a results folder.
8. Pressing `Discard Last` shows exactly `Discard t-2 (1 picture)?` `Yes, Discard` `Keep` for a capture, and `Discard t-2
   (0:03, 4 pictures)?` for a recording of 4 frames at 0 to 3 seconds; `Keep` sends nothing and gives back the usual row;
   `Yes, Discard` sends exactly `{"type": "collect", "kind": "discard", "task": "t", "name": "t-2", "amount": <amount>}` and
   shows `Discarding t-2…` with no button, until the answer, which is shown (red for `refused` or `failed`) while the count is
   read again.
9. Previous and Next are hidden while confirming or discarding. No button text appears twice in any of the new states.
10. With task files `a.yaml` and `b.yaml` and result folders `a/`, `c/`, `d/` (and `events.jsonl`), the panel shows `Results
    with no task file: 2 folders in the data folder (leafpeek recording task-folders lists them)`; with only `a/` there is no
    such row; the row also appears under `No collection tasks.`; a folder `A` does not match `a.yaml`, and a wrong `b.yaml`
    still counts as `b`'s task file.
11. `leafpeek recording task-folders --task-files <f>` prints the listing of decision 5 for a temporary data folder (sizes from
    files of known sizes, `no task file` marks, the last line) and exits 0; with a missing `<f>` it prints the error and exits
    2; with no `tasks` folder it prints `No task results in <path>.`. It changes no file (the folder's listing and every file's
    modification time are the same before and after).
12. docs/recordings.md ("Collection tasks": the panel paragraph, step 2, step 3, "Watching for results" lines and "On each
    line", "How it works inside"), docs/design.md (12.5 and the data folder paragraph near "What the Development plugin
    collects") and the capability description say what this spec decides. `grep -n "discard" docs/recordings.md
    docs/design.md` finds each.
13. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
14. On Windows (the Windows session): the new tests in tests/test_collecting.py and tests/test_development.py pass, and one
    real discard through `leafpeek run` there moves the folder and writes a line ending in CRLF.

## Risks

- **Discarding a result an agent is using.** On a Mac the move succeeds while an agent cuts or reads it, and the agent's tool
  then fails on a missing path. The `discard` line tells the agent why; decision 7 says what to do. On Windows the move fails
  instead, and the owner sees why.
- **A wrong press.** The confirmation row is the guard; a discarded result is moved, never deleted, and can be moved back by
  hand (decision 6).
- **Leftovers that are not.** A task file on another branch, or not yet pulled to this computer, makes its folder look left
  over. The command and panel only list; step 3 says to check git before deleting.
- **The waiting state.** A lost `collected` for a discard keeps the panel in `Discarding…` until the plugin is turned off and
  on, like the other waiting states; the time-limit item covers them all and is told of this one.
- **An agent that does not know `discard` lines.** Agents follow docs/recordings.md, which this change updates; a watcher that
  ignores unknown events misses only the note that a result was discarded, and the result is gone from where it looked.
- **Disk use.** Discarded results still use disk until the task is finished; the command shows them, by size, with the rest.

## Decisions for the owner

Nothing blocks the work. These are noted for the owner to overrule if wanted:

1. Whether a minimum recording length is still wanted once Discard exists (decision 1).
2. Whether discarded results should be deleted sooner than when their task is finished (decision 6).
