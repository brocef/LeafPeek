# Implement round 1: end a plugin's program when the host fails to finish starting it

The first implement round; there is no earlier rejection to answer. It makes the three fixes of plan review 1 (the comment
of 2026-12-09 20:16:58), listed under "Changes after plan review 1". Nothing is committed yet.

## What was done, step by step

### Step 1a. The test, seen to fail

`tests/test_plugins.py`: `test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs`, parametrized
`which` over 1 (the writer's thread cannot start) and 3 (the standard-error reader's cannot, after the `pids` file
exists). It wraps `threading.Thread.start`, `host._Process.__init__` (to keep the run) and `host.os.killpg` (the spy of
`test_the_group_is_ended_only_while_its_leader_is_unreaped`), as the plan says, and asserts criteria 1 to 5 in the plan's
order. `import signal` was added at the top.

Run before the change (`.venv/bin/pytest tests/test_plugins.py -k could_not_finish_starting -q`): both cases failed at
criterion 2, `assert program.returncode is not None` with `returncode` `None`: the plugin's program was left running
and unreaped. Criterion 1 passed (the message was already right). In case 3 the test also had an error at teardown from
the guard in `tests/conftest.py`: "the thread leafpeek plugin orphans was still running 5 seconds after its test ended"
(the writer, never woken, waits for ever). This matches the probe the plan cites.

### Step 1b. The change

`leafpeek/host/plugins.py`, `_Process.__init__`: everything after `Popen` (`started()`, the `hello`, the three thread
starts) is in a `try`; `except BaseException:` calls `self.end(0.0)` and then a bare `raise`, with a plain-words comment.
`end`'s docstring adds "failing to finish starting" to its list of ways a run ends, and `__init__` to the callers that keep
the one-thread rule. Nothing else changed.

After it: both cases pass; `.venv/bin/pytest tests/test_plugins.py -q` three times in a row: 48 passed each time
(31.9 s, 31.8 s, 31.9 s).

### Step 2. Documentation

- `docs/plugins.md` (the paragraph on ending a plugin's programs) and `docs/capabilities/host/manage-apps/description.md`:
  "(turned off, crashed, hung, too slow, or LeafPeek shutting down)" became "(turned off, crashed, hung, too slow, LeafPeek
  shutting down, or LeafPeek failing to finish starting it)". The capability's status is unchanged.
- `docs/design.md:1213` says "however it ends" with no list; not changed, as the plan says.
- The project has no Documentation Sync entries (as the plan found); nothing else to update.

## Changes after plan review 1

1. **The spec's Windows non-goal** was replaced with the reviewer's text: on Windows `_end_group` does nothing, so `end`
   waits for the program, and if the writer never started nothing closes its standard input, so that wait never ends and
   the host freezes; milestone 6 must end the program (a job object, or `kill()`) before waiting, for this way of ending
   too.
2. **An empty `runs` list.** The test's assertions and its cleanup are in `try`/`finally`; the cleanup takes the program
   only `if runs and hasattr(runs[0], "_program")`, so a failure before the run was made shows its own error, not a
   `NameError` or `IndexError` from the cleanup.
3. **The ids in `pids`.** The cleanup also kills, with `SIGKILL`, every id in the `pids` file if it exists, so a wrong
   fix cannot leave the two programs running for 30 seconds. One departure from the comment's wording: it kills an id
   only while `os.getpgid(id)` is still the run's group number, so that an id the system has since given to some other
   program is never signalled (the repository's rule that only a plugin's own programs are signalled, kept in the test
   too). It does nothing when the code under test has already ended the group, the normal case.

## Test results (run just now)

- `.venv/bin/pytest -q`: 1651 passed, 4 skipped in 330 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `ps -axo pid,pgid,command`, searched for `orphans`, `time.sleep(30)` and "child still here", afterwards: nothing.

## What the plan or spec got wrong

- The spec's Windows non-goal understated the risk (fixed above, from plan review 1).
- The plan's cleanup (step 1a.6) killed only the plugin's own program; with the change in place that is enough, but
  without it the two other programs would have outlived a failing test (plan review 1, fix 3). The plan's step text was
  left as written; this round records the difference.
- The plan expected case 1's failure to show at `returncode`, `killpg` and threads; the test stops at the first failing
  assertion, so only criterion 2 was seen to fail directly. Criteria 3 to 5 failing before the change rests on the plan's
  probe, and on the conftest guard's report of the leftover thread in case 3.
- Otherwise nothing: the line numbers and the shape of `__init__` were as the plan said.

## Records changed

- `docs/capabilities/host/manage-apps/description.md` (declared in `capabilities.yaml` as changed).
- No taxonomy change.
- `spec/spec.md` (the Windows non-goal).
