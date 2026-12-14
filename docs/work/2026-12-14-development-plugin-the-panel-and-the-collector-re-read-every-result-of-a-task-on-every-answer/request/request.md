Filed 2026-12-14 from the spec review of leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review.

`Panel._recount` (leafpeek/devtools/development/tasks.py, about lines 267-270: `count` and `newest` for the task) and the
collector's `_note` (leafpeek/host/collecting.py, about line 228: `count(self.folder, task)` under the lock) each count a
task's results again for every answer, and `count` opens every result's `recording.jsonl`. A task with many results, or
results that are slow to read, makes each answer slower, and `_note` does it while holding the collector's lock.

Asked for: measure how long one answer's recount takes for a task with its largest amount (50 results) and with a few
hundred results, on the Mac and on Windows; if it matters (say, more than a tenth of a second), reduce it, for example by
keeping each result's "counts or not" once it is saved, or by counting only the result just saved. If it does not matter,
record the measurement and close the item.
