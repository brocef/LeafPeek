# Plan: the browser share sends whole pictures twice a second, from a worker

Built on Windows, on branch `picture-rate`. Revised after plan review round 1. Each Python step's tests are written first
and seen to fail. Only `tests/test_browser_share.py` and `tests/test_inputs.py` run while the owner plays.

1. **The page** (`leafpeek/tools/browser_share.html`, D1 to D4):
   - `PACE_MS = 500` and `AGAIN_MS = 1000` sit at the top of the script, with a comment saying they are the only places
     that set the pace.
   - The worker's code is a `Blob`, so that the page stays one file. It holds `oneFrame`'s drawing, the PNG encoding and
     the `POST`, with the timings of D4.
   - The page tries `new MediaStreamTrackProcessor({track}).readable` and posts it to the worker with the stream
     transferred.
   - If any of that is missing or throws, today's loop runs. That loop uses `PACE_MS` and `AGAIN_MS`, and sends
     `worker: false`.
   - The worker posts each answer's status line back to the page.
   - The browser's name and the page's `visibilityState` are sent to the worker at the start and on each
     `visibilitychange`.

2. **The share** (`leafpeek/tools/browser_share.py`): `ABOUT` gains `worker`, `visible`, `frame_gap_ms`, `draw_ms` and
   `send_ms`. Tests: the new names are kept, and unknown ones are still dropped (criterion 6).

3. **A slow reader** (criterion 5, D5). `PushInput.__init__` gains `most_waiting: int = MOST_WAITING`, and
   `SharedInput` passes 1. Tests:
   - Through the real `Share`: pictures 2 to 5 put, then `latest(after=1)` gives 5.
   - Through `SharedInput`: pictures put every 50 ms while the test's engine takes 200 ms a picture. Each picture read is
     newer than the one before, and none is older than 50 ms plus the 200 ms when it is read. Seen to fail with 4.
   - `PushInput()` still keeps 4.

4. **The check** (criteria 1 to 4): `tools/check_share_page.py`, started by hand.
   - It serves the real `browser_share.html`. One of the test helpers' made game pictures (`frame_with("level-41")`,
     doubled), never a kept one, plays as a video.
   - It starts a separate Chrome, `--headless=new`, with an empty profile in a temporary folder, at low priority, and
     stops it by its profile afterwards.
   - The made video stands in for `getDisplayMedia` through a small script it injects, so no screen is ever captured.
   - It runs the page in front, hidden behind a second tab, and shown again. It runs that once with the worker, once with
     `PACE_MS` 1000, and once with `MediaStreamTrackProcessor` taken away.
   - It prints pictures a second, `png_ms`, and whether starts and answers alternated.
   - It writes nothing outside its temporary folder.

5. **Reading the live share's timings**: `tools/measure_picture_rate.py`, started by hand. It reads `/latest` as a reader
   for a given time and prints pictures a second, the gaps and the timings of D4. It writes nothing, and is for QA.

6. **Documents** (criterion 8):
   - `docs/displays.md`;
   - design 5.5;
   - the gaps of `tools/browser-share`, `helpers/gain-messages` and `plugins/progression-tracker`;
   - `docs/compatibility.md`;
   - a release note.

7. **Checks.** `leafpeek check-rules leafpeek/`, `tcw validate`, `tests/test_browser_share.py` and `tests/test_inputs.py`.
   The full suite runs once the owner stops playing. Then implement round 1, push, and tell the orchestrator.
