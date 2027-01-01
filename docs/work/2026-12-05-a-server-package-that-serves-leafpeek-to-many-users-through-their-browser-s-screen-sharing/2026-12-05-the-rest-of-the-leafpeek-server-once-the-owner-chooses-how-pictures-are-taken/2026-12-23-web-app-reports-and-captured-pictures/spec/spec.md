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
3. **The plugin reads the disk itself** (`rust/leafpeek/src/development/panel.rs:131`, `:148`): whether the tasks folder is there, the task files and what is wrong with them, each task's count and newest result, the folders of results without a task file, and before a discard what the result holds. A page sees none of it.
4. **The page's files are the player's saved data** (`/leafpeek-data`, `rust/web/src/page.rs:22`). A picture written there would be kept in the browser and count towards its limit.
5. **The worker may reach only its own version's folder:** its policy is `connect-src <host>/reader/<version>/` (`official-web-app/shared/reader-files.ts:44`).

What helps: the page's program can already give the last picture's pixels without loss (`in_browser.rs:305`); the collector works through the traits `Clips` and `Kept` (`collecting/mod.rs:56`, `:66`); and the text of `readings.json` is made by code without files or threads (`collecting/joined.rs:77`).

**It waits for nothing.** Until this spec the item waited for `2026-12-23-the-full-system-on-one-computer-started`. What this item needs of it is there: `npm run dev` starts the database and the sign-in (`official-web-app/scripts/dev.ts:51`), makes the reader from the clone (`:55`), and stops them at its end (`:40`, `:62`). What that item adds, such as starting the overlay, is not needed here.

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
2. The page's collector takes the engine's newest picture, looked at no more than 2 seconds ago (`FRESH`, `collecting/mod.rs:43`), makes the text of `readings.json`, and hands both out with the step's answer, as plugins' messages go out. It writes nothing, and waits for nothing.
3. The worker sends one request to the local site, and goes on reading.
4. The site checks the request and passes it to the **keeper**, a small program of LeafPeek's own that it started.
5. The keeper runs today's collector, which chooses the name, writes the recording and `readings.json`, and adds the line to `events.jsonl`.
6. Its `collected` goes the same way back, and the panel shows it.

A capture and a discard go the same way; a discard carries no picture.

**The 2 seconds count from the last look, not from the last change.** A browser gives no new picture while the window stands still. The reader then looks at its last picture again (`web/library/src/reader/reading.ts:337`), and each look counts as new (`in_browser.rs:241`). So a report works in a game that stands still, as long as the share runs. Once the share has ended nobody looks, and it is refused.

### 2. The keeper: one piece of code writes the format

A program in `rust/`, in a package of its own so that `npm run dev` need not build the whole developer's tool. It reads requests from its input and writes answers to its output, and ends when its input closes, so it outlives nobody. It lives for the whole run and not for one request, because the collector keeps in memory which results are being written and which tasks were complete (`collecting/mod.rs:116`); two of them at once could mix that up.

It hands `TaskCollector` a `Clips` and a `Pictures` that give the picture of the request. Names, numbers, `.last`, `discarded/`, the most reports waiting (`:41`) and every line of `events.jsonl` stay with that collector, unchanged.

**Refused were:** writing the format in the site's TypeScript (a second writer that has to be kept equal), and packing the recording in the page (the parent's section 15). Packing means compressing a whole picture in the worker, between two readings; raw pixels only have to be copied.

**What the plugin gets by message.** The collector tells all that the plugin reads from the disk today, in one message `tasks`, in `leafpeek run` too. So it is one plugin, which no longer reads the disk.

| Field | What it holds |
|---|---|
| `folder`, `missing` | The place of the task files, and whether there is no such folder |
| `collects`, `why` | Whether anything can be saved, else the reason in one sentence |
| `tasks` | Each task: `id`, `title`, `kind`, `amount`, `seconds`, `delay`, `instructions`, `platform`, `pictures`; `count`; and `newest`, its newest result with `name` and `about` (how many pictures, how long, or that it cannot be read), or null |
| `problems` | One sentence for each task file that is wrong |
| `leftovers` | How many folders of results have no task file |

It comes when the plugin asks, which it does at each of its starts, and right after every `collected` but a `stop`'s: a stop changes nothing on the disk, and what it ended gives a `collected` of its own. So the count, and the result that Discard Last offers, are those after the newest answer. In `leafpeek run` the disk is read for it on a thread of the collector's own.

