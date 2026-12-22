# Plan: the browser share sends the next picture when a reader has taken the last one

Written on the Mac, branch `faster-share`, 2026-12-21, from the spec as revised after review round 1. "Criterion N" is the
spec's acceptance criterion N; "D", "M" and "W" are its design, measurement and Windows steps.

## Rules for every step

- Each step's new tests are written first and seen failing, then the code. After each step,
  `tests/test_browser_share.py`, `tests/test_engine.py` and the step's other named test files pass.
- No test waits a fixed time. Each waits on an event (a wrapped method that sets an `Event`, a thread's end, the share's
  count of questions) with a time limit only to fail, through `until` and `within` in `tests/test_browser_share.py`.
- Nothing changes under `leafpeek/platform/`, and no dependency is added: none is needed. If one turns out to be, it goes in
  a commit of its own and the implement round says so first.
- PushInput's tests live in `tests/test_engine.py` (beside `test_with_one_waiting_a_newer_picture_replaces_the_one_that_waits`).
  The spec names `tests/test_inputs.py`, which does not exist; no new file is made for it.
- Heavy runs (`tools/check_share_page.py`, M1) happen only when the orchestrator says the Mac is quiet (step 6).

## Steps

1. **The share answers a picture when a reader takes it (D1, D3, D5; criteria 1 to 6).**
   - `leafpeek/tools/browser_share.py`:
     - `UNTAKEN = 1.0` beside `FRESH`. `Share` keeps `taken` (only grows) and a stopping mark, both under `_changed`.
     - `after(number, wait, take=True)`: in the locked step that picks the fresh tuple, a taking call sets
       `taken = max(taken, given number)` and notifies. A 204 (nothing fresh) sets nothing.
     - `Share.held(n)`: waits on `_changed` until `taken >= n`, `UNTAKEN` has passed since n arrived, or stopping.
       `do_POST` calls `put`, then `held`, then answers 204 with `X-Holds: taken`. All HTTP writes stay outside the lock.
     - `do_GET` reads `watch=1` and passes `take=False`. `stop` sets the mark and `notify_all` before `shutdown`.
     - The share's own line (`_run`, `share.after(0, 0)`) passes `take=False`.
     - `latest(address, after, timeout, watch=False)` adds `&watch=1`.
   - `tools/measure_picture_rate.py` watches unless given `--take`. `leafpeek/tools/browser_check.py` (`_from_share`) calls
     `latest(..., watch=True)`.
   - New tests in `tests/test_browser_share.py`, through the real `Share` over HTTP, each POST from its own thread:
     - criterion 1: the POST is unanswered until a reader is given it, or a later picture; 204 with `X-Holds: taken`;
     - criterion 2: the three races, using `Share.after` directly to set the order exactly;
     - criterion 3: `UNTAKEN` small answers; a long one keeps the answer back while a watcher is answered;
     - criterion 4: `watch=1` and `Share.after(0, 0, take=False)` leave the POST held; `latest(..., watch=True)` sends it;
     - criterion 5: two taking readers; criterion 6: `stop` with a POST held, its thread ended within the limit.
   - "Unanswered" is shown without a fixed wait: the test first makes a later event happen that would have answered it
     (a watcher given the picture, a second POST arriving) and then checks the first POST's thread is still waiting.
   - Existing tests that change, and why (spec S4):
     - an `autouse` fixture in `tests/test_browser_share.py` sets `UNTAKEN = 0`, so every POST already there (the `post`
       helper, `:73`) is answered at once, as today. The new tests set their own `UNTAKEN`;
     - the wrappers of `share.after` gain `take=True` and pass it on: `readers` (`:106`), the one at `:217`, and
       `tests/test_browser_check.py:169`;
     - `tests/test_browser_check.py`'s shared check still passes with `watch`.

2. **`SharedInput` asks again once the engine took what it handed on (D4; criteria 7 and 8).**
   - `leafpeek/engine/inputs.py`, `PushInput`:
     - its queue holds each picture's number. `submit` returns that number, or None when it kept nothing.
     - `next` sets `used` under a `threading.Condition` and notifies.
     - `wait_used(n, seconds) -> bool` waits until `used >= n`, closed, or `seconds` (no polling).
     - `close()` sets the closed mark and notifies; `open()` clears it. `next` itself is unchanged.
   - `leafpeek/tools/browser_share.py`, `SharedInput`:
     - after a `submit` that returned n, `_follow` calls `self._frames.wait_used(n, LOST)`; none after None or a raise;
     - `open` also opens its `PushInput`, and `close` also closes it.
   - Tests:
     - in `tests/test_engine.py`: `submit`'s return, `used` after `next`, `wait_used` ended by a take, by `close` and by
       its limit, `open` after `close`;
     - in `tests/test_browser_share.py` (criterion 7): wrap the input's `wait_used` to set an `Event` when it is entered,
       as `readers` does for questions. Once entered, the share has had one question; the test calls `next` and waits for
       the second. Also: `close` ends the wait (the thread ends), `Engine.stop` does through it, and a picture that cannot
       be read starts no wait.
   - Criterion 8: every other `PushInput` test in `tests/test_engine.py`, `tests/test_host_process.py` and `tests/test_run.py`
     passes unchanged.

