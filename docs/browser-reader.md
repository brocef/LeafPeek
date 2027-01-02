# The files for LeafPeek's reader in a browser

A web page can run LeafPeek's reader itself, as a program compiled for the browser. The player's browser then reads the game, and its pictures need not go to any server. https://leafpeek.app gives its players this reader.

This page says what these files are, how to make them, how to give them out, and what the reader does when it breaks.

How a page starts them, by the file `worker.js` among them, is in [displays.md](displays.md#leafpeeks-reader-in-a-page-of-your-own), with a small page to try it.

## What we give out

| File | What it is | Who loads it |
|---|---|---|
| `leafpeek.wasm` | LeafPeek itself, compiled from `rust/` to WebAssembly: the readers, the Market Analyzer, the tables and the small pictures of letters | every player's browser |
| `worker.js` | the script of the worker that a page starts | every player's browser |
| `plugin-frame.html`, `plugin-guard.js`, `plugin-kit.js` | what [shuts a plugin in](#how-a-plugin-is-shut-in) | every player's browser |
| `plugin-database.js`, `plugin-store.wasm` | what a plugin with a database has besides: the kit's part for it, and SQLite as a program in WebAssembly | the browser of a player who runs such a plugin. None of LeafPeek's own is one yet |
| `own-party_quester.js`, `own-debugger.js`, `own-progression_tracker.js` | Party Quester, the Debugger and the Progression Tracker, which are written with the plugin kit and [shut in](#how-a-plugin-is-shut-in) as a stranger's plugin will be | every player's browser |
| `table-….json`, five files | the game's tables for plugins that ask for them | every player's browser loads those of the items, for these three |
| `packages.json` | every part of the files above, with its version, licence and source | nobody by itself |
| `licences.txt` | every part of that list, and below it the text of its licence | nobody by itself |

- **To download:** 2.2 MB when the web server compresses with brotli, 3.1 MB with gzip and 9.6 MB without. Party Quester and what shuts it in are 0.1 MB of that with either, and 0.8 MB without (31 December 2026).
- **Only the computer that makes the files** contacts anything, when cargo fetches its packages once. A player's browser gets everything from the site it is on.
- **Left out of LeafPeek:** what takes pictures of the screen or draws on it, the commands, and the Development plugin.

**What the licences ask of whoever gives the files out** (this is not legal advice):

| Part | What it asks |
|---|---|
| The packages that are compiled into the program | Their licence texts. **So link to `licences.txt`,** and to `packages.json`. |
| Item and map data | To name OSMS Data Explorer, CC BY 4.0 ([docs/game-data.md](game-data.md)). |
| Names and pictures from the game | They are Nexon's, and no licence covers them. |

**Which packages may be in it** stands in [`rust/approved.toml`](../rust/approved.toml), each with its reason. A new one is approved by a person first ([design, section 2](design.md#2-rules-that-cannot-be-broken)). The parts that cargo does not know, and texts that are in
none of the packages, are in `tools/program-parts/`. The command stops when a part has no text.

## Making the files

```sh
node tools/build-reader.mjs
```

- **It needs** Node, Rust (`rustup` gets the version that `rust/rust-toolchain.toml` names, with what it needs for WebAssembly) and a Clang that can make WebAssembly, for SQLite: the Mac's own can. It needs no package of npm's.
- **The result** is one folder, `build/reader/<version>/`, or below `--to FOLDER`. A version of the same kind that the command made there before is removed.
- **What is made is public.** So the command stops when a file would tell of this computer's folders or its user. `tools/program-parts.mjs` knows what may not be told.
- **It holds nothing of LeafPeek for development,** the plugin that saves reports and captures. The command looks for its words in every file, and stops when one stands there (`tools/development-words.mjs`). A version for development has the word `development` before its checksum, as in `0.4.0-development-3f2a91c07b4e`.
  `--development` makes one: with the plugin, and with the worker `web/library/reader-development/worker.js`, which sends its requests to the local site. Never give it out.
  The worker asks the address `development-results`, beside its own files, and only a site that was started for development answers there: with `GET` it gives our own page a secret, and with `POST` it has one request saved. The worker names each request, since a
  browser sends one again by itself when its connection ends without an answer; the site saves only one of each name.
- **`worker.js` is not built here.** It is in the repository (`web/library/reader/worker.js`), and `npm run build:reader` makes it anew, with the one for development. So are the scripts for plugins (`web/plugin-kit/built/`, `npm run build:shut-in`).

**The version** is LeafPeek's own with a checksum of the files, such as `0.4.0-3f2a91c07b4e`. So one address never changes what it holds. The same source gives the same version on computers with the same compilers; another Clang can give another version of the same source.

## Giving them out

Any web server can do it, under an address that ends in `/<version>/`:

- **Compress them,** best beforehand with brotli. The command does not.
- **Let browsers keep them for a year** (`Cache-Control: public, max-age=31536000, immutable`).
- **Name the type** of `leafpeek.wasm` (`application/wasm`).
- **A policy for the worker** can allow it nothing but this folder: `default-src 'none'; script-src <host>/<folder>/ 'wasm-unsafe-eval'; connect-src <host>/<folder>/`. The program needs `'wasm-unsafe-eval'` to be compiled, and nothing more; no text is run as a script. The tests run under it.
- **`plugin-frame.html` needs another policy, in the place of that one.** A browser holds to both when it gets two, and the other one forbids this file's script. [What it says](#how-a-plugin-is-shut-in) stands below. Do not let browsers keep this file for a year either, so that a new policy reaches them.

**The version** is LeafPeek's own, from `rust/Cargo.toml`, with a checksum of the files, such as `0.4.0-3f2a91c07b4e`. The same source gives the same version and the same bytes on computers with the same compilers; another Clang can give another version of the same source. Either way one address never changes what it holds.

**Browsers:** Chrome and Edge from version 91, Firefox from 89 and Safari from 16.4, for the vector instructions of WebAssembly. No player is left out by it: the page needs `MediaStreamTrackProcessor` before that, which only newer versions of Chrome and Edge have.

**How long a page waits,** in Chromium on a Mac that did much else at the same time (2026-12-27, the median of 5). The files came from the same computer, so a player's download comes on top. For comparison, the reader of version 0.3, in Python, whose files were 20 MB at best:

| Milliseconds | 0.3 | Since 0.4 |
|---|---|---|
| until LeafPeek is loaded | 2,659 | 23 |
| until the first picture is read | 3,325 | 167 |
| a later picture | 58 | 14 |

## How the parts lie

`web/library/src/reader/work.ts` is the worker, and `rust.ts` beside it loads the program. The program is `rust/web` with the feature `page`; `rust/web/src/page_exports.rs` says how the two talk. What the reader of 0.3 kept in a player's browser, this one opens.

## How a picture reaches the program

The browser hands over a shared picture as a frame (`VideoFrame`), often in the form of video, and LeafPeek needs its red, green and blue. `web/library/src/reader/pixels.ts` knows four ways to them:

| Way | What it does | What it costs at 2560 x 1440 |
|---|---|---|
| `own` | copies the frame as the browser holds it (`copyTo`), and LeafPeek's program makes the colours | 0.1 ms and some 3 ms for the colours. Our made-up frames in the graphics chip took 1.6 ms to copy |
| `copy` | the browser copies the frame into the program's own memory (`copyTo`) | 0.5 ms for a frame in ordinary memory, 7 ms for one in the graphics chip's |
| `graphics` | draws it on a canvas in the graphics chip and reads that back | about 3.5 ms for either. For frames in ordinary memory the browser then holds some 800 MB more |
| `plain` | draws it on a plain canvas and reads that back | 4.6 and 8.4 ms. For frames in ordinary memory the browser then holds some 550 MB more |

Measured on 30 December 2026 in Chromium 159 on an Apple M5 Max, with made-up frames. No browser says where a frame lies. A real shared window in Chrome on a Mac, measured the same day at 1920 x 1050, behaved like one in the graphics chip: 7.1 ms by `plain`, 5.6 by `copy`, 3.5 by `graphics`, and 0.1 for the copy that `own` makes.

**How LeafPeek makes the colours.** Video holds brightness for each pixel, and colour once for 2 x 2 pixels. Chromium gives a pixel its block's colour when the frame lies in ordinary memory, and smooths the colour between the blocks in the graphics chip. `rust/picture/src/video.rs` does both. The first gives the canvas's very colours. The second is off by 1 at most, in 0.03 % of the pixels (Apple M5 Max; 13,876 recorded pictures, none of which read differently).

- **LeafPeek tries `own` first.** The first three pictures of a share are drawn on the plain canvas, and what the program makes of the copy is compared with that. So LeafPeek finds the browser's rule, or that neither fits. When the colour lies in blocks, the browser's own `copy` is quicker, so LeafPeek tries that too and keeps `own` in reserve.
- **Then, or when neither fits, it chooses among the other three.** The next three pictures go every way. The plain canvas's pixels are read, and the others are compared with them. A way with one other value is out. Of the rest the quickest is taken; the copy also when it takes up to half as long again, since it needs the least memory.
- **The choice begins anew** when the size, the format, the visible part or the colour space changes, and with each share.
- **While `own` is the way, it is compared again every two minutes,** counted by the pictures' own time. The browser may move the pictures between the graphics chip and ordinary memory during a share. Its rule for the colours changes then, and nothing in the frame says so.
  - One picture with colour in it is drawn on a plain canvas, which goes at once, and LeafPeek reads that. When its own colours do not fit any more, it says so in the console and chooses anew.
  - A picture that tells nothing, such as a grey one, is followed by another try ten seconds later.
  - Two minutes, because a comparison is dear for one look and cheap over that time. It makes the look some 15 ms longer at 2560 x 1440 (9 become 25 ms in play), and there are 200 ms between two looks at the quickest pace. The browser's graphics process holds some 200 MB more for about a second.
  - Formats with red, green and blue are not compared again: they have no such rule. And of every picture in ordinary memory that is drawn the browser keeps something, 270 to 430 MB after 80 comparisons. With pictures in the graphics chip nothing stayed.
- **A copy that fails** means the plain canvas from then on. Two minutes later the ways are tried again, once in a share.
- **After a copy that gives no answer within 5 seconds nothing is copied any more,** in this share or another, until LeafPeek starts anew. The browser may still write into the room that it was given, so that room is neither used nor given back.
- **A picture without colour does not count,** since it would not show a difference.
- **The graphics chip is tried only for some formats.** With I420 and I422 it mixes the colours of neighbouring pixels.
- **Whenever a copy is missing or fails,** the plain canvas is there, which every browser has. The table in the work item's spec has every case.
- **The browser's console says what was chosen,** once for each choice: `LeafPeek gets this share's pictures (NV12, 2560 × 1440) by "own", with the colour smoothed. ...`, with the time of a copy and how far the colours were off. For the other ways it names each one's time.

A copy takes a moment in which the worker goes on: a click is handled, but no other picture is begun. When the share ends meanwhile, the picture is dropped, and nothing is drawn any more, also when the copy fails.

## How a plugin is shut in

Plugins that a player loads from a file will come from strangers. Each will run so, and LeafPeek's own too. **So far Party Quester does,** since 31 December 2026. LeafPeek's other plugins are still inside its program. The reader's worker can load a stranger's ([below](#plugins-from-files)), and a page that asks for it has a page "Manage plugins" ([displays.md](displays.md)).

```
the page ── hidden frame, sandbox="allow-scripts"
   │              └── the guard, a worker of LeafPeek's
   │                     │        └── the kit and the plugin, a worker that the guard makes
   └── the reader ───────┘
       a worker       a channel
```

**What protects the player is the browser,** by two things:

| | What it does |
|---|---|
| `sandbox="allow-scripts"` on the frame | The browser gives the frame an origin that equals no other. So the plugin has nothing of your site: no sign-in, no storage, no files, and no permission that a player gave it. It has nothing of another plugin either, but for [one thing in Safari](#in-which-browsers) |
| The policy of `plugin-frame.html` | The frame and its workers may load nothing and connect to nothing |

**The policy:**

```
default-src 'none'; script-src 'sha256-…' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts
```

- **The checksum** is that of the one script in the file. It changes with the version. `framePolicy` in `tools/plugin-files.mjs` gives the whole policy for a file.
- **It allows WebAssembly,** since 2027-01-01, which [a plugin's database](#a-plugins-files) needs. `'wasm-unsafe-eval'` allows no text to be run as a script, and WebAssembly reaches nothing that the plugin's JavaScript does not. An endless loop in it can go on for a while after the plugin has ended. In Chromium and Firefox one in JavaScript goes on as long. In WebKit it is longer, and there no plugin of a stranger runs.
- **The first three parts stand in the file itself too,** so a plugin cannot reach the internet where a server forgets the header. The last two count only in the header.
- **A server that cannot work out a checksum** may write `'unsafe-inline'` in the header in its place. The browser holds to the file's own policy as well, and that one names the checksum, so no other script runs. Leave out nothing else.

**Your page's own policy** needs one entry, if it has a policy: `frame-src <host>/<folder>/plugin-frame.html`. Name this one file and not `'self'`: a frame could otherwise lead itself to any address of your site, with something in it. One thing stays possible: a browser does not count what stands behind a `?`, so the frame's document could load its own file again with something there, and your server would get that request. Only the script in that document could do it, which is LeafPeek's: a plugin runs in a worker, and a worker can lead nothing to another address.

**What the guard does.** It stands between the plugin and the reader, and passes on texts, and the bytes of [a file](#a-plugins-files) that a text has announced. It ends a plugin that sends anything else, or more than 1,000,000 letters at once, or too much over time. The reader checks the same once more (`web/library/src/reader/plugins/`).

**How much is too much:** 200 messages or 4,000,000 letters a second. The guard counts them over 10 seconds and the reader over 20. Both can stand still for a while in a hidden page on a busy computer, and what an honest plugin said meanwhile then comes all at once. `allowed.ts` works the numbers out: a plugin that writes 100 lines a second, the most that the kit lets out, and draws 25 times a second is not ended when each of the two stands still for 5 seconds. LeafPeek asks for 5 drawings a second at most.

**A plugin's own words** on why it could not start, and the lines that it had written by then, are put on one line each by the reader. Marks that turn the direction of writing, and characters that control a screen, are replaced, and so is half a letter, which JavaScript's texts can hold. So a plugin cannot write what looks like a line of LeafPeek's own.

**Its log stands in the browser's console too,** since no page shows it: the kit writes each line there with the plugin's name before it, and why the plugin could not start. That is for whoever writes plugins. Nothing of it goes to the reader's `lines()`.

**How LeafPeek speaks to it.** The page's worker carries JSON texts between LeafPeek's program and the plugin's channel (`rust/web/src/shut_in.rs`, `web/library/src/reader/work.ts`).

- **LeafPeek never waits for a plugin.** It sends what the picture says and reads on. Only the view waits for the drawings, 50 ms at most.
- **A drawing that comes later** is shown as well: the view is made once more, in which all that are late have their drawings, and not once for each. A plugin that still owes an answer from an earlier look, or that still loads, is waited for neither with the look nor with those that are late, until it has caught up.
- **Of a plugin's log** at most 1,000 lines, or 7,260,000 bytes as they are sent, are read between two of LeafPeek's steps, and reading them may take a fifth of the time. What is more is left out, and the log says once how many lines are missing. An honest plugin loses none by this: the kit lets out 100 lines a second of 2,000 letters each, and 600 of the longest gather at most while somebody stands still for 5 seconds.
- **One state is on its way at a time.** Behind it only the newest waits, so a plugin that stood still does not have to catch up with old ones. Events and clicks all go to it, in their order.
- **Whose a drawing is** goes by the channel on which it came, and by nothing that is written in it. Each start has a new channel. What still comes on an old one is dropped, also when LeafPeek itself was started again in between.
- **After a click** a drawing gets a view of its own, however late it is, so that the player sees what the click did.
- **When a drawing took longer than 10 ms to read,** the next one of that plugin waits for LeafPeek's next step. Only the newest waits.
- **A plugin that is turned off** has 2 seconds to end by itself. It is started again only when the old one is gone.
- **A file of the kit that cannot be loaded** is not the plugin's fault: it is tried again, and the plugin stays on ([When a plugin goes wrong](#when-a-plugin-goes-wrong)).

**What it costs,** measured in Chromium on a Mac with a shop open (2026-12-30): the last drawing of one plugin was there 0.5 ms after the look and those of four after 0.6 ms, each the middle of 64 looks. LeafPeek's own work for a look, about 8 ms, was not measurably longer.

**What a flood costs,** measured on the same Mac on 2026-12-30, by `node tests/browser/measure/flood.mjs`: as many texts as a plugin gets through at once before its guard ends it were given to LeafPeek's program one right after the other, in a worker in Chromium and in the way in which the reader hands them over. Each kind was tried 15 times, and the time is that of all its texts together.

| Texts | Median | Longest |
|---|---|---|
| 2,000 lines for the log of 12,000 letters | 38 ms | 45 ms |
| 2,000 lines of 2,000 letters, each written as `\u0061` | 39 ms | 42 ms |
| 2,000 lines of 20,000 Korean letters | 19 ms | 20 ms |
| 2,000 drawings of 20,000 letters | 5 ms | 5 ms |
| The same with Korean letters, which take three bytes each | 19 ms | 22 ms |
| 40 drawings of 990,000 Korean letters | 9 ms | 11 ms |
| 40 drawings with 490,000 numbers each | 30 ms | 33 ms |
| 40 drawings of lists in lists | 47 ms | 50 ms |

These times are from a Mac that was busy with other work. On the same Mac with little else to do (a load of 8) the longest of all was 42 ms.

**What keeps it low:** copying the letters is what costs time, and of all these drawings only the newest is ever looked into. So of one plugin at most 8,000,000 letters are copied between two of LeafPeek's steps (`between-steps.ts`). Of the drawings beyond that the newest waits for the next step, and a line is counted but not copied. Before this, 40 drawings of nearly 1,000,000 Korean letters took up to 98 ms.

**What is no protection:** the kit takes every name away from the plugin's worker that no plugin is promised, such as `fetch`. That is so that plugins do not come to rest on it. WebGPU, by which a plugin could use the graphics processor, goes with them. A plugin that got around the kit would have it in Safari.

**What this does not stop:**

- A plugin can keep the processor busy and fill the memory. The browser may go on working on it after LeafPeek has ended it, and no page can see that.
  - **Most loops had ended soon:** in Chromium after 2 to 13 seconds, and a sort of 30 million numbers after 40 at most.
  - **Calls that are made to last went on for more than 60 seconds** in Chromium and in Firefox, each keeping a processor core busy (measured on 1 January 2027 by `tests/browser/measure/loops.mjs`). It gets nothing to see by that.
  - **Loading the page anew does not end them.** Closing the tab does, within 1 to 5 seconds. In Firefox all tabs of the site have to be closed.
- It can draw wrong numbers.
- With the browser's developer tools open, the browser itself may fetch an address that a script names for them (`sourceMappingURL`). This was not tried.

### A plugin's files

A plugin has up to 5 MB of its own ([docs/plugins.md](plugins.md#files)). They lie among LeafPeek's files and are saved, taken out and deleted with them: those of LeafPeek's own plugins in `plugin-data/<name>/`, those of a plugin from a file in `loaded/<name>/data/`. So one that stands in for a plugin of LeafPeek's gets at nothing of that one.

**How one goes over.** The plugin says in a text what it wants: `{"type":"file","does":"write","name":"list.json","bytes":120}`. When it writes, the bytes come right after that as a message of their own, which is handed over and not copied. LeafPeek answers with what came of it, and with the bytes of a file that is read.

| What | Who looks |
|---|---|
| Bytes come only right after a text that announced them, and are just as many | the guard and the reader (`allowed.ts`), then LeafPeek's program |
| One thing at a time: the next only after the answer | the guard and the reader |
| In 10 seconds at most three times the room, which is 15 MB. Each time counts as 65,536 bytes at least | the guard and the reader |
| The name, the size of a file, the room and the number of files | the kit, so that the plugin's author is told; then LeafPeek's program (`rust/web/src/shut_in/own_files.rs`), as if nobody had looked |

- **Whose file it is** goes by the channel, as with a drawing. A name can hold no folder, so there is no way to another's.
- **A plugin that breaks one of the first three** is ended, since the kit never does. One that asks for a wrong name or too much is told so, and goes on.
- **The kit waits by itself** before the third is reached. So a plugin that saves very often gets slower, and is not ended for it. Only one whose own `async` function needs more than 10 seconds because of this is ended as hanging, as with any other start that takes too long.
- **1 MB of the 15 is kept back until the plugin is told goodbye,** so that there is room for what it saves at its end. What does not fit then either is given up at once, and the plugin's log says so.
- **Whole or not at all:** LeafPeek touches the file only once all its bytes are there, in one step. A worker that ends meanwhile leaves the old one.
- **What is added to a file** of more than 65,536 bytes changes only its last parts of 4,096 bytes, so only those are saved in the player's browser. A smaller file is saved whole.
- **When LeafPeek ends** the plugins are told first, and have 2 seconds to save. What there was to save before that is saved meanwhile, so one that is slow to end puts off nobody else's. One that has not ended by then is ended, and its log says so. A tab that is closed may give them less.

- **How much there is room for** also depends on what everybody else has (below). The guard knows with how many bytes a write can have room. It asks the reader before it hands over more, with the text alone, so what is refused never reaches the reader's process.

**A database** (a plugin whose manifest says `database: true`, since 2027-01-01). SQLite runs in the plugin's own worker and has the whole file in its memory. LeafPeek has the file too, to save it. So a database takes its size twice, and a plugin should sum up or remove what it no longer needs ([docs/plugins.md](plugins.md#a-database)). Both sides keep to this:

- **What changed goes over,** in parts of 4,096 bytes and in pieces of at most 1,000,000. All of one hand-over is of one moment. LeafPeek gathers the pieces beside the file and puts them in with the last one, in one step. So a plugin that ends in the middle leaves the old file.
- **Each hand-over names the version of the file on which it rests.** LeafPeek refuses one that rests on another. After an answer that did not come or was no clear yes, the kit asks how the file stands before it does anything else.
- **The last changes go over at the goodbye.** For them the kit keeps back as much as the plugin may have in all, out of the three times of the table above. For one of LeafPeek's own with a database that room is 185 MB, and for one from a file 5 MB as before.
- **What had no room is told to the player.** While the plugin runs its changes can be taken yet, and its page says that new records are not being kept. When it closes its database or ends and LeafPeek never took them, the log says so, and the page says since when nothing was kept, until the player presses "OK" there. It is noted in `<folder>.not-kept.json` beside the plugin's folder, from the first refusal on: so it is also told after the tab was closed, the browser was ended or LeafPeek broke. When a later hand-over is taken, the note goes again. This note is LeafPeek's own: also for a plugin from a file it counts in row 4 [below](#who-gives-up-room-first) and is saved by itself, since it is needed just when the plugin's own room is full. It has less than 300 bytes, is written once however often the same changes are refused, and no plugin can name it.
- **After a very large change or question the plugin is started anew, once.** SQLite's memory never becomes smaller. So when it has more than 100 MB beyond the file, everything was taken and the plugin has changed nothing for 5 seconds, LeafPeek ends the plugin as if it were turned off, and starts it again. Nobody counts that as a fault, and events that come meanwhile wait.

### Plugins from files

The reader's worker looks at such a file, loads it, goes back from it and removes it (`web/library/src/reader/plugins/loading.ts`). What becomes of it is decided in LeafPeek's program (`rust/host/src/plugins/loaded.rs`). LeafPeek goes on meanwhile, and so do its other plugins.

**All of one plugin lies in one folder,** `loaded/<name>/`:

| | What |
|---|---|
| `plugin.js` | its file, as the player chose it |
| `agreed` | what the player agreed to that it gets, as a list of words such as `reads:shop`, `events:died` and `database` |
| `settings.yaml` | its settings |
| `data/` | what it keeps |
| `copy` | only until a copy of LeafPeek's own plugin's files is made for it (below) |
| `title` | the title of a plugin that was removed and whose data stayed |

The name is the one in its manifest, of `a` to `z`, digits, `_` and `-`. So no name leads to another folder, and no two differ only by capitals.

1. **The browser is asked first** whether it keeps such plugins apart ([In which browsers](#in-which-browsers)): before a file is taken, and before a kept one is started. A yes holds until the page is loaded again. After a no it is asked again when the player tries again.
2. **Looking at a file runs none of its code.** The answer has what the player is to be told: its name and title, what it reads, whose place it takes, and what it asks for beyond the version that is there.
3. **Loading takes only the file that was looked at,** by its checksum, and only when everything new in it was agreed to. Everything that can be wrong is found before anything is changed. There has to be room for the file and for the 5 MB that it may keep. If there is not, the refusal says so and how much is missing.
4. **The one before it has 2 seconds to save,** and the new one starts after that. The first file of a name is turned on, also when its manifest says `on: false`, since the player has just asked for it. An update stays on or off as it was.
5. **What the player agreed to is kept and compared at each start.** A newer LeafPeek can give a plugin more than the one that asked: another panel to one that reads all, or other players' names. One that would get more than was agreed to does not run, and LeafPeek's own runs where it stands in for one. The list says what is new, and `start_kept` starts it once the player has agreed. If the page closes between the writing of the file and of `agreed`, the player is asked once more.

**One with the name of one of LeafPeek's own plugins stands in for it.** It has that one's title and its place in the list, and nothing of its files or settings is touched.

- **A copy** of the own plugin's files and settings can be made for it, while nothing of it is there yet, neither files nor settings. The copy is made right before its first start, when the own one has ended. Until then a file `copy` in its folder says that it is still to be made, so a page that closes in the middle spoils nothing: the next start makes it anew. No copy is offered where it would not fit, or where it could hold other players' names.
- **"Go back"** starts the own one again, with everything as it was, and with what the page last handed over (`reader.hand`) while the other one had its place. The other one keeps what it has, and goes on with that when the player starts it again, for which its file is not needed.
- **One that LeafPeek turns off gives the place back by itself,** whatever the reason: it cannot start, it did not answer, it ended too often, it is silent, or another plugin ended while it ran. The player is told why. It is not tried again until the player starts it. One that the player turns off keeps the place.
- **A kept file that a newer LeafPeek refuses** does not run. The own one does, and the list says why, with no `version` of it: by that a page knows that starting it would only fail.

**Removing** takes the file away, and with it all that the plugin has kept if the player wants that. Then every run of it is ended at once, also one that was turned off just before and still saves, and only then its folder goes. If the data stay, another plugin of that name would get them. So a look at its file names the earlier one (`left_by`), and the player has to agree to it.

- **After an end that was forced or not asked for, the next plugin of that name waits 45 seconds,** also when its file was removed or gone back from meanwhile: what is left of the old run may still keep a processor core busy. LeafPeek's own never waits for that.
- **How long it takes is measured** from the moment at which a state goes to it until its drawing is back, and told as an average of ten. So it holds the way there and back too, and the waiting while the computer is busy.
- **What was stopped stays off,** also when the page is loaded again or LeafPeek is made anew after a fault, until the player starts it. This is noted in `settings/loaded.json`, a small file of LeafPeek's own, so that a plugin which has used up its room cannot keep the note from being saved. When that file cannot be read, no plugin from a file starts by itself.
- **When LeafPeek starts, its own plugins come first.** Those from files start once LeafPeek's own have drawn, or after 5 seconds.
- **Two of strangers with the same title** both get their name behind it, as in "Kill Counter (kills_2)". A short title that two have is left out.
- **Other players' names** stand in a shop (its seller and its title) and in "Character Info". A plugin from a file gets neither: `NAMES_OF_OTHERS` in `rust/host/src/plugins/names_of_others.rs` says so, until it is decided whether one may that says it reads them. Nor does it get what a page hands over (`reader.hand`), since LeafPeek cannot know whether names are in it. The page is told so ([displays.md](displays.md)), and the plugin's own log says it once, so that nobody wonders why a copy of Party Quester shows no party.

### Who gives up room first

All that LeafPeek keeps for one player in a browser has a limit. Four rows say who stops first. Rows 2 to 4 may grow only while **LeafPeek's own files** together stay within their numbers. What plugins from files have takes nothing from them:

| | What | May grow while LeafPeek's own files are within |
|---|---|---|
| 1 | What plugins from files have, everything below `loaded/` but LeafPeek's notes `data.not-kept.json` | 50 MB and 200 files for all of them together, the plugins themselves and their settings among them; and only while **everything**, LeafPeek's own files included, is within 180 MB and 1,800 files |
| 2 | Databases of LeafPeek's own plugins, by their names (`*.sqlite3`, and what SQLite lays beside them) | 180 MB |
| 3 | New small pictures of items | 200 MB and 2,000 files |
| 4 | Settings, sessions and all other files of LeafPeek and its own plugins, whatever their size | 220 MB and 2,200 files. Beyond that nothing at all is saved |

**Everything together** has at most 270 MB (270,000,000 bytes) and 2,400 files. The rows do not pass that by themselves. This limit holds even if one of them has a fault.

- **What does not grow is always saved,** also where there is too much already. So nobody is kept from making something smaller.
- **What an older version kept is opened whole,** however large it is. Only what is new has to fit.
- **A plugin from a file is refused** before anything is touched: its write fails with "there is no room for it", and its page tells the player, until there is room or the plugin has written that file smaller, or removed it.
- **A store of LeafPeek's own is held back by itself.** The save leaves it as it was last, and saves everything else. `current().keeping.heldBack` names it, and the page tells the player ([displays.md](displays.md)). What is new in it stays in memory. Once there is room, the next save has it, with all that changed meanwhile.
- **What belongs together is held back together,** so that what is kept of it is of one moment: all databases of one plugin, with the files that SQLite lays beside them; or all that a plugin from a file has. With a picture of an item the list `items/seen.json` is held back too, since it would name a picture that is not there.
- **What one step changes in two files has to lie in one row.** When a session ends, the Tracker adds it to `sessions.jsonl` and removes `current.json`. Were the first held back and the second not, the session would be in neither. So a list of sessions stays in row 4 however long it is, and the older lists, `sessions-1.jsonl` and so on, lie in the same row. A plugin of LeafPeek's own that moves something from a file into its database, or the other way, must not remove the old before the new is saved: nothing here guards that, and no plugin does it today.
- **A store that is held back counts as it is kept,** not as large as it has become in memory. So it takes no room from the others.
- **Only sizes are looked at,** so this makes a save no slower, however much there is.

`web/library/src/reader/room.ts` decides it for a save, and `rust/host/src/plugins/room.rs` for a single write. `tests/room.json` holds both to the same cases.

### When a plugin goes wrong

`rust/host/src/plugins/blame.rs` holds the rule as one function. `web/library/src/reader/plugins/watch.ts` finds out what has ended.

| What happens | LeafPeek's own | From a file |
|---|---|---|
| An error in one of its functions | is written into its log, and it goes on | the same |
| An error while it starts | off, and its page says why | the same |
| It hangs: it owes a drawing, and its guard has answered 10 questions meanwhile, one second apart | started again; nobody else is blamed | off at once |
| It keeps a database and is not ready after 60 such answers ([below](#a-plugin-with-a-database-has-longer-to-start)) | started again; off at the fifth time in a row | started again after 45 seconds; off at the third time in a row |
| It ended, and its guard with it | started again | off |
| Its guard ended it for what it sent | started again; off at the fifth time in 10 minutes | started again after 45 seconds; off at the third end in 10 minutes |
| Any other end | started again; see the pauses below | the same as in the row above, and counted with it |

- **All plugins share one process of the browser,** so one that fills its memory ends every other. Nobody can see which one it was. When one of LeafPeek's own ends with its guard while a plugin from a file runs, those from files are stopped first and stay off until the player starts them again. LeafPeek's own come back at once.
- **LeafPeek's own wait before a new start:** not at all after the first end, then 5, 15, 30 and 60 seconds, and 60 from there on. After five minutes without an end this begins anew. While a plugin from a file runs, and for a minute after it stopped, they wait for nothing after such an end and the pause does not grow.
- **One from a file that hangs is off at the first time** (since 1 January 2027), since each new run could leave the browser one more thing to work on. Its page says: "… did not answer, and was turned off. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough." The last two sentences also stand there when it is off for what it sent, for other ends, or since its database was not ready. One in the place of LeafPeek's own gives the place back: the notice stands for 10 seconds, and "Manage plugins" keeps the words.
- **Time asleep or frozen is not counted.** The 10 seconds are 10 answers of its guard, and a question counts only when the reader asked it on time. So a plugin that is ended right after a sleep had owed its answer for 10 seconds awake.
- **A good plugin that needs more than 10 seconds** while LeafPeek is awake is turned off all the same: [plugins.md](plugins.md#when-something-goes-wrong) says how an author avoids that.
- **The 45 seconds** give the browser time to be done with the old run, which mostly is enough and is no promise. Turning a plugin from a file off and on, or loading it again, does not start it earlier when a run of it was ended, or did not end by itself within the 2 seconds that it has to save. They are kept in memory alone, so after a new load of the page the player can start it at once.
- **A new run gets** the events that came in the pause, and what your page handed the plugin last.
- **An end counts from the plugin's last answer,** not from when it was noticed.
- **A plugin's page says how often it was started again,** and its log says why each time.

**The browser does not say when a plugin's process ends,** so the reader asks each guard once a second. Silence alone ends nothing, since a hidden page on a busy computer is given little time:

1. A guard leaves two questions in a row unanswered. A new guard without a plugin is started beside it, in the same process.
2. Both are asked, once a second. When the new one has answered three times and the old one not once, the old one has ended. One that falls silent only now, and has not answered since the new one was started, is judged with it: the new one then answers three times more. So all that end together are started again together.
3. When the old one answers first, nothing has happened, and the new one is taken away.

A question that the reader itself asked more than half a second late does not count. After 30 seconds of silence the new guard is started in any case. One that does not answer either is replaced, because the process can end with the new guard already in it.

**A plugin that cannot be loaded** is on, says so on its page, and is tried again after 10, 20, 40, 80 and then always 160 seconds. This is so when

- one of its files is missing or does not come within 60 seconds. `plugin-frame.html` is asked for at each start: a page that is older than the site no longer finds it, and only loading the page anew helps. One that runs already goes on;
- no guard answers, neither its own nor five new ones, or ten for a plugin that had answered before. Your page's policy may forbid the frame then.

**Before that, the player reads soon that a frame does not start.** To find out for sure takes more than a minute, as above. Until then the plugin's page and the overlay say: "The browser does not seem to start it. LeafPeek goes on trying."

- **When it is said:** the browser is done with the frame (`load`, or `error`), and the frame has not said "ready" 5 looks later, one second apart. A look that came late does not count. Where the browser says nothing of the frame, it takes 15 looks.
- **When it goes:** as soon as the frame runs, or its guard has answered. When the plugin is given up, the words for that take its place, and they stay while it is tried again.
- **It ends nothing,** and nothing is ended sooner for it. So a wrong guess costs one sentence for a moment, as where the site takes more than 15 seconds to give out the file.
- **A frame that runs** is never said not to start. When its plugin hangs then, or its guard is silent, the rules above count, with their own words.

#### A plugin with a database has longer to start

A plugin whose manifest says `database: true` opens its records before it is ready, and has the whole file checked. That takes long with very many records or on a slow computer.

- **It has 60 answers of its guard in place of 10** (`OPENS_WITHIN` in `rust/host/src/plugins/run.rs`), until it has said that it is ready. From then on the 10 hold for it too. A plugin without that line has 10 from the beginning.
- **From the third second on** the view has `starting: true` for it. "Manage plugins" says "Is still starting." in place of "Runs." Its page and its card on the Overview then say in the place of the empty panel: "It is still starting. With many records this can take up to a minute." It is no problem. It is left out while the browser does not seem to start the frame, since the page says that then.
- **When the time is over** it is ended, and its page says that it was not ready after 60 seconds. Such ends are counted in a row, also for LeafPeek's own: a check that always needs longer would else keep a processor core busy for ever. The clock has no part in it, since on a busy computer the guard answers late and one try can take many minutes. The count ends when the plugin was ready once, or when the player turns it on.
- **While it is tried again,** its page keeps the sentence that it was not ready, and no longer says when it starts again.
- **Once it is off for that,** its page says: "Its records could not be opened in time. They are kept as they are." For one from a file it adds: "If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough." The player can turn it on again, and then it is counted anew.

What a page hears of a frame, measured on a Mac on 2026-12-31 by `node tests/browser/measure/frame-starts.mjs`, five times each, in milliseconds after it was made. "Ready" came only from the frames that ran, and within 6 milliseconds of `load`.

| The frame | Chromium | Firefox | WebKit |
|---|---|---|---|
| runs | `load` after 3 to 5 | `load` after 3 to 6 | `load` after 3 to 6 |
| is refused by the page's policy | `load` after 1 | no `load`, but `error` after 2 to 3 | `load` after at most 1 |
| is refused by its own policy, or by `X-Frame-Options` | `load` after 2 | `load` after 22 to 46 | `load` after 3 to 5 |
| is there, and its script is refused | `load` after 2 | `load` after 5 to 11 | `load` after 4 to 5 |
| has no file at its address | `load` after 2 to 3 | `load` after 2 to 5 | `load` after 4 to 6 |
| loses its connection | `load` after 2 | nothing | nothing |
| gets no answer from the server | nothing | nothing | nothing |
| is refused by the browser itself, as for an extension (`net::ERR_BLOCKED_BY_CLIENT`) | `load` after 2 | not tried | not tried |

So the sentence is there after about 5 seconds, and where the table says "nothing" after about 15. No real extension was tried. One that blocks a frame in Firefox or Safari may leave the page without a word, and then it takes the 15 seconds.

### In which browsers

| | Chrome, Edge, Firefox | Safari |
|---|---|---|
| LeafPeek's own plugins | run | run |
| Plugins from files, by strangers | may run | **are not loaded at first** |

**Why not in Safari,** for two reasons. In WebKit, its engine, all plugins share the browser's `caches`. What one writes there another can read, also after the browser was started anew, and it stays when the player deletes LeafPeek's data. So a plugin could keep something that nobody knows of, or hand it to another plugin. LeafPeek's own do not use `caches`. And an endless loop in WebAssembly goes on there after its worker has ended, which no page can see or stop.

**The browser is asked, and not its name, but for WebKit:** `keepsPluginsApart` in `web/library/src/reader/plugins/keeps-apart.ts` makes a frame, tries in its worker whether any storage opens, and removes it. It says no as well when no answer comes. In WebKit it says no without trying, also should a newer one keep storage apart: a site that is online would else load strangers' plugins there at once, loops and all. It knows WebKit by the browser's description of itself, which has `AppleWebKit/` and not `Chrome/`, also in a worker. This no stays until somebody has measured those loops in that WebKit; `tests/browser/plugin-apart.test.mjs` says what. Every browser on an iPhone is WebKit too. Where the answer is no, no plugin from a file runs: LeafPeek's own run in their places, and one that stands in for none says why it is off. Nothing of them is lost.

### The tests

They run in Chromium, and in the Firefox and WebKit that Playwright keeps, where they are on the computer.

- **`tests/browser/plugin-ways-out.test.mjs`** has a hostile plugin try every way out that we know, in a worker that still has all its names. It tries each way in an ordinary worker too, to show that the test would have seen it. In Chromium and Firefox the site has the player's permissions there, such as that for notifications, and the plugin has none of them. These tests can give WebKit neither permissions nor a certificate, so there it is tried without them and over http alone.
- **`tests/browser/plugin-apart.test.mjs`** has two plugins look for what they share, and asks each browser how it describes itself.
- **`tests/browser/plugin-channel.test.mjs`** has plugins send what they should not, loop without end, and be honest while everybody else stands still.
- **`tests/browser/built-as-a-strangers.test.mjs`** has Party Quester draw beside a copy of its built file that counts as a stranger's: both draw the same, and only LeafPeek's own gets the names of a party.
- **`tests/browser/party-quester-in-a-page.test.mjs`** has all that a page, an overlay and a player do with it, a new version on the site while a page is open, and a browser that shows no frame.
- **`tests/browser/plugin-draws.test.mjs`** has the whole reader run both examples, a plugin that is always late and one that hangs. LeafPeek is made to break over what a plugin says, and the window is shared a second time.
- **`tests/browser/plugin-files.test.mjs`** has plugins that go around the kit reach for files that are not theirs and hand over too much, ends one in the middle of a write, and looks from a second tab at what the first saved last.
- **`tests/browser/plugin-database.test.mjs`** has plugins with a database: the same questions as with Node, 200 changes by chance, a plugin that ends between two pieces or while its file is checked, one of 120 MB, a full one, LeafPeek breaking right after a hand-over, and one plugin that tries to reach the database of another.
- **`tests/browser/room.test.mjs`** has a store of 199 MB that version 0.4.0 kept, 1,995 files, and a plugin from a file that writes until it is refused. Each time settings and the running session are saved, and are there after a reload.
- **`tests/browser/plugin-goes-wrong.test.mjs`** has plugins loop without end, fill their memory and go around the kit, beside the whole reader. It needs a whole Chromium, since the small one without windows gives the frames no process of their own. On a Mac it also makes the plugins' process stand still behind another tab, where nothing may be started again.
- **`tests/browser/plugin-unstarted.test.mjs`** has the page's policy refuse a plugin's frame, and then lets the same frame start.
- **`tests/browser/measure/hidden-under-load.mjs`** is run by hand: 10 minutes behind another tab, beside twice as many busy programs as the computer has cores.
- **`tests/browser/measure/database.mjs`** is run by hand, some 7 minutes: a plugin's database of 14, 120 and 179 MB in each browser, in a slowed Chromium and with Node. On a Mac, on 2027-01-01, one with 120 MB opened in 0.2 to 0.3 seconds, one visit to a shop took 13 milliseconds at most to go over in 95 of 100 cases, and LeafPeek's reader stood still for less than 2. The plugin then had 164 MB of memory, and the page with the reader 177. With 14 MB it was 63 and 74.
- **`tests/browser/measure/report.mjs`** is run by hand: 20 reports of LeafPeek for development from a window of 2560 x 1440, with the program that saves. On the Windows computer, on 2026-12-31, a report held the reading up by at most 17.4 ms, and no picture was left out.

## When it breaks

On a computer a fault of the program (a panic, as Rust calls it) in a reader or a plugin ends only what it happened in. In a browser it cannot be caught: it ends the whole call at once, and what stands in the program's memory may be half done. So the worker does this:

1. It asks the broken program for nothing but its files. These are whole: before a file changes, all the memory that the change needs is asked for, so nothing can break it off halfway. A file that is handed in piece by piece takes the old one's place only with its last piece. And the database's file changes only after a commit.
2. It puts them into a new copy of the program, piece by piece, has them saved, all of them whole this once, and makes LeafPeek anew with them. What broke it, such as a picture or a click, is not given to it again. A session goes on from what was last written, at most 10 seconds before, and has to be resumed.
3. The page shows the player one sentence of it for 5 minutes, among the notices of the view.
4. After three new starts within 5 minutes the next fault ends the reader, once the last save is made or 10 seconds have passed.

- **What is told of a fault** is its place in the code alone, as `LeafPeek broke at market/src/store.rs:184:9.`, in the console, the log and `why`. The program's own words for it never leave the program, since they can hold a piece of what was read. A stack that is full and a memory that is full have no place: `LeafPeek broke (unreachable).`
- **`tests/browser/after-a-fault.test.mjs`** breaks the very program that is given out, from outside: whenever it asks JavaScript for the time, JavaScript calls it a second time, which it does not allow. So nothing in it is made for a test.
- **Over a save it breaks as over anything else:** when it breaks while its files are listed or read, the same four steps follow. Over the last save the files are taken out, and that save is tried once more.
- **When it breaks while it closes,** what it had written is taken out and saved, and another tab can go on. What its plugins wanted to write last can be missing, so `finish()` answers once with a sentence for the player, `BROKE_AT_ITS_END`, and not with null.
- **When the browser gives no more memory,** the files can still be read. A file is handed over in pieces of 64 KB, each where it lies, without a copy. 4 MB are held back for the list of the files, and freed after the first fault. And before the program touches its files it asks for the little memory that this can take, so that it breaks before it and not in the middle. The same test tries it at many limits.
- **What can still go wrong:** the browser has a limit of its own for calls within calls. When it is met at the very moment at which LeafPeek uses a file in any way (reads it, writes it, or only asks whether it is there), no file can be read any more. That is very unlikely: in a trial with 1,851 such faults it never happened. The reader then ends and says so, and the last save stays, whole.
  - **How old that save can be:** mostly 1 to 2 seconds. Where the browser's storage is slow, as long as a save takes and up to 30 seconds more. While saves fail there is no limit, and `current().keeping` says so all that time.
  - **What a plugin had not written yet** is missing as well, as after every fault: up to 10 seconds of a session or of an open shop.

## Browser and desktop compared

It is one program for both, so only the compiler can make a difference. Three things look for one:

- **`npm run test:browser`** has the program read made-up pictures in a real browser, with clicks and settings, by a made-up clock. Every view, line of the console and kept file is compared with what version 0.3 answered (`tests/browser/as-python.test.mjs`).
- **`node tools/compare-reader.mjs`** builds the program for WebAssembly and asks it for every picture and every case of a single function in `rust/books` that a page can answer. `--book BOOK --pictures FOLDER` takes another book.
- **The kept pictures** in the data folder show other players' names. So the command prints counts alone. Compare them by hand after a new version of the compiler.

On 2026-12-27 nothing differed: 803 made-up pictures with 3,565 values, and 16,546 cases. Nor did anything in the kept books of the data folder: 10,259 readings of a picture with 74,546 values, and 277 cases.
The kept book on the screens before play (`before-play-kept.jsonl`) is for `cargo dev test` alone, since the program for web pages has nothing that can be asked for it.