**One writer for a data folder.** Two that collect into the same folder could take the same number (`keep`, `collecting/mod.rs:418`). With development mode on by itself, two sites from two worktrees, or a site beside `leafpeek run`, become usual. So whoever collects holds a lock on a file of its own in `tasks/`, as LeafPeek holds its folder today (`Files::hold`, `rust/files/src/lib.rs:115`): the keeper, and `leafpeek run` in development mode. `running.lock` cannot serve, since `leafpeek run` holds it whenever it runs (`rust/leafpeek/src/around.rs:181`).

- **The second one runs without collecting.** `why` says that another LeafPeek collects into this folder, and that this one can once the other has ended. It tries again at each start of the plugin.
- **The system frees the lock** when its holder ends in any way.
- **On a disk that knows no locks** nothing is collected, and `why` says so.

### 3. The plugin stays in Rust

The owner's rule for plugins excepts "perhaps … the debugging and development plugins" (`2026-12-30-players-run-leafpeek-in-the-browser-…`, request).

| | Gain | Cost |
|---|---|---|
| **Rust, in the page's program for development (chosen)** | One plugin for both ways of running. The leave to collect stays a field that no plugin file can set (`rust/host/src/plugins/running.rs:512`). The kit is not touched. | It moves into a package of its own, and the reader for development is built apart from the usual one: on the first start some minutes more. |
| TypeScript with the public kit | As the other plugins | The kit would have to let a plugin ask for whole pictures to be saved, or know one plugin by name. Either widens what the kit may do. |
| A part of the page | No plugin | It is not over the game, where the owner needs it, since the overlay draws what plugins draw. A second panel beside that of `leafpeek run`. |

### 4. The door of the local site

**Address:** a name in the reader's own folder, `/reader/<version>/development-results`, in a file that is a route only in development (`.reader.ts`, `official-web-app/next.config.mjs:23`). Three reasons: the worker's policy lets it go there and need not be widened; the library finds it beside its own file and has to name no site; and `proxy.ts` leaves out addresses of this form (`:43`), so Next.js does not cut the body at its 10 MB, which a picture of 2560x1440 exceeds.

**A `GET`** gives the run's secret and nothing else, with `no-store`. **A `POST`** carries one request to the keeper.

**Where each check stands.** A route sees no connection, and may be called only after a body was taken in. So whatever has to come before the body stands in `app/only-ours.ts`, which Node asks before Next.js sees the request.

| Check | For | Where | Refuses |
|---|---|---|---|
| The connection comes from this computer | both | `only-ours.ts` | Another computer |
| No header of a proxy or tunnel is there | both | `only-ours.ts` | Whoever asks through one |
| `Host` is the site's own address | both | `only-ours.ts` | A foreign name that leads to this computer (DNS rebinding) |
| `Sec-Fetch-Site` is `same-origin` | `GET` | the route | Another site or port open in the same browser, and the frame in which a plugin is shut in |
| `Origin` is the site's own address | `POST` | `only-ours.ts` | The same; such a frame has the origin `null` |
| The run's secret stands in a header of our own | `POST` | `only-ours.ts` | A form, a request without the browser's question beforehand, and a page of an earlier run |
| `Content-Length` is there and at most 60 MB | `POST` | `only-ours.ts` | An endless or huge body |
| At most one request is being saved and one waits | `POST` | `only-ours.ts` | A flood. The place is free again when the answer is out or the connection breaks |

- **The secret** is made anew at each start. No other site can read it, since the answer allows no other origin. It is not the text of `shared/development.ts`, which answers whoever connects to its port (`:17`).
- **Another program on the same computer is not stopped,** whoever of its users runs it: only a browser is bound to what these headers say. It can fetch the secret and have files saved. That is accepted for a developer's own computer (2026-12-31).
- **The first three checks exist** (`official-web-app/app/only-ours.ts:48`), but only while one signs in by name. They hold in development mode too from now on, whatever the way of signing in.
- **The limit of 100,000 bytes** (`only-ours.ts:29`) is lifted for this one address, and only in development.
- **A sign-in is not asked for.** The folder belongs to the computer, and in a local site anybody can sign in under any name.
- **No name from the page becomes a path.** The page names only a task, a kind and, for a discard, a result. The keeper takes a task only if a file of `tasks/` has that name, and a result only if it is that task's newest; every other name it makes itself. Width and height must fit the number of bytes.
- **The keeper writes nothing when less than 1 GB of the disk is free,** as the parent's section 14 decides, and says so in its answer.
- **The log** gets the kind and the outcome, never a picture, a reading or the secret.

### 5. On by itself, and how it stays out of what is given out

`npm run dev` makes the reader with a cargo feature for development, as `tried` is one (`rust/web/Cargo.toml:38`), and with a worker that knows the address. The tool puts them where the usual files go, so the page needs no change and does not know. `npm run dev -- --plain` gives what players get.

