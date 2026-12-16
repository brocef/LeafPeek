# Plan: read plugin output as it arrives

Follows the spec's design and its acceptance criteria 1 to 9. Each step leaves the suite passing.

## Ground rules

- **Where:** a Git worktree for this item, as the implement rule in `.tcw/tcw-config.yaml` says. Run the tests there with
  the main tree's `.venv/bin/pytest` by its full path.
- **No fixed sleeps** in new code, product or tests. Waits are on a condition variable, the host's steps, or state the test
  can read, and every time limit fails the test.
- **The check after each step:** the tests named in the step pass. After step 5, the full suite, `leafpeek check-rules
  leafpeek/` (exit 0) and `tcw validate` (0 errors).
- **At most two full-suite runs at once on this Mac**, counting other agents'.
- **Order with the speed-up item:** see the spec, "How this fits with the test speed-up item". Before starting, check
  whether that item has merged. If it has, use `tests/waiting.until` in new tests and run `tests/test_no_fixed_sleeps.py`
  in every check.

## Step 1. Tests first

- **Files:** `tests/test_plugins.py`, `tests/test_ui_parts_host.py`, a new stand-in `tests/plugins/burst/` (`plugin.yaml`,
  `main.py`).
- **The burst stand-in:** on each message from the host, it reads a `mode` file in its folder. When the mode has changed
  to `burst`, it writes 500 drawings whose panel says `stale <n>`, then one that says `newest`, in a single write and flush.
  Otherwise it writes nothing. It never sleeps. It reads standard input to its end and stops on `goodbye`.
- **Add** the tests of criteria 1, 2, 5 and 7, and restore criterion 3's:
  - **Criterion 2:** wrap the real `Drawing.of` with a counter (`monkeypatch`). Switch the mode, then step the host
    through the file's waiting helper until the drawing says `newest` (5 s safety net). Count the steps it took, and
    assert the checks are fewer than steps + 2.
  - **Criterion 3:** `_plugin_folder` gains `every_message=True`. With `False`, its program writes only when the mode
    file differs from the mode it last wrote for. The existing "says why once" test keeps `True`, since it needs the same
    mistake sent again and again. The restored test runs every case of `refused.json`, putting `good` between two cases
    only when their expected refusals are the same text. If it takes over 2 s on the quiet Mac, split it with
    `pytest.mark.parametrize` into slices of cases, as the speed-up item does for long tests (its D9).
  - **Criterion 5:** feeds raw lines straight to the reading code, without a program, like `_taker`.
  - **Criterion 7:** a run whose checking thread is waiting for a step, then the program ends, and no further step: both
    threads end. The test joins them with a limit that fails.
  - **Criterion 1:** parse `plugins.py` with `ast` and check the reading and checking methods.
- **Rewrite** `test_drawings_sent_without_a_pause_are_held_back` (criterion 4): count checks and lines read over 20 steps,
  with no sleep.
- **Done when:** the new tests of criteria 1, 2 and 4 fail on today's code for the reason the spec gives (a sleep found;
  all 501 checked or the safety net reached; more checks than steps + 1). Record the failures in the implement round. The
  others pass or fail only because the names they use do not exist yet.

## Step 2. The reading thread without the pause

- **Files:** `leafpeek/host/plugins.py`.
- **Do:**
  - Add `MOST_LINES = 1_000`, with a comment giving the per-step limits and why.
  - Add to `_Process` the shared state under the existing `self._changed` condition, or under a second one if the
    writer's wait would otherwise wake for nothing. Choose by reading `_write`'s `wait_for`, and say which in the round. The
    state is: the step count, the box for the newest drawing attempt, the count of attempts dropped, and the lines and
    bytes read since the last step.
  - Add `stepped()`: increment the step count, reset the per-step counts, and `notify_all`.
  - In `_read`: remove line 289. Before each `readline`, wait while the per-step limits are reached and the run is not
    ending. Parse each line. Handle a `collect` at once, as `_take` does. Put a drawing attempt (a parsed `draw`, or the
    refusal text for a line that is too long or unreadable) in the box. If the box already held one, count it dropped.
    While `_ending`, read and drop, as today.
  - At the end of the output (the end of the file, or an error), mark the reading done and wake the checker.
- **Done when:** criterion 5's test and the existing refusal tests pass.

## Step 3. The checking thread and the step

- **Files:** `leafpeek/host/plugins.py`.
- **Do:**
  - Add `_check`, started with the other threads in `__init__` (named `leafpeek plugin <name>` like them). It waits until
    the box holds an attempt and no check has happened since the last step, or the run is ending, or the reading is done.
    It takes the attempt out of the box under the lock and checks it outside the lock, using today's `Drawing.of` and
    `_refuse` code. When ending, it stops. When the reading is done, it checks what is left once, without waiting for a
    step, then stops.
  - `Running.step`: call `self._process.stepped()` once per step, just before `send_state`.
  - Update the docstrings that name the reading thread: the class's, `_Process.__init__` (`on_collect` is still called on
    the reading thread), and `Running._collect`.
- **Done when:** criteria 2, 4, 5 and 7 pass, and the whole of `tests/test_plugins.py` and `tests/test_ui_parts_host.py`
  passes.

## Step 4. Measure the work a flooding plugin costs

- **Files:** none committed. A script in the session's scratch folder.
- **Do:** run `Plugins` with a stand-in that writes the largest drawing the limits allow (built as the UI parts item's
  measurement did, implement round 1) as fast as it can. Step it every 0.1 s for 100 steps, as the host does. This pacing
  is the behaviour being measured, not a wait in a test. Record the process's CPU time divided by the time taken, on main
  and on the branch, on a quiet Mac (no other pytest run; `uptime` before and after). Repeat with `tests/plugins/flood`.
- **Done when:** the implement round has the table. If the branch's large-drawing figure is over 30% of a core, lower the
  byte limit until it is not, and record the value chosen.

## Step 5. Documents

- **Files:** `docs/plugins.md`, `docs/design.md`, `docs/release-notes/upcoming/<this item's folder name>.md`.
- **Do:** as the spec's "Documents" section says. In `docs/plugins.md`, change only the paragraph "The host checks every
  drawing". In `docs/design.md`, change section 12.5 (the new paragraph after "UI parts in the protocol", line 1600's
  reason) and add one line to section 19.
- **Done when:** `tcw validate` gives 0 errors and `git diff` shows no other document changed.

## Step 6. Whole suite, and Windows

- **Do:** on the Mac, run the full suite, `leafpeek check-rules leafpeek/` and `tcw validate`. On the Windows PC, run
  `tests/test_plugins.py` and `tests/test_ui_parts_host.py`. Use the Windows peer session when it is up; otherwise list it
  for the owner's QA and say so in the round.
- **Done when:** criterion 9 holds, with the counts in the implement round.

## Risks to watch

- **A test that waits for a plugin's second message without stepping the host** would now wait for a step that never
  comes. Only the first check after a step is immediate. Search `tests/` for waits on a plugin's drawing or problem that
  do not step (`wait_for` and `_wait` in `test_plugins.py` and `test_ui_parts_host.py`, and `test_development.py`). Tests
  that run a whole `Host` are safe, since it steps itself. Fix any found by stepping in the wait, and list them in the round.
- **The writer's condition:** sharing `self._changed` with the writer is fine only if `wait_for`'s predicate ignores the
  new state. A wrong predicate would make the writer spin.
- **A plugin blocked on its full pipe stops reading its input,** so the host's writer may block too, and after `STUCK`
  (10 s) the run is ended as hung. This is today's behaviour for a flooding plugin. It cannot happen to a plugin within the
  limits, because the limits reset every step.
