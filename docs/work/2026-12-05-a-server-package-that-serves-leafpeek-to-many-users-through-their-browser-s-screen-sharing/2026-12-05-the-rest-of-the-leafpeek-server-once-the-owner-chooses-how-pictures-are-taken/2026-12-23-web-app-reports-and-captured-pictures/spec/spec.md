# Spec: development mode for LeafPeek in the browser

Lines are those of `d96344ff6`. "The site" is `official-web-app/`, "the page's program" is `leafpeek.wasm`, "the worker" is the reader's `worker.js`.

## Capability changes

| | Capability | What changes |
|---|---|---|
| changed | `tools/development-tasks` | Also in the browser with `npm run dev`; a task and a result say whether pictures are exact or a browser's. Recordings stay with `leafpeek run`. |
| changed | `tools/development-reports` | Also in the browser with `npm run dev`. |
| changed | `tools/browser-reader-files` | The tool that makes the reader's files can make them for development. |

Terms: `frame/recording/collection-task` and `frame/recording/report` gain the kind of pictures. Players' capabilities do not change.

## Problem

In the browser nothing can be reported and no task can be served.

1. **The page's program has no such plugin.** It holds four (`rust/web/src/plugins.rs:17`). The Development plugin lies in the program `leafpeek` (`rust/leafpeek/src/development/`), and the host for a browser is given neither development mode nor a collector (`rust/host/src/in_browser.rs:168`, `:178`).
2. **The collector starts threads** (`in_background`, `rust/host/src/collecting/mod.rs:192`), which a page cannot. So the host without threads refuses it (`rust/host/src/driven/mod.rs:57`). `with_everything` (`:64`) takes a collector that starts none.
3. **The plugin reads the disk itself:** the task files and the folders of results (`panel.rs:151`, `tasks.rs:159`). A page sees neither.
4. **The page's files are the player's saved data** (`/leafpeek-data`, `rust/web/src/page.rs:22`). A picture written there would be kept in the browser and count towards its limit.
5. **The worker may reach only its own version's folder:** its policy is `connect-src <host>/reader/<version>/` (`official-web-app/shared/reader-files.ts:44`).

What helps: the page's program can already give the last picture's pixels without loss (`in_browser.rs:305`); the collector works through the traits `Clips` and `Kept` (`collecting/mod.rs:56`, `:66`); and the text of `readings.json` is made by code without files or threads (`collecting/joined.rs:77`).

**The blocker is none.** The item waits for `2026-12-23-the-full-system-on-one-computer-started`. What this item needs of it is there: `npm run dev` starts the database and the sign-in (`official-web-app/scripts/dev.ts:51`), makes the reader from the clone (`:55`), and stops them at its end (`:40`, `:62`). What that item adds, such as starting the overlay, is not needed here.

## Goals

1. `npm run dev` is development mode, with no setting.
2. Report, the list of tasks, Capture and Discard Last work from the shared picture, on the page and over the game.
3. Results have the form and the place of today, written by the code that writes them today.
4. What is given out holds none of it, and tests show that.
5. The reading does not wait for the disk or the network.

## Non-goals

- Recordings, and downloads on the official site (the request's "Out of scope").
- Development mode for the local web app of `leafpeek run`'s own page, which has it, and for the page of `build:reader-page`.
- Samples of letters: they are not taken from a browser's pictures today, and stay off there.
- A plugin of another developer that collects.
- Guarding against programs on the same computer. They run with the developer's rights and can write to the folder themselves.

## Design

### 1. The way of a report

1. The developer presses Report on the panel; the plugin counts down as today and sends the host `collect`.
2. The page's collector takes the engine's newest picture, at most 2 seconds old (`FRESH`, `collecting/mod.rs:43`), makes the text of `readings.json`, and hands both out with the step's answer, as plugins' messages go out. It writes nothing, and waits for nothing.
3. The worker sends one request to the local site, and goes on reading.
4. The site checks the request and passes it to the **keeper**, a small program of LeafPeek's own that it started.
5. The keeper runs today's collector, which chooses the name, writes the recording and `readings.json`, and adds the line to `events.jsonl`.
6. Its `collected` goes the same way back, and the panel shows it.

A capture and a discard go the same way; a discard carries no picture.

### 2. The keeper: one piece of code writes the format

A program in `rust/`, in a package of its own so that `npm run dev` need not build the whole developer's tool. It reads requests from its input and writes answers to its output, and ends when its input closes, so it outlives nobody. It lives for the whole run and not for one request, because the collector keeps in memory which results are being written and which tasks were complete (`collecting/mod.rs:116`); two of them at once could mix that up.

It hands `TaskCollector` a `Clips` and a `Pictures` that give the picture of the request. Names, numbers, `.last`, `discarded/`, the most reports waiting (`:41`) and every line of `events.jsonl` stay with that collector, unchanged.

**Refused were:** writing the format in the site's TypeScript (a second writer that has to be kept equal), and packing the recording in the page (the parent's section 15). Packing means compressing a whole picture in the worker, between two readings; raw pixels only have to be copied.

