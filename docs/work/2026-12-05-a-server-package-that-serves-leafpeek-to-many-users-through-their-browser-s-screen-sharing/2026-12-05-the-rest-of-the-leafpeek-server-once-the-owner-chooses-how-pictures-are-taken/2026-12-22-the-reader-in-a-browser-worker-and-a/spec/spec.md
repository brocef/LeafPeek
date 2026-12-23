# Spec: the reader in a browser worker, and a small page for it

Written on 2026-12-23, on the code of `aaa5ea35`. Child 4 of the official web app; "the parent" is `../../spec/spec.md`. The trial is `resources/wasm-trial/` on the branch
`wasm-trial` at `3015f23e`. Its lessons are taken, its code is not. The reader's files are those of the branch `reader-pack` at `8af72de5`.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `apps/reader-in-browser` | As a developer, I run LeafPeek's reader in a web page of my own. Gap: it forgets everything at its end. |
| changed | `apps/drive-host` | Its gap "No page uses it yet" goes. |
| changed | `tools/browser-reader-files` (comes with `reader-pack`) | Its gap, the missing worker, goes. |
| new term | `browser-reader` | LeafPeek's engine, host and plugins in a worker of a web page. |

## Problem

- **Nothing joins the parts.** `DrivenHost` (`leafpeek/host/driven.py:242`) reads a picture when somebody calls `step()`. The share kit gives pictures to a worker (`web/library/src/share/newest.ts`). The reader's files hold
  Python and LeafPeek, and no `worker.js`; the site's image refuses a version without one (`official-web-app/container/compress.mjs:28`).
- **A page has only `PollingConnection`,** which asks a web server for the view (`web/library/src/connection/polling.ts`).
- **A shop visit can be split at an uneven pace.** `visits.py:334-339` ends a visit by seconds alone. With the shop seen at 0 s, one picture without it at 1.5 s and the shop again at 3 s, the visit ends at 2 s. If it is
  older than 5 minutes it is not continued, and its second half is compared with its first.

## Goals

1. A page starts the reader, hands it a share, and gets a `Connection` that the library's pages take as it is.
2. The reader always reads the newest picture, at the player's pace or as fast as the computer allows.
3. Whatever goes wrong is said on the page. Only the player ends a reader that says nothing.
4. The owner can try it with the game, with one command.

## Non-goals, and who brings them

| Left out | Child |
|---|---|
| The check before Start (`checking`, `begin`), the web app's page, saving the log to a file | 7 |
| The offers to start again, a second tab | 31 |
| Saving, "save and stop", the lock | 9 |
| What was shared, the title bar's place, the overlay | 22, and "The game's place in a browser's picture" |

- No change to the share kit, to `leafpeek/platform/` or to any package.
- Reading an interface at normal size: an item of its own.

## Design

### 1. The parts

| Part | Where |
|---|---|
| Python's side: the host, one step at a time, and the log | `leafpeek/host/in_browser.py`. It runs in regular Python too, so it is tested there. |
| The messages, typed | `web/library/src/reader/messages.ts` |
| The worker: loading, and the loop that reads | `web/library/src/reader/worker.ts`, `reading.ts`, `pace.ts` |
| The page's side | `BrowserReader`, in `@leafpeek/web/reader`: an entry of its own, without React, like the share kit |
| The small page | `web/local-app/reader/`, where the library's build tool (Vite) already is. So no new package or workspace. |

**`worker.js` is one file, built and committed** (`web/library/reader/worker.js`, by `npm run build:reader`), as the local app is. The build step of the reader's files needs nothing but Python, so it cannot build it. The file begins with a checksum of
each source, of the build's configuration and of itself, and a test without Node compares it.

### 2. The messages

Each is an object with a `type`. A page uses `BrowserReader` and does not see them.

| To the worker | |
|---|---|
| `load` | Load Python and start the host. Child 9 adds what to load. |
| `share` | `pictures` (the stream, handed over) and `browser` (its name, from whose end the system is told) |
| `send` | `ask`, a number, and `message`, as `docs/displays.md` describes it |
| `hidden` | whether the page is hidden, for the log |

| To the page | |
|---|---|
| `loading` | `part`: `python`, `packages`, `leafpeek` |
| `ready` | the host runs |
| `view` | `view`, as JSON text; only when it changed |
| `answer` | `ask`, `taken`, and the host's `reason` when it refused |
| `look` | after each look at the window: the picture's size, milliseconds, pictures a second, whether it was the last one again, whether the computer is slow (section 3), and why the picture was not read, if so |
| `ended` | the share's pictures are over **and** the last reading is finished; with the stream's error, if it had one |
| `failed` | the reader cannot go on, and why |

