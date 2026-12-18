# Implement round 1

Built on Windows, on branch `picture-rate`, from the plan and plan review round 2's six build instructions. The owner was playing
throughout: only the affected test files ran, and the page check ran alone, in a separate headless Chrome at below-normal priority.

## What changed

- **The page** (`leafpeek/tools/browser_share.html`):
  - `PACE_MS = 500` and `AGAIN_MS = 1000` at the top are the only places that set the pace, for both ways of sending.
  - The pictures are sent from a worker made from a `Blob` of `sendingWorker`, given the track's `MediaStreamTrackProcessor`
    stream and the page's origin (instruction 1: a Blob worker cannot resolve `/picture`, so it posts to
    `location.origin + "/picture"`; the share's rule sees the page's own Origin, and the share's only page rule is
    `frame-ancestors 'none'`, which does not touch workers).
  - The worker reads every frame Chrome gives and keeps only the newest, closing the one it replaces, any frame read while
    stopping, and the one held at the end (instruction 2). After a slow send it takes that newest frame.
  - It starts a picture at most every `PACE_MS`, and only after the last `POST` answered. It sends the last picture again after
    `AGAIN_MS` without a frame, as before.
  - Ending (instruction 3): Stop and the browser ending the share stop the track and tell the worker, which cancels its reader.
    Sharing again starts a new worker. A share that does not answer is told as before, and tried again at the pace. A worker
    that fails after it took the stream (an uncaught error, or one its loops catch, posted as `broken`) ends the sharing with
    "Sharing ended: …".
  - A browser without `MediaStreamTrackProcessor` or `Worker`, or one that cannot hand the stream over, sends from the page as
    before, at `PACE_MS` and `AGAIN_MS`.
  - `X-About` carries `worker`, `visible`, `frame_gap_ms`, `draw_ms` and `send_ms`. The status line shows about how many
    pictures a second were sent over the last 10 seconds.
  - The text "A picture is sent once a second" now says about two (instruction 5).
- **The share** (`leafpeek/tools/browser_share.py`): `ABOUT` keeps the new names; `worker` is a yes or no like `again`.
- **A slow reader (D5)**: `PushInput` takes `most_waiting` (default `MOST_WAITING`, 4, unchanged), and `SharedInput` gives 1.
- **Tools**:
  - `tools/check_share_page.py` runs the real page against the real `Share` on free ports of its own, never 8770 or 8772, in a
    separate Chrome (`--headless=new`, an empty profile in a temporary folder, below-normal priority). A made 2560 × 1440 video
    drawn 25 times a second from a worker stands in for `getDisplayMedia`. It stops only the Chrome it started (`taskkill /T` of
    its own process id on Windows, its own process group elsewhere) and removes its folder (instruction 6).
  - `tools/measure_picture_rate.py` reads a running share as a reader and prints the pace and the page's times. It writes
    nothing.
- **Documents**: `docs/displays.md`, design 5.5 and 8.4, `docs/compatibility.md`, the three capabilities' gaps, and a release
  note.

## Tests

Seen to fail first, then pass:

- `tests/test_engine.py`: pictures handed over wait four deep by default, and with `most_waiting=1` a newer picture replaces
  the one that waits.
- `tests/test_browser_share.py`:
  - the page's timings are kept, and `worker` is a yes or no;
  - a reader behind gets the newest picture;
  - a reader slower than the share reads the newest picture. This is through the real `Share` and `SharedInput`, with no clock
    and no sleep (instruction 4): the test waits on an event for each picture the input hands on, and asks for none meanwhile.
    It failed with four waiting.

Runs: `tests/test_browser_share.py` 119 passed; `tests/test_engine.py` 28 passed. The full suite waits until the owner stops
playing.

## The page check

`tools/check_share_page.py`, run twice after the fix below, all checks passed both times. Second run:

| Check | Measured |
|---|---|
| Worker, in front | 2.0 pictures a second, PNG median 68–71 ms |
| Worker, hidden behind a tab | 2.0 a second, PNG median 65 ms, `visible` hidden |
| Worker, shown again (where the old loop fell to 1 a second) | 2.0 a second, PNG median 68 ms |
| Never two sends at once | at most 1, throughout |
| Slow sends (each held 0.9 s) | 1.0 a second, one at a time |
| Share started again under the page | "not answering", at most a few tries in 3 s, then 2 a second again on the same stream |
| Stop | nothing after it, "Sharing stopped…" |
| Sharing again on the same page | 2.0 a second from the worker |
| The browser ends the share | nothing after it, "The browser stopped sharing…" |
| `PACE_MS` 1000 | 1.0 a second |
| Without `MediaStreamTrackProcessor` | the page's own loop, 2.0 a second, `worker` false |
| The worker fails after taking the stream | nothing sent, "Sharing ended: Uncaught Error: made to fail…" |

**A defect the check found.** The first run failed "share started again": the worker's message for a send that failed carried
its count as `failed`, which the page took as the worker failing, so the first unanswered send ended the sharing. The worker's
own failure is now posted as `broken`.

## Not done here

- The owner's share is unchanged. Starting browser-share again and reloading the page waits for the owner's word (the QA plan).
- `tools/measure_picture_rate.py` was tried for 10 s on the running old page: 1.01 pictures a second, `png_ms` median 1,074,
  no `worker` told. That is the baseline for QA.
