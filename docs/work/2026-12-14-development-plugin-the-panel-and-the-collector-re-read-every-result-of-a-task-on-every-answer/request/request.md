Filed 2026-12-14 from the spec review of leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review.
Rewritten into the request's five sections on 2026-12-14 by the builder, with the owner away; the filed text is kept under
"What and why". Nothing was asked of the owner: the filed text says what is wanted, and each assumption is marked.

## What and why

`Panel._recount` (leafpeek/devtools/development/tasks.py, about lines 267-270: `count` and `newest` for the task) and the
collector's `_note` (leafpeek/host/collecting.py, about line 228: `count(self.folder, task)` under the lock) each count a
task's results again for every answer, and `count` opens every result's `recording.jsonl`. A task with many results, or
results that are slow to read, makes each answer slower, and `_note` does it while holding the collector's lock.

Asked for: measure how long one answer's recount takes for a task with its largest amount (50 results) and with a few
hundred results, on the Mac and on Windows; if it matters (say, more than a tenth of a second), reduce it, for example by
keeping each result's "counts or not" once it is saved, or by counting only the result just saved. If it does not matter,
record the measurement and close the item.

## Product changes

None. The panel's counts, the events file's `count` fields and what `leafpeek recording task-folders` prints stay the same;
only the time an answer takes may change.

## Out of scope

- The panel's waiting states (`capturing`, `recording`, `recording_name`, `given_up`, `discarding` and their time limits) and
  the collector's discard and capture locks (`_writing`, `_discarding_task`): settled by the two items at qa named under
  References, and not to be reopened here.
- The panel's first count of every task when it starts (one read per result, once per run of the plugin).
- Changing what counts as a result (the notes `task <id>` and at least one picture) or the events file's fields.

## Constraints

- The counts must stay exactly what they are now, also when a result is still being written, has been discarded, or was
  changed or removed by hand while LeafPeek runs.
- Works the same on the Mac and Windows. **(Assumption: the Windows measurement is made by the Windows session, since this
  item was built on the Mac.)**
- Tests make their results in a temporary folder, never in `~/LeafPeekData`.

## References

- leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review: the spec review that filed
  this; its spec decision 5 is the discard lock this change must keep.
- leafpeek.work/2026-12-13-development-plugin-stop-waiting-for-an-answer-that-never-comes-a-time-limit-for-capture-start-recording-and:
  the panel's waiting logic, which calls `_recount` from `answered`.
- docs/recordings.md, "Collection tasks" and "Watching for results": what the panel and the events file count.
