# Plan: read plugin output as it arrives

Follows the spec's design and its acceptance criteria 1 to 13. Each step leaves the suite passing. Revised after the
adversarial review of 2026-12-16 (comments folder).

## Ground rules

- **Where:** a Git worktree for this item, as the implement rule in `.tcw/tcw-config.yaml` says. Run the tests there with
  the main tree's `.venv/bin/pytest` by its full path.
- **No fixed sleeps** in new code, product or tests. Waits are on a condition variable, the host's steps, or state the test
  can read, and every time limit fails the test.
- **No bare timed waits in tests.** No expression statement `x.join(<number>)` or `x.wait(<number>)` (the speed-up item's
  form 3 flags them). A thread's end is waited for with the file's `wait_for(lambda: not thread.is_alive(), 5)`, or
  `tests/waiting.until` if the speed-up item has merged. A run's threads are found by their name, `leafpeek plugin <name>`.
- **The check after each step:** the tests named in the step pass. After step 5, the full suite, `leafpeek check-rules
  leafpeek/` (exit 0) and `tcw validate` (0 errors).
- **At most two full-suite runs at once on this Mac**, counting other agents'.
- **Order with the speed-up item:** see the spec, "How this fits with the test speed-up item". Before starting, check
  whether that item has merged. If it has, use `tests/waiting.until` in new tests and run `tests/test_no_fixed_sleeps.py`
  in every check.

## Step 1. Tests first

### Stand-ins

- **`tests/plugins/burst/`** (`plugin.yaml`, `main.py`): on each message from the host, it reads a `mode` file in its
  folder. When the mode has changed to `burst`, it writes 500 drawings whose panel says `stale <n>`, then one that says
  `newest`, in a single write and flush. Otherwise it writes nothing. It never sleeps. It reads standard input to its end
  and stops on `goodbye`.
- **`tests/plugins/flood_listening/`**: on each message from the host, it writes 5,000 tiny drawings (well past
  `MOST_LINES` and the 64 KB pipe, so it blocks on a full pipe), then reads the next message. On `goodbye` it writes a
  `goodbye` file in its data folder, standing for a plugin's own saving, and stops with exit code 0. It never sleeps.

### What each test waits on

All tests that count checks wrap the real `Drawing.of` with a counter (`monkeypatch`) that counts each call on entry. A
test that steps reads the step count and the counter at each step, so "checks since this step" is the counter minus its
value when the step returned.

- **Criterion 4 (rewritten flood test).** Steps `tests/plugins/flood` with `now` = start + 0.1 × k (`Plugins.step` takes
  `now`), so the share rule always has time on its side and no real clock is waited on. After each step it waits on the
  run's own condition, `assert process._changed.wait_for(<test>, 5)`, which the counter wakes after each check (it takes
  the condition and calls `notify_all`; on today's code too, where it is called with no lock held), and which the reader
  and checker wake when they start waiting for a renewal (step 2). It waits until either:
  - checks since this step are 3 or more (a failure: the test then asserts at most 2), or
  - the run is settled: `getattr(process, "settled", False)`.

  It loops until 20 renewals (`process.renewals`), with a 5 s safety net and a step limit of 100. Then it asserts the
  totals of criterion 4, reading `process.lines_read` (a running total) and `process.renewals`. The `getattr` lets the
  test run on today's code and fail for its real reason: today's reader never stops, so a third check after the first
  step is certain (about 60 ms later), and the per-step assertion fails with "3 checks between two steps".
- **Criterion 2.** Switch the mode, then step through the file's `until` helper until the drawing says `newest` (5 s
  safety net), recording `process.lines_read` and the counter at each step. Assert checks < 2 × (steps + 1), checks +
  `process.dropped` == 501, and at most two steps from the one where `lines_read` first covered all 501 lines to the one
  where the drawing said `newest`. Today's code reaches the safety net (at least 10 s).
