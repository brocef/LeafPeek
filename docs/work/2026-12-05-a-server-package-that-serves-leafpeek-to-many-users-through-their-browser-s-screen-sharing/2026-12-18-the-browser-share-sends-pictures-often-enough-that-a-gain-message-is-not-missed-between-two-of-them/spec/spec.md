# Spec: the browser share sends whole pictures twice a second, from a worker

Written on Windows, on branch `picture-rate`. Revised after plan review round 1 (comments 20261218T164023Z and
20261218T164058Z).
- Every measurement below was made on kept or recorded pictures, or in a separate headless Chrome 159 with an empty
  profile and made video. Each ran at idle or low priority while the owner played, and none used a second share of the
  game.
- Area pictures (the message area alone, more often) are no longer built here. Their design and numbers are kept at the
  end, for a later item.

## Capability changes

- **Changed: `tools/browser-share`.** The share page sends a whole picture about twice a second instead of about once,
  encoding it in a worker, and tells its timings in `X-About`.
- **Changed: `helpers/gain-messages` and `plugins/progression-tracker`.** Their gap "about one picture a second, so a
  message can come and go between two pictures" becomes two pictures a second, with what that was measured to tell.

## What was measured

### 1. How long a message stays readable

**From the Windows recordings.** 11 native recordings (`auto-*`, 905 pictures, 4 a second, Windows letters). A line was
followed from the picture where it first appears, at bracket strength 0.9 or more, for as long as it can still be told
apart. This gave 14 lines, a small sample.

| Age (s) | 0 | 0.25 | 0.5 | 0.75 | 1.0 | 1.25 | 1.5 | 1.75 | 2.0 | 2.25 |
|---|---|---|---|---|---|---|---|---|---|---|
| Median strength | 0.96 | 0.87 | 0.80 | 0.71 | 0.64 | 0.60 | 0.58 | 0.53 | 0.53 | 0.47 |
| 10th percentile | 0.93 | 0.84 | 0.76 | 0.67 | 0.60 | 0.52 | 0.44 | 0.37 | 0.35 | 0.30 |
| Share at 0.45 or more | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 0.58 | 0.58 | 0.50 |

- Every line stays at 0.45 or more for 1.25 s.
- Every line stays at 0.6 or more for about 1.0 s. From a browser's pictures, most lines below 0.6 go unread (gain
  messages item: 262 of the 336 unread lines were fainter than 0.6).

**From the 240 shared pictures.** 30 lines were followed 1.1 s apart. Their median strength is 0.94 when first seen, then
0.83 a picture later, then 0.77. A message's age when first seen is unknown there, so these only agree with the native
curve, not refine it.

**So a picture every 0.25 s sees each message about 4 times while it can be read, and every 0.5 s about twice.** Every
1.1 s it is seen once or not at all, which is what the owner's test found.

**What the `gains` helper then tells.** The same 11 recordings, with the message area made browser-like (`browser_like`,
smooth, then halved) and read as from a browser. The helper was run over every picture, and over one picture in 2, 4 and
5, averaged over each offset:

| One picture every | 0.25 s | 0.5 s | 1.0 s | 1.25 s |
|---|---|---|---|---|
| EXP told (status bar rose 630) | 630 | 630 | 583 | 542 |
| EXP messages told | 10.0 | 10.0 | 9.2 | 8.6 |
| Mesos told | 496 in 7 messages | the same | the same | the same |
| Items told | 3 | 3 | 3 | 3 |

There are few messages in these recordings, so this shows the direction rather than a rate. Two pictures a second already
tell all of them, which this item builds. Four would give a margin, if the owner's share shows that it is needed (the later
item at the end).

### 2. Why a picture takes 1.1 seconds: the page's main thread

The live share (task b9ip78hw6, read as any reader reads it, nothing changed) still reports `png_ms` 1,062 to 1,080 for
each whole picture, 1.07 to 1.09 s apart. The 240 kept pictures say 1,088 to 1,127.

The same pictures were encoded in a separate headless Chrome 159 (same version, its own profile, low priority):

