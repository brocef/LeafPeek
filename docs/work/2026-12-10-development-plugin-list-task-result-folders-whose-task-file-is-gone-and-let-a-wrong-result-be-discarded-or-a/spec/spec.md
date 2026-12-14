# Spec: list task result folders whose task file is gone, and let a wrong result be discarded

Revised 2026-12-13 after spec review round 1 (the orchestrator's adversarial spec reviewer, and the Windows session's
reviewer, who measured on NTFS); the comment of that date lists what changed and why.

## Capability changes

- **Changed** `leafpeek.capabilities/tools/development-tasks`: its description gains two sentences, before its last one:
  "The newest result of a task can be discarded from the panel, after a second press to confirm: it is moved into the task's
  `discarded/` folder, no longer counts, and the move is added to `tasks/events.jsonl`. `leafpeek recording task-folders` lists
  every task's results folder with the disk space deleting it would free, and marks those with no task file in the checkout it
  reads; the panel says how many there are." Status stays Supported; gaps unchanged.
- No taxonomy change. "Collection task" (`leafpeek.taxonomy/frame/recording/collection-task`) already names the thing; a
  discarded result and a leftover folder are details of it, not new terms.

## Problem

Two gaps, both found by plan review 1 of the Development plugin item (the request):

1. **Leftover result folders.** A task's results go to `<data folder>/tasks/<id>/` (leafpeek/host/collecting.py:140-148,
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
   results and the space deleting it would free, says which checkout and branch the task files were read from, and marks each
   folder with no task file in that checkout (and, when git can tell, whether another branch has one). It changes nothing.
2. The panel says, in one row, how many result folders have no task file, so the owner sees it without running anything.
3. The panel offers **Discard Last** for the task shown when that task has a result. Pressing it asks for confirmation;
   confirming asks the host to move the task's newest result into `tasks/<id>/discarded/`. LeafPeek never deletes a result.
4. Each discard (done, failed or refused) adds one line to `tasks/events.jsonl`, so the watching agent learns of it.
5. A task whose count drops below its amount by a discard, and later reaches it again, gets a new `complete` line; no
   `complete` is lost to a result saved while a discard is under way.
6. docs/recordings.md and docs/design.md say all of this, including what an agent does with a `discard` line, how an agent
   catching up handles a result that was discarded later, and that the leftover check is part of finishing a task.

## Non-goals

- **Deleting** anything: neither the command nor the panel deletes a folder. Deleting stays the agent's step 3 of
  "Collection tasks", as today (decision 6).
- **A minimum length** per task or for every recording (decision 1).
- Discarding any result but the newest, or bringing a discarded result back from the panel (decision 3; by hand it is one
  move, docs say how).
- A time limit for the panel's new "Discarding…" state: that is the waiting-state item
  (leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and),
  which has a comment naming this new state.
- Whether an agent should wait a while after a `complete` before using the results, in case the owner discards one: noted
  for a separate item (comment of 2026-12-13), not decided here.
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

**Its limit, stated plainly.** Discard comes after the fact. For a task with `amount: 1`, an accidental Start and Stop
saves a result that counts at once, so the `complete` line is written at once, and an agent watching may start on it before
the owner can press Discard Last. The `discard` line that follows is then a correction, not a prevention. What catches it
today already: the agent runs `leafpeek recording moments` on every saved result before using it (docs/recordings.md,
"On each line", `result` `saved`), which shows a 1-second recording for what it is; and a catching-up agent reads ahead for
`discard` lines (decision 7). A minimum length would prevent the `complete` for the short case only.

### Decision 2: the host moves the result, on a thread of its own; the plugin only asks

Discarding is a new `collect` kind, `discard`, done by `TaskCollector` (collecting.py), answered with `collected` like the
others.