**What a page uses:**

```ts
const reader = new BrowserReader("/reader/<version>/worker.js"); // begins to load at once
await reader.read(await chooseWindow());  // settled when the share has ended and nothing of it is read any more
reader.connection                         // for the library's App
reader.current(), reader.subscribe(…)     // loading, ready or failed, and why; the last picture's numbers
reader.silent()                           // milliseconds without a word while a share is read, else 0
reader.end()                              // ends the worker at once
```

- **A share can be handed over before the reader is ready.** Its older pictures are thrown away meanwhile.
- **`read` stops the share** whenever the reading of it is over: by an error of the stream, a failed reader or `end()`. Otherwise the browser would go on sharing for nobody.
- **The connection's state:** `not_shared` before the first share, `connecting` until the reader is ready, then `connected`. It stays so after a share, and the values stand with their age. `lost` after `failed` and `end()`.

### 3. The pace

**A picture is due** a second divided by `pictures_per_second` after the last one was due, but not before the reader has rested for half the time of its last look.

- **The time is that of everything done for a picture:** fetching it, reading, plugins. The computer is busy with all of it, so the host need not tell reading apart.
- **Counted from when the last was due, not taken.** Pictures come about every 100 ms, so counting from the taking would give 2.5 a second where the player chose 3. A reader that is late by more than one turn begins to count anew.
- **The rest also brings the newest picture.** While Python reads, pictures wait in the stream, and the first to arrive is the oldest. They all arrive during the rest. For the same reason the first picture is taken a quarter of a second after
  Python's last step of loading.
- **What wakes the reader is an arriving picture.** A timer of the worker is set as well, for the picture that came shortly before the window stopped changing. If a browser slows that timer, the next picture wakes the reader all the same.
- **The setting is read after each step,** and a changed setting is handled at once. So it holds from the next picture on.
- **While nothing new comes for a second** (or for a quarter of a second past a slower pace), the last picture is given again (`again=True`), as the desktop's share does. Without a share the host makes a step alone. So ages, notices and clicks go on.

**A slow computer** is told by the usual time for a new picture, the median of the last 5, not by counting pictures. Looks at the last picture again do not count. A window that stands still, or a player who chose 1 a second, would otherwise look slow.

| For a whole minute, 1.5 times the usual time allows | `slow` | Sentence |
|---|---|---|
| fewer than 1.5 a second, and fewer than the player chose | `fewer` | "This computer reads fewer pictures, so some gain messages can be missed." |
| fewer than 0.5 | `too slow` | "This computer is too slow to read the game in the browser." |

### 4. The title bar and the scale

**Nothing is cut.** A picture of a window comes with its title bar, and the readers find each panel wherever it lies.

- **The browser does not say how high the bar is,** and the picture's size does not tell: a full-screen game on a screen of 1920 × 1110 would lose its top rows. The item "The game's place in a browser's picture" forbids that guess.
- **Reading does not need it.** The kept pictures from Chrome hold their title bars, and the comparison of browser and desktop was made with them (`docs/browser-reader.md`).
- **The places in the view are places in the picture,** as `docs/displays.md` says. Only the overlay needs the game's own, and child 22 brings that.

**The scale** needs nothing either: the engine finds the doubled interface itself (`docs/compatibility.md`). The view's `scale` is 1 while a status bar is read when the interface is at normal size. The page then says what to do.

### 5. Errors and the end

| What | What happens |
|---|---|
| **A file cannot be loaded,** or the worker's own does not start | `failed` with the reason. The page can make a new `BrowserReader`. |
| **One picture is refused or throws** | The `look` says why, the whole error goes to the console, and the next picture is tried. A new picture that is read takes the problem away. |
| **Reading a picture ends with an error,** which the engine catches | The `look` says why for as long as it lasts, and the engine has logged it. Reading goes on, however many come in a row: one screen of the game may cause it, and it must not cost the player the session. |
| **Five steps in a row throw** | `failed`: Python itself is broken then. A refused picture (too large) does not count. |
| **A plugin fails** | As on the desktop: the host says so in the view. |
| **The reader is silent** | It says something at least once a second while a share is read. `silent()` tells for how long it did not. Nothing ends it but the player. |
| **The share ends** | `ended`, once the reading under way is finished. The reader stays, and another share goes on with the same sessions. The last picture is forgotten. |

