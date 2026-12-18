# Plan: the browser share sends the message area often enough that no gain message is missed

Built on Windows, on branch `picture-rate`. Each Python step's tests are written first and seen to fail. Only the affected
test files run while the owner plays: `tests/test_browser_share.py`, `tests/test_engine*.py` (those on observations),
`tests/test_gains.py`, `tests/test_inputs.py`, and `tests/test_gain_messages.py`.

1. **Measure the page first (D2).** Add timing to `X-About`:
   - `visible` (`document.visibilityState`);
   - `frame_gap_ms`, the time since the last frame Chrome gave;
   - `draw_ms` and `png_ms`.

   The owner's next ordinary reload of the share page then shows, through a reader, whether frames keep coming four
   times a second in the background. That reading happens in step 6, not as a second share. The share already keeps
   these fields (`ABOUT`), which gain the new names.

2. **The share (D3, D4)** in `leafpeek/tools/browser_share.py`:
   - `Share` keeps one numbered sequence of pictures, each whole or area with its rectangle and size, and the rectangle
     last asked for with its time.
   - `POST /picture` answers 200 with `{"area": ..., "size": ...}` while a rectangle was asked for in the last 5 s, and
     204 otherwise.
   - `POST /area` takes a PNG with the same checks as `/picture` (origin, host, length, PNG signature, `LARGEST`). An
     `X-About` without a valid rectangle and size inside `LARGEST` is refused with 400.
   - `GET /latest` reads `area` and `size` from its query (four and two whole numbers, or nothing) and answers with
     `X-Kind`, `X-Area` and `X-Size`. The oldest whole picture after N goes first.
   - Peers on the home network may ask with `area` too, since they are readers. They may not post.

   Tests in `tests/test_browser_share.py`, through the real `Share`:
   - each answer, the order of D4, and refusals;
   - a page that ignores the answer, sending whole pictures only, still works (criterion 6).

3. **The reader's input** (`SharedInput`, `latest()`):
   - It asks with the rectangle and size the engine last read the gain area at. The engine sets them on the input through
     a small method, `want_area(rect, size)`, called after each whole picture.
   - It hands area pictures on as `Observation(..., area=rect, size=size)`.
   - `PushInput.submit` gains `area` and `size`, keyword-only and None by default.
   - `Observation` gains `area: tuple[int, int, int, int] | None = None` and `size: tuple[int, int] | None = None`, so
     every other input is unchanged.

4. **The engine (D5)** in `leafpeek/engine/loop.py`:
   - When `seen.area` is set, it checks it against the last whole picture's size and `gain_lines` `ReadArea`.
   - If they match, it reads the area with the gain extension alone, through a new `analysis.read_area(pixels,
     extension, area, browser, font_set)`. That halves by the area's scale as `analyse` does, and sets `from_browser()`
     and `font_set()`.
   - Only `gain_lines` and `gain_unread` are passed to `GameState` and the helpers, through the path that whole pictures
     take for those two names.
   - `picture_time`, `state.areas()`, the kept picture and the reading rate are left alone.
   - If they do not match, the area picture is dropped, and the engine logs that once a minute at most.

   Tests:
   - an area cut from a made whole picture reads the same lines as the whole picture (criteria 2 and 4);
   - status values keep their age (criterion 4);
   - a wrong size or rectangle is dropped (criterion 4);
   - a helper test with area pictures between whole ones 1 s apart (criterion 5).

5. **The page (D2, D6)** in `leafpeek/tools/browser_share.html`:
   - The loop moves into a worker, made from a `Blob` of its code so that the page stays one file. The page transfers
     `new MediaStreamTrackProcessor({track}).readable` to it.
   - The worker reads frames. Every 1,000 ms it draws and sends the whole picture, as now. Every 250 ms, while the share
     has given a rectangle for frames of this size, it draws only that rectangle of the frame into an sRGB canvas of its
     size and posts it to `/area`.
   - It keeps the last whole picture's answer for the rectangle.
   - It posts its counts back to the page, which shows "N pictures and M message-area pictures a second" in its line.
   - Without a worker `MediaStreamTrackProcessor` or transferable streams, today's loop runs unchanged.
   - Checked by hand: in a separate headless Chrome with its own empty profile, a made canvas video is shared through
     `captureStream` in place of `getDisplayMedia`. A small test copy of the page's worker code is used for this, never
     the owner's screen.
   - Then an area picture is compared with the same rectangle of a whole picture of the same frame (criterion 2), and the
     rates are noted.

6. **Measure with the owner's ordinary share.** After the orchestrator restarts LeafPeek on main with this change (during
   QA, not now), a reader reads the share's `X-About` for a minute and writes the rates.

   The tool `tools/measure_picture_rate.py` reads `/latest` as any reader does and prints rates and gaps. It writes
   nothing. It also holds the recordings' measurement of criterion 7, from this spec's scratch scripts, and runs at
   lower priority.

7. **Documents** (criterion 8):
   - `docs/displays.md`, for the share's answer, `/area` and the new `X-About` fields;
   - design 5.5 and 8.4;
   - the gaps of `tools/browser-share`, `helpers/gain-messages` and `plugins/progression-tracker`;
   - `docs/compatibility.md`;
   - a release note.

8. **Checks.** `leafpeek check-rules leafpeek/`, `tcw validate`, and the affected test files one at a time. The full suite
   runs when the owner stops playing. Then implement round 1, push, and tell the orchestrator.
