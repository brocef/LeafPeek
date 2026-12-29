# The files for LeafPeek's reader in a browser

A web page can run LeafPeek's reader itself, as a program compiled for the browser. The player's browser then reads the game, and its pictures need not go to any server.

**From 0.4 on it is the reader in Rust:** [its part of this page](#the-reader-in-rust) says what its files are and how they are made, and new pages use that one. The rest of this page is about the reader of 0.3, in Python with NumPy, OpenCV and PyYAML, which can still be made until Python leaves the repository, right after 0.4.0.

This page says what these files are, how to make them, and how to take a newer version.

How a page starts them, by the file `worker.js` among them, is in [displays.md](displays.md#leafpeeks-reader-in-a-page-of-your-own), with a small page to try it.

## What we give out

*For the owner's review. Every change to this table or to [`tools/reader-packages.json`](../tools/reader-packages.json) is a change of dependencies, and is approved by a person before it is merged ([design, section 2](design.md#2-rules-that-cannot-be-broken)).*

**Four downloads,** which the build step takes only with exactly these checksums:

| Download | Version | Bytes | SHA-256 | Licence |
|---|---|---|---|---|
| pyodide, with Python 3.14.2 | 314.0.8 | 6487361 | `9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb` | MPL-2.0; Python: PSF-2.0 |
| numpy | 2.4.6 | 2960568 | `a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf` | BSD-3-Clause, parts under 0BSD, MIT, Zlib and CC0 |
| opencv-python, with FFmpeg 4.4.1 | 4.11.0.86 | 10675764 | `469a8ba6758ec4e0bce12436da977a1db3a953e320927c3f55ca6233a5d20acf` | Apache-2.0 and MIT; FFmpeg: LGPL-2.1 or later |
| pyyaml | 6.0.3 | 112901 | `a05d2a48c13ed72a8c60c73b30b753a25c3a591bb66c15428b7e95e69a9e806f` | MIT |

- **From where:** the first from npm (`registry.npmjs.org`), the others from the address that Pyodide names for its packages (`cdn.jsdelivr.net/pyodide/v314.0.8/full/`). Pyodide's own list holds the same three checksums.
- **Only the computer that makes the files contacts these.** A player's browser gets everything from the site it is on.
- **To download:** about 20 MB for a player's first visit, when the web server compresses. LeafPeek itself is 0.6 MB of it.
- **We change nothing in them.** Each file that we give out of them is byte for byte as it was published. So OpenCV's files for finding faces and number plates are among them, though LeafPeek uses none.

**What the licences ask of whoever gives the files out** (this is not legal advice):

| Part | What it asks |
|---|---|
| FFmpeg, inside OpenCV | Its licence text, its exact source, and what somebody needs to build OpenCV again with a changed FFmpeg. The list names the source with its checksum, and both recipes. A build of our own without FFmpeg would end this. |
| Pyodide and hiwire (MPL-2.0) | To say where their source is. |
| libjpeg, inside OpenCV | The sentence "this software is based in part on the work of the Independent JPEG Group" in what comes with it. |
| The other parts | Their licence texts. |
| Item and map data | To name OSMS Data Explorer, CC BY 4.0 ([docs/game-data.md](game-data.md)). |
| Names and pictures from the game | They are Nexon's, and no licence covers them. |

`tools/reader-packages.json` names every part, 32 with those compiled into another, each with its version, licence and source. It is given out with the files, as `packages.json`.

**The texts of the licences** go out in one more file, `licences.txt`: every part of the list, and below it the text of its licence. It has 0.6 MB, and no player's browser loads it by itself. **Whoever gives the files out links to it,** and to `packages.json`.

| Where a text comes from | For which parts |
|---|---|
| The package itself | NumPy, PyYAML, OpenCV with its files for finding faces, and four of the parts inside OpenCV, whose texts its package holds |
| `tools/reader-licences/`, one file for each part | every part whose text is in none of the packages. It is as it stands in the part's own source at that version; the file says where |
| nowhere | SQLite and liblzma, which are in the public domain, and the game's names and pictures, which no licence covers |

FFmpeg's text is in the folder although OpenCV's package has one: that one lacks the end. The command stops when a part has no text, and when a file of the folder is for another version than the list names.

## Making the files

```sh
python tools/build_reader.py
```

- It needs Python 3.13 or newer and nothing else, so a plain Python image can run it.
- The first run downloads 20 MB into `~/.cache/leafpeek-reader-files`. `--downloads FOLDER`, or the variable `LEAFPEEK_READER_DOWNLOADS`, names another folder. Later runs download nothing.
- The result is one folder, `build/reader/<version>/`, or below `--to FOLDER`. A version that the command made there before is removed.
- **Only files that Git tracks are packed,** as they stand in the working folder: what is made here is public, and other files there may be private. A tracked file that is missing stops the command.
- `--development` puts the Development plugin and its collection tasks in, for LeafPeek's developers.

**Where there is no Git,** as in most image builds, the command stops until it is handed Git's list. Whoever starts such a build hands in:

1. `leafpeek/`, `LICENSE`, `web/library/reader/worker.js`, `tools/build_reader.py`, `tools/reader-packages.json` and `tools/reader-licences/`; for `--development` also `tasks/`.
2. The list, made in the clone with `git ls-files -z leafpeek tasks > FILE`, and named with `--tracked FILE`.

The clone's `.git` folder and the program `git` do as well, and need no list.

**The version** is LeafPeek's own with a checksum of the files, such as `0.1.0-3f2a91c07b4e`: for the reader in Rust the one in `rust/Cargo.toml`, for the one in Python that of `leafpeek/__init__.py`. The same source gives the same version and the same bytes on every computer. With `--rust` that holds only for computers with the same compilers, since each builds the program itself; another Clang can give another version of the same source. Either way one address never changes what it holds.

**Left out of LeafPeek:** what takes pictures of the screen or draws on it, the commands, the web pages, and the Development plugin.

## The reader in Rust

From version 0.4 on LeafPeek is written in Rust, and so is the reader that https://leafpeek.app gives its players. Until Python leaves the repository the reader for a page exists twice, and **one option of the build chooses**:

```sh
python tools/build_reader.py          # Python's, as above
python tools/build_reader.py --rust   # the one in Rust
node tools/build-reader.mjs           # the same files, byte for byte, without Python
```

The last one is the one that stays. It needs Node and Rust, and knows no option but `--to FOLDER`. `tests/node/build-reader.test.mjs`, which `npm test` runs, compares both. What it knows of licences, and of what may not be told of the computer that builds, is in `tools/program-parts.mjs`.

- **For a page the two are the same:** the same address, `<version>/worker.js`, the same messages, and the same files kept in the player's browser. What one of them kept, the other opens.
- **What is given out:** `leafpeek.wasm`, `worker.js`, `packages.json` and `licences.txt`. A player's browser loads the first two: 2.0 MB when the web server compresses with brotli, 2.8 MB with gzip and 8.2 MB without. Python's reader is 20 MB at best. The licences ask nothing beyond their texts, since neither FFmpeg nor Python is in it.
- **How long a page waits,** in Chromium on a Mac that did much else at the same time (2026-12-27, the median of 5, by `rust/web/measure/first_picture.py`). The files came from the same computer, so a player's download comes on top:

  | Milliseconds | Python | Rust |
  |---|---|---|
  | until LeafPeek is loaded | 2,659 | 23 |
  | until the first picture is read | 3,325 | 167 |
  | a later picture | 58 | 14 |

- **To make them** takes Rust (`rustup` gets the version that `rust/rust-toolchain.toml` names, with what it needs for WebAssembly) and a Clang that can make WebAssembly, for SQLite: the Mac's own can. `tools/wasm-archive.mjs` packs what it compiles, so Node has to be on the PATH. There are no downloads but the packages that cargo fetches once. What a package is allowed to be stands in [`rust/approved.toml`](../rust/approved.toml).
- **The policy** stays the one above. The program needs `'wasm-unsafe-eval'` to be compiled, as Python does, and nothing more; no text is run as a script.
- **Browsers:** Chrome and Edge from version 91, Firefox from 89 and Safari from 16.4, for the vector instructions of WebAssembly. No player is left out by it: the page needs `MediaStreamTrackProcessor` before that, which only newer versions of Chrome and Edge have.

**How the parts lie:** `web/library/src/reader/work.ts` is the worker for both. `python.ts` and `rust.ts` each load one program and offer it in the same form. In Rust the program is `rust/web` with the feature `page`; `rust/web/src/page_exports.rs` says how the two talk.

**When it breaks.** In Python an error in a reader or a plugin ends only what it happened in. In Rust a fault of the program (a panic) is caught in the same way on a computer, but not in a browser: there it ends the whole call at once, and what stands in the program's memory may be half done. So the worker does this:

1. It asks the broken program for nothing but its files. These are whole: each one is replaced in one step, and the database's file only after a commit.
2. It puts them into a new copy of the program, has them saved, and makes LeafPeek anew with them. What broke it, such as a picture or a click, is not given to it again. A session goes on from what was last written, at most 10 seconds before, and has to be resumed.
3. The page shows the player one sentence of it for 5 minutes, among the notices of the view.
4. After three new starts within 5 minutes the next fault ends the reader, once the last save is made or 10 seconds have passed.

- **What is told of a fault** is its place in the code alone, as `LeafPeek broke at market/src/store.rs:184:9.`, in the console, the log and `why`. The program's own words for it never leave the program, since they can hold a piece of what was read. A stack that is full and a memory that is full have no place: `LeafPeek broke (unreachable).`
- **`tests/test_rust_reader_after_a_fault.py`** breaks the very program that is given out, from outside: whenever it asks JavaScript for the time, JavaScript calls it a second time, which it does not allow. So nothing in it is made for a test.
- **Over a save it breaks as over anything else:** when it breaks while its files are listed or read, the same four steps follow. Over the last save the files are taken out, and that save is tried once more.
- **When it breaks while it closes,** what it had written is taken out and saved, and another tab can go on. What its plugins wanted to write last can be missing, so `finish()` answers once with a sentence for the player, `BROKE_AT_ITS_END`, and not with null.
- **When the browser gives no more memory,** the files can still be read. A file is handed over where it lies, without a copy. 4 MB are held back for the list of the files, and freed after the first fault. And before the program touches its files it asks for the little memory that this can take, so that it breaks before it and not in the middle. The same test tries it at many limits.
- **What can still go wrong:** the browser has a limit of its own for calls within calls. When it is met at the very moment at which LeafPeek uses a file in any way (reads it, writes it, or only asks whether it is there), no file can be read any more. That is very unlikely: in a trial with 1,851 such faults it never happened. The reader then ends and says so, and the last save stays, whole.
  - **How old that save can be:** mostly 1 to 2 seconds. Where the browser's storage is slow, as long as a save takes and up to 30 seconds more. While saves fail there is no limit, and `current().keeping` says so all that time.
  - **What a plugin had not written yet** is missing as well, as after every fault: up to 10 seconds of a session or of an open shop.

**That both say the same** is tested by `tests/test_rust_reader_in_browser.py`: the same made pictures, clicks and settings in one browser, by a made-up clock, with every view, line of the console and kept file compared.

## Giving them out

Any web server can do it, under an address that ends in `/<version>/`:

- **Compress them,** best beforehand with brotli. The build step does not. The packages (`.whl`) are compressed as they were published, so only the other files gain by it:

  | What the web server compresses | MB to download |
  |---|---|
  | every file | 20 to 21 |
  | script, WebAssembly and JSON, but not `.zip` and `.whl` | 22 to 23 |
  | nothing | 30 |

- **Let browsers keep them for a year** (`Cache-Control: public, max-age=31536000, immutable`).
- **Name the types** of `.mjs` (`text/javascript`) and `.wasm` (`application/wasm`).
- **A policy for the worker** can allow it nothing but this folder: `default-src 'none'; script-src <host>/<folder>/ 'wasm-unsafe-eval'; connect-src <host>/<folder>/`. The comparison below runs under it.

## Browser and desktop compared

The browser has an older OpenCV, NumPy and Python than the desktop. So a test, `tests/test_reader_in_browser.py`, has both read the same made pictures of every kind of panel, and compares every value, reason, area and event.

- **It needs the downloads and a Chromium,** and fetches neither. Without the downloads it is skipped, and the reason names the command: `python tools/build_reader.py --download-only`. Where `LEAFPEEK_READER_DOWNLOADS` names a folder without them, it fails.
- **It uses** the newest Chromium that Playwright keeps on the computer, else an installed Chromium, Chrome or Edge, without a window and with an empty profile of its own. `LEAFPEEK_CHROMIUM` can name another.

**The kept pictures** in the data folder are compared by hand, before a new version is taken. They show other players' names, so the command prints only counts. It ends with an error when anything differs, or when nothing was read:

```sh
nice python tools/compare_reader.py
```

| Date | Files | Pictures | Values read | Different values, areas and events | Different reasons |
|---|---|---|---|---|---|
| 2026-12-23 | `0.1.0-99e8c1a0afa3` | 545 that Chrome shared | 8,752 | 0 | 0 |
| 2026-12-23 | the same | 760 recorded | 10,537 | 0 | 0 |
| 2026-12-23 | the same | the same 760, by the rules for a browser's pictures | 10,509 | 0 | 0 |

The desktop had Python 3.14.10, NumPy 2.5.5, OpenCV 5.1.0 and PyYAML 6.0.4, on a Mac. The browser was Chromium.

**The reader in Rust** is one program for both, so only the compiler can make a difference. `node tools/compare-reader.mjs` builds it for WebAssembly and asks it for every picture and every case of a single function in `rust/books` that a page can answer; `--book BOOK --pictures FOLDER`
takes another book. It prints counts alone too. On 2026-12-27 nothing differed: 803 made-up pictures with 3,565 values, and 16,546 cases. Nor did anything in the kept books of the data folder: 10,259 readings of a picture with 74,546 values, and 277 cases.
The kept book on the screens before play (`before-play-kept.jsonl`) is for `cargo dev test` alone, since the program for web pages has nothing that can be asked for it.

## Taking a new version

1. **Look at what changed** in Pyodide's release notes and in the recipes of its packages. The tag of `pyodide/pyodide-recipes` stands in Pyodide's `Makefile.envs`, as `PYODIDE_PREBUILT_PACKAGES_BASE`.
2. **Change `tools/reader-packages.json`:** the downloads, and then every part. Python's parts are in its `Misc/sbom.spdx.json`, Pyodide's in its `cpython/Makefile` and `src/js/vendor/`, OpenCV's in its recipe and in what `cv2.getBuildInformation()` says.
3. **Bring the new texts into `tools/reader-licences/`,** for each part there whose version changed: out of the part's own source at the new version, whole and unchanged. The first line of the file is the part's name and version, as in the list. Never write one from memory.
4. **Change the first table on this page.** A test compares it with the list.
5. **Run the test and the comparison** of the kept pictures, and add a line to the table above.
6. **The owner approves** before it is merged.