3. **The page (D2, B3; criteria 10 to 15).**
   - `leafpeek/tools/browser_share.html`:
     - `PACE_MS` goes; `MOST_PER_SECOND = 4` is the one place for the ceiling. `?most=N` (whole number 1 to 4) lowers it.
     - The worker and the page-thread loop start the next picture when the answer comes, no sooner than
       `1000 / most` ms after the last start. Without `X-Holds: taken` on the answer, no sooner than 500 ms after it.
     - `AGAIN_MS` counts from the start of the last send in both. The fallback's frame wait (`:203`) is shortened by the
       time since that start.
     - The worker and the page are given `most` in place of `pace`.
   - `tools/check_share_page.py`:
     - a simulated reader thread asks through `browser_share.latest` over HTTP (taking, as `SharedInput` does) and waits
       `--reader-ms` (default 150) before asking again. That wait stands in for the engine's reading: it is the workload
       being measured, not a wait for an event.
     - `page_with` changes `MOST_PER_SECOND` as it changed `PACE_MS`. A new `goto` order opens `/?most=2`.
     - Settling uses an `Event` set on the next arrival instead of the fixed `time.sleep`s, in every case this step touches.
     - New cases, each printed with pass or FAIL: criterion 10 (in front, hidden, shown again; `MOST_PER_SECOND` 10),
       criterion 11 (no reader, changing and still; `?most=2`), criterion 12 (arrivals against takes; never two at once),
       criterion 13, criterion 14 (`Watched(holds=False)`, a stand-in POST handler that puts and answers 204 at once with
       no `X-Holds`; and `git show main:leafpeek/tools/browser_share.html` served by the new share), criterion 15
       (the no-processor page, no reader and `?most=2`).
     - The old `PACE_MS 1000` and "slow sends" cases are replaced by these. The restart, Stop, still-window, resize,
       failing-once and failing-worker cases stay, with the reader running and their limits unchanged.
     - M2: at each case's start and end, the processor time of every process whose command line holds this check's own
       profile folder, from `ps -A -o pid,time,command` on a Mac and `Get-CimInstance Win32_Process` (user plus kernel
       time) on Windows. It asks about no other process.
   - Done when: the Python tests still pass (the page has none of its own) and the check runs (step 6).

4. **Timings (D6, D7; criterion 9).**
   - `leafpeek/tools/browser_share.html`: `made_ms` (frame given to start of its POST) in `X-About`, from worker and page.
   - `leafpeek/tools/browser_share.py`:
     - `ABOUT` gains `made_ms` and `upload_ms`. `do_POST` measures `upload_ms` from its start to the end of `rfile.read`.
       The spec says "from the request line"; the headers' read is the difference, under a millisecond.
     - `after` also returns when the picture arrived; `do_GET` adds `X-Held-Ms` and `X-Waited-Ms` (whole numbers).
       `latest` returns them in `about` as `held_ms` and `waited_ms`.
     - `SharedInput` keeps, for the last minute, each picture's `made_ms`, `upload_ms`, held, trip, unpacking and the wait
       in `wait_used`. `timing_line(records, seconds)` makes the minute line (taken a second; median and 90th percentile
       of age and of each part, D6).
     - `Share` counts pictures taken and bytes given in 200 answers. `_ten_second_line(...)` gives D7's line, which
       `_run` prints.
   - `leafpeek/tools/browser_app.py`: with `LEAFPEEK_DEVELOPMENT=1`, its loop prints `timing_line` once a minute.
   - Tests in `tests/test_browser_share.py`: criterion 9 over HTTP; `timing_line` and `_ten_second_line` on made records;
     one picture read by `SharedInput` from the real share has every part, none below 0.

5. **`leafpeek run --rate` and M4's collection task (A8).**
   - `leafpeek/tools/run.py`: `--rate` (number, default 4). Outside 1 to 10 it prints one line and starts nothing.
     `play(..., rate=4)` builds `LocalCapture(rate=rate)`.
   - `tests/test_run.py`: a new test that `--rate 8` reaches `LocalCapture` and `--rate 11` is one line. The three tests
     that replace `run.LocalCapture` with `PushInput` (`:201`, `:345`, `:372`) use a stand-in that takes `rate`.
   - `tasks/faster-share-eight.yaml`: `kind: recording`, `platform: any`, `amount: 1`, `seconds: 180`, `work:` this
     item. Steps: start `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay --rate 8` (on Windows as
     `docs/recordings.md` says); kill monsters for a minute; open a shop and move the pointer over its rows; change map once.