- **Criterion 8.** Start `flood_listening`, step once, wait (on the counter's condition, 5 s net) until the run is settled.
  Then `Plugins.close()` with no further step. Assert the `goodbye` file exists, the plugin's log says it stopped with exit
  code 0, and `wait_for` that every thread named for this plugin has ended.
- **Criterion 7.** A `burst` run whose checker is waiting for a renewal (settled after a burst), then the program is ended
  through `Running.turn(False)` with no further step: `wait_for` that its threads end.

### The other tests

- **Criterion 3:** `_plugin_folder` gains `every_message=True`. With `False`, its program writes only when the mode file
  differs from the mode it last wrote for. The existing "says why once" test keeps `True`, since it needs the same mistake
  sent again and again. The restored test runs every case of `refused.json`, putting `good` between two cases only when
  their expected refusals are the same text. If it takes over 2 s on the quiet Mac, split it with
  `pytest.mark.parametrize` into slices of cases, as the speed-up item does for long tests (its D9).
- **Criteria 5, 9, 10 and 11:** synchronous, with no program, through `_taker` and the functions of step 2: `stepped(now)`,
  `_read_line(line)` and `_check_once()`. Criterion 11 sets the run's work total directly.
- **Criterion 6:** the two existing tests call `stepped(now)`, `_read_line` and `_check_once` in place of `_take`. `_taker`
  sets up the new state through the same `_fresh_state()` that `__init__` calls (step 2), so it cannot drift.
- **Criterion 1:** parse `plugins.py` with `ast` and check the reading and checking methods.

### Done when

The new tests of criteria 1, 2 and 4 fail on today's code for the reason the spec gives, and the round records each
failure:

- criterion 1: a `sleep` found in `_read`;
- criterion 2: the 5 s safety net reached, with the drawing not yet `newest`;
- criterion 4: "3 checks between two steps" at the first step.

The other new tests fail only because the names they use (`stepped`, `_read_line`, `_check_once`, `settled`, `dropped`)
do not exist yet.

## Step 2. Shared state, the reading thread, the waking

- **Files:** `leafpeek/host/plugins.py`.
- **Constants:** `MOST_LINES = 1_000`, `MOST_CHECKS = 2`, `MOST_SHARE = 0.2`, each with a comment giving the limit and why.
- **State,** under `self._changed`, set up in `_fresh_state()` (called from `__init__` and by `_taker`): the box (one `draw`
  message or nothing), `checks_left`, `lines_left`, `bytes_left`, `renewals`, `lines_read`, `dropped`, `work` (seconds
  of parsing, `collect` handling and checking since the last renewal), `renewed_at` (the `now` of the last renewal, or
  none), `reading_done`, and the two flags behind `settled` (reader waiting for a renewal; checker waiting for one).
- **Waking:** every `notify()` in `_Process` becomes `notify_all()` (`send`, `send_state`, `ask_to_end`, `end`), and so are
  the new ones. The writer's `wait_for` predicate is unchanged; it does not read the new state.
- **`stepped(now)`:** under the lock, if `renewed_at` is none or `work <= MOST_SHARE × (now - renewed_at)`: set
  `checks_left = MOST_CHECKS`, refill `lines_left` and `bytes_left`, zero `work`, set `renewed_at = now`, add one to
  `renewals`, and `notify_all`. Otherwise do nothing.
- **`_read_line(line)`,** called by `_read` for each line, and by the synchronous tests:
  - parse it with the lock released, timing the parse;
  - `collect`: handle it with the lock released, as `_take` does, timing it;
  - unreadable or too long: `_refuse` with today's text; the box is not touched;
  - `draw`: under the lock, if the box is full add one to `dropped`; put it in the box; `notify_all` only if the box was
    empty;
  - under the lock: add the time to `work`, one to `lines_read`, and take one line and the line's bytes off the limits.
- **`_read`:** remove line 289. Before each `readline`, wait while `lines_left` or `bytes_left` is used up and the run is
  not ending, marking the reader as waiting for a renewal while it does and calling `notify_all` when it starts to (so a
  test waiting for `settled` is woken). The checker does the same when it starts waiting with no check left. While ending, read and drop, as today. At the end
  of the output (end of file or an error), set `reading_done` and `notify_all`.
- **Drawing and refusal:** both are now written by two threads, so `_refuse` and the acceptance set them under the lock;
  the log line is written after the lock is released.
- **Done when:** the tests of criteria 5, 6 and 9 pass.

## Step 3. The checking thread and the step

- **Files:** `leafpeek/host/plugins.py`.
- **`_check_once()`:** under the lock, if the box holds a `draw` and `checks_left > 0`, take it and take one off
  `checks_left`; otherwise return false. Then, with the lock released, check it with today's `Drawing.of` code, timing
  it; set the drawing or the refusal under the lock and add the time to `work`. Return true.
- **`_check`,** the thread, started with the others in `__init__` (named `leafpeek plugin <name>` like them): wait until
  the box holds a `draw` and `checks_left > 0`, or the run is ending, or `reading_done`. Ending: stop. Otherwise call
  `_check_once()`. Once `reading_done`, a drawing still in the box is checked once even with no check left (no renewal
  may ever come for a run whose program has ended), and then the thread stops.
- **At the end of the run:** if `dropped` is not zero, one debug line in the core's log (the spec's wording), written by
  `end` after the program has been reaped.
