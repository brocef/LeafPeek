# Spec: the reader's files for the browser, with exact versions

Written on 2026-12-23. It is child 3 of the official web app; "the parent" is `../../spec/spec.md`, "the findings" are `../../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`.

**What was tried first** *(tried)*. A throw-away program outside the repository made the files, then with the packages packed again. Playwright's Chromium without a window loaded them in a worker, under the policy that
the parent's section 10 asks for, and imported LeafPeek's driven host 2 seconds after the browser was started. A request to another address was refused.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `tools/browser-reader-files` | As a developer, I can make with one command the files with which a web page runs LeafPeek's reader. Gap: the worker that uses them is the next child's. |

## Problem

- A page needs Python, NumPy, OpenCV, PyYAML and LeafPeek as files of its own site. Only throw-away code on the branch `wasm-trial` puts them together.
- Python 3.14.2, NumPy 2.4.6 and OpenCV 4.11 read there; on the desktop it is 3.14.10, 2.5.5 and 5.1. That both read the same was measured once, by hand (findings, section 1).
- These are dependencies, so the owner must be able to see what we would give out, and under which licences.

## Goals

1. One command makes a folder that any web server can give out, from exact versions, with nothing but Python's standard library.
2. The same source gives the same bytes, and so the same version, on every computer.
3. A test holds browser and desktop together, on every computer that has the files and a Chromium.
4. The owner finds all they must approve in one short place.

## Non-goals

The worker, its messages and its pace (child 4); giving the files out on the site (child 5); the page `/licences` (child 16); an OpenCV of our own (child 17); running the Development plugin in the browser, for which a later item uses `--development`.

## Design

### 1. The command

`python tools/build_reader.py [--to FOLDER] [--downloads FOLDER] [--tracked FILE] [--development] [--download-only]`

- **It lies in `tools/`,** not in the `leafpeek` program: it is for whoever works from the repository, and LeafPeek itself contacts no internet service (design section 2).
- **It needs only Python 3.13 or newer.** It never imports `leafpeek`, which needs NumPy, so a plain Python image can run it while a site's image is built.
- **The result goes to `build/reader/<version>/`,** which Git ignores already (`.gitignore`, `build/`). `--to` names another folder.
- **The folder holds one version.** A new one is made beside it under another name and then renamed, so a half-made version never stands there. Each run works in a folder of its own, so several can run at once. Then the command removes older versions that it made
  itself, and touches nothing else. It knows them by their name and by the `packages.json` in them.

### 2. What is in a version

All files lie in one folder without folders in it, with names of letters, digits, `.`, `_` and `-`. That is what the parent's address `/reader/<version>/<file>` needs.

