# Spec: each task result, and each task reaching its amount, is written to one file an agent can watch

## Capability changes

- **Changed** `leafpeek.capabilities/tools/development-tasks`: its description gains one sentence: "Each result saved, failed
  or refused, and each task reaching its amount, is added as one line to `tasks/events.jsonl` in the data folder, which an
  agent can watch to process results as they arrive." Status stays Supported; gaps unchanged.
- No taxonomy change: "collection task" (`leafpeek.taxonomy/frame/recording/collection-task`) already names the thing; the
  events file is a detail of it, not a new term.
- No other capability changes. The plugin protocol's `collect` gains a field (`amount`), but it is honoured only for the
  Development plugin (design 12.5), so `apps/connect` (the plugin kit) reads the same.

## Problem

The collector (leafpeek/host/collecting.py) answers each request only to the plugin that asked: `tell` builds the `collected`
message and calls `answer` (collecting.py:90-92), which `Running._answer` sends to the plugin's process
(leafpeek/host/plugins.py:565-568). Nothing outside LeafPeek is told. What an agent can see is the core's log, free text:
"the capture %s was saved" (leafpeek/frames/clips.py:164), "the recording %s was saved" (clips.py:236), and "the task
recording %s failed part way; what was written before is kept in %s" (clips.py:247). A refusal is not logged at all; it is
only answered (collecting.py:116-123). And nothing anywhere says a task has reached its amount: only the plugin knows the
amount (it reads `tasks/<id>.yaml`, leafpeek/devtools/development/tasks.py:85) and counts results (tasks.py:102-121) to turn
the title green.

So an agent waiting on a task has to poll the results folder or match task ids in the log, and cannot tell "complete" from
"one more result".

## Goals

1. Each result of a capture or record request (status `saved`, `failed` or `refused`) adds exactly one line to
   `<data folder>/tasks/events.jsonl`, written by the host's collector.
2. The first time a task's count of results reaches its amount, one `complete` line follows that result's line; never again
   for that task while the count stays at or above the amount, including across a restart of LeafPeek.
3. The file is only appended to, one whole line per write, never rewritten or trimmed by LeafPeek; it holds no names of
   players and no pictures.
4. A failure to write a line never stops, delays or fails a recording or capture, and never changes the answer to the plugin.
5. docs/recordings.md and AGENTS.md say how an agent watches the file and what it does on each kind of line.

## Non-goals

- Lines for `started`, or for `stop` requests (sent by the plugin each time it starts, plugin main.py:38, and normally
  refused with "nothing is being recorded"): they are not results. A recording's `saved` or `failed` is written whatever
  stopped it.
- Lines for requests with no valid task id or an unknown kind: there is no task to report on. Those are only answered, as
  today.
- Trimming, rotating or deleting the file. At a few hundred bytes a line it stays small.
- A notice when a task's file changes or is deleted, or anything about tasks that get no results.
- Waking an agent: LeafPeek writes the file; the agent's own tool watches it.
- Changing the panel's look, the task file format, or what other plugins may do.

## Design

### Where the host learns a task's amount

The task file stays the one source of truth, and the plugin stays its only reader. **The plugin sends the amount in each
`capture` and `record` request**: `collect` gains `amount`, a whole number from 1 to 50, the task file's `amount`
(tasks.py:85). The collector refuses a `capture` or `record` without it, or with another value: "amount must be a whole
number from 1 to 50" (checked after `task`, before `seconds`). `stop` takes no `amount`. The limit 50 moves to
`leafpeek/host/collecting.py` as `MOST_AMOUNT = 50`, and tasks.py imports it, as it already imports `TASK` and `LONGEST`
(tasks.py:17), so the two can never differ.

The amount of the request whose result it is, is the one used for that result's line and its `complete`.