| Step, whole picture 2560 × 1440 | Time | Size |
|---|---|---|
| PNG, on the page, software canvas | 107–110 ms | 6.8 MB |
| PNG, in a worker | 99 ms | 6.8 MB |
| PNG from an I420 `VideoFrame`, drawn as the share page draws it, GPU allowed | 126 ms (draw 1 ms) | |
| The same with `willReadFrequently` | 98 ms (draw 7 ms) | |
| Raw RGBA + `CompressionStream("deflate-raw")` | 212 ms | 9.0 MB |
| Raw RGB + deflate-raw | 161 ms (+9 ms packing) | 8.3 MB |
| WebP at quality 1 | 439 ms | 4.2 MB, every byte equal after decoding (lossless) |
| `getImageData`, whole | 4 ms | |
| **PNG of the message area alone, 600 × 164** | **3 ms**, in a worker too | 200 KB |

Two pictures 1.1 s apart differ in 155 of the 920 tiles of 64 × 64. Finding them takes 8 ms.

**The cause, tested.** Plan review round 1 suggested an explanation: on the page's main thread, Chrome starts
`convertToBlob` only when the page is idle, and forces it after about a second, while in a worker it encodes at once.

It was tested in the separate headless Chrome:
- A made video: a canvas drawn 25 times a second by a worker, with a kept picture and a moving square, shared through
  `captureStream`.
- The share page's loop was run in two versions: on the page's main thread, and in a dedicated worker with the
  `MediaStreamTrackProcessor` stream handed to it. Each read frames as Chrome gives them and encoded one whole picture
  every 500 ms, never two at once.
- Each version ran with the page in front, with the page hidden behind a second tab (`visibilityState` "hidden"), and
  with the page shown again after that tab closed. That makes six cycles, 3 s each.

| Page state | Frames given a second | Main thread: `png_ms`, pictures a second | Worker: `png_ms`, pictures a second |
|---|---|---|---|
| In front, first time | 22.8 | 117–176, 2 | 110–138, 2 |
| Hidden, six cycles | 23.0–24.0 | 125–153, 2 | 109–122, 2 |
| Shown again, six cycles | 24.0–24.7 | **1,101–1,126**, 1 | 110–127, 2 |

- **Frames keep coming.** Chrome gives frames 21 to 25 times a second in every state, hidden too. The pace is not set by
  the video.
- **The page's main thread can wait about a second before it encodes.** It did so in every "shown again" cycle (six of
  six), and in one of two longer runs that ended that way. It gives the share's own 1.1 s: about 1 s of waiting, then
  about 0.1 s of encoding.
- **The worker never waits.** It encoded in 109 to 138 ms in every state.

When the real page behind the game enters this state is not known, as a headless page cannot be placed behind a game.
The owner's share reports it every time.

Other forms were measured and are not needed:
- WebP is 4 × slower than PNG.
- Raw pixels with deflate are 2 × slower and larger.
- Sending only changed tiles: 17 % of tiles change in 1.1 s, and the reader would need the last picture.

### 3. What two whole pictures a second cost

| Where | Today, about 1 a second | Twice a second |
|---|---|---|
| Player's PC: encoding, in the worker | about 0.1 s a second (plus about 1 s of waiting, which costs nothing) | about 0.22–0.25 s of one of 16 cores a second |
| Home network | 3.8–6.8 MB a second, by map | 7.6–13.6 MB a second, 61–109 Mbit/s |
| The Mac that reads (orchestrator's measurement: 31 ms unpacking, 62 ms the engine's step, inventory open) | about 0.09 s a second | about 0.19 s of one core a second |
| This PC as a reader (62.5 ms unpacking, 85.7 ms analysing, 30 kept pictures) | about 0.15 s a second | about 0.3 s a second |

**Wi-Fi.** The owner's network carried 5.7 MB in 0.14 s, about 40 MB a second, in the two-computer test. 13.6 MB a second
is a third of that. On a slower network a picture takes longer to send, and since the page never starts a picture before
the last was sent, the pace falls on its own rather than queueing.

**A slow reader.**
- The share keeps only the newest picture, and `GET /latest?after=N` gives the newest one after N, so a reader that falls
  behind skips pictures.
- But `SharedInput` hands pictures to a `PushInput`, which keeps up to 4 waiting (`MOST_WAITING`), first in first out,
  and drops the oldest only when full. An engine slower than the pace would therefore read pictures up to 4 behind, 2 s
  at two a second. It would not fall further, but it would be late. D5 changes that for the share.

**Against area pictures.**
- Area pictures would cost the PC about 0.01 s a second and the reader about 0.016 s, against 0.25 s and 0.19–0.3 s here.
  They would need a new kind of picture, and changes in the share, the input, the engine and the helpers.
