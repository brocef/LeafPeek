# Request

Asked by the project owner, 2026-12-11.

## What and why

Agents should be alerted in real time when a collection task gets a result or is completed, so they can process results as
they come in.

Today the only signal is the core's log ("the capture <task>-<n> was saved", "the recording <task>-<n> was saved", and a
warning when a task recording fails part way), which an agent can only watch by matching each task's id in free text.

## Product changes

Write one line of JSON per event to a single file in the data folder, for example <data>/tasks/events.jsonl, appended and
flushed at once:

- a result saved, failed part way, or refused: task, kind, result name, folder, status, the task's count and amount after it;
- a task reaching its amount ("complete").

No names of players and no pictures go in it, only these fields.

Document in docs/recordings.md (and AGENTS.md) how an agent watches it, for example `tail -n 0 -F <data>/tasks/events.jsonl`
in a background watch that wakes the agent on each line, and what the agent does on each event: check the result, follow the
recording steps, and note it in the task's work item.

## Out of scope

Not stated by the owner. Inferred: the panel itself, the task file format, and what other plugins may do are not changed.

## Constraints

Written by the host's collector, not the plugin; a write failure must never stop a recording; the file is only appended, never
rewritten; tests use tmp_path.

## References

- leafpeek.work/2026-12-10-development-plugin-a-list-of-in-game-data-collection-tasks-with-buttons-that-record-or-capture-the-results:
  the Development plugin and collector this extends.
