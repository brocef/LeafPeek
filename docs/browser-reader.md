# The files for LeafPeek's reader in a browser

A web page can run LeafPeek's reader itself, as a program compiled for the browser. The player's browser then reads the game, and its pictures need not go to any server. https://leafpeek.app gives its players this reader.

This page says what these files are, how to make them, how to give them out, and what the reader does when it breaks.

How a page starts them, by the file `worker.js` among them, is in [displays.md](displays.md#leafpeeks-reader-in-a-page-of-your-own), with a small page to try it.

## What we give out

| File | What it is | Who loads it |
|---|---|---|
| `leafpeek.wasm` | LeafPeek itself, compiled from `rust/` to WebAssembly: the readers, the plugins, the tables and the small pictures of letters | every player's browser |
| `worker.js` | the script of the worker that a page starts | every player's browser |
| `packages.json` | every part of the two files above, with its version, licence and source | nobody by itself |
| `licences.txt` | every part of that list, and below it the text of its licence | nobody by itself |

- **To download:** 2.0 MB when the web server compresses with brotli, 2.8 MB with gzip and 8.2 MB without.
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
- **The result** is one folder, `build/reader/<version>/`, or below `--to FOLDER`. A version that the command made there before is removed.
- **What is made is public.** So the command stops when a file would tell of this computer's folders or its user. `tools/program-parts.mjs` knows what may not be told.
- **`worker.js` is not built here.** It is in the repository (`web/library/reader/worker.js`), and `npm run build:reader` makes it anew.

**The version** is LeafPeek's own with a checksum of the files, such as `0.4.0-3f2a91c07b4e`. So one address never changes what it holds. The same source gives the same version on computers with the same compilers; another Clang can give another version of the same source.

## Giving them out

Any web server can do it, under an address that ends in `/<version>/`:

- **Compress them,** best beforehand with brotli. The command does not.
- **Let browsers keep them for a year** (`Cache-Control: public, max-age=31536000, immutable`).
- **Name the type** of `leafpeek.wasm` (`application/wasm`).
- **A policy for the worker** can allow it nothing but this folder: `default-src 'none'; script-src <host>/<folder>/ 'wasm-unsafe-eval'; connect-src <host>/<folder>/`. The program needs `'wasm-unsafe-eval'` to be compiled, and nothing more; no text is run as a script. The tests run under it.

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
- **A picture without colour does not count,** since it would not show a difference.
- **The graphics chip is tried only for some formats.** With I420 and I422 it mixes the colours of neighbouring pixels.
- **Whenever a copy is missing or fails,** the plain canvas is there, which every browser has. The table in the work item's spec has every case.
- **The browser's console says what was chosen,** once for each choice: `LeafPeek gets this share's pictures (NV12, 2560 × 1440) by "own", with the colour smoothed. ...`, with the time of a copy and how far the colours were off. For the other ways it names each one's time.

A copy takes a moment in which the worker goes on: a click is handled, but no other picture is begun. When the share ends meanwhile, the picture is dropped.

## When it breaks

On a computer a fault of the program (a panic, as Rust calls it) in a reader or a plugin ends only what it happened in. In a browser it cannot be caught: it ends the whole call at once, and what stands in the program's memory may be half done. So the worker does this:

1. It asks the broken program for nothing but its files. These are whole: each one is replaced in one step, and the database's file only after a commit.
2. It puts them into a new copy of the program, has them saved, and makes LeafPeek anew with them. What broke it, such as a picture or a click, is not given to it again. A session goes on from what was last written, at most 10 seconds before, and has to be resumed.
3. The page shows the player one sentence of it for 5 minutes, among the notices of the view.
4. After three new starts within 5 minutes the next fault ends the reader, once the last save is made or 10 seconds have passed.

- **What is told of a fault** is its place in the code alone, as `LeafPeek broke at market/src/store.rs:184:9.`, in the console, the log and `why`. The program's own words for it never leave the program, since they can hold a piece of what was read. A stack that is full and a memory that is full have no place: `LeafPeek broke (unreachable).`
- **`tests/browser/after-a-fault.test.mjs`** breaks the very program that is given out, from outside: whenever it asks JavaScript for the time, JavaScript calls it a second time, which it does not allow. So nothing in it is made for a test.
- **Over a save it breaks as over anything else:** when it breaks while its files are listed or read, the same four steps follow. Over the last save the files are taken out, and that save is tried once more.
- **When it breaks while it closes,** what it had written is taken out and saved, and another tab can go on. What its plugins wanted to write last can be missing, so `finish()` answers once with a sentence for the player, `BROKE_AT_ITS_END`, and not with null.
- **When the browser gives no more memory,** the files can still be read. A file is handed over where it lies, without a copy. 4 MB are held back for the list of the files, and freed after the first fault. And before the program touches its files it asks for the little memory that this can take, so that it breaks before it and not in the middle. The same test tries it at many limits.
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