It also reads the task files, and tells the tasks with their counts and newest results. So the plugin gets them by message, and `leafpeek run` tells it in the same message: one plugin, which no longer reads the disk.

### 3. The plugin stays in Rust

The owner's rule for plugins excepts "perhaps … the debugging and development plugins" (`2026-12-30-players-run-leafpeek-in-the-browser-…`, request).

| | Gain | Cost |
|---|---|---|
| **Rust, in the page's program for development (chosen)** | One plugin for both ways of running. The leave to collect stays a field that no plugin file can set (`rust/host/src/plugins/running.rs:512`). The kit is not touched. | It moves into a package of its own, and the reader for development is built apart from the usual one: on the first start some minutes more. |
| TypeScript with the public kit | As the other plugins | The kit would have to let a plugin ask for whole pictures to be saved, or know one plugin by name. Either widens what the kit may do. |
| A part of the page | No plugin | It is not over the game, where the owner needs it, since the overlay draws what plugins draw. A second panel beside that of `leafpeek run`. |

### 4. The door of the local site

**Address:** a name in the reader's own folder, `/reader/<version>/results`, in a file that is a route only in development (`.reader.ts`, `official-web-app/next.config.mjs:23`). Three reasons: the worker's policy lets it go there and need not be widened; the library finds it beside its own file and has to name no site; and `proxy.ts` leaves out addresses of this form (`:43`), so Next.js does not cut the body at its 10 MB, which a picture of 2560x1440 exceeds.

**A `GET`** gives the run's secret and nothing else. **A `POST`** carries one request to the keeper. Both are refused, before a byte of the body is read, unless all of this holds:

| Check | Refuses |
|---|---|
| The connection comes from this computer, and no header of a proxy or tunnel is there | Another computer |
| `Host` is the site's own address | A foreign name that leads to this computer (DNS rebinding) |
| `POST`: `Origin` is the site's own address. `GET`: `Sec-Fetch-Site` is `same-origin` | Another site or port open in the same browser |
| `POST`: the run's secret stands in a header of our own | A form or a request without a question beforehand, and a page of an earlier run |
| `Content-Length` is there and at most 60 MB | An endless or huge body |
| At most one request is being saved and one waits | A flood |

- **The secret** is made anew at each start. No other site can read it, since the answer allows no other origin. It is not the text of `shared/development.ts`, which answers whoever connects to its port (`:17`).
- **The first two checks exist** (`official-web-app/app/only-ours.ts:48`), but only while one signs in by name. They hold in development mode too from now on, whatever the way of signing in.
- **The limit of 100,000 bytes** (`only-ours.ts:29`) is lifted for this one address, and only in development.
- **A sign-in is not asked for.** The folder belongs to the computer, and in a local site anybody can sign in under any name.
- **No name from the page becomes a path.** The page names only a task, a kind and, for a discard, a result. The keeper takes a task only if a file of `tasks/` has that name, and a result only if it is that task's newest; every other name it makes itself. Width and height must fit the number of bytes.
- **The keeper writes nothing when less than 1 GB of the disk is free,** as the parent's section 14 decides.
- **The log** gets the kind and the outcome, never a picture, a reading or the secret.

### 5. On by itself, and how it stays out of what is given out

`npm run dev` makes the reader with a cargo feature for development, as `tried` is one (`rust/web/Cargo.toml:38`), and with a worker that knows the address. The tool puts them where the usual files go, so the page needs no change and does not know. `npm run dev -- --plain` gives what players get.

| What is given out | Why it holds nothing | The test that shows it |
|---|---|---|
| The reader's program | The feature is off, and `make` takes it only when asked (`tools/build-reader.mjs:72`). Today's file holds none of the words of the plugin or the collector (looked for in the one built from `ef60b268b`: "Unrecognized element", "Discard Last", "events.jsonl", "readings.json"). | Looks for these words in the finished file |
| The worker and the npm package | The other worker's source lies outside the library's `src`, all of which goes into the package | Looks for the address's name in both |
| The site | The route's ending is no route in a build | Asks the built site: 404 |
| The site's reader when it is put online | It is made by the same tool, without the word (`official-web-app/scripts/site/deploy.ts:39`) | The tool that puts a site online refuses a reader for development |
| The overlay | It does not contain the plugin, and only draws | Looks for the same words in the finished file |

Each of these tests is seen to fail once, on files made for development.

### 6. Where tasks come from and results go

