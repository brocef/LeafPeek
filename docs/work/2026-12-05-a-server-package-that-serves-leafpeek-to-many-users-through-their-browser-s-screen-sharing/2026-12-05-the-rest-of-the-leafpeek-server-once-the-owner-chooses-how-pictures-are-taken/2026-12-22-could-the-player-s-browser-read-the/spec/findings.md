# Findings: can the player's browser read the game itself?

**Yes: LeafPeek's own Python reader runs in a browser worker without a change, and all 19,581 values it read in 1,305 kept pictures are the desktop's.** On the owner's Mac it reads two pictures a second with about
a quarter of one core beside a player shop and half a core at an NPC shop, also for seven minutes in a hidden tab while a tab was shared. A slower Windows laptop may miss the goal at shops (an estimate), so one real test on such a laptop should
come before parts 3, 5 and 6b are given up.

Measured on 2026-12-22 with throw-away code, on an Apple M5 Max, in Playwright's Chromium 159 without a window. No product code was changed.

## 1. Does it run, and does it read the same?

| | In the browser | On the desktop |
|---|---|---|
| Pyodide (Python compiled to WebAssembly) | 314.0.8 | |
| Python | 3.14.2 | 3.14.10 |
| NumPy | 2.4.6 | 2.5.5 |
| OpenCV | 4.11.0 | 5.1.0 |
| PyYAML | 6.0.3 | 6.0.4 |

**Every value, area and event was compared by checksum:**

| Pictures | Values read | Different values | Different reasons for having none |
|---|---|---|---|
| 545 kept from Chrome and 760 from recordings | 19,581 | 0 | 10 |
| the same 760, read by the rules for a browser's pictures | 10,748 | 0 | 24 |
| both sets again, with the repair below | the same | 0 | 0 |

- All areas and all events were equal in every run.
- The 760 are recordings and single captures of the game's own pixels: status bar, inventory, shops, descriptions, minimap, gain messages, several window sizes.

**One fault, in our code.** WebAssembly here counts memory in 32 bits. `Finder.near` (`leafpeek/engine/find.py:114`) makes a view of the picture that takes no memory but is over 2 GB in name, and NumPy refuses it. The
finder then says "failed" instead of "not open".

- It happened on pictures of 1920 × 1080, 1920 × 1200 and 2560 × 1440 in which the interface was not found at double size.
- No value was lost. The panels concerned are not supported from a browser at normal size today; they would fail there once they are.
- The repair takes the few places directly instead of through the view: five lines, tried in a copy, same answers on both sides and about the same speed in the browser.

**What does not run there, and what takes its place:**

| | In the browser | What was done or is needed |
|---|---|---|
| Threads | "can't start new thread". Locks and events work. | `Engine.process()` needs none. `Engine.start()`, the host's own thread, `Engine.on()`, sample keeping and icon downloads need another way. |
| Starting programs | not possible | Each plugin is a program today (section 5). |
| Files | a file system in memory, gone with the tab | Learned items, settings and SQLite work in it. It must be saved elsewhere. |
| Network | only what a page may do | The reader needs none. Item icons would need the other site's permission for web pages, or our server. |
| Clock | works | Time zones need Pyodide's `tzdata`; the player's own zone was not tested. |

## 2. How fast?

Milliseconds to read one picture, **median and 95th percentile**. The Mac's load was 6 to 12. The desktop used one OpenCV thread. Unpacking a PNG (46 ms) is left out: the page would not need one.

**Real pictures from Chrome:**

| Screen | Pictures | 2560 × 1440, browser | desktop | 1366 × 796, browser | desktop |
|---|---|---|---|---|---|
| Status bar only | 7 and 10 | 65, 68 | 19, 27 | 53, 104 | 12, 32 |
| Player shop | 22 | 107, 127 | 41, 51 | none kept | |
| Description | 27 | 101, 161 | 37, 64 | none kept | |
| Inventory | 4 and 2 | 158, 163 | 60, 60 | 167, 207 | 78, 104 |
| NPC shop | 14 | 246, 269 | 98, 105 | none kept | |

