# Spec: read plugin output as it arrives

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
to about a fifth of one core. It does so by time, though, so it also delays plugins that are not flooding at all.

`docs/design.md` section 12.5 (line 1600) relies on the pause too: a Development plugin `discard` runs on its own thread
partly "since the host's reading thread sleeps four times as long as each message took".

## What changes

The work stays limited, but by the host's own steps rather than by sleeping. Two threads per run share it.

**The reading thread** (today's `_read`, without the sleep) reads each line as soon as the plugin writes it and parses it.

- A `collect` is handled at once, in order, as today. It is never dropped.
- A message of a type the host does not know is ignored, as today.
- A drawing attempt is put in a one-place box, replacing whatever unchecked attempt was there. A drawing attempt is a
  `draw` message, a line that is not readable (not JSON, or not an object with a text `type`) or a line that is too long.
  Today those last two set the plugin's refusal just as a refused `draw` does, so they count as drawings here too.
- **Its limit:** between two host steps it reads at most `MOST_LINES` lines (1,000) and stops before another line once it
  has read `LONGEST` bytes (1 MB) or more; one line may take it to just under 2 MB. Past either, it waits for the next step,
  and the plugin waits on its full pipe. A plugin that answers each message never comes near this.

**The checking thread** (new) waits until the box holds an attempt, takes it, and checks it: an accepted drawing becomes
the plugin's drawing, and a refused one sets its refusal, exactly as `_take` and `_refuse` do today.

- **Its limit:** at most one check between two host steps. The first check after a step happens at once.

**The host's step** tells each running plugin it has stepped (`Running.step` calls a new `_Process.stepped()`), which
wakes either thread if it was waiting for a step. Neither thread ever sleeps for a set time. Each waits on a
`threading.Condition` for a line, an attempt, a step or the end of the run.

### What a plugin sees

- **The newest drawing is never behind older ones.** It is checked at most one step after it is read (about 0.1 s in
  `leafpeek run`), plus the check itself, however many older drawings came before it.
- **A drawing that a newer one replaced before it was checked is dropped unchecked.** It is never shown and never
  refused. So "the last good drawing stays" now means the last good drawing that was checked. The plugin has already moved
  on from a dropped drawing, so showing it would only show something stale.
- The log line "drawing was refused", said once each time a plugin goes from an accepted drawing to a refused one, is
  unchanged. It is said only for drawings that were checked.
- `collect` messages keep their order and are all handled, as before.

### How much work, compared with today

Per flooding plugin and per host step: up to 1,000 lines and about 2 MB read and parsed, and one drawing checked. With
the largest drawings that is about 10 ms of parsing and 16 ms of checking on the Mac, about 26 ms per 100 ms step, close to
today's cap of a fifth of a core. With tiny lines, as in `tests/plugins/flood`, it is a few milliseconds per step. Plan
step 4 measures it before and after. If the large-drawing figure on the Mac is over 30 ms per step, the byte limit is
lowered until it is not, and the implement round says so.

### Why not other ways

- **Only remove the pause.** A flooding plugin would then hold the interpreter lock most of the time and slow the engine.
  That is what the pause was for.
- **Check on the host's step thread.** No new thread, but a large drawing (16 ms, more under load) would lengthen every
  step of the host, and a fault in a plugin's message would run on the thread the whole host depends on. The class's rule
  is that reading and writing have threads of their own "so that a plugin that does neither holds up nobody".
- **Keep a byte queue and parse later.** A stale drawing cannot be told from a `collect` without parsing it, so the
  parsing cost is the same. Only the newest attempt needs to be kept, so one box is enough.
- **Wait for the pipe to be readable** (`select` and the like). It does not work on pipes on Windows, and would need code
  in the platform layer. The reading thread blocks in `readline`, which works the same on the Mac and on Windows, as it does
  today.

## Rules this keeps

- **Game rules (design section 2):** untouched. This is only between the host and its own plugin programs. Nothing reads or
  writes the game's memory, files or network, or sends it input.
- **Platform layer:** not touched. Plain `threading` and the pipes that `platform.processes().start` already gives. No new
  dependency. So no person review is needed under design section 2.
- **No fixed sleeps:** the product code loses its only sleep on this path. Waits are on a condition variable that a line,
  an attempt, a step or the end of the run wakes. The tests wait on the host's steps and on state they can read. Each time
  limit is only a safety net that fails the test.
- **Mac and Windows:** the same code on both. The changed tests run on both (plan step 6).

## Capability changes

None. A player and a plugin author can do nothing new. The capability `host/manage-apps` ("A plugin whose drawing the host
refuses keeps its last good drawing and shows why") still holds. `capabilities.yaml` declares no change.

## Documents

- `docs/plugins.md` (Public-Plugin-API): "The host checks every drawing" becomes "the host checks the newest drawing". It
  also says that one replaced by a newer one before it was checked is dropped unchecked, and that the host takes a
  plugin's drawings at most once per step.
- `docs/design.md` section 12.5 (Design-Decision): a short paragraph with this decision, the reason in line 1600 reworded
  (the reading thread no longer sleeps; a `discard` still has its own thread so that a move retried on a Windows lock does
  not stop the host reading the plugin), and a dated line in the review history, since the decision came from the combined
  review.
- `docs/release-notes/upcoming/<this item's folder name>.md` (User-Visible). Under Fixed: a plugin's panel no longer lags
  behind under load. Under For plugin authors: only the newest of several quick drawings is checked and shown.

## Acceptance criteria

Each has the test that proves it. Tests named "new" are added by this item.

1. **No pause after a line.** `_read` has no `time.sleep`, and nothing on the reading or checking path waits for a set time.
   Test: new `test_no_pause_in_reading_plugin_output`, a syntax-tree check of the reading and checking methods in
   `plugins.py` for `sleep` calls and for `wait` with a number. The speed-up item's general check covers `tests/` only.
2. **A burst of stale drawings does not delay the newest.** A plugin writes 500 drawings and then a newest one in one
   write. The newest becomes the plugin's drawing, and fewer than the number of steps taken plus 2 drawings are checked,
   far below 501. The wait has a 5 s safety net. Today's code needs at least 10 s (501 lines × 20 ms) and checks all
   501, so it fails both. Test: new `test_a_burst_of_stale_drawings_does_not_delay_the_newest` (`tests/test_plugins.py`).
3. **Every refused case, from a running plugin.** For each case of `tests/ui_parts/refused.json`, a running plugin sends
   it, and the plugin's `shown_problem` becomes that case's refusal with its place. It never holds the case's marker, and
   the last good drawing stays. The test plugin writes only when its mode changes, so it does not answer every step.
   Test: restored `test_every_refused_case_from_a_running_plugin` (`tests/test_ui_parts_host.py`), next to the direct
   test, which stays.
4. **A flooding plugin is still held back, by steps.** With `tests/plugins/flood` running, over any run of steps the
   number of checks is at most the number of steps plus 1, and the lines read are at most `MOST_LINES` × (steps + 1).
   Test: `test_drawings_sent_without_a_pause_are_held_back`, rewritten to count against steps with no sleep.
5. **Collects are never dropped.** `draw`, `collect`, `draw` in one burst: the `collect` is handled once, and only the
   second drawing is checked. Test: new `test_a_collect_between_drawings_is_handled_and_only_the_newest_is_checked`. It
   feeds the lines to the reading code without a program, as `_taker` does today.
6. **Refusals are unchanged for drawings that are checked.** A too-long line, an unreadable line and a refused `draw` each
   set the same text as today, and the core's log says it once per change from accepted to refused. Tests: the existing
   `test_a_refused_drawing_keeps_the_last_good_one_and_says_why_once` and `test_every_refused_case_is_the_plugin_s_problem_never_quoting`,
   adjusted only for the new names.
7. **The threads end with the run.** After a run ends (turned off, crashed, shut down), its reading and checking threads
   end, also when the checking thread was waiting for a step that never comes. Test: the suite's own thread check
   (`tests/conftest.py`) over every plugin test, and new `test_a_run_s_threads_end_without_another_step`.
8. **The host's step is not slowed.** The existing step-time tests in `test_plugins.py` (misbehaving plugins, the loud
   plugin) pass unchanged.
9. **Whole suite.** `.venv/bin/pytest` passes on the Mac, and `tests/test_plugins.py` and `tests/test_ui_parts_host.py`
   pass on Windows. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` gives 0 errors.

## How this fits with the test speed-up item

The speed-up item (`docs/work/2026-12-15-make-the-test-suite-fast-*`, at plan) touches the same places:

- Its spec keeps `plugins.py:289` as "a deliberate brake on a plugin", and its plan step 6d replaces the "nothing happens"
  window at `test_plugins.py:210` (the `time.sleep(0.5)` in the flood test) with an ordering marker.
- It replaces the polling helpers in `test_plugins.py` and `test_ui_parts_host.py` with `tests/waiting.until`, and adds
  `tests/test_no_fixed_sleeps.py`, which fails on any `time.sleep` under `tests/`.

**Recommended order: this item merges first.** It is small, needs no person review, and fixes a test known to fail under
load. The speed-up item waits for the owner's review of pytest-xdist before its merge in any case. After this item, the
speed-up item:

- drops its row for `plugins.py:289`, which is gone, and its 6d entry for line 210, which this item has rewritten with no
  sleep and no "nothing happens" window;
- converts this item's new tests along with the rest. They wait only through the files' existing `until` and `_until`
  helpers, which it replaces anyway, and their stand-in programs never sleep, so its check passes on them.

**If the speed-up item merges first instead,** this item rebases onto it. Its new tests wait through `tests/waiting.until`
and must pass `tests/test_no_fixed_sleeps.py`. Line 289 and the flood test are changed here as described, whatever the
speed-up item did to them.

## Open questions

None blocking. The limits (1,000 lines, about 2 MB, one check per step) are set by measurement in plan step 4, inside the
rule above.