6. **M1, and the check on the Mac.**
   - `tools/measure_fewer_pictures.py RECORDING...`: reads each recording through the engine at every picture, one in 2
     (both starts) and one in 4 (four starts), averaged over starts. It prints the measures of M1 and writes nothing.
     Browser-like pictures through `tests/chrome_like.py`, as `tools/measure_tolerant_reading.py` imports it. It reads
     no player's name out, and prints only counts and item names.
   - Implement stops here and reports "ready for M1 and the check". The orchestrator checks the Mac is quiet and answers.
   - Then implement runs, at low priority, with the worktree on `PYTHONPATH` and the main tree's Python:
     - M1 over the 11 recordings of the spec;
     - `tools/check_share_page.py` once, as a first try on a Mac (the tool says "untried" there). Chrome is at
       `/Applications/Google Chrome.app`. A Mac pass shows the check works; criteria 10 to 15 count only from W1 and W2.
       If it cannot run on the Mac, the round says why and W1 and W2 alone stand.

7. **Texts and documents (D8; criteria 17 and 18)**, as the Documentation Sync block says. The rate measured at home
   is written in step 9, once it is known; this step writes everything else.

8. **Hand over to the Windows session.** Implement commits, writes implement round 1 with every printout so far, and stops.
   The orchestrator passes the spec's "Steps for the Windows session" to the Windows session:
   - W1 and W2 (game closed), any time;
   - W3 to W5 when the owner says the game is open and plays; W6 (the collection task) whenever the owner chooses.

9. **Apply the measurements (D9; criterion 16)**, in a second implement round, once the orchestrator brings the printouts:
   - put W1 to W5 and M1 in the round, in full; judge criteria 10 to 15 from W1 and W2;
   - choose the ceiling by D9's two rules and write which rule decided it;
   - if not 4, set `MOST_PER_SECOND`, `?most`'s top, and the check's expected rates to the new ceiling;
   - write the measured rate into the places of step 7, and the reason into design 5.5's dated line.
   - When W6's recording arrives (after review is fine): check its frames are about 0.125 s apart (the engine may not
     keep 8 a second), run M1 on it at 8, 4 and 2, and add the printout to the item as a comment through the orchestrator.

## Documentation Sync

Evaluated against every entry; each that fires is done in step 7 (rate figures in step 9):

- `docs/displays.md` [Public-Display-API]: `:229-235` gets the new pace, `?most`, `watch=1` for programs that only look,
  `X-Holds`, and the timing headers.
- `docs/design.md` [Design-Decision]: 5.5 "A browser's pace" (`:536-544`) and `:1536`; `PushInput.submit`'s return and
  `close` at `:515` and `:1861`. A dated line for review round 1's decisions.
- `docs/compatibility.md` [Compatibility]: `:210`'s rate. No row's support changes.
- `README.md` [Public-CLI-API]: the `leafpeek run` row of "Commands" (`:289`) names `--rate`.
- `README.md` and `examples/` [Public-Engine-API]: `PushInput` is exported and gains `submit`'s number, `used`,
  `wait_used` and `close`. The README's "Using LeafPeek from Python" names none of them, and no example uses them,
  so neither changes; checked, not assumed.
- `docs/recordings.md` [Recordings]: one line where `leafpeek run`'s recording is described: `--rate` sets its pace.
- Capabilities [criterion 18]: `tools/browser-share` (line 10), `plugins/progression-tracker` (line 12),
  `helpers/gain-messages` (lines 53-54), through the `capabilities-create` skill; `capabilities.yaml` already lists them.
- `docs/release-notes/upcoming/2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second.md`
  [User-Visible], under `## Changed`: the share keeps up with LeafPeek, up to 4 a second; about 1 a second when nothing
  reads; `?most=2` for the old pace. Under `## New`: `leafpeek run --rate`.
- `leafpeek/tools/browser_share.html:15`: D8's sentence.
- Not fired: `docs/plugins.md`, `examples/web_page.py`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/game-data.md`, `docs/items.md`.
- Done when `grep -rniE "about (two pictures|twice) a second" docs/*.md docs/capabilities leafpeek` prints nothing and the
  gain-messages capability (whose words break across lines) is read by eye.
- Not edited here: the server item's spec. The spec's "What the server spec should change" is passed to the orchestrator.

## Checks before each report

- `tests/test_browser_share.py`, `tests/test_engine.py`, `tests/test_browser_check.py`, `tests/test_run.py`,
  `tests/test_host_process.py`, through the main tree's `pytest` from the worktree. The orchestrator runs the full suite.
- `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/`, and `tcw validate`.

## Verification the tests cannot give

- The page's behaviour in a real Chrome (criteria 10 to 15): `tools/check_share_page.py`, W1 and W2 on Windows; a first
  Mac run in step 6.
- Cost on the player's PC and the delay (D9): W3 to W5, with the owner playing; the owner says whether the game stuttered.
- Whether 4 a second helps the readers: M1 on the Mac; above 4 (M4), from W6's recording.
- The owner's QA plan (the item's newest comment), after implement and review.