**The files say which kind they are:** the version of a reader for development has the word `development` in it, and so has its folder and its address.

- A start takes only its own kind. When a build fails, the site starts with the reader made before (`official-web-app/scripts/reader.ts`), but never with one of the other kind; without one of its own it says that no game can be shared.
- Making one kind leaves the other's folder alone. Today a build removes every version made before it.
- Putting a site online refuses a version with that word, and looks for the plugin's words in the file as well, in case a folder was renamed.

| What is given out | Why it holds nothing | The test that shows it |
|---|---|---|
| The reader's program | The feature is off, and `make` takes it only when asked (`tools/build-reader.mjs:72`). Today's file holds none of the words of the plugin or the collector (looked for in the one built from `ef60b268b`: "Unrecognized element", "Discard Last", "events.jsonl", "readings.json"). | Looks for these words in the finished file |
| The worker and the npm package | The other worker's source lies outside the library's `src`, all of which goes into the package | Looks for the address's name in both |
| The site | The route's ending is no route in a build | Asks the built site: 404 |
| The site's reader when it is put online | It is made by the same tool, without the feature (`official-web-app/scripts/site/deploy.ts:39`) | The tool that puts a site online is given one for development, once as it is and once with its folder renamed, and refuses both |
| The overlay | It does not contain the plugin, and only draws | Looks for the same words in the finished file |

Each of these tests is seen to fail once, on files made for development. The overlay is the same in both ways, so its test is seen to fail on a copy into which one of the words was written.

### 6. Where tasks come from and results go

- **Tasks:** `tasks/` of the checkout in which `npm run dev` was started. With several worktrees that is the one whose site runs, and so whose LeafPeek is being tested.
- **Results:** the data folder as LeafPeek finds it, `LEAFPEEK_DATA` or the usual one.
- The start prints both, with the branch.
- **Tests never reach the real folder.** Only tests give `npm run dev` another folder for its settings, as its second argument. The data folder is then the third argument, and `LEAFPEEK_DATA` from outside is not taken, since a developer's shell may name the real one. Without the third argument development mode is off, and the start says so. The keeper gets the folder as an argument too.

### 7. Exact pictures and a browser's