A click that was sent is answered in any case: when Python breaks over it, with the error; when the reader fails or is ended, with "LeafPeek is not running." It is handled without looking for a picture
(`DrivenHost.step(look=False)`): after a reading of more than 3 seconds that would find none, and say that the pictures stopped.

**Memory:** Python's memory never shrinks. Nothing here keeps more than one picture, and the logs in Python's files keep their limits (`log_file_kb`, `log_files_kept`).

### 6. The log

- **The core's lines go to the browser's console:** information by `console.log`, warnings by `warn`, errors by `error`.
- **One line a minute while a share is read:** pictures a second, the longest gap, the usual time for one, and whether the page was hidden.
- They can hold values read from the game (parent, section 7). Nothing sends them anywhere.

### 7. When a shop visit ends, at every pace

**The rule:** one picture without the shop ends no visit. A visit ends when the shop was not seen for 2 seconds (`GONE`) **and** a second picture without it has come, or no picture comes at all.

- `NEXT` and its 1.25 seconds go. The plugin counts pictures by `State.picture_time`, which it gets already and which is None when none arrive.
- **A picture sent again counts as the second.** The window has not changed, so the shop is still not there.
- **At 2 a second or more the end stays at 2 seconds,** since the second picture has long come by then. At 1 a second it comes at 2.1 seconds instead of 2.4.
- A host that tells no `picture_time` goes by the 2 seconds alone.
- **A picture that could not be taken is no picture without the shop.** The time of the last one then stands on for up to 3 seconds (`FAILING` in `engine/loop.py`). The visit ends when that lasts 2 seconds.

### 8. The small page

`python tools/reader_page.py --open` makes the reader's files, gives out the page on `127.0.0.1` with the policy of the parent's section 10, and opens it. It takes no picture and no value: it answers `GET` for a fixed list of files.

- **On top:** the button to share, the loading, pictures a second, milliseconds for each, the picture's size, and in words what is wrong: normal size, slow, silent, failed. A button ends the reader and starts a new one.
- **Below:** the library's `App`. The Overview has the status bar, the Debugger's page the map, inventory and shops as read.
- **Any web server can give it out:** `--to FOLDER` writes everything into one folder instead.

## Acceptance criteria

1. **(Parent 29)** In a headless Chromium, the small page from a plain web server shares a canvas with a made picture, shows its level, and shows the Debugger's page with the inventory of the picture.
2. **(Parent 7)** With reading made to take 800 ms, pictures are taken each 1.2 seconds (within 10%), always the newest, and `slow` is `fewer` after a minute and not before.
3. At 1, 2, 3 and 5 a second chosen, with pictures every 100 ms, that many are read in the mean (within 10%). A change of the setting holds from the next picture.
4. With the worker's timers held back, arriving pictures alone keep the pace.
5. A window that stands still: its last picture is read once, then given again each second, and `slow` stays empty.
6. **(Parent 26, the reader's half)** In the worker, under its policy, requests to `/`, to another path of the same server, to another port and to another site fail, and so does a WebSocket.
7. **(Parent 8)** Measured once: over as many kept pictures as two hours hold at two a second, Python's memory grows by less than 50 MB in the second half. The number, the time for a picture, the time to start and the Mac's load stand in `implement/round-1.md`.
8. A picture with a title bar of 56 rows and the same one without give equal values, and areas 56 rows apart.
9. Each row of section 5's table has a test. `read` is settled, and the share stopped, for each kind of end.
10. A view goes out only when it changed. A refused message is answered with the host's reason.
11. A core's line of each level reaches the right function of the console, once.
12. A visit older than 5 minutes goes on over one picture without the shop when pictures come 0.2, 0.5, 1.04, 1.5, 3 and 10 seconds apart, and unevenly. After two pictures without it, it ends; at 2 a second and more, after 2 seconds as today.
13. A changed source without a new `worker.js`, and a `worker.js` changed by hand, each fail a test that needs no Node.
14. `npm test`, `npm run check:next`, `check-rules` and `tcw validate` pass. Nothing names the official web app.

## Risks

| Risk | What is done |
|---|---|
| **A canvas is not a share** | The owner tries the page with the game (QA plan). The trial used the same way with the real game. |
| **`reader-pack` is not merged yet** | Its build step gets `worker.js` once it is in main. Until then this item's browser tests wait for it. |
| **A hidden page gets less of the processor** (the trial saw gaps of up to 10 seconds) | The pace does not rest on timers, and the log's line tells of gaps. Criterion 6 of the parent decides on the owner's PC. |
| **The committed `worker.js` and the app's record change with each change of the library** | One command, `build:app`, builds both; each test names it. |
