# Spec: the browser share sends the message area often enough that no gain message is missed

Written on Windows, on branch `picture-rate` from main 504daaf6. Every measurement below was made on kept or recorded
pictures, or in a separate headless Chrome with an empty profile. Each ran at idle or low priority while the owner played,
and none used a second share of the game.

## Capability changes

- **Changed: `tools/browser-share`.** Besides the whole picture, about once a second as now, the share page sends the
  message area about four times a second, losslessly, wherever the readers say it is.
- **Changed: `helpers/gain-messages` and `plugins/progression-tracker`.** Their gap "a message can come and go between two
  pictures" becomes a measured limit at four pictures a second.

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
tell all of them. Four gives a margin for faster kills, a message covered for a moment, and a slow picture.

### 2. Where the 1.1 seconds go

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

**So encoding is about 0.1 s, not 1.1 s.**
- The share page is in the background while the game is in front. Chrome then slows the page's renderer, and wakes its
  main-thread timers about once a second.
- The 1.1 s is therefore the background page's pace. A faster format does not fix it: WebP and deflate are slower than
  PNG here.
- A cheaper picture does: the message area costs 3 ms, about 1/35 of a whole picture. Even at a background page's speed,
  that stays small.
- Timers on the page's main thread cannot pace it. Of the background limits, only the once-a-second timer is known;
  whether frames themselves keep arriving four times a second in a background page was not measured, since that needs the
  owner's own share. The first build step measures it.

### 3. What it costs

**On the player's PC:**
- 4 area pictures a second: about 12 ms of encoding, plus drawing the area from the frame, a few ms each, in the
  page's worker. That is under 3 % of one of 16 cores. The whole picture stays about once a second, as now.
- On the home network: about 0.8 MB a second more, beside the 6.8 MB a second of whole pictures now.

**On the computer that reads** (this PC, idle priority, 30 kept pictures):
- A whole picture costs 62.5 ms to decode and 85.7 ms to analyse with every reader. The Mac's 160 ms with a full
  inventory is of this kind, and it stays about once a second.
- A message area costs 1.3 ms to decode (182 KB) and 2.6 ms to read with the gain reader. Four a second add about 16 ms
  a second.

### 4. What more pictures change in the `gains` helper

The helper is built for 4 pictures a second, as native capture takes them (`inputs.RATE`). Its fade limits are rates per
second (`FASTEST`, `USUAL`, `SLOWEST`), so `_moved` works out how far the lines moved from the time between pictures, and
needs no change.

With pictures 0.25 s apart, a line moves at most one place between two pictures in almost every case. That makes a new
line that repeats the one above it (two "+18" in a row) easier to tell, not harder. The rule that a drawn item is believed
at once (round 1, D6) stays. More pictures only add readings of the same line, which the helper already tells once
(`test_a_drawn_item_seen_in_two_pictures_as_one_line_is_told_once`).

### 5. Over the internet

- A whole picture is 6.8 MB. Once a second that is far beyond a home's upload over the internet.
- A message area is 180 to 200 KB. Four a second is about 6 Mbit/s, still a lot for many uploads.
- The same design serves the internet if:
  - area pictures say where they come from (the rectangle and the picture's size), so that a server page can send them
    alone and whole pictures only rarely;
  - a later page can halve the area itself first, 2 × 2 as the engine does, a quarter of the size.

  This item keeps both open. It does not build them.

## Decisions

- **D1. The message area 4 times a second; the whole picture about once a second, as now.**
  - The area is the gain reader's rectangle, in the whole picture's pixels (`ReadArea` of `gain_lines`, 600 × 164 at the
    2× interface).
  - Other readers keep the whole picture's pace.
- **D2. The page's capture loop moves into a dedicated worker, paced by arriving frames, not timers.**
  - The page hands the track's `MediaStreamTrackProcessor` stream to a worker. The worker reads frames as Chrome gives
    them, and takes one for the area when 250 ms have passed since the last (`performance.now`), and one for the whole
    picture when 1,000 ms have.
  - When the game does not change, Chrome gives no frames, and nothing new is sent. The whole picture is sent again
    unchanged, as now, with `again`.
  - A worker is used because Chrome slows a background page's main thread. The first build step measures it, and the
    implement round reports it.
  - Browsers without `MediaStreamTrackProcessor` in a worker keep today's loop, whole pictures only.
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
- **D6. Lossless, PNG.**
  - The area is cut from the frame in the same canvas step as the whole picture, `drawImage` of the `VideoFrame` with a
    source rectangle into an sRGB canvas, so its pixels equal that rectangle of a whole picture of the same frame.
  - WebP (4 × slower), raw with deflate (2 × slower, larger) and changed tiles (17 % of tiles change in 1.1 s; the reader
    would need the last picture) were measured and not chosen.
- **D7. Nothing else changes.** Local capture, pushed pictures, the other readers, the `gains` helper's rules, and the
  home-network and origin checks (D3's answer goes only to the page, as today's 204 does) all stay as they are.

## Acceptance criteria

1. With the page in the background behind the game, area pictures arrive 3.5 or more times a second (median over a
   minute) while the game changes. Whole pictures still arrive about once a second. This is measured in QA from the
   share's counts.
2. An area picture's pixels equal the same rectangle of a whole picture of the same frame. In Python this is tested by
   cutting a whole picture. The page is checked once by hand in implement, in a headless Chrome on a made video, never
   the owner's screen.
3. The share:
   - answers a `POST /picture` with the rectangle a reader asked for in the last 5 s, and with 204 otherwise;
   - takes `POST /area` under the same origin and peer rules as `/picture`;
   - gives a whole picture before any later area picture to a reader behind (D4).
4. The engine:
   - reads a matching area picture into `gain_lines` and `gain_unread` only;
   - leaves the status values' age, the areas and the kept picture as the last whole picture left them;
   - drops an area picture of another size or rectangle.
5. The helper, on a made sequence of whole pictures 1 s apart with area pictures between, tells a message that lives 1.2 s
   and shows only in area pictures, and tells it once.
6. A page from before this change still works with the new share: whole pictures only, as now.
7. The recordings' measurement, run by hand with a kept tool: the helper over browser-like areas at 4 a second tells all
   of the status bar's EXP rise. The implement round reports it.
8. The documents are updated:
   - `docs/displays.md`, for the share's new answer and `/area`;
   - design 5.5 and 8.4;
   - the three capabilities' gaps;
   - `docs/compatibility.md`'s note that messages can come and go between two pictures;
   - a release note under "Changed".

## Constraints

- No full suite, and no measuring that slows the game while the owner plays. The page is checked on made video only.
- Pictures stay lossless after Chrome's own video step.

## QA plan, for the owner

Use the one-computer setup or the two-computer one, whichever you play with.

1. Reload the share page (http://127.0.0.1:8772), share the game's window again, and play with the game in front.
2. After a minute, look at the share page's line. It says how many message-area pictures a second it sends; this should be
   about 4.
3. Kill monsters for a few minutes. The Progression Tracker's mesos and items should now count every pickup you see.
   Compare a few by eye.

The orchestrator checks the reader's side: area pictures read, and the EXP told against the status bar's rise.
