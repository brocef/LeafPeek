# Plan: end a plugin's program when the host fails to finish starting it

Follows the spec (`../spec/spec.md`); criteria are numbered as there. The code and test steps change only
`leafpeek/host/plugins.py` and `tests/test_plugins.py`, so this item can be built at the same time as the settings item
"a whole number too large for a float is refused as not fitting", which changes only `leafpeek/host/settings.py`,
`tests/test_settings.py`, `tests/test_host_settings.py` and `docs/plugins.md`'s settings section. Both touch
`docs/plugins.md`, in different sections (this one line 126, that one lines 70-84); whoever commits second rebases
over the first. Neither blocks the other.

The test keeps every file in `tmp_path` (the `start` fixture puts the plugins' data and logs there): the guard in
`tests/conftest.py` refuses any write in the home folder outside the repository.

## Step 1. The test, seen to fail, then the change that ends the run (criteria 1 to 6)

One step, in two parts: the test alone leaves the suite failing, so it is never committed without the change.

### 1a. The test

`tests/test_plugins.py`, after `test_a_program_outside_the_group_is_left_alone_and_silent` (`:550`), a new test
`test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs(start, tmp_path, monkeypatch, which)`,
parametrized `which` over `1` (the writer's thread fails) and `3` (the standard-error reader's thread fails):

1. Wrap `threading.Thread.start` with `monkeypatch.setattr(threading.Thread, "start", ...)`, keeping the real one. The
   wrapper counts threads named `leafpeek plugin orphans`; on the `which`-th it raises
   `RuntimeError("can't start new thread")` without starting it, and when `which == 3` it first waits for
   `tmp_path / "orphans" / "pids"` with `wait_for(..., 5)`. Every other thread goes to the real `start`.
2. Wrap `host._Process.__init__` with `monkeypatch.setattr`, appending `self` to a list before calling the real one, so
   the test has the run although its `__init__` fails.
3. Wrap `host.os.killpg` with the spy of `test_the_group_is_ended_only_while_its_leader_is_unreaped` (`:498-511`),
   recording `(number, unreaped)` and calling the real one.
4. `plugins, _ = start("orphans")`; `plugin = plugins.all[0]`; `until(plugins, lambda: plugin.problem)`. Stepping stops
   there, so the plugin is not started again (its next start is 1 second later).
5. `program = runs[0]._program`. Assert, in this order:
   - `plugin.problem == "orphans could not start: can't start new thread"` (criterion 1);
   - `program.returncode is not None` and `not alive(program.pid)` (criterion 2);
   - when `which == 3`: `wait_for(lambda: not any(alive(pid) for pid in pids_of(tmp_path, "orphans")), 2)` (criterion 3);
   - `calls == [(program.pid, True)]` (criterion 4);
   - `wait_for(lambda: not [t for t in threads_of("orphans") if t.name == "leafpeek plugin orphans"], 2)` (criterion 5).
6. Cleanup, so that a failing run of the test leaves nothing for 30 seconds: in a `finally` (or a `request.addfinalizer`),
   if `program.returncode is None`, call `os.killpg(program.pid, signal.SIGKILL)` with the real `killpg` (saved before
   step 3) and then `program.wait()`. This runs only when the code under test has not ended the run; add a comment
   saying so, and that it is the test cleaning up after a failure, not part of what is tested. (`import signal` at the
   top.)

Run `.venv/bin/pytest tests/test_plugins.py -k could_not_finish_starting` before 1b and record in the implement round
how each case failed. Expected, from a probe of the same scenario against the code as it is
(`/private/tmp/claude-501/s/838861347434/scratchpad/startfail/probe.py`, run during spec): `returncode` is `None` and
`killpg` was never called in both cases; for `which == 3` the two programs in `pids` are alive and two
`leafpeek plugin orphans` threads remain. If either case passes before 1b, the test is wrong; stop and fix it.

### 1b. End the run when `__init__` fails after `Popen`

`leafpeek/host/plugins.py`, `_Process.__init__` (`:216-221`): after `self._program = subprocess.Popen(...)`, put
`started()`, the `hello` and the loop that starts the three threads in a `try`; `except BaseException:` calls
`self.end(0.0)` and then `raise` (bare, so the original error and its traceback go on unchanged). A comment in plain
words: the program is already running, and nothing else holds it yet, so it is ended here, group and all, before the
error is passed on; otherwise it would be left running with no way to reach it.

`end`'s docstring (`:335-341`): add "failing to finish starting" to the list in "Every run, however it ends (…)", and
note that in that case `end` is called from `__init__`, before anything else has the run, so the one-thread rule holds.

Nothing else changes: not `Running.step`, `crashed`, `_end_group` or `end`'s body.

Done when: both cases of the new test pass; `.venv/bin/pytest tests/test_plugins.py` passes three times in a row (the
crashed-children tests depend on timing); `.venv/bin/pytest` passes.

## Step 2. Documentation Sync (criterion 7)

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `CLAUDE.md` nor `AGENTS.md` has the
section). The documents that list the ways a plugin ends, as one block:

- `docs/plugins.md:126`: "however it ends (turned off, crashed, hung, too slow, or LeafPeek shutting down)" becomes
  "however it ends (turned off, crashed, hung, too slow, LeafPeek shutting down, or LeafPeek failing to finish starting
  it)".
- `docs/capabilities/host/manage-apps/description.md`: the same change to its last sentence, which is the capability
  change `capabilities.yaml` declares. Its status field stays as it is.
- `docs/design.md:1213`: "when a plugin ends, however it ends," needs no list change; no edit.

Then `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` is clean (criterion 6).

## Verification (what the tests cannot check)

- A real thread shortage cannot be caused on purpose; the test imitates it at `Thread.start`, the call that raises in
  that case. Failures in `started()` or in queuing `hello` go through the same `except` and are not tested separately.
- Windows is not covered (spec, Non-goals).