- **The browser takes 2.5 to 3.5 times as long as the desktop.**
- **Halved by the page first** (the engine then need not look for the interface's size): 3 to 15% less.
- **Other runs.** All 1,305 pictures gave about the same at load 7 to 8 (player shop 118, NPC shop 230), and about 30% more when the load rose to 14.
- **1366 × 768 without pictures from Chrome:** recordings read by the browser rules took 55 (status bar), 103 (player shop), 123 (inventory), 385 (description) and 420 (NPC shop), at load 13. These are not Chrome's colours, and shops at normal size are not supported from a browser yet.

**The goal: two pictures a second within half of one core.**

- Live, with the picture taken from a shared tab: 2.00 pictures a second, 0.28 of a core for the reading page, 0.05 for the browser's graphics process.
- By the times above: status bar 0.13, player shop 0.21, inventory 0.32, NPC shop 0.49 (0.54 at the 95th percentile). So it is met on this Mac, just barely at an NPC shop.

**Which steps cost most** (milliseconds, 2560 × 1440):

| Screen | Steps |
|---|---|
| Status bar only | find descriptions 15, the interface's size 13, the minimap 12 |
| Player shop | read the shop 27, find descriptions 26, read the inventory 17, the interface's size 14 |
| Description | read the shop 29, find descriptions 27, read the description 15, the interface's size 14 |
| Inventory | read the inventory 99, find descriptions 18 |
| NPC shop | read the shop 135, read the inventory 72 |

**This OpenCV build uses no vector instructions** (steps that handle several numbers at once): its build settings name none. `inRange` takes 6 times as long as on the desktop and `matchTemplate` 2.7 times. A build of our own with them should help; by how much was not measured.

**Memory:** Python's memory was 91 MB at the start, 158 to 189 MB after 890 live pictures, and 227 MB after all 1,305 kept ones. It settled there and never shrinks. The browser's own memory around it was not measured.

**An ordinary, slower Windows laptop: an estimate, not a measurement.** I assume one core 2 to 3.5 times slower than this Mac's, from general knowledge of such processors.

| Screen | One picture | Share of a core at two a second |
|---|---|---|
| Status bar only | 130 to 230 ms | 0.3 to 0.5 |
| Player shop | 210 to 380 ms | 0.4 to 0.8 |
| NPC shop | 490 to 860 ms | 1.0 to 1.7: it falls to one or two pictures a second |

One check: with the browser held to background priority on this Mac, about 1.6 to 2 times slower, a player shop took 225 ms and an NPC shop 402. Everything was still read.

**No number here comes from the debugging protocol's slowdown** (`Emulation.setCPUThrottlingRate`). It reaches pages only: in Edge on the Windows PC a worker's speed did not change, and asked directly it refused. Background priority is something else: the
system itself then gives the whole browser slower cores.

## 3. The start

| Part of the download, compressed | MB |
|---|---|
| OpenCV | 9.1 (10.7 as published; its face-finding files are left out) |
| Python and its library | 5.5 |
| NumPy | 3.0 |
| LeafPeek without its web pages, tools and capture code | 0.7 |
| PyYAML | 0.1 |
| **All** | **18.3** |

| Seconds until the first picture is read | First visit | Later visits |
|---|---|---|
| Files on this computer | 2.2 | 1.9 to 2.0 |
| 100 megabits a second | 3.5 | 1.9 to 2.1 |
| 25 megabits a second | 7.9 | 1.9 |

- Later visits downloaded nothing. The Mac's load was 13 to 14.
- With the browser held to background priority, Python and LeafPeek were ready in 3.3 seconds instead of 1.5.
- Most of OpenCV is never used, so a build of our own would also be smaller.

## 4. A hidden tab

**While a tab was shared, it went on at full speed.** The reading page was hidden throughout, and its worker read a shared tab that showed kept pictures at 2560 × 1440:

| | |
|---|---|
| Time hidden | 7 minutes |
| Pictures read | 834, 1.99 a second |
| Longest gap | 0.61 seconds |
| The page's own half-second timers | slowed to one a second |
| The worker's half-second timers | not slowed (longest 0.65 seconds) |
| The page's own thread blocked for 8 seconds | the worker read on |
| The Mac's load | rose to 56 through other work; the pace held, the 95th percentile of reading rose to 224 ms |

**This seems to depend on the share itself.** Later tests followed a canvas on the page and shared nothing (sharing on this Mac made macOS ask the owner for a permission, so it was stopped):

| Median time to read a picture | In front | Behind another tab |
|---|---|---|
| a tab shared, one run | 156 ms | 152 ms |
| a canvas followed, first run | 120 ms | 304 ms |
| a canvas followed, second run | 117 ms | 316 ms |

So a browser may give a hidden page less of the processor, and spare one that shares. That is my reading, not proven. A real shared window on Windows decides it: the kit for that is on the branch `browser-reader-kit`.

**One more doubt:** in all these runs the page was attached to the debugging protocol. Edge names an inspected page among those it does not put to sleep. The canvas runs were slowed all the same, so it does not hide everything. The kit's play mode leaves the
page unattached.

- The page takes the pictures with `MediaStreamTrackProcessor` and hands the stream to the worker, which picks one every half second as they arrive, without a timer.
- **Ask for 10 pictures a second and take two.** When only two were asked for, 1.5 a second were read.

**What the browsers' documentation says:**

| Browser | Can it? | Hidden tabs |
|---|---|---|
| Chrome | Yes, since 94 | Page timers go to once a second, and after 5 minutes at most to once a minute. [Freezing under Energy Saver](https://developer.chrome.com/blog/freezing-on-energy-saver) leaves out pages that capture a screen, window or tab. |
| Edge | Yes, built like Chrome | [Sleeping tabs](https://support.microsoft.com/en-us/topic/learn-about-performance-features-in-microsoft-edge-7b36f363-2119-448a-8de6-375cfd88ab25) leave out a page that captures a window or screen. |
| Safari on a Mac | Perhaps: [the same interface since 18](https://github.com/mdn/browser-compat-data/blob/main/api/MediaStreamTrackProcessor.json), inside workers | Not found, not tested |
| Firefox | Not this way: it has no `MediaStreamTrackProcessor` | [Timers at most once a second](https://developer.mozilla.org/en-US/docs/Web/API/Window/setTimeout#timeouts_in_inactive_tabs). Taking pictures on the page might give one a second; not tested. |

In 2018 Chrome's makers proposed slowing workers of hidden tabs. Nothing of it was seen here, but it shows that this can change.

## 5. What else changes

**Plugins can run in the same worker.** The real `Host` ran there with the Debugger, the Market Analyzer and the Progression Tracker, over 88 kept pictures. Only the class that starts a plugin's program was replaced, by one that calls the plugin directly.

- The Market Analyzer's SQLite file held 16 visits and 114 listings, as on the desktop.
- The plugins took 4 ms a picture (12 at the 95th percentile).
- The host's thread and the real class need a proper form for this. That is the largest piece of new Python work.

**The browser as the sandbox.** It keeps players apart and protects the player's computer, which is what parts 3 and 4 were to build. It does not protect the account from a plugin in the reader's worker (next heading).

### A player's own plugin from a local folder

**It works.** A small plugin outside the package (`plugin.yaml` and `main.py`) was handed to the page, got a made-up state, and its panel came back.

| Step | Time |
|---|---|
| A second Pyodide for it, once | 0.9 to 1.2 s, 31 MB (38 with NumPy) |
| The plugin's first start | 0.34 s, nearly all of it loading LeafPeek's plugin library |
| Starting it again after a change | 3 ms |
| One drawing | 0.6 ms |

**Noticing a saved change:**

- **A folder input** (every browser): a changed file can no longer be read (`NotReadableError`), so the player must choose the folder again. Tried.
- **`showDirectoryPicker`** (Chrome and Edge only): its folder can be read again, and `FileSystemObserver` reports a change. Tried with the browser's private folder, which has the same interface: told after 1 ms. The picker itself and a folder on the disk were not tried.

**Shipped plugins.** All three run unchanged in the reader's worker. In a worker of their own, all need NumPy, only because `leafpeek.plugin` imports the engine; the Market Analyzer needs OpenCV too, through the player shop's reader. A
plugin library without those imports would save strangers' plugins 3 MB. A plugin that is not written in Python cannot run.

**What a plugin can reach.** The same Python tried each thing in both places, with a made-up session cookie:

| | In the reader's worker | In the closed worker |
|---|---|---|
| Our site as the signed-in player | reached | stopped |
| Another web site | reached | stopped |
| The site's saved data (IndexedDB) | reached | stopped |
| A script from elsewhere | reached | stopped |
| The game's picture | reached | not there |

**The smallest arrangement that holds a stranger's plugin** (tried, all of it):

- a frame with `sandbox="allow-scripts"` only, so that it has no origin of its own, no cookies and no storage;
- its policy: `default-src 'none'; connect-src 'none'; worker-src blob:`, and scripts only from our own Pyodide files;
- a worker in it for each plugin. The page hands it Pyodide's files, the plugin and the values, and takes back only drawings, which the host checks as today.

**What remains open:** it can ask our own address for script files, and so put a few letters into our server's log. It can use much processor time or memory until the page ends its worker; that was not tried. It sees what it is given, which
includes other players' names in shops. And the player can be fooled by what it draws. A security review should come before strangers' plugins are offered.

**The cost** is about 1 second and 31 to 38 MB for each such plugin. LeafPeek's own can stay in the reader's worker.

**What the browser itself makes impossible for a plugin:** reading or writing the game's memory, sending keys or clicks to it, reading or changing its files, and seeing its network traffic. No web page has a way to do these, short of a fault in the
browser. Three of the four rules in design section 2 then hold without trust in the author; the game's files too, unless the player hands the page the game's folder.

### Keeping data in the browser

**IndexedDB is enough, also for SQLite.** Pyodide's IndexedDB file system makes a folder of it, and a plugin's `data_folder` works there unchanged. Tried, with a real end of the browser each time:

| | |
|---|---|
| The Market Analyzer's file after closing and starting the browser | the same 16 visits and 114 listings; SQLite's own check is good |
| After the browser was killed just after a save | the saved data whole; a file written after the save gone |
| Replacing one file and adding to another, as the Progression Tracker does | right after both. The plugin itself saved nothing in these tests |
| Loading at the start | 4 ms |
| Saving | 1 to 4 ms for the plugins' files, 3 ms for a file of 1 MB, 33 for 10 MB, 190 for 50 MB |

- **Files live in memory and are safe only after a save** (`syncfs`), which the host must ask for: say after each write of a plugin, at most once a second. What came after the last save is lost when the tab closes or crashes. A page that is closed gets no sure time to save.
- **Each save writes a changed file whole.** Small files are no matter. A database of many megabytes would want the origin's private file system, which can change a part of a file; not tried.
- After a power cut the last saves may be missing: by default a browser does not wait for the disk.
- **Two tabs overwrite each other's files.** Only one may hold the data; a Web Lock can see to that. Not tried.

**What a browser allows** ([documentation](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)):

| | Chrome and Edge | Firefox | Safari |
|---|---|---|---|
| Most for one site | 60% of the disk | 10% of the disk, at most 10 GB | about 60% |
| Clears by itself | when the disk is nearly full, the site used longest ago first, all of its data at once | the same | also after 7 days of use without a visit to the site |
| `navigator.storage.persist()` | decided by how the site is used, without asking; then only the player clears it | asks the player | decided without asking |

A private window forgets everything at its end. So the browser's copy should not be the only one of anything that matters: the account keeps the other.

### Which kind of worker

**Reading belongs in a dedicated worker.** A service worker can only help with files.

| | Can it read? | How long it lives |
|---|---|---|
| Dedicated worker | Yes. The page can hand it the picture stream (tried); by the standard only this kind may have `MediaStreamTrackProcessor` | as long as its page; went on for 7 minutes in a hidden tab |
| Shared worker | Not tried. It would live as long as any of the site's pages, but the share still belongs to the page that asked for it | as long as one page uses it |
| Service worker | No. [The standard](https://www.w3.org/TR/service-workers/) lets the browser end it whenever it has no event to handle | seen here: ended within 75 idle seconds |

**A service worker does not shorten the second start.** Four starts each, in seconds: 1.5 to 1.6 from the browser's ordinary cache, 1.5 to 1.6 with a service worker that keeps the files. Nearly all of it is starting Python. It would make the site
open without a connection, and keep all files of one version together. Neither is needed at first.

### The server at the start

**What the server would still do:** the site, sign-in, saved data, deleting an account, and the messages to a paired overlay.

- **How small?** By estimate, one small server (2 cores, 2 GB) with Postgres on it is enough for the site, Discord sign-in, a queue and a little stored data, for a thousand or more players at once: 41 KB from each every 30 seconds is 33 small
  writes and 1.4 MB a second. Today's plan sets 20 players. Not measured.
- The reader's files are the larger part: a thousand first visits are 18 GB. A content network would carry them.
- **What would a queue protect?** Nothing that runs during play: reading costs the server nothing. It could smooth a rush of sign-ins, since Discord limits how often we may ask it, and hold back new accounts while the site is tried out. A limit on new
  accounts a day does the same more simply. It matters again only if the server also reads (way B).
- A site of files alone would cost almost nothing, but has no accounts; the owner decided on Postgres and Discord sign-in.

**The overlay and other programs:** the values now arise in the browser, so they reach the overlay through the server (one view is 24 KB, sent when it changes) or not at all. This keeps the session program of part 2, but in a small form.

**Updating the reader:** a new version is there for everybody at the next page load. An open tab keeps the old one, so the page must say when a new one is out, and saved data must be readable by both.

## 6. What is lost, and the risks

- **Weak computers.** The work moves from our server to the player's machine, beside the game. The time limit for a slow machine is not known until one is tried.
- **Battery.** About 0.2 to 0.5 of a fast core without a pause. Not measured.
- **Fewer browsers.** Chrome and Edge on a computer. That holds for today's plan too, whose first goal names Chrome.
- **Kept pictures (part 9)** would stay with the player, or be sent only when they agree.
- **We see less.** Errors happen on players' machines, and we learn of them only if the page reports them.
- **`Content-Security-Policy`.** With `script-src 'self'` alone, Python does not start; with `'wasm-unsafe-eval'` added, it does (tested). The site's policy today does not limit scripts, so it would work as it is.
- **Licences.** Pyodide is MPL-2.0: we may use it, and must publish changes to its own files. OpenCV is Apache-2.0, NumPy BSD, PyYAML MIT. This OpenCV build contains FFmpeg, which is LGPL and asks more of whoever passes it on. A
  build without video drops it. The licence texts must be on the site. This is not legal advice.
- **Pyodide's age.** Python 3.14 came to it in June 2026, about eight months after Python's own release, and it plans one large version a year. LeafPeek must keep to what it offers. OpenCV there is a main version behind ours, so the
  comparison of section 1 should become a standing test.
- **Trust.** A player can change any value their browser sends. That does no harm while values stay with their account. Shared market prices would need several independent players, limits and a check for outliers. Pictures sent to a server can be forged too, but with more work.

## 7. The other way: a compiled reader

The reader is about 7,500 lines of Python (`engine` and `builtin`), and still changes every week. Written again in Rust or C++ it would perhaps be as fast as the desktop and a few MB small, but it would take months, and until the
Python one is gone every change to a reader would be made twice. It is worth it only if real laptops prove too slow after the cheaper steps: our own OpenCV build with vector instructions, a faster NPC shop and inventory reader, and fewer pictures a second.

## 8. What was not tested

- **A real shared window.** The source was another tab, or a canvas. So: the game in front of the browser, a covered or full-screen game, and the real Chrome.
- **Windows, and any slower computer.** Whether Windows gives a hidden browser less processor time is not known; I found no statement by Chrome's makers.
- Edge, Firefox and Safari themselves.
- The game running beside it, battery, and a share of several hours.
- Kept pictures of shops and descriptions from Chrome at 1366 × 768: there are none.
- Saving to the account; two tabs at once; the folder picker with a real folder; a plugin that uses up the processor or memory.
- Where reading could be made faster: taken over by others, so there is no list here.

## 9. Recommendation

**Way A, after one test.** Let the owner play for 15 minutes with the kit's play mode and a real share on Windows, and look at the pace of the hidden page above all. The PC at hand is a very fast one, so an ordinary laptop still has to follow. Go on if it reads at least one picture a second at the NPC
shop and two elsewhere, and the game does not stutter. Until then parts 3, 4, 5 and 6b keep waiting.

- **Way A: the browser reads.** The server keeps the site, sign-in and saved data.
- **Way B: both.** The browser reads, and a server reads for those whose computer is too slow. Two ways to build, test and explain.
- **Way C: the server reads,** as planned.

| Part | A: the browser reads | B: both | C: as planned |
|---|---|---|---|
| 1 host process (done) | stays for other programs; the site does not use it | used | used |
| 2 skeleton (at qa) | stays; its session program serves only the overlay | stays | stays |
| 3 launcher and pool | dropped | needed | needed |
| 4 sharing and plugin pages | smaller: the share page and the check before Start, but no pictures sent and no host processes | whole, and the browser's form | whole |
| 5 limits, record of shares | mostly dropped; limits on saving remain | needed | needed |
| 6a sending less, Python (done) | not used by the site; stays for the planned capture agent | used | used |
| 6b sending less, browser | dropped | needed | needed |
| 7 development share's page | stays, on the same picture-taking code | stays | stays |
| 8 kept between visits | smaller: saved data in the database, no folders | both forms | whole |
| 9 kept pictures | smaller: with the player, or sent when they agree | both forms | whole |
| 10 for operators | smaller: no measurement with 20 players | whole | whole |

**New work in Way A:** the host without threads and plugins without programs; the worker and its loading page; saving in the browser and with the account; the closed frame, before strangers' plugins are offered; the repair of section 1; the standing comparison test; and probably our own OpenCV build.

**Useful whichever way is chosen:** a faster NPC shop and inventory reader. They are the slowest on the desktop too.
