# Spec: read plugin output as it arrives

Revised after the adversarial review of 2026-12-16 (comments folder). Every finding was accepted; how each was handled is
in the comment of that date.

## What is wrong today

`_Process._read` in `leafpeek/host/plugins.py` is a thread that reads each line a plugin writes, handles it, and then
sleeps for `max(0.02, 4 × the time the line took)` (line 289). Handling a drawing means parsing its JSON and checking it
whole (`Drawing.of`, up to about 16 ms for the largest drawing on the Mac, more on a loaded machine).

So the host handles at most 50 lines a second, and fewer when drawings are large or the machine is busy. A plugin that
answers each message from the host writes more than that whenever the host steps faster than the reader keeps up. Its
lines then wait in the pipe (64 KB, several hundred small replies), and a new reply is read only after every older one
has been parsed, checked and slept on. The newest drawing can arrive seconds late, and the plugin's panel lags by as much.

This is the likely cause of the failure in the UI parts item (implement round 2): a test that sent 77 refused drawings
from a running plugin twice waited over 10 s for one reply in the full suite. The test helper steps the host every 20 ms,
the test plugin answered every step, and under load each check took long enough that the 4× pause fell behind.

## Why the pause is there

Its comment says: "so that a plugin that sends without pausing does not slow the core". The line dates from the first
commit (afc6568) and no design text explains it further. `tests/test_plugins.py::test_drawings_sent_without_a_pause_are_held_back`
checks it: a plugin that prints drawings in a loop gets at most 26 checked in half a second.

The concern is real. Parsing and checking hold Python's global interpreter lock (the lock that lets only one thread run
Python code at a time), so an unbounded reader would take time from the engine's own thread. The pause limits that work
to about a fifth of one core, however slow the machine, because it is a ratio of the time each line took. It does so by
sleeping, though, so it also delays plugins that are not flooding at all.

`docs/design.md` section 12.5 (line 1600) relies on the pause too: a Development plugin `discard` runs on its own thread
partly "since the host's reading thread sleeps four times as long as each message took".

## What changes

The work stays limited, but by the host's own steps and the host's own clock rather than by sleeping. Two threads per
run share it: the reading thread (today's `_read`, without the sleep) and a new checking thread.

### The reading thread

It reads each line as soon as the plugin writes it, and parses it.

- A `collect` is handled at once, in order, as today, and never dropped. It is handled outside the run's lock (below).
- A message of a type the host does not know is ignored, as today.
- A `draw` message is put in a one-place box, replacing any `draw` there that was not checked yet. The replaced one is
  dropped, and counted (below).
- A line that is not readable (not JSON, or not an object with a text `type`) or too long never goes in the box, and never
  replaces a `draw` waiting there. The reading thread sets the plugin's refusal for it at once, with today's text, since
  there is nothing to check. The core's log says it under today's rule (once per change from accepted to refused).

So a plugin that writes a stray line after each drawing behaves as today: its newest good drawing is still checked and
shown, and the refusal comes and goes with each stray line.

**Its limit:** between two renewals (below) it reads at most `MOST_LINES` lines (1,000) and stops before another line
once it has read `LONGEST` bytes (1 MB) or more; one line may take it to just under 2 MB. Past either, it waits for a
renewal, and the plugin waits on its full pipe. `collect` lines count toward the limit like any other.

### The checking thread

It waits until the box holds a `draw` and it may check, takes it out, and checks it: an accepted drawing becomes the
plugin's drawing, and a refused one sets its refusal, exactly as `_take` and `_refuse` do today.

**Its limit:** at most two checks between two renewals. Two, not one, because the Python kit writes a drawing after every
`click`, `input` and `page` as well as after every `state` (`leafpeek/plugin.py:241-266`). A click wakes the host
(host.py:238 and 262), and that one step both passes the click and sends the state, so a plugin answering both writes two
drawings in it. With one check per step the second would wait for the next step, use that step's check, and leave the
plugin one step behind for the rest of its run. Two checks absorb it. Unused checks do not build up past two.

### Renewal: steps, bounded by the host's clock

The host's step tells each running plugin it has stepped (`Running.step` calls a new `_Process.stepped(now)`, with the
step's own `now`). That renews both limits, and wakes either thread if it was waiting for one, with one condition:

- **A renewal happens only if the run's reading and checking work since the last renewal took at most `MOST_SHARE` (a
  fifth) of the time since then.** Work is measured around each parse, `collect` and check (`time.perf_counter`); the
  time since is measured on the step's `now` (the host's clock). Otherwise that step renews nothing, and a later one does.