| File | What it is |
|---|---|
| `pyodide.mjs`, `pyodide.asm.mjs`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json` | Pyodide 314.0.8, byte for byte as published. The last one is its list of packages |
| `numpy-….whl`, `opencv_python-….whl`, `pyyaml-….whl` | the packages, byte for byte as published |
| `leafpeek.zip` | LeafPeek |
| `packages.json` | every package in the files, with version, licence and source (section 5) |

**Why the packages stay as published** *(decided in the code review of 2026-12-23, and measured)*

| MB to download, when the web server compresses | every file | all but `.zip` and `.whl` | nothing |
|---|---|---|---|
| Packages as published | 20 to 21 | 22 to 23 | 30 |
| Packed again without compression, as first built (by the reviewer) | 16.8 | 47.8 | |

- Whoever gives the files out need not know which types their host compresses: the worst case is near the best one.
- The bytes are the ones published, so they are the same on every computer, and Pyodide's own checksums hold. Pyodide's list needs no change either: it names 357 packages, but Pyodide fetches only what is asked for.
- OpenCV's 17 files for finding faces and number plates are given out too, though LeafPeek uses none of them. The list names their licences.
- **`leafpeek.zip` stays uncompressed** (2.8 MB): Python's compression gives other bytes with another version of its library, and Python on Windows uses another library than on the Mac.

### 3. LeafPeek in it

- **Only files that Git tracks,** as they stand in the working folder. The result is public, and whatever else lies there may be private: a picture with a player's name, a file with keys. A tracked file that is missing stops the command.
- **In:** those under `leafpeek/` that end in `.py`, `.json`, `.yaml`, `.png`, `.css` or `.svg`.
- **Of `platform/` only** `__init__.py`, `base.py` and `posix.py`, by name. The rest takes pictures or draws on the screen, and so may a new file there.
- **Out:** `tools/` with `cli.py` and `__main__.py` (the commands), `host/web/` (web pages), `tables/meowdb.json`, and `devtools/`.
- **Out always:** names that end in `.untracked.png`, since such a picture may show players' names (design 14.5), and names that begin with a dot.
- **`--development`** puts `leafpeek/devtools/` and `tasks/` in, at the places where the Development plugin looks for them. The version is then another one, since the content is.

**Without Git** the command stops, and says what to hand in. The site's image is built this way: `official-web-app/Dockerfile.dockerignore` lets in only what it names, neither `.git` nor `leafpeek/` nor `tools/`, and the stage `reader`
of the `Dockerfile` is empty so far. Child 5 fills it, in one of these ways:

| | What the caller hands in |
|---|---|
| Built in the image, with a list | `leafpeek/`, `tools/build_reader.py`, `tools/reader-packages.json`, and the output of `git ls-files -z leafpeek tasks`, named with `--tracked FILE`. Whoever starts the image build makes the list just before |
| Built in the image, with Git | the same files, the clone's `.git` folder, and an image that has the program `git` |
| Fetched by checksum | nothing: a developer built the files in a clone, and the image takes them from where they were put |

### 4. The version

`<LeafPeek's version>-<12 characters>`, such as `0.1.0-3f2a91c07b4e`. The characters are the beginning of a SHA-256 over the name and the SHA-256 of each file, in the order of the names.

What could make it differ between computers, and what is done:

| | |
|---|---|
| Line ends, when Git on Windows writes CR LF | text files are packed with LF |
| The order of files | sorted by their name as text; a path's own order differs on Windows |
| Times, modes and the system in a zip | fixed values |
| Compression | none in `leafpeek.zip`; the packages are not packed again (section 2) |

A test packs a small made-up tree and compares with a checksum written in the test, so the Mac and Windows are held to one number.

### 5. What the owner approves, and the list of packages

- **`tools/reader-packages.json` is the one list.** Its first half names the four downloads: address, version, size, SHA-256. Its second half names every package that they hold, also those compiled into another, with
  version, licence, source, and the file it is in. The build step reads it, and gives the second half out as `packages.json`, for child 16.
- **Files inside others that name no package** are in the list too, by hand: among them two small script libraries in Pyodide, `stackframe` and `error-stack-parser`, and OpenCV's files for finding faces.
- **The build stops** when a download has another checksum, when Pyodide's own list names another checksum for a package, or when a package in the files is not in the list.
- **`docs/browser-reader.md` is the short place for the owner:** the four downloads, the licences that ask something of us, and how to take a new version. A test compares its table with the list.
- **FFmpeg** (LGPL 2.1 or later) is inside OpenCV. The list holds its exact source (4.4.1, with checksum) and the recipes of FFmpeg and OpenCV at the tag `314-20260911` of `pyodide/pyodide-recipes`. Pyodide 314.0.8
  names that tag in its own build settings, and its checksums of the three packages are ours *(checked)*.

### 6. Without the internet

- **Downloads are kept** in `~/.cache/leafpeek-reader-files`, one folder for all working copies, or where `--downloads` or the variable `LEAFPEEK_READER_DOWNLOADS` says. The checksum is compared at each use. The command fetches only what
  is missing, 20 MB in all, and says so first.
- **Tests never fetch.** Where a download is missing, the comparison is skipped, and the reason names the command to run: `python tools/build_reader.py --download-only`. Where the variable names a folder without them, the test
  fails: whoever set it expects the comparison to run.
- **All other tests of the build step** use small made-up downloads, so they run everywhere.

### 7. The standing comparison (the parent's criterion 1)