**Reason.** The host is the only writer of results and of `tasks/events.jsonl`: one lock in one program keeps every line
whole and keeps a task's result line and its `complete` line together (collecting.py:96-119, docs/recordings.md, "The lines").
A plugin moving folders itself would be a second writer, could not write the line safely, and would move a result the host
may still be writing.

**On its own thread, as reports are.** The host reads each plugin's messages on one thread (`_read`,
leafpeek/host/plugins.py:312-331), and after each message it sleeps four times as long as the message took (:329), so that
a plugin sending without pause cannot slow the core. A move retried for about 1.5 seconds (below) handled on that thread would
stop the Development plugin's messages for about 1.5 + 6 = 7.5 seconds, near the 10 seconds after which a plugin that sends
nothing is ended as hung (`STUCK`, plugins.py:38). So, like a report (`_saving`, collecting.py, `_save_miss`), the reading
thread only checks the request's kind, task id and amount, then starts one thread (`leafpeek discard`) and returns; that
thread does the rest of the checks, the move, the line and the answer. One discard at a time: a second request while one runs
is refused on the reading thread with `a discard is still being done`. `join` (collecting.py:254), which LeafPeek's stop calls
with `REPORT_WAIT` (host.py:191), waits for a discard as it waits for a report, within the same timeout; a discard that is
still running then ends on its own (the thread is a daemon), its rename either done or not.

**The message.** Plugin to host: `{"type": "collect", "kind": "discard", "task": <id>, "name": <result>, "amount": <the
task file's>}`. `amount` is checked as for `capture` and `record` (1 to 50, refused otherwise); it is used only for the line's
`amount` field and the answer's text. Host to plugin: `collected` with `kind` `discard`, `status` `discarded`, `refused` or
`failed`, `name` (the `name` asked for when it is text, else `""`), `text`.

**What the host checks, in order, refusing with this text and moving nothing.** On the reading thread:

1. `kind` is one of `KINDS` (collecting.py:31), which gains `discard`; the task id fullmatches `TASK` (collecting.py:26);
   `amount` is 1 to 50: the existing checks and texts, unchanged.
2. No discard is running: otherwise `a discard is still being done`.

On the discard's thread, under the collector's lock:

3. `name` is text that fullmatches `<task>-<digits>`: otherwise `name must be a result of <task>, <task>-<number>`. This is
   what keeps the move inside the task's folder: no `/`, `\`, `.` or `..` can pass.
4. `tasks/<task>/<name>` is a folder: otherwise `<name> is not there`.
5. `<name>` is the task's newest result (decision 3): otherwise `only the newest result, <newest>, can be discarded`.
6. `<name>` is not still being written: the collector keeps the names of the captures and recordings it started and has not
   yet heard `saved` or `failed` for. Otherwise `<name> is still being written; discard it once it is saved`.
7. `tasks/<task>/discarded/<name>` does not exist: otherwise `discarded/<name> is already there; move one of them by hand`.

