# Implement round 2: review fixes

From the Mac adversarial code review of round 1 (verdict: merge after one fix).

1. A discard asked for once LeafPeek is closing is now refused ("LeafPeek is shutting down, so nothing can be discarded"),
   with its `refused` line, as reports already were. Before, a "Yes, Discard" handled during `Host.stop` could start a discard
   thread after `join` had returned; the program could then end after the move and before its line, leaving a moved result
   with no `discard` line. New test `test_a_discard_asked_for_while_leafpeek_stops_is_refused`; it fails with the check turned
   off. `close()`'s docstring names discards too.
2. `task-folders` passes each branch's full ref name to `git ls-tree`, so a tag, or a local branch named like a remote one,
   is never read instead.

The review's other notes are left for a follow-up item (filed with this round): the header on a detached HEAD or a checkout
with no commits; a folder whose name differs from its task's only in case counted with its own spelling; the panel's start
counting every folder's results when it needs only whether each has a task file; a results folder that cannot be read
giving a traceback; a rare extra `complete` line when a capture is saved during a move that then fails; Discard Last shown on
a task whose capture with no countdown is still being written (and no test of hiding it then).

Tests: test_collecting, test_development and test_task_folders, 222 passed, 1 skipped (the Windows-only lock test, which the
Windows session ran: 222 passed there at e96d5a9).