This keeps a flooding plugin's cost near today's fifth of a core however fast the host steps (clicks make steps closer
together) and however slow each check is (a loaded machine). A plugin that answers each step with small drawings never
comes near it.

Neither thread ever sleeps for a set time. Each waits on the run's condition (`self._changed`) for a line, a `draw` in the
box, a renewal or the end of the run.

### Waking: one condition, `notify_all` everywhere

The writer, the reader and the checker all wait on the one existing condition, `self._changed`. Every wake-up on it in
`_Process` becomes `notify_all()`: `send`, `send_state`, `ask_to_end`, `end`, `stepped`, and the new ones. Today's
`notify()` wakes only one waiting thread, so with three waiting a wake-up meant for the writer (a `goodbye`) could be
used up by the checker, and the plugin would never be told to end.

Each thread's wait has its own test (`wait_for` with a predicate), so a wake-up meant for another only makes it check its
test and wait again. To keep those wake-ups few, the reader wakes the others only when the box goes from empty to holding
a `draw`, and at the end of the output.

When the run is ending (`ask_to_end` or `end`), the reader stops waiting for renewals and reads and drops, as today, so a
plugin blocked on its full pipe can go on, read its `goodbye`, and run its own saving. The checker stops.

### The lock

The run's lock (the one inside `self._changed`) is held only to put a `draw` in the box, take it out, update the counts,
and set the drawing and refusal, which two threads now write. A `collect` (`_on_collect` → `Running._collect` →
`collector.ask`, which writes to `tasks/events.jsonl`) is handled with the lock released, and so is each parse, each check
and each log line.

### The dropped count

`_Process.dropped` counts `draw` messages replaced in the box before they were checked, over the whole run. It is read in
two places: the tests of criteria 2 and 5, and one line in the core's log at debug level when the run ends, only if it is
not zero ("the plugin X wrote N drawings that a newer one replaced before they were checked").

## What a plugin sees

- **The newest drawing is never behind older ones.** It is checked at most one step after it is read (about 0.1 s in
  `leafpeek run`), plus the check itself, however many older drawings came before it. A plugin whose drawings cost more
  than a fifth of the host's time to check (large drawings on a loaded machine) may wait a few steps more, as it waits for
  today's pause.
- **A `draw` that a newer one replaced before it was checked is dropped unchecked.** It is never shown and never refused.
  So "the last good drawing stays" now means the last good drawing that was checked. The plugin has already moved on from
  a dropped drawing, so showing it would only show something stale.
- An unreadable or too-long line still sets the refusal at once, as today, and does not drop a waiting drawing.
- The log line "drawing was refused", said once each time a plugin goes from an accepted drawing to a refused one, is
  unchanged. For `draw` messages, it is said only for those that were checked.
- `collect` messages keep their order and are all handled, as before.

## How much work, compared with today

Per flooding plugin, between renewals: up to 1,000 lines and about 2 MB read and parsed, and two drawings checked. The
share rule bounds that to about a fifth of the host's time, the same as today's pause, at any step rate and on any
machine. Plan step 4 measures it before and after: on a quiet Mac, under load, and with steps as fast as a display could
cause them. If a branch figure is over a quarter of a core, `MOST_SHARE` or the byte limit is lowered until it is not, and
the implement round says so.

## Why not other ways

- **Only remove the pause.** A flooding plugin would then hold the interpreter lock most of the time and slow the engine.
  That is what the pause was for.
- **Check on the host's step thread.** No new thread, but a large drawing (16 ms, more under load) would lengthen every
  step of the host, and a fault in a plugin's message would run on the thread the whole host depends on. The class's rule
  is that reading and writing have threads of their own "so that a plugin that does neither holds up nobody".
- **Check on the reading thread when allowed.** The reader is blocked in `readline` when the last drawing arrives, so
  nothing would check it until another line came.
- **Keep a byte queue and parse later.** A stale drawing cannot be told from a `collect` without parsing it, so the
  parsing cost is the same. Only the newest drawing needs to be kept, so one box is enough.
- **Wait for the pipe to be readable** (`select` and the like). It does not work on pipes on Windows, and would need code
  in the platform layer. The reading thread blocks in `readline`, which works the same on the Mac and on Windows.
- **A second condition for reader and checker.** Fewer wake-ups for the writer, but every place that ends a run would have
  to wake both, and missing one leaves a thread waiting forever. One condition with `notify_all` cannot miss one.
- **Let one check per step carry over, up to two.** It does not fix the lag of finding 4: a plugin that answers every
  state uses each step's check, so nothing is ever left over to absorb a click's extra drawing.