- **Tasks:** `tasks/` of the checkout in which `npm run dev` was started. With several worktrees that is the one whose site runs, and so whose LeafPeek is being tested.
- **Results:** the data folder as LeafPeek finds it, `LEAFPEEK_DATA` or the usual one.
- The start prints both, with the branch.
- **Tests never reach the real folder.** `npm run dev` takes another folder for its settings as an argument, and only tests do that. Then development mode is on only with `LEAFPEEK_DATA` set; without it, it is off and the start says so.
- `leafpeek run` beside it: nothing is promised of two programs that write the events file at once, as `docs/recordings.md` says today.

### 7. Exact pictures and a browser's

A browser's picture is not the game's own, pixel for pixel, so it cannot stand for one (the parent's section 15).

- **A result says what it is:** `pictures`, `exact` or `browser`, in the recording's notes, in `readings.json` and in the line of `events.jsonl`. `leafpeek run` writes `exact`.
- **A task may say what it needs:** `pictures: exact`, `browser` or `any`; without it, `exact`. The four captures and seven recordings that are open get theirs in this change, each from its own instructions.
- **The panel lists what fits,** and counts the others with the reason: other computer, exact pictures, or a recording, which needs `leafpeek run`.

### 8. When something is missing

| What | What the developer sees |
|---|---|
| The picture is older than 2 seconds, or none is shared | The collector's own sentence, as today |
| The site does not answer in 25 seconds, or the keeper has ended | "failed", with the reason, before the plugin's own 30 and 60 seconds are over |
| The keeper could not be built | `npm run dev` says so and goes on; the panel says that nothing can be saved |
| LeafPeek broke and went on | The panel begins anew, and reads the counts again |

### 9. Server part 7

`2026-12-20-server-part-7-the-development-share-s` wants `browser-share`'s page as a React page, so that developers test the picture-taking code of the site. With this item they test the site itself. Assumption: nothing else needs it. Whether it is discarded is the owner's word.

## Acceptance criteria

1. After `npm run dev` without any setting for it, the panel "Development" is among the plugins of the page and, with the overlay connected, over the game. With `--plain` it is in neither.
2. Report, "Item", and the countdown give one new folder in `reports/` with a recording of one picture and `readings.json`, and one line `report` with `saved` in `tasks/events.jsonl`. The recording's pixels equal those that the engine read, byte for byte.
3. The same picture and readings, given to the collector of `leafpeek run` and to the keeper, give the same files and the same line, but for the time, the names made of it, and `pictures`.
4. Capture gives `tasks/<task>/<task>-<n>` and its line; the capture that reaches the amount gives the line `complete` once. Discard Last moves the newest result to `discarded/`, and its number is not given again.
5. A task for exact pictures, one for the other computer and a recording are not offered in the browser, and the panel counts each kind. All task files of the repository load.
6. A report works when the game's window has not changed for 10 seconds.
7. **The door:** for each row of the table in section 4 a test sends a request that is right but for that one thing. It is refused, the keeper is asked nothing, and no file is made. The right request passes in the same test.
8. A task called `../x`, one that has no file, a result that is not the newest, and a size that does not fit the bytes are each refused, and no file is made outside `tasks/` and `reports/`.
9. The tests of section 5 pass, and each has been seen to fail on files made for development.
10. **The reading:** on the owner's Windows computer, with a window of 2560x1440 at 4 pictures a second, 20 reports in a row, each begun when the one before is answered: the step that takes the picture lasts at most 50 ms longer than the median of the steps without one, and as many pictures are read each second as without reports.
11. No picture, reading or secret is in the output of `npm run dev`, in LeafPeek's log or in the browser's kept data after a report. The kept data are as large as before, but for the log's own lines.
12. After Ctrl+C on a Mac, and after closing the window on Windows, no keeper runs.
13. Without `LEAFPEEK_DATA`, a start with a folder of its own has no development mode. No test writes to the real data folder.
14. The tests of `leafpeek run`'s Development plugin pass, changed only where the plugin gets its tasks by message or a line gains `pictures`.
15. `docs/recordings.md`, `docs/design.md` (12.5), `docs/browser-reader.md`, the site's README and the three capabilities say it.

## Risks

- **A door into a folder on the developer's computer.** Any page open in the same browser can knock. Of the checks in section 4, `Origin` and the secret each stop such a page alone; a reviewer should try to get past them.
- **Next.js:** that a body of more than 10 MB reaches the route whole follows from its source and our matcher (`dist/server/body-streams.js`), and was not tried. If it does not, the worker sends the picture in parts.
- **Development and what players get are two builds.** A fault may show in one alone. `--plain` is there for that, and the measurements of speed and size are made with it.
- **The first start takes longer,** since cargo builds the reader for development in a folder of its own, and the keeper.
- **The plugin's old comparisons** (`cargo dev development`) expect that it reads the disk. Moving that part changes them; how many is not counted yet.
- **Only four of eleven open tasks are captures.** Until recordings follow, the browser serves reports first of all.
