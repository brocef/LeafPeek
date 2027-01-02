# Measurements behind 2027-01-01-records-on-the-disk.md

Mac with M5 Max, 1 January 2027, Chromium 159.0.8154.6, Firefox 159, WebKit 27.2 (Playwright's builds, headless). Code, recorded statements and raw output: `disk-trial/` beside this file (`out-*.txt`, `node show.mjs FILE`). Each measurement held the lock for heavy runs; load 2.6 to 4.4 before and after.

**What ran.** The first trial's plugin was run once in Node and its statements written down: 40 opened shops (20 to 175 statements each in the first twelve), the 8 heaviest questions on checked equipment, 4 on other items, the list of items, the totals at opening, 5 writes of a visit. Every way runs these same statements. Times are SQL and reading alone, without the plugin's drawing. "Cold" empties SQLite's cache and the trial's; the computer's own file cache stayed warm. "Warm" is the same again. Values are middle / 95 of 100 / longest.

**Stores.** *Large*: the made-up year with the first trial's index. *Arranged*: made from `small-year.sqlite3` by `small.sql`, `arranged.sql` and `more.sql`: offers, looks and places ordered by item; last place, number read and certainty of each visit kept with the visit; views under the old names. 45 MB.

**Same answers?** Large and arranged gave the same rows for all kinds of statement but two, those that look at places and at a seller's visits. These differ for visits older than 30 days, whose places the small store leaves out; for visits within 30 days all 2,496 were the same.

## Arranged store, Chromium, 64 KB blocks

| Way | Cache | Shop cold | Shop warm, middle | Checked, cold | Item, cold | Totals | quick_check |
|---|---|---|---|---|---|---|---|
| Blobs, 3 runs | 8 MB | 13.2-13.8 / 25-26 / 26-27 | 5.7-5.9 | 10-11 / 18-20 | 5 | 2,460-2,490 | 151-155 |
| Blobs | 2 MB | 40.5 / 86 / 87 | 40 | 25 / 46 | 5 | 20,800 | 163 |
| Blobs | 16 MB | 13.6 / 26 / 26 | 5.9 | 10 / 20 | 5 | 522 | 157 |
| Blobs, 16 KB blocks | 8 MB | 21.8 / 40 / 40 | 5.9 | 19 / 30 | 9 | 615 | 334 |
| Blobs, 4 KB blocks (first version) | 8 MB | 79 / 124 / 154 | 5.9 | 68 / 107 | 36 | 999 | 1,461 |
| Private files, 3 runs | 8 MB | 7.3-8.0 / 18-19 / 19-20 (25 in the memory run) | 5.6 | 6 / 12-13 | 2 | 805-820 | 86 |
| JSPI, 64 KB values, 3 runs | 8 MB | 16.6-17.8 / 29-31 / 102-152 (39 in the memory run) | 6 | 14 / 21-23 | 7 | 3,420-3,450 | 178-184 |
| JSPI, 4 KB values as stored today, 3 runs | 8 MB | 23-25 / 40-42 / 41-44 | 5.9 | 17-19 / 26-31 | 11 | 4,660-4,750 | 270-282 |
| JSPI in a worker of LeafPeek's own, 1 run | 8 MB | 15.7 / 28 / 28 | 6 | 12 / 19 | 7 | 2,914 | 159 |
| Ask again, 1 run, 10 shops | 8 MB | 35 / 59 / 59 | – | 33 / 46 | 22 | 26,800 | – |
| All in memory, 3 runs | 8 MB | 6.5 / 17 / 17 | 5.8 | 5 / 11 | 2 | 600 | 75 |

The private files and "all in memory" ran in a worker of the page; a message for each question from the plugin was not added.

**Shops one after the other, cache kept** (Blobs, 8 MB): 8.6-9.1 / 19 / 20.

**Reads for a shop** (64 KB blocks, 8 MB): 73 in the middle, 126 at most; 7.2 and 11.3 MB.

## Large store, Chromium, 5 shops at most

| Way | Cache, blocks | Shop cold | quick_check |
|---|---|---|---|
| All in memory | 8 MB, 4 KB | 52 / 90 / 90 | 238 |
| Private files | 16 MB, 4 KB | 61 / 133 / 133 | 406 |
| Blobs | 16 MB, 64 KB | 918 / 1,021 / 1,021 | 1,777 |
| JSPI | 16 MB, 4 KB | 1,963 (one shop) | 4,846 |

Forty shops, all in memory, with the cache of SQLite alone small: 15 / 97 / 105 (the last row of the proposal's second table). A first run over this store lasted over 10 minutes; I ended it.

## Writing a visit, Blobs, arranged store, 8 MB

Change 6.7-6.9 ms for the first and 1.6-3.2 for the others; save in one copy, flushed to the disk, 1.5-9.7; 94 to 112 pages (0.38-0.46 MB). The first answer after the heavy questions came after 17-19 ms. Large store: 29 to 38 pages. `integrity_check` afterwards was "ok" in every run. The second copy was not written in the trial; it costs the same once more (reckoned). One 8 MB Blob written anew: 164-186 ms in Chromium, 95-110 in Firefox, 1,325-1,335 in WebKit.

## Memory (Chromium, `footprint`, after clearing up, after shops and questions but not the totals)

| | Page, reader and plugin | Browser's main process |
|---|---|---|
| Nothing running | 17 MB | 15 MB |
| Blobs, 2 / 8 / 16 MB | 210 / 103 / 111 | 49 / 43 / 41 |
| JSPI, 8 MB | 105 | 47 |
| Private files, 8 MB | 63 | 15 |
| All in memory once: arranged / large | 112 / 192 | 15 / 15 |

One run each. SQLite's program had 12.5 MB with a cache of 8, and 37 once the totals had run. With those totals in the run, page and plugin had 199 MB (8 MB cache) and 754 (2 MB): many reads leave much behind for the browser to clear up. LeafPeek itself and the kit are not in these numbers.

## Found on the way

- **A new `slice` of a Blob for each read** left Chromium so much to clear up that later calls waited 0.3 to 21 s. Each piece is now cut once and kept; the longest wait was then 19 ms with 8 MB.
- **Handles:** after the record was written over and deleted, an old Blob still gave its old bytes, in all three browsers.
- **File missing:** Chromium `NotFoundError`, Firefox `UnknownError`.
- **File shortened:** Chromium with `FileReaderSync`: `NotReadableError` every time, in both builds. With `arrayBuffer()`: the browser closed in several runs of the headless shell, and in later runs, also of the full build, no answer came in 6 s. A new Blob made of such a piece was saved without an error. WebKit's `arrayBuffer()` gave fewer bytes and no error.

- **WebKit's profile had 16 GB** after the two runs with Blobs (Chromium 677 MB with both stores, Firefox 279 MB with one). I saw it only while deleting the profiles and did not look at which files. I assume the rewriting: that Blob was put together from 2,048 pieces of two 8 MB Blobs, and WebKit may keep the whole source for each piece. So there it should be read and written as plain bytes.

## Other browsers, arranged store, 8 MB

| | Blobs, shop | Private files, shop | JSPI, shop |
|---|---|---|---|
| Firefox 159 | 13-14 / 27-28 / 28-31 | 8 / 21 / 24 | 47 (one shop) |
| WebKit 27.2 | 40 and 49 (one shop each) | 8 / 18 / 21 | 61 (one shop) |

"One shop": the trial's 12 seconds were used up by the totals, which come first. WebKit's first answer after a save took 1 s.

## Not tried

Windows; a cold disk; real Chrome, Edge and Safari; a kill or power cut in the middle of a save; checksums in the layer; the second copy's storage; shared memory; the real reader, guard and kit (the trial has stand-ins, with the guard's hop); converting a real store.

## Sources

- JSPI, Chrome and Edge 137: <https://caniuse.com/wf-wasm-jspi>, <https://web-platform-dx.github.io/web-features-explorer/features/wasm-jspi>
- JSPI, Firefox 153: <https://developer.mozilla.org/en-US/Firefox/Releases/153>, <https://groups.google.com/a/mozilla.org/g/dev-platform/c/8cOxM-dWaNs>. Caniuse still says no for 153 to 155.
- `FileReaderSync`: <https://developer.mozilla.org/docs/Web/API/FileReaderSync>
- Shared memory and its two headers: <https://web.dev/articles/coop-coep>