Rejected: the collector reading `tasks/<id>.yaml` itself. The loader is in `leafpeek/devtools/`, which the core may not
import (a release leaves it out); moving it into the core would put a development-only format into every release, and the
host would need the repository's path. The amount at the moment of the request is also the one the panel showed the owner.

### Counting moves to the core

The collector needs the same count the panel shows. `count(results, task)` (tasks.py:102-121) moves unchanged to
`leafpeek/host/collecting.py`; tasks.py imports it from there, so `tasks.count` still works and the panel and the file can
never disagree on what counts (a folder `<task>-<n>`, not starting with `.`, whose header notes are `task <task>`, holding at
least one frame).

### The line format

One JSON object per line, written with `json.dumps(..., ensure_ascii=True)` (so a line holds no newline but its last), with
fields in this order.

A result line:

```json
{"time": "2026-12-11T15:04:05+09:00", "event": "result", "task": "shop-scrolling", "kind": "record", "status": "saved", "name": "shop-scrolling-1", "folder": "/Users/x/LeafPeekData/tasks/shop-scrolling/shop-scrolling-1", "text": "saved shop-scrolling-1: 2880 pictures", "count": 1, "amount": 1}
```

| Field | Value |
|---|---|
| `time` | local time with its offset, to the second: `datetime.now().astimezone().isoformat(timespec="seconds")` |
| `event` | `result` |
| `task` | the task's id |
| `kind` | `capture` or `record`, as asked |
| `status` | `saved`, `failed` or `refused` |
| `name` | the result's name, `""` when refused |
| `folder` | the result's absolute path when that folder exists after the result (a saved result, or a recording that failed part way); otherwise `""` (a refusal, or a failed capture, whose folder is removed, clips.py:161) |
| `text` | the same line of text the panel is sent, at most 300 letters (cut, with `…`) |
| `count` | the task's count of results after this result, read from the disk with `count` |
| `amount` | the request's `amount`, or `null` when the request was refused for its amount |

A complete line, written straight after the result line that brought the count to the amount:

```json
{"time": "2026-12-11T15:04:05+09:00", "event": "complete", "task": "shop-scrolling", "folder": "/Users/x/LeafPeekData/tasks/shop-scrolling", "count": 1, "amount": 1}
```

`folder` is the task's results folder. The text comes from Clips and the collector (Problem), so it holds result names,
paths and error messages, never anything read from the game's pictures.

### When "complete" is written

The collector keeps, in memory, the count it last saw for each task (`_counted`). In `ask`, for a `capture` or `record`
with a valid id and amount, before anything is made for the request, it sets `_counted[task]` to `count(...)` if it has none
for that task yet (the first request for the task since LeafPeek started). When a result with status `saved` or `failed`
arrives, under the collector's lock it reads `after = count(...)`; if `_counted[task] < amount <= after` it writes the
`complete` line; then `_counted[task] = after`.

So:

- the count is read from the disk, so a restart changes nothing: a task already at its amount before the restart gets no
  second `complete`, and one at 4 of 5 gets it when its fifth result arrives after the restart;
- two captures in flight together write one `complete` between them, since both results are handled under one lock and the
  second sees the first's raised count;
- if results are deleted so that the count falls below the amount (by hand; the documented end of a task deletes the task
  file too), reaching it again writes `complete` again. That is the count "reaching its amount" again, and is accepted.

A refusal never writes `complete`: nothing was added.

### Writing safely

- **Threads.** Results arrive on Clips' writer and capture threads, and refusals on the plugin's reading thread
  (plugins.py:556-560). One `threading.Lock` in the collector covers reading the count, the `_counted` table and writing both
  lines, so a result line and its `complete` are never split by another's.
- **Two copies of LeafPeek, or an agent reading.** Each line is written by opening the file with
  `os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)`, one `os.write` of the whole line's bytes, and `os.close`.
  With `O_APPEND` the operating system puts each write at the end, so two writers never overwrite each other's lines, and a
  line well under a kilobyte (the `text` limit keeps it so) is written whole. No buffer is kept open, so each line is on disk
  when the request is answered. A short write (fewer bytes written than asked, for example a full disk) is logged as a
  failure.