## Rules this keeps

- **Game rules (design section 2):** untouched. This is only between the host and its own plugin programs. Nothing reads or
  writes the game's memory, files or network, or sends it input.
- **Platform layer:** not touched. Plain `threading` and the pipes that `platform.processes().start` already gives. No new
  dependency. So no person review is needed under design section 2.
- **No fixed sleeps:** the product code loses its only sleep on this path. Waits are on a condition variable that a line,
  a `draw`, a renewal or the end of the run wakes. The share rule reads the clock only when a step arrives; it never waits
  for time to pass. The tests wait on the host's steps and on state they can read. Each time limit is only a safety net
  that fails the test.
- **Mac and Windows:** the same code on both. The changed tests run on both (plan step 6).

## Capability changes

None. A player and a plugin author can do nothing new. The capability `host/manage-apps` ("A plugin whose drawing the host
refuses keeps its last good drawing and shows why") still holds. `capabilities.yaml` declares no change.

## Documents

- `docs/plugins.md` (Public-Plugin-API): "The host checks every drawing" becomes "the host checks the newest drawing". It
  also says that one replaced by a newer one before it was checked is dropped unchecked, that an unreadable line is still
  refused at once, and that the host checks at most two of a plugin's drawings per step.
- `docs/design.md` section 12.5 (Design-Decision): a short paragraph with this decision, the reason in line 1600 reworded
  (the reading thread no longer sleeps; a `discard` still has its own thread so that a move retried on a Windows lock does
  not stop the host reading the plugin), and a dated line in the review history, since the decision came from the combined
  review.
- `docs/release-notes/upcoming/<this item's folder name>.md` (User-Visible). Under Fixed: a plugin's panel no longer lags
  behind under load. Under For plugin authors: only the newest of several quick drawings is checked and shown.

## Acceptance criteria

Each has the test that proves it. Tests named "new" are added by this item. "Settled" below means `_Process.settled` is
true: both threads are waiting for a renewal (the reader at its limit, the checker with no check left) or for input.

1. **No pause after a line.** `_read` has no `time.sleep`, and nothing on the reading or checking path waits for a set time.
   Test: new `test_no_pause_in_reading_plugin_output`, a syntax-tree check of the reading and checking methods in
   `plugins.py` for `sleep` calls and for `wait` with a number. The speed-up item's general check covers `tests/` only.
2. **A burst of stale drawings does not delay the newest.** A plugin writes 500 drawings and then a newest one in one
   write. The newest becomes the plugin's drawing; fewer than 2 × (steps + 1) drawings are checked, far below 501; every
   one of the 501 is either checked or dropped (`checks + dropped == 501`); and once the reader has read the newest, it is
   shown within two more steps. The wait has a 5 s safety net. Today's code needs at least 10 s (501 lines × 20 ms) and
   checks all 501, so it fails. Test: new `test_a_burst_of_stale_drawings_does_not_delay_the_newest` (`tests/test_plugins.py`).
3. **Every refused case, from a running plugin.** For each case of `tests/ui_parts/refused.json`, a running plugin sends
   it, and the plugin's `shown_problem` becomes that case's refusal with its place. It never holds the case's marker, and
   the last good drawing stays. The test plugin writes only when its mode changes, so it does not answer every step.
   Test: restored `test_every_refused_case_from_a_running_plugin` (`tests/test_ui_parts_host.py`), next to the direct
   test, which stays.
4. **A flooding plugin is still held back, by renewals.** With `tests/plugins/flood` running, stepped with a `now` that
   moves 0.1 s per step: between two steps there are at most 2 checks; over the run, checks are at most 2 × renewals,
   renewals at most the steps, and lines read between `MOST_LINES` × renewals and `MOST_LINES` × (renewals + 1). Test:
   `test_drawings_sent_without_a_pause_are_held_back`, rewritten (plan step 1 says what it waits on).
5. **Collects are never dropped.** `draw`, `collect`, `draw` in one burst: the `collect` is handled once, only the second
   drawing is checked, and `dropped` is 1. Test: new
   `test_a_collect_between_drawings_is_handled_and_only_the_newest_is_checked`. It feeds the lines to the reading code
   without a program, as `_taker` does today.
6. **Refusals are unchanged.** A too-long line, an unreadable line and a refused `draw` each set the same text as today,
   and the core's log says it once per change from accepted to refused. Tests: the existing
   `test_a_refused_drawing_keeps_the_last_good_one_and_says_why_once` and
   `test_every_refused_case_is_the_plugin_s_problem_never_quoting`, which call the synchronous functions named in plan
   step 2 (`_read_line` and `_check_once`) in place of `_take`.
7. **The threads end with the run.** After a run ends (turned off, crashed, shut down), its reading and checking threads
   end, also when the checker was waiting for a renewal that never comes. Tests: the suite's own thread check
   (`tests/conftest.py`) over every plugin test, and new `test_a_run_s_threads_end_without_another_step`.
8. **Closing a run whose reader is held.** A plugin that floods and also reads its input is closed with `Plugins.close`
   while its reader is at its line limit and its checker is idle, with no further step: its `goodbye` arrives, it runs
   its own saving (writes a file) and stops with exit code 0 (not ended by force), and all its threads end. Test: new
   `test_a_run_closed_while_its_reader_is_held_says_goodbye`.
9. **An unreadable line does not drop a waiting drawing.** `draw`, then an unreadable line, then a check: the drawing is
   accepted and shown, the refusal was set for the unreadable line and said once in the core's log, and `dropped` is 0.
   Test: new `test_an_unreadable_line_does_not_drop_a_waiting_drawing`, synchronous like criterion 5's.
10. **A click's extra drawing does not leave a plugin behind.** Synchronously: a renewal, two drawings (a click's and a
    state's) both checked; then for three more renewals, one drawing each, each checked at once after its renewal. Test:
    new `test_a_click_s_extra_drawing_does_not_leave_the_plugin_a_step_behind`.
11. **The share rule.** Synchronously, with a fake work time: a step whose `now` is less than five times the work since
    the last renewal renews nothing; a later one does. Test: new `test_a_step_renews_only_within_the_share`.
12. **The host's step is not slowed.** The existing step-time tests in `test_plugins.py` (misbehaving plugins, the loud
    plugin) pass unchanged.