A browser's picture is not the game's own, pixel for pixel, so it cannot stand for one (the parent's section 15).

- **A result says what it is:** `pictures`, `exact` or `browser`, in the recording's notes, in `readings.json` and in the line of `events.jsonl`. `leafpeek run` writes `exact`.
- **A task may say what it needs:** `pictures: exact`, `browser` or `any`; without it, `exact`. The four captures and seven recordings that are open get theirs in this change, each from its own instructions.
- **The panel lists what fits,** and counts the others with the reason: other computer, exact pictures, or a recording, which needs `leafpeek run`.

### 8. Answers that come late, or not at all

**Each request has a number of its own,** which the plugin gives it and which its `collected` repeats. Only an answer with its number ends a wait. Today the oldest capture of a task is taken as answered (`panel.rs`, `answered`).

**Nobody but the panel gives up on a request that is under way.** A site or a worker that gave up earlier would call "failed" what the keeper still saves. The panel waits as long as today, 30 seconds for a capture and 60 for a report or a discard. Then it says "No answer from LeafPeek" and gives its buttons back.

| What | What the developer sees |
|---|---|
| **`saved` comes after the panel gave up** | The panel shows it, and the message `tasks` that follows counts it. It ends no other wait |
| The developer pressed again meanwhile | Two results, since each press is one request; nothing is ever sent again by itself. Both are counted, and Discard Last takes the newer away |
| The connection breaks after the request went out | "The connection to the local site broke: it may still have been saved." The next `tasks` has the true count |
| The connection breaks while the request still waits its turn | It is dropped, and nothing is saved |
| The site is not there | "failed" at once, with that reason |
| The keeper has ended | "failed", with that reason. The site starts it again for the next request |
| The keeper could not be built | `npm run dev` says so and goes on; `collects` is false, and the panel says why |
| No share runs, or the last look is older than 2 seconds | The collector's own sentence, as today |
| The plugin or LeafPeek starts again | The panel begins anew and asks for `tasks`. An answer to a request of before is shown and ends no wait |

### 9. Server part 7

`2026-12-20-server-part-7-the-development-share-s` wants `browser-share`'s page as a React page, so that developers test the picture-taking code of the site. With this item they test the site itself. Assumption: nothing else needs it. Whether it is discarded is the owner's word.

## Acceptance criteria

1. After `npm run dev` without any setting for it, the panel "Development" is among the plugins of the page and, with the overlay connected, over the game. With `--plain` it is in neither.
2. Report, "Item", and the countdown give one new folder in `reports/` with a recording of one picture and `readings.json`, and one line `report` with `saved` in `tasks/events.jsonl`. The recording's pixels equal those that the engine read, byte for byte.
3. The same picture and readings, given to the collector of `leafpeek run` and to the keeper, give the same files and the same line, but for the time, the names made of it, and `pictures`.
4. Capture gives `tasks/<task>/<task>-<n>` and its line; the capture that reaches the amount gives the line `complete` once. Discard Last moves the newest result to `discarded/`, and its number is not given again.
5. A task for exact pictures, one for the other computer and a recording are not offered in the browser, and the panel counts each kind. All task files of the repository load.
6. While the share runs, a report works when the game's window has not changed for 10 seconds. After the share has ended it is refused, and no file is made.
7. **The door.** Each of these requests is right but for the one thing named. It is refused, the keeper is asked nothing, and no file is made. The right request passes in the same test.
   - `GET` and `POST`, each: from an address that is not this computer's; with a proxy's header; with another `Host`.
   - `GET`: with `Sec-Fetch-Site` `same-site`, `cross-site`, and without it.
   - `POST`: with the `Origin` of another port of `localhost`, with `null`, and without one; with the secret of an earlier run, and without one; without `Content-Length`; with one byte more than 60 MB; as the third while one is saved and one waits. After a waiting one's connection breaks, the next is taken.
   - In a real browser, a page of another port and the frame in which a plugin is shut in: neither gets the secret, and a `POST` of theirs is refused.
   - For the checks that stand before the body, the answer comes before the body is sent.
8. A task called `../x`, one that has no file, a result that is not the newest, and a size that does not fit the bytes are each refused, and no file is made outside `tasks/` and `reports/`.
9. The tests of section 5 pass, and each has been seen to fail as section 5 says. A start with `--plain` whose build fails, with only a reader for development there, starts without a reader; and the other way round.
10. **One writer:** of two keepers on one folder, and of a keeper beside `leafpeek run` in development mode, the second makes no file and its panel says why. After the first was ended by force, the second collects once its plugin starts again.
11. **Late and missing answers,** each with a keeper that a test holds up or ends: a `saved` after the panel gave up is shown, counted, and ends no wait of a second request; a second press gives two results and the count two; a keeper that ends gives "failed" with its reason, and the next request is saved; a site that is gone gives "failed"; a keeper that was not built gives a panel that says so; an answer after the plugin started again ends no wait.
12. With less than 1 GB free, as a test tells the keeper, nothing is written and the panel says why.
13. **The reading:** on the owner's Windows computer, with a window of 2560x1440 at 4 pictures a second, 20 reports in a row, each begun when the one before is answered: the step that takes the picture lasts at most 50 ms longer than the median of the steps without one, and as many pictures are read each second as without reports.
14. No picture, reading or secret is in the output of `npm run dev`, in LeafPeek's log or in the browser's kept data after a report. The kept data are as large as before, but for the log's own lines.
15. After Ctrl+C on a Mac, and after closing the window on Windows, no keeper runs.
16. With a folder of its own for the settings and no third argument there is no development mode. With `LEAFPEEK_DATA` naming another folder, and a third argument, a report lands in the third argument's folder, and in the other nothing is made or changed.
17. The tests of `leafpeek run`'s Development plugin pass, changed only where the plugin gets its tasks by message, a request has a number, or a line gains `pictures`.
18. These say it: `docs/recordings.md`, also that only one collects into a folder, `docs/design.md` (12.5), `docs/browser-reader.md`, `docs/privacy.md` (what a local site for development keeps, and where), `AGENTS.md` (how development mode is started), `CONTRIBUTING.md` ("Development mode and collection tasks"), the site's README and the three capabilities.

## Risks

- **A door into a folder on the developer's computer.** Any page open in the same browser can knock. Of the checks in section 4, `Origin` and the secret each stop such a page alone; a reviewer should try to get past them.
- **Next.js:** that a body of more than 10 MB reaches the route whole follows from its source and our matcher (`dist/server/body-streams.js`), and was not tried. If it does not, the worker sends the picture in parts.
- **Development and what players get are two builds.** A fault may show in one alone. `--plain` is there for that, and the measurements of speed and size are made with it.
- **The first start takes longer,** since cargo builds the reader for development in a folder of its own, and the keeper.
- **The plugin's old comparisons** (`cargo dev development`) expect that it reads the disk. Moving that part changes them; how many is not counted yet.
- **Only four of eleven open tasks are captures.** Until recordings follow, the browser serves reports first of all.