- **Failures.** The file is written before the plugin is answered, inside its own `try`: an `OSError` is logged as a warning
  in the core's log ("the task events file <path> could not be written: <error>") the first time, and not again until a line
  is written again; nothing is raised. The answer to the plugin is then sent as today. Any other exception in building or
  writing a line is caught and logged the same way. The writer threads are protected a second time by Clips' `_tell`
  (clips.py:24-29), which already catches whatever `told` raises.
- **Never rewritten.** No code opens the file other than for appending, and the collector never removes it. The folder
  `<data folder>/tasks` is made (`mkdir(parents=True, exist_ok=True)`) when a line is written, as a refusal may come before
  any result exists.

`events.jsonl` sits beside the task folders. Nothing that reads `tasks/` mistakes it for a task: `next_name`, `_keep` and
`count` look only inside `tasks/<task>/` (collecting.py:31-61, tasks.py:107-109), and a task id cannot contain `.`
(collecting.py:17).

### What an agent does (docs/recordings.md, AGENTS.md)

A new part of "Collection tasks" in docs/recordings.md, "Watching for results", says:

- **Watching.** While a task waits for the owner, run in the background
  `tail -n 0 -F ~/LeafPeekData/tasks/events.jsonl` (the data folder as at the top of the file: `LEAFPEEK_DATA`, or the core's
  `data_folder`), as a watch that wakes the agent on each new line (in Claude Code, the Monitor tool). `-F` keeps following
  when the file does not exist yet. A tool that wakes only when a command ends uses a loop that ends once the file has more
  lines than were already handled, then prints them:
  `F=~/LeafPeekData/tasks/events.jsonl; N=<lines handled>; until [ "$(cat "$F" 2>/dev/null | wc -l)" -gt "$N" ]; do sleep 5; done; tail -n +$((N + 1)) "$F"`,
  started again after each wake with the new `N`. (`tail -F | head -n 1` is not used: it does not end until a second line
  arrives.) A watch started late reads the lines it missed with `tail -n +1` and skips those already handled.
- **On each line**, with `task` naming `tasks/<task>.yaml`, whose `work` names the work item:
  - `result` `saved`: check the result (`.venv/bin/leafpeek recording moments <folder>`), follow "After each recording" for it,
    and note in the work item (`tcw work comment`) the result's name and what it shows.
  - `result` `failed` with a `folder`: a recording that failed part way; check what it holds as above, and note whether it is
    usable. Without a `folder`: nothing was kept; note it if it repeats.
  - `result` `refused`: nothing was made; the owner saw the reason on the panel. Note it in the work item only if it shows the
    task file is wrong (for example its `amount`).
  - `complete`: the task has all its results. Go on with the work item that waits on it, and finish the task as in "Finishing".
- The file is never trimmed by LeafPeek; leave it, so watchers' line counts stay right.

AGENTS.md's sentence on collection tasks (AGENTS.md:29-30) gains: "and watch `tasks/events.jsonl` in the data folder to
process each result as it arrives (docs/recordings.md, "Watching for results")."

docs/recordings.md's paragraph "How it works inside" and design 12.5 (docs/design.md:1230-1232) add `amount` to `collect`
and one sentence on the events file.

### Sweep