- Two whole pictures a second need none of that, give every reader fresher values, and measured as telling everything
  (section 1).
- So whole pictures twice a second are built now. Area pictures wait until the owner's share shows that messages are
  still missed or the cost is too high, or until the internet needs them.

### 4. What more pictures change in the `gains` helper

The helper is built for 4 pictures a second, as native capture takes them (`inputs.RATE`). Its fade limits are rates per
second (`FASTEST`, `USUAL`, `SLOWEST`), so `_moved` works out how far the lines moved from the time between pictures, and
needs no change.

With pictures 0.25 s apart, a line moves at most one place between two pictures in almost every case. That makes a new
line that repeats the one above it (two "+18" in a row) easier to tell, not harder. The rule that a drawn item is believed
at once (round 1, D6) stays. More pictures only add readings of the same line, which the helper already tells once
(`test_a_drawn_item_seen_in_two_pictures_as_one_line_is_told_once`).

## Decisions

- **D1. Whole pictures twice a second.**
  - The pace lives in one place in the page: `PACE_MS = 500` for a changed picture, and `AGAIN_MS = 1000` for sending
    the last picture again while the game does not change, as now.
  - Lowering `PACE_MS` back to 1000 gives today's pace.
- **D2. The loop moves into a dedicated worker.**
  - The page hands the `MediaStreamTrackProcessor` stream of the shared track to a worker, made from a `Blob` of code
    in the same file. The worker reads frames as Chrome gives them, takes one when `PACE_MS` has passed since the last
    began (`performance.now`, not timers), draws it into an `OffscreenCanvas` in sRGB, and encodes it as PNG.
  - It posts the picture to `/picture` itself, and starts the next only after that answer, so it never starts one before
    the last was sent.
  - When no frame comes for `AGAIN_MS`, it sends the last picture again with `again`, as the page does now. That one
    wait uses a worker timer.
  - The page keeps the buttons, the status line, and the end of sharing.
- **D3. Today's loop stays for browsers without these features.** That covers a browser with no
  `MediaStreamTrackProcessor`, or one that cannot hand its stream to a worker. That loop also uses `PACE_MS` and
  `AGAIN_MS`, so the pace is said once.