- **The pictures** are those the tests make from the repository's own pieces (`tests/parts_pictures.py`), which show every kind of panel LeafPeek reads: as they are, doubled, and as Chrome on a Mac and on Windows sends them.
- **What is compared,** for each picture: every value with its reason, every area and every event, written out as text. One small Python file reads them on both sides.
- **LeafPeek's whole host** also starts once in the browser, and its three plugins run without a problem: so nothing they need was left out.
- **The browser** gets the files from a server on `127.0.0.1`, at `/reader/<version>/`, under the policy above.
- **Which Chromium:** the program in `LEAFPEEK_CHROMIUM`; else the newest that Playwright keeps on this computer, without a window; else an installed Chromium, Chrome or Edge. None is ever fetched. It runs without a window, with an empty profile of
  its own that is deleted afterwards, and can look up no address but this computer's.
- **No driver is needed.** The page asks the test's server for the next picture and sends back what was read. So there is neither Playwright nor another package. The test fails when the browser ends early, or when no answer comes within 2 minutes.

### 8. The comparison by hand

`python tools/compare_reader.py` does the same with the kept pictures, before a new Pyodide or OpenCV is taken.

- It reads every picture in `browser-check/` of the data folder by the rules for a browser, and 760 spread over `recordings/` by both rules: for the game's own pixels, and for a browser's.
- **It ends with an error** when anything differs, and when a set has no pictures or nothing was read from it.
- **It prints only counts:** pictures, values read, and how many values, reasons, areas and events differ, by the name of the value. No file's name, no text that was read, no picture. It writes nothing to the data folder.
- Whoever ran it writes the counts, the date and the versions into the table in `docs/browser-reader.md`.

## Acceptance criteria

1. In a clean copy of the repository, with the downloads there, the command makes one folder under `build/reader/`. Its name and the names in it match `^[0-9A-Za-z][0-9A-Za-z._-]*$`, and it holds the files of section 2 and no others.
2. The made-up tree gives the checksum written in the test on the Mac and on Windows; also with CR LF line ends, with other file times, and with its files made in another order.
3. `leafpeek.zip` holds exactly the files under `leafpeek/` that Git tracks, less those that section 3 leaves out. A file that Git ignores or does not know is not in it, and without Git or its list nothing is made. With `--development` it also holds `leafpeek/devtools/` and `tasks/*.yaml`. A file that ends in `.untracked.png` is in neither.
4. A download with a changed byte, a package that is not in the list, and a checksum that Pyodide's own list does not have each stop the build with a message that names it, and leave no new version behind.
5. **The parent's criterion 1:** the pictures of section 7 give equal values, reasons, areas and events on the desktop and in Chromium. With one value changed on one side, the test fails and names the picture and the value.
6. Without the downloads, or without a Chromium, that test is skipped with the command or variable that helps. Where `LEAFPEEK_READER_DOWNLOADS` is set and the files are not there, it fails. No test reaches the internet.
7. The build step runs with `python -I -S`, which has no packages installed, and never imports `leafpeek`.
8. The kept pictures are compared once, and the counts stand in `docs/browser-reader.md`. The command ends with an error when anything differs or a set shows nothing.
9. The table in `docs/browser-reader.md` and `tools/reader-packages.json` name the same downloads, versions, sizes and checksums.

## Risks

| Risk | What is done |
|---|---|
| **A skipped test looks like a passed one** | The reason names the command. `CONTRIBUTING.md` says that a change to the readers or to the list is merged only after the test ran. |
| **A host may not compress every type.** [Vercel's list of compressed types](https://vercel.com/docs/how-vercel-cdn-works/compression) names WebAssembly, JavaScript and JSON, not zip or unknown types; it says that it is not complete | The packages are compressed as published, so it costs about 2 MB (section 2). |
| **A published file goes away** | npm and the CDN keep versions. If one is lost, the build stops with its name; nothing else is taken in its place. |
| **The list of what is compiled into Pyodide and OpenCV is made by hand,** from their recipes and from what OpenCV says of itself | The build checks only whole packages. The list is made anew with each new version; `docs/browser-reader.md` says from which files. |
| **Licences:** this is not legal advice | The owner decides, in this review and in child 16. |
| **The site takes a version only with a `worker.js` in it** | Child 4 writes it, and adds it to the build step. Until then a version holds everything but that. |