13. **Whole suite.** `.venv/bin/pytest` passes on the Mac, and `tests/test_plugins.py` and `tests/test_ui_parts_host.py`
    pass on Windows. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` gives 0 errors.

## How this fits with the test speed-up item

The speed-up item (`docs/work/2026-12-15-make-the-test-suite-fast-*`, at plan) touches the same places:

- Its spec keeps `plugins.py:289` as "a deliberate brake on a plugin", and its plan step 6d replaces the "nothing happens"
  window at `test_plugins.py:210` (the `time.sleep(0.5)` in the flood test) with an ordering marker.
- It replaces the polling helpers in `test_plugins.py` and `test_ui_parts_host.py` with `tests/waiting.until`, and adds
  `tests/test_no_fixed_sleeps.py`, which fails on any `time.sleep` under `tests/` and on a wait or join with a number
  whose result is thrown away (its form 3).

**Recommended order: this item merges first.** It is small, needs no person review, and fixes a test known to fail under
load. The speed-up item waits for the owner's review of pytest-xdist before its merge in any case. After this item, the
speed-up item:

- drops its row for `plugins.py:289`, which is gone, and its 6d entry for line 210, which this item has rewritten with no
  sleep and no "nothing happens" window;
- converts this item's new tests along with the rest. They wait only through the files' existing `until`, `wait_for` and
  `_until` helpers, which it replaces anyway. None of them has a bare `join(<number>)` or `wait(<number>)` statement (a
  thread's end is waited for through `wait_for(lambda: not thread.is_alive())`), and their stand-in programs never sleep,
  so its check passes on them.

**If the speed-up item merges first instead,** this item rebases onto it. Its new tests wait through `tests/waiting.until`
and must pass `tests/test_no_fixed_sleeps.py`. Line 289 and the flood test are changed here as described, whatever the
speed-up item did to them.

## Not in this item

- **Many hosts on one server.** The server item (2026-12-05) plans up to 20 players' hosts on one server. The share rule
  limits each plugin run to about a fifth of a core, so 20 hosts with flooding plugins could together use several cores.
  Whether the hosts share one Python process (and one interpreter lock), and any limit across hosts, is for that item.
- **A host whose step fails before reaching the plugins.** If `Host._step` raises before `self._plugins.step` on every
  step (a settings file check failing, say), no plugin is stepped, so each reader stops at its limit and each checker
  after its checks. Today such a plugin was still read. The host already logs every failed step; a host that fails every
  step is broken for the player either way.
- **`collect` floods.** A plugin allowed to collect (only LeafPeek's own Development plugin) could have up to 1,000
  `collect`s handled per renewal, each writing a line to the events file. The share rule counts that work too.

## Open questions

None blocking. The limits (1,000 lines, about 2 MB, two checks per renewal, a fifth of the host's time) are confirmed by
measurement in plan step 4, inside the rule above.