Every place a task's result is told: the collector's `tell` (collecting.py:90-92) is the only path from Clips' `told`
(clips.py:162, :165, :225, :248, :251) and from the collector's own refusals (:95, :99, :102, :106, :120, :123) to the
plugin, so writing the line there covers every result. Every place `collect` is built: the plugin's `Panel.start`,
`Panel.stop`, `Panel.capture`, `Panel.tick` (tasks.py:197, :201, :209, :219) and main.py:38; the three for `record` and
`capture` (:197, :209, :219) gain `amount`. Tests that build `collect` messages: tests/test_collecting.py's `ask` helper and
tests/test_development.py:184, :193, :212, and the test plugin `tests/plugins/collector/main.py`, which sends captures
without `amount` (to fake collectors only; it gains `"amount": 1` so that it shows a valid request, and
`tests/test_plugins.py`'s `test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder`, which compares the exact
messages, gains it too: corrected in implement round 1). The only real collector is built in `leafpeek/tools/run.py:49`, which needs no change.

## Acceptance criteria

1. A capture for task `t` with `amount` 2 on an empty `tasks/` folder answers `saved` as today, and `tasks/events.jsonl`
   then holds exactly one line, which parses as JSON with `event` `result`, `task` `t`, `kind` `capture`, `status` `saved`,
   `name` `t-1`, `folder` equal to `str(<tasks>/t/t-1)`, `count` 1, `amount` 2, and a `time` that
   `datetime.fromisoformat` reads with an offset.
2. A second capture then writes its `result` line with `count` 2, followed by one `complete` line with `task` `t`, `count` 2,
   `amount` 2, `folder` `str(<tasks>/t)`. A third capture writes only its `result` line (`count` 3).
3. A new collector (as after a restart) over a folder where `t` already has 2 results, asked one more capture with `amount`
   2, writes no `complete`; over a folder with 1 result, the next capture writes one.
4. Two captures asked back to back, before either is written, with 1 result already there and `amount` 2, give exactly one
   `complete` line in the file.
5. A record request answers `started` and later `saved`; the file holds one line for it (`saved`), none for `started`. A
   `stop` with nothing recording writes no line.
6. A refused capture (no picture yet) writes a `result` line with `status` `refused`, `name` `""`, `folder` `""`, and the
   count unchanged. A capture or record without `amount`, or with `amount` 0, 51, `true` or `"2"`, is answered `refused` with
   "amount must be a whole number from 1 to 50", makes no folder for the task, and writes a line with `amount` null. A request
   with a bad task id writes no line.
7. A recording that fails part way with one picture kept writes `failed` with `folder` set and the count including it; a
   capture that fails writes `failed` with `folder` `""`.
8. When the events file cannot be opened (its path is a folder), a capture still answers `saved` and its result exists; the
   core's log has the warning once for two such results.
9. The file is opened only with `O_APPEND`: a line written into it beforehand by a test is still its first line afterwards.
   Two threads writing 50 lines each through the collector's writing method give 100 lines, each valid JSON.
10. The panel sends `amount` with every `capture` and `record` (`{"type": "collect", "task": "b", "kind": "capture", "amount":
    5}`), and none with `stop`; `tasks.count is collecting.count` and `tasks` uses `collecting.MOST_AMOUNT` for the limit.
11. docs/recordings.md has "Watching for results" with the `tail -n 0 -F` command, the loop, and what to do on each kind of
    line; AGENTS.md names `tasks/events.jsonl`; design 12.5 and "How it works inside" name `amount` and the events file.
12. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **A stale plugin process.** Requests without `amount` are now refused. The plugin and the host are in one repository and
  the plugin is started by the host it talks to, so they always match; a developer running a changed host with an old
  plugin process is not possible, since the host starts the plugin's process from the same files.
- **The file grows forever.** A few hundred bytes per result; thousands of results make a megabyte. Accepted (Non-goals).
- **`count` reads every result's header under the lock.** It stops at each folder's first frame entry (tasks.py:117), so
  even 50 results take milliseconds; a slow disk delays only the next result's line, never a recording, since the lock is
  the collector's, not Clips'.
- **The owner's home path is in the file.** The file stays in the data folder, never in the repository, like the results it
  names.
- **Moving `count`** could break the panel if its behaviour changed; it moves unchanged and the panel's existing counting
  tests (tests/test_development.py) keep running through `tasks.count`.