- **D4. Timings in `X-About`.** With each picture the page tells:
  - `worker` (true or false);
  - `visible` (`document.visibilityState`, as the page last saw it);
  - `frame_gap_ms`, the time from the frame taken to the one before it was given;
  - `draw_ms`, `png_ms` and `send_ms` (the last picture's send).

  The share keeps these names (`ABOUT`), each cut to 200 characters as now. `tools/measure_picture_rate.py` reads them
  as any reader does.
- **D5. A slow reader reads the newest picture.** `PushInput` takes `most_waiting` (default `MOST_WAITING`, 4, as now
  for every other program), and `SharedInput` gives 1. A picture that arrives while one waits replaces it. So an engine
  slower than the pace reads fewer pictures, each the newest at the time, never more than one picture behind.
- **D6. Nothing else changes.** The share's server, the engine, the helpers and the readers stay as they are.

## Acceptance criteria

1. In the separate headless Chrome with made video (`tools/check_share_page.py`, by hand, on a made picture, never the
   owner's screen), the new page reaches 1.8 or more pictures a second with `png_ms` under 300 in each state of the
   table above. That includes the "shown again" state, where the main-thread loop falls to 1 a second. The implement
   round reports it.
2. With `PACE_MS` set to 1000, the same check gives about 1 a second. The pace is set in that one place.
3. The page never starts a picture before the last one's `POST` has answered: in the check, the starts and answers
   alternate.
4. Without `MediaStreamTrackProcessor` in the check, today's loop runs and pictures still arrive.
5. A slow reader (tests in `tests/test_browser_share.py`, through the real `Share` and `SharedInput`):
   - a reader that asks after picture 1 while pictures 2 to 5 have come gets picture 5;
   - an engine that takes longer than the share's pace reads fewer pictures, each newer than the last, and none older
     than one pace plus its own reading time when it reads it;
   - with the default, every other `PushInput` still keeps 4 (`tests/test_inputs.py`).
6. The share keeps the new `X-About` names, and drops unknown ones as now.
7. QA: on the owner's share behind the game, pictures arrive 1.8 or more times a second (median over a minute), with
   `worker` true. The Progression Tracker's mesos and items count the pickups the owner sees.
8. The documents are updated:
   - `docs/displays.md`, for the share's pace and the `X-About` fields;
   - design 5.5;
   - the three capabilities' gaps;
   - `docs/compatibility.md`'s note that messages can come and go between two pictures;
   - a release note under "Changed".

## Constraints

- No full suite, and no measuring that slows the game while the owner plays.
- Pictures stay lossless after Chrome's own video step: PNG of the frame as today.

## QA plan, for the owner

This waits for the owner's word, because it stops the sharing for a moment.

1. browser-share must be started again so that it serves the new page. The orchestrator or the Windows agent does that
   when the owner says it is a good moment.
2. Reload the share page (http://127.0.0.1:8772), press the button and share the game's window again, then play with the
   game in front.
3. After a minute, the share page's line should say it sends about 2 pictures a second.
4. Kill monsters for a few minutes. The Progression Tracker's mesos and items should count every pickup you see. Compare a
   few by eye.

The orchestrator checks the reader's side: the pictures' timings (`tools/measure_picture_rate.py`) and the EXP told
against the status bar's rise.

## For a later item: area pictures

If two whole pictures a second still miss messages, or cost too much, or for the internet, send the message area alone
more often. These are the measurements and the design, kept for that item.

### What area pictures would cost

**On the player's PC:**
- 4 area pictures a second: about 12 ms of encoding, plus drawing the area from the frame, a few ms each, in the
  page's worker. That is under 3 % of one of 16 cores. The whole picture stays about once a second, as now.
- On the home network: about 0.8 MB a second more, beside the 6.8 MB a second of whole pictures now.

**On the computer that reads** (this PC, idle priority, 30 kept pictures):
- A whole picture costs 62.5 ms to decode and 85.7 ms to analyse with every reader. The Mac's 160 ms with a full
  inventory is of this kind, and it stays about once a second.
- A message area costs 1.3 ms to decode (182 KB) and 2.6 ms to read with the gain reader. Four a second add about 16 ms
  a second.

### Over the internet

- A whole picture is 6.8 MB. Once a second that is far beyond a home's upload over the internet.
- A message area is 180 to 200 KB. Four a second is about 6 Mbit/s, still a lot for many uploads.
- The same design serves the internet if:
  - area pictures say where they come from (the rectangle and the picture's size), so that a server page can send them
    alone and whole pictures only rarely;
  - a later page can halve the area itself first, 2 × 2 as the engine does, a quarter of the size.

  This item keeps both open. It does not build them.

Design:

- **The message area 4 times a second**, the gain reader's rectangle (600 × 164 at the 2× interface). A PNG of it costs
  3 ms in a page or a worker, and 180–200 KB.
- **D3. The readers say where the area is; the share tells the page.**
  - A reader adds `area=x,y,w,h&size=W,H` to its `GET /latest` when it knows the gain area, from the last whole picture.
    The share keeps the most recent rectangle asked for in the last 5 seconds.
  - It answers each `POST /picture` with `200` and `{"area": [x, y, w, h], "size": [W, H]}`, or with `204` when no
    reader asked.
  - The page sends area pictures only for frames of that size, to a new `POST /area`. The body is the PNG of the
    rectangle, and `X-About` carries its rectangle and size.
  - A page from before this change ignores the answer's body and goes on as now.
- **D4. One numbered sequence at the share.** Whole and area pictures share one counter. `GET /latest?after=N` gives the
  oldest whole picture after N if there is one, otherwise the newest area picture after N. `X-Kind: area`, `X-Area` and
  `X-Size` say which, so a reader never misses a whole picture because area pictures came after it. Area pictures are
  kept for `FRESH` like whole ones.
- **D5. The engine reads an area picture with the gain reader only.**
  - An `Observation` may carry `area` (its rectangle) and `size`.
  - The engine reads it only when the last whole picture had the same size and its `gain_lines` area is that rectangle.
    It reads it at that `ReadArea`'s scale, halved as now, and updates `gain_lines` and `gain_unread`. The helpers get
    the observation as usual.
  - It does not change the status bar's values or their age (`picture_time`), the areas, the kept picture, the reading
    rate shown, or the overlay's areas.
  - An area picture that does not match is dropped, and counted in the log once a minute at most.
- **Lossless.** The area is cut from the frame in the same canvas step as the whole picture, so its pixels equal that
  rectangle of a whole picture of the same frame.
