---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), in a git worktree at afa63f1 with only this item's patch applied.

## Checks

- Full suite: 1614 passed, 4 skipped. test_plugins.py and test_logs.py were run three more times (73 passed each
  time), and test_debugger.py gave 36 passed.
- check-rules exit 0; `tcw validate` clean.
- `ps` afterwards: no orphans or escapes program was left.

## Criteria

1-10 met:
- 1, 2: test_a_crash_ends_the_programs_the_plugin_started (both programs gone, and no plugin or log thread left,
  within 2 s).
- 3: test_nothing_follows_leafpeek_s_line_about_a_crash.
- 4: test_ending_politely_ends_the_programs_too, for turning off and for close.
- 5: test_the_group_is_ended_only_while_its_leader_is_unreaped.
- 6: test_a_program_outside_the_group_is_left_alone_and_silent.
- 7: test_a_closed_plugin_log_is_not_opened_again, with plan review edit 3's check that the program is still alive.
- 8: test_logs.py::test_a_closed_log_is_never_opened_again.
- 9: the suite passes, and no existing test was changed.
- 10: met once the wording fixes below are made.

Departures 1 to 3 are sound.

## Trying to break it

- **No stranger's group can be signalled.** The plugin's program leads its own session, so its group number is its
  process id, and that number can't be reused while the program is unreaped. The host reaps in one place only
  (`wait()` in `end`), and `_end_group` asks again just before `killpg`.
- **The exit code is collected exactly once.**
- **Nothing reaches the log after the end line.** The reader writes while holding the lock `silence()` takes.
- **A closed log is never reopened.** `_shut` is set under the handler's lock, and `emit` returns at once.
- **No plugin or log thread is left** for programs in the group.
- **The Debugger timing failure seen during implement is unrelated.** That test ends no plugin; the likely cause is
  load from other suites running at the same time.

## Findings

Belongs to this change; all fixed by the orchestrator before the commit:
- W1/W2. docs/plugins.md said a program in a session of its own writes nothing to the log. In fact its lines reach the
  log while the plugin runs, and a program in another process group is not ended either. It now reads: "A program that
  puts itself in a session or process group of its own is not ended; what it writes reaches the plugin's log only
  until the plugin has ended."
- W3. The host/logs capability description now adds that, for a run turned off, nothing it writes later than 1 second
  after it ended is added.

Needs a separate change; noted, not filed, all small:
- S1. On a very slow machine, "ended (shut down)" can be dropped if its writer thread misses the wait in `finish()`.
  Before this change the log would have been reopened to write it.
- S2. Quitting can take up to 1 s longer just after a plugin was turned off.
- S3. check-rules run from a copy of the repository without PYTHONPATH flags the copy's own rules.py. This is not
  caused by this change.
- S4. Something outside the host collecting the exit code in the moment between the second `waitid` and `killpg` is
  not guarded. Nothing in leafpeek/ collects exit codes. Revisit if a SIGCHLD handler or an asyncio child watcher is
  ever added.