- **`Running.step`:** call `self._process.stepped(now)` once per step, just before `send_state`. A run created in this
  step gets its first renewal here.
- **Docstrings** that name the reading thread: the class's, `_Process.__init__` (`on_collect` is still called on the reading
  thread, with no lock held), and `Running._collect`.
- **Done when:** criteria 2, 4, 5, 7, 8, 10 and 11 pass, and the whole of `tests/test_plugins.py` and
  `tests/test_ui_parts_host.py` passes.

## Step 4. Measure the work a flooding plugin costs

- **Files:** none committed. A script in the session's scratch folder.
- **Do:** run `Plugins` with a stand-in that writes the largest drawing the limits allow (built as the UI parts item's
  measurement did, implement round 1) as fast as it can. Record the process's CPU time divided by the time taken, on main
  and on the branch, in three conditions:
  - **quiet:** no other pytest run (`uptime` before and after), stepped every 0.1 s for 100 steps, as the host does;
  - **fast steps:** stepped every 20 ms for 500 steps, as quick clicks or the test helpers cause;
  - **under load:** as "quiet", while one full-suite run goes on (it counts toward the limit of two).

  Repeat with `tests/plugins/flood`. The pacing is the behaviour being measured, not a wait in a test.
- **Done when:** the implement round has the table. If any branch figure is over a quarter of a core, lower `MOST_SHARE`
  or the byte limit until it is not, and record the values chosen.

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
- **Done when:** criterion 13 holds, with the counts in the implement round.

## Risks to watch

- **A test that waits for a plugin's later drawings without stepping the host** would now wait for a renewal that never
  comes. Only the first two checks after a renewal are immediate. Search `tests/` for waits on a plugin's drawing or
  problem that do not step (`wait_for` and `_wait` in `test_plugins.py` and `test_ui_parts_host.py`, and
  `test_development.py`). Tests that run a whole `Host` are safe, since it steps itself. Fix any found by stepping in the
  wait, and list them in the round.
- **Wake-ups:** with `notify_all`, the writer wakes for the reader's and checker's changes too. It only re-checks its
  predicate; the reader wakes others only when the box goes from empty to full, so a flood costs one wake-up per check,
  not per line. If step 4 shows the writer's wake-ups in the profile, say so in the round.
- **A plugin blocked on its full pipe stops reading its input,** so the host's writer may block too, and after `STUCK`
  (10 s) the run is ended as hung. This is today's behaviour for a flooding plugin. It cannot happen to a plugin within the
  limits, because a plugin doing little work is renewed every step.
- **The share rule and a slow first check.** A run whose first drawing takes long to check may skip a few renewals after
  it. That is the rule working; criterion 3's test, which sends large refused cases, must not wait without stepping.