**Keeping `complete` right while the move runs.** Still under the lock, after the checks pass, the collector lowers
`_counted[task]` (collecting.py:80, the task's count when last seen) to the count without this result: the count now, less
one when this result itself counts. Then it leaves the lock for the move. A result saved while the move runs then compares
against the lowered number in `_note` (collecting.py:133-136), so that if it brings the count back to the amount, its
`complete` line is written. (Before this rule, the number was lowered only after the move, so such a result wrote no
`complete`, and an agent that read the `discard` line's lower count waited for one that never came.) When the move fails,
`_counted[task]` is set, under the lock, to the count read then, which is what it means: the count when last seen.

**The move.** Outside the lock: `tasks/<task>/discarded/` is made if missing, then `os.rename(tasks/<task>/<name>,
tasks/<task>/discarded/<name>)`: one step on the same volume, on both systems, so the result is either wholly in place or
wholly moved. On a `PermissionError` (on Windows, a file in the folder held open by another program) it is tried again after
each of `WAITS` (collecting.py:44, about 1.5 seconds in all), as reports already do. If it still fails, or fails another way,
the answer and the line are `failed`, the result stays where it was and still counts, and the text names the case without
whole paths (a Windows error's text holds both full paths, which can pass the line's 300 letters, `LONGEST_TEXT`,
collecting.py:34):

| Error | Text |
|---|---|
| `PermissionError` | `<name> could not be moved: something has a file in it open (a viewer, or a recording tool); close it and try again` |
| `FileNotFoundError` | `<name> could not be moved: it is no longer there` |
| `FileExistsError` or `NotADirectoryError` (for example a file named `discarded`) | `<name> could not be moved: tasks/<task>/discarded is not a folder; move it aside by hand` |
| any other `OSError` | `<name> could not be moved: <error.strerror, or the error's class name when it has none>` followed by ` (Windows error <winerror>)` when it has a `winerror` |
| any other exception | `<name> could not be moved: <the exception's class name>`; logged with its trace |

Every one of these, and every refusal from check 3 on, writes its `discard` line before the answer (goal 4). A `discarded/`
folder made for a failed move is left (empty, used by the next discard).

**After a move**, under the lock: the count is read again; `_counted[task]` is set to it; the line is written with `folder`
the new path and `count` that number; then, outside the lock, the answer `discarded`, with text
`discarded <name>: <count> of <amount> now`.

### Decision 3: only the newest result

The newest result is the `<task>-<n>` folder directly in `tasks/<task>/` with the highest `n`, whether or not it counts (a
recording that failed before its first picture is a folder with no frame, and is worth discarding too). A new function
`newest(results: Path | None, task: str) -> str | None` in collecting.py gives it, and both the panel and the collector use it.

**Reason.** The request asks for "the last result". It is the one just taken, which the owner has just seen; offering an older
one needs a list to step through on the game's screen and makes a wrong press costlier. Pressing Discard Last again discards
the one before. An older wrong result among several right ones can be left: the agent picks which results to use
(docs/recordings.md, step 2: "taking more than `amount` is allowed, and the agent picks which to use").

**Numbers are never given again.** `next_name` (collecting.py:140-148) takes one more than the larger of `.last` and the
highest `<task>-<n>` directly in the task's folder. A discarded result is no longer there, so if `.last` were missing or could
not be read (`_last` gives 0, collecting.py:150-158), its number would be given again. `next_name` therefore also looks at the
`<task>-<n>` folders in `tasks/<task>/discarded/`.

### Decision 4: what the panel shows

The task's last row today is one of: `Start Recording`, `Capture`, a countdown with `Cancel`, a recording's time with
`Stop Recording`, or nothing while a report counts down or saves (tasks.py:192-204). Changes, all only when the panel has a
results folder (`self.results`, tasks.py:146):

- **Discard Last.** When the task shown has a newest result and nothing is under way, the row with `Start Recording` or
  `Capture` gains a second button, `Discard Last`. Example: `[Capture] [Discard Last]`. "Under way" is: a capture's
  countdown; a capture sent and not yet answered `saved`, `failed` or `refused` (the panel keeps this, as it keeps a recording
  until its answer, so the result being written is not offered); a recording; the Report menu counting down or saving; a
  discard being confirmed or done.
- **Confirming.** Pressing it replaces that row with one row: `Discard market-value-item-3 (1 picture)?` or
  `Discard shop-scrolling-2 (0:01, 12 pictures)?` followed by the buttons `Yes, Discard` and `Keep`. The length is the
  recording's last entry's time (as `leafpeek recording info` gives it, leafpeek/tools/info.py:26), shown `m:ss`, left out for
  a result of one picture or none; a result whose `recording.jsonl` cannot be read shows `(cannot be read)`. These are read
  once, when Discard Last is pressed. Previous and Next are hidden while confirming, as during a countdown (tasks.py:188).
  `Keep` goes back with nothing sent.
- **Discarding.** `Yes, Discard` sends the `collect` (decision 2) and shows `Discarding <name>…` with no buttons, Previous
  and Next still hidden, until the `collected` with `kind` `discard` comes. Then the answer's text is shown for 10 seconds
  (`SHOWN`, tasks.py:16), in red when `refused` or `failed`, the task's count and newest result are read again, and the usual
  row comes back.
- A `collected` for `discard` that comes when the panel is not discarding (a run of the plugin started in between) is shown
  and recounts, and changes no state.
- **Leftovers.** One row, `Results with no task file: 2 folders in the data folder (leafpeek recording task-folders lists
  them)` (`1 folder` for one), in the usual colour, after the `Not shown` rows and before the wrong files in red. It is also
  shown with `No collection tasks.` and with `No collection tasks for pictures from …`, since a folder is most likely left
  over after the last task is finished. It is worked out once, when the plugin starts (as the task files are read then,
  docs/recordings.md: "To reread the task files, turn the plugin off and on"), so it can be out of date while the plugin
  runs: a task file deleted or a folder removed meanwhile shows only after the plugin is turned off and on. Not shown when
  the repository's tasks folder is missing (nothing can be told then) or the count is 0.
- Every button text stays unique in every state (tests/test_development.py:391).

### Decision 5: the leftover check, and the command

A new function in collecting.py, `task_folders(results: Path, task_files: Path, sizes: bool = True) -> list[TaskFolder]`, with
`TaskFolder` a small frozen dataclass: `name`, `path`, `counted` (`count`), `discarded` (folders in `discarded/`), `size`
(bytes, or `None`), `has_task_file` and `made_by_leafpeek`. It lists only the folders directly in `results` (so `events.jsonl`
is skipped), in name order.

- **Has a task file** when some file directly in `task_files` is named the folder's name plus `.yaml`, **compared without
  regard to case** (`casefold`). The data folder is on the Mac's or Windows' disk, which ignore case: `tasks/A` and `tasks/a`
  are one folder, a hand-made `A/` is where `count` and `next_name` read and write task `a`'s results, and comparing exactly
  would call live results left over and invite their deletion. A task file that exists but does not load (a wrong field)
  still counts as there: it is not gone.
- **Made by LeafPeek** when the folder's name fullmatches `TASK` (collecting.py:26) exactly; the collector makes no other
  name. A folder such as `A/` or `old stuff/` is marked as not made by LeafPeek, whatever its task file.
- **Size** is the space deleting the folder would free: the sum of `st_size` of every file under it whose `st_nlink` is 1,
  as `leafpeek recording list` counts it (leafpeek/frames/cutting.py:85). A picture that `recording cut` hard-linked into a
  part in `recordings/` (cutting.py:23-28) is shared and is not freed, so it is not counted. Found with `os.walk` (symbolic
  links not followed, and a symbolic link to a file not counted); `None` when any `OSError` comes up. Done only by the
  command; the panel asks `sizes=False`, which walks nothing, so the plugin's start stays quick however many GB are there.

`leafpeek recording task-folders [--task-files <folder>]`, an action of `leafpeek recording` (leafpeek/tools/info.py:63-79),
next to `list`, and named in the command's help text (`COMMAND`, info.py:107, gains `task-folders` in its list of actions).
`--task-files` defaults to the repository's `tasks/` beside the package (`Path(leafpeek.__file__)` two levels up, as `leafpeek
run` finds it, leafpeek/tools/run.py:34); the data folder is `data.data_folder()` (leafpeek/frames/data.py:41).

**Which checkout.** `.venv/` belongs to the main checkout, so `.venv/bin/leafpeek` reads the main checkout's `tasks/`, while
an agent working in another worktree has other task files. The command therefore says where the task files came from: the
folder, and, when git is there, the checkout's top folder (`git -C <task files folder> rev-parse --show-toplevel`) and its
branch (`git -C <task files folder> rev-parse --abbrev-ref HEAD`). The mark is worded `no task file in this checkout`. For each
such folder, when git is there, it adds `; on branch <b>` naming each branch (local `refs/heads/` and remote-tracking
`refs/remotes/`, from `git for-each-ref`) whose tree has `tasks/<name>.yaml` today (`git ls-tree --name-only <branch> --
tasks/`, one call per branch, compared without regard to case). Not `git log --all -- tasks/`: that lists every task file that
ever existed, including those deleted when their task was finished, which is exactly what a true leftover has, so it would
mark every leftover. Git is run with a timeout of 10 seconds and its errors ignored; without git (or outside a checkout) the
header says `(not a git checkout)` and no branch is named. Git only reads.

Output, with sizes in MB below 1,000 MB and GB above:

```
Task results in /Users/x/LeafPeekData/tasks
Task files from /Users/x/LeafPeek/tasks (checkout /Users/x/LeafPeek, branch main)
  market-value-item     3 counted  1 discarded     12 MB
  old-task              2 counted                 2.1 GB  no task file in this checkout; on branch shop-rows
  Old-Stuff             0 counted                  1 MB  no task file in this checkout; not made by LeafPeek
2 folders have no task file in this checkout (2.1 GB). Check the branches named, then delete as docs/recordings.md, "Collection tasks", step 3 says, once not needed.
```

When no folder lacks a task file the last line is `Every folder has a task file in this checkout.`; when `<data
folder>/tasks` does not exist or has no folders, the only line is `No task results in <path>.` A folder whose size could not be
read shows `size unknown`, and a total that includes one is `size unknown`. When the task-files folder does not exist (a
packaged release, or a wrong `--task-files`), it prints `No task files at <path>: run it in a copy of the repository, or name
the folder with --task-files` to standard error and exits 2, listing nothing, since every folder would look left over.
Otherwise it exits 0 whatever it finds: it is a listing, not a test. Paths are printed as the system writes them (backslashes
on Windows).

**Reason for a command and a row.** The agent deletes the folder (step 3), so the agent needs the full list with sizes and
branches, from a terminal, on whichever computer it works; the owner needs only to notice that something is left, which one
row does, and the row's text names the command. Finding sizes means touching every file (one PNG per picture, so thousands per
recording), which the command can afford and the plugin's start should not. The panel's row does not ask git: it runs in the
checkout whose task files it shows, which is the one that matters to the owner.

**Where it lives.** In collecting.py beside `count`, which it uses; the panel already imports from there (tasks.py:15), and
`leafpeek recording` imports it only for this action. The git questions live in info.py, used only by the command. Not in
`leafpeek/devtools/`, which a packaged release leaves out and which nothing outside it may import
(tests/test_development.py:640).

### Decision 6: what discarded results and leftovers become

- A discarded result stays in `tasks/<id>/discarded/` until the task is finished; step 3 of "Collection tasks" then deletes
  the whole `tasks/<id>/`, discarded results with it, without asking the owner, as it does today. The owner's press is the
  owner's "yes" to its not being used; LeafPeek itself still deletes nothing (the request: "never deleting without the owner's
  yes").
- To bring one back by hand: move `tasks/<id>/discarded/<id>-<n>` back to `tasks/<id>/<id>-<n>` while `leafpeek run` is not
  collecting for that task; it counts again at the panel's next start. No line is written for that; documented as such.
- `count` looks only at folders directly in `tasks/<id>/` named `<id>-<n>`, so `discarded/` is never counted; `next_name`
  also looks in `discarded/` (decision 3), so a discarded result's number is never given again even without `.last`.
- Leftover folders are listed, never deleted by LeafPeek. Step 3 gains: after deleting the folder, run `leafpeek recording
  task-folders` from the checkout whose task file was deleted and check the task is no longer listed; and an agent that finds
  a leftover not its own checks the branches the command names (and any not pulled yet) before deleting it.

### Decision 7: the events file

A discard adds one line, through the same `_line` (collecting.py:96-119), so it inherits every promise there: one whole line
per write, CRLF on Windows (the file is written through `os.open` without `O_BINARY`, which on Windows translates `\n`), at
most 300 letters of text, never rewritten. Fields, exactly: `time`, `event` `discard`, `task`, `status` (`discarded`,
`failed` or `refused`), `name` (the result asked for when it is text, else `""`; a request with a bad task id or kind writes
no line, as today), `folder` (the result's new absolute path, `.../tasks/<id>/discarded/<name>`, when the move happened;
otherwise `""`), `text` (what the panel was told), `count` (the task's counted results after it) and `amount` (as sent; `null`
when refused for it). A refusal on the reading thread for a discard already running also writes its line.

No `complete` line is written by a discard itself (it can only lower the count). Its line and a result's lines for the same
task never interleave within a line, since each is written whole under the one lock; a result saved while the move runs can
write its `result` and `complete` lines before the discard's line, and the discard's `count` is then read after both.

What an agent does with it (docs/recordings.md, "On each line"):

- `discard` `discarded`: do not use that result. If it was already used (cut into `recordings/`, or named in the work item),
  note in the work item (`tcw work comment`) that the owner discarded it, and whether what was cut from it should go too (ask
  the owner only if that cannot be told from the parts). If the task's file still exists and the line's `count` is below
  `amount`, the task is not finished: wait for its next `complete`.
- `failed`: the result is still there and counted; nothing to do unless it repeats. `refused`: nothing changed.
- **Catching up.** An agent that reads several lines at once (a watch started late, or one that woke after a while) first
  looks ahead through all the new lines for `discard` `discarded` lines, and skips each `result` `saved` whose `name` a later
  line discarded: its `folder` is gone by then. A `complete` followed by a `discard` that leaves `count` below `amount` is
  not acted on.

The sentence "The first `complete` for a task is written once" (docs/recordings.md:162) becomes: a `complete` is written each
time a task's count goes from below its amount to its amount or more while LeafPeek runs; that happens again only after a
discard took it below; a restart does not write it again.

### Decision 8: Windows

- **Locks.** On Windows a folder cannot be renamed while a program has a file in it open without delete sharing (a picture
  viewer, Windows Defender or the search indexer for a moment, an agent's `leafpeek recording moments`). The retries of
  decision 2 cover the brief ones, on the discard's own thread; a lasting one fails cleanly with the text that says so, and the
  owner can press again. On a Mac the rename succeeds even while a file is open, and a program reading it keeps its open
  files but finds later paths gone (Risks).
- **Paths.** The `collect` names only a task id and a result name, never a path; the host builds paths with `pathlib`. The
  line's `folder` is the absolute Windows path, escaped by JSON (`"C:\\Users\\..."`); the `text` never holds a path. The panel
  shows only names. The command prints native paths.
- **Case.** Decision 5: task files are matched without regard to case.
- **Line ends.** Decision 7. Tests read lines with `splitlines()` and so pass on both.
- **Tests.** Tests run on the Mac with the move patched to fail; one test, run only on Windows and skipped elsewhere, holds a
  file in the result open with `open()` and checks the real lock (criterion 14).

### Sweep

Every place that reads a task's results folder, so none counts or lists `discarded/` by mistake and none reuses a number:
`count` (collecting.py:48), `next_name` (:140, changed by decision 3), `_last` (:150), `_keep` (:160, writes only `.last`),
`Panel.__init__` and `Panel.answered` (tasks.py:148, :258), the tests' `result` helper (tests/test_development.py:32).
`grep -rn '"tasks"' leafpeek` finds the collector's folder (leafpeek/tools/run.py:52) and the plugin's (main.py:23, :33) and
nothing else reading result folders. `KINDS` in collecting.py (:31) is the only list of `collect` kinds; plugins.py passes every
`collect` through (plugins.py:323-324) without looking at its kind. The reading thread's sleep (plugins.py:329) applies to every
`collect`; with decision 2 none of them waits on a disk except a capture's and recording's start, as today.

## Acceptance criteria

All file effects are checked in a temporary data folder (`tmp_path`); no test writes in `~/LeafPeekData`.

1. `newest(results, "t")` gives `"t-10"` for folders `t-2`, `t-10`, `t-9` (numbers compared as numbers), ignores
   `discarded/`, `.last`, `t-x` and files named `t-11`, and gives `None` for an empty or missing folder or `results=None`.
   `next_name` gives `t-8` when `.last` is missing, `t-3` is in the folder and `t-7` is in `discarded/`.
2. A `collect` `discard` for the newest result of task `t` (amount 2) returns at once (the `ask` call ends before the move,
   which a test holds); once done, `tasks/t/t-2` is at `tasks/t/discarded/t-2` with its contents unchanged, the answer is
   exactly `{"type": "collected", "task": "t", "kind": "discard", "status": "discarded", "name": "t-2", "text": "discarded t-2:
   1 of 2 now"}`, and `tasks/events.jsonl` gained exactly one line with exactly the fields of decision 7, `folder` the new
   path. `count(results, "t")` is then 1 and the next capture is named `t-3`.
3. Each refusal of decision 2 (a name `../x`, `t-2/..`, `u-1`, `t-`, a missing `t-5`, an older `t-1`, a result still being
   written, a `discarded/t-2` already there, `amount` 0, a second discard while one runs) answers `refused` with its text,
   moves nothing, and writes one `refused` line (none for a bad task id or kind, as today).
4. A rename that raises `PermissionError` twice and then succeeds is retried and answers `discarded`. One that always raises
   `PermissionError` answers `failed` with the table's text, leaves the result where it was and counted, and writes a `failed`
   line with `folder` `""`. A `FileNotFoundError`, a file named `discarded` in the task's folder, an `OSError` with a
   `winerror`, and a `RuntimeError` each answer `failed` with the table's text, which holds no path and is at most 300 letters,
   and each writes a `failed` line.
5. With amount 2 and results `t-1`, `t-2` (a `complete` already written), discarding `t-2` and then capturing `t-3` writes
   a second `complete` line. With the move held, a capture `t-3` saved while it is held, then the move let go: a `complete`
   line is written for `t-3` and the discard's line has `count` 2. With the move held and then failing, `_counted["t"]` ends
   at the count read after the failure. A collector made afresh over a folder already at 2 whose first request is a capture
   writes no `complete`.
6. The discard's checks and move run on their own thread: with the move held, the `ask` for the discard has returned, and a
   capture of another task asked meanwhile is answered `saved` within 2 seconds. `join(timeout)` waits for a running discard.
7. The panel shows `Discard Last` beside `Capture` or `Start Recording` only when the task shown has a result and nothing is
   under way (decision 4's list, including a capture sent and not yet answered); never without a results folder.
8. Pressing `Discard Last` shows exactly `Discard t-2 (1 picture)?` `Yes, Discard` `Keep` for a capture, and `Discard t-2
   (0:03, 4 pictures)?` for a recording of 4 frames at 0 to 3 seconds; `Keep` sends nothing and gives back the usual row;
   `Yes, Discard` sends exactly `{"type": "collect", "kind": "discard", "task": "t", "name": "t-2", "amount": <amount>}` and
   shows `Discarding t-2…` with no button, until the answer, which is shown (red for `refused` or `failed`) while the count is
   read again.
9. Previous and Next are hidden while confirming or discarding. No button text appears twice in any of the new states.
10. With task files `a.yaml` and `b.yaml` (`b.yaml` wrong) and result folders `a/`, `B/`, `c/`, `d e/` and the file
    `events.jsonl`: `task_folders` gives `B`, `a`, `c`, `d e` with `has_task_file` True, True, False, False and
    `made_by_leafpeek` False, True, True, False; the panel shows `Results with no task file: 2 folders in the data folder
    (leafpeek recording task-folders lists them)`; with only `a/` there is no such row; the row also appears under `No
    collection tasks.`.
11. `leafpeek recording task-folders --task-files <f>` prints the listing of decision 5 for a temporary data folder (sizes from
    files of known sizes, a hard-linked file not counted, the marks, the last line) and exits 0; the header names the
    checkout and branch of a temporary git repository made by the test, and a leftover whose task file is on another branch
    of it is marked `; on branch <b>`; with git made unavailable (`PATH` without it) the header says `(not a git checkout)`;
    with a missing `<f>` it prints the error and exits 2; with no `tasks` folder it prints `No task results in <path>.`. It
    changes no file in the data folder or the task-files folder (every path's modification time and size are the same before
    and after). `leafpeek recording --help` names `task-folders`.
12. docs/recordings.md ("Collection tasks": the panel paragraph, step 2, step 3, "Watching for results" lines and "On each
    line" with catching up, "How it works inside"), docs/design.md (12.5 and the data folder paragraph near "What the
    Development plugin collects") and the capability description say what this spec decides. `grep -n "discard"
    docs/recordings.md docs/design.md` finds each.
13. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
14. On Windows (the Windows session): the new tests in tests/test_collecting.py, tests/test_development.py and
    tests/test_task_folders.py pass, including the Windows-only test: with a file in the result held open by `open()`, a
    discard answers `failed` with the `PermissionError` text and the result is still counted; after the file is closed, a
    second discard answers `discarded`. One real discard through `leafpeek run` (which needs the game running on Windows, with
    `LEAFPEEK_DEVELOPMENT=1`) moves the folder and writes a line ending in CRLF.

## Risks

- **Discarding a result an agent is using.** On a Mac the move succeeds while an agent cuts or reads it, and the agent's tool
  then fails on a missing path. The `discard` line tells the agent why; decision 7 says what to do. On Windows the move fails
  instead, and the owner sees why.
- **A `complete` acted on before a discard** (decision 1's limit): the `discard` line is a correction, which decision 7 tells
  the agent how to apply. Whether agents should wait after a `complete` is for a separate item.
- **A wrong press.** The confirmation row is the guard; a discarded result is moved, never deleted, and can be moved back by
  hand (decision 6).
- **Leftovers that are not.** A task file on another branch, or not yet pulled to this computer, makes its folder look left
  over. The command names local and remote-tracking branches that have the file; a branch not yet fetched cannot be named.
  The command and panel only list; step 3 says to check before deleting.
- **The panel's row is from the plugin's start** (decision 4), so it can be out of date until the plugin is turned off and on.
- **The waiting state.** A lost `collected` for a discard keeps the panel in `Discarding…` until the plugin is turned off and
  on, like the other waiting states; the time-limit item covers them all and is told of this one.
- **LeafPeek stopping during a discard.** The stop waits up to `REPORT_WAIT` for it; a rename is one step, so the result is
  either moved or not, and a line may be missing for a move that ended after LeafPeek did. Running `task-folders` shows the
  truth on disk.
- **An agent that does not know `discard` lines.** Agents follow docs/recordings.md, which this change updates; a watcher that
  ignores unknown events misses only the note that a result was discarded, and the result is gone from where it looked.
- **Disk use.** Discarded results still use disk until the task is finished; the command shows them with the rest.

## Decisions for the owner

Nothing blocks the work. These are noted for the owner to overrule if wanted:

1. Whether a minimum recording length is still wanted once Discard exists (decision 1, with its limit for `amount: 1` tasks).
2. Whether discarded results should be deleted sooner than when their task is finished (decision 6).
