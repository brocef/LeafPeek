# Implement, round 1: part 2, the licences (steps 6 to 8)

Branch `licences`, worktree `.claude/worktrees/licences`, from `755cdea8`. Not merged. Not run: the full suites, the container tests, and anything on Windows. This round says nothing about part 1, the notice.

## What was done

1. **The texts** (`tools/reader-licences/`, d6db7951): 20 files, copied by a script out of each part's own source at the version that the list names. Where the list has a checksum for a source (LibYAML, FFmpeg, libwebp, libtiff), the download had it. None was written or shortened by hand.
2. **`licences.txt`** (`tools/build_reader.py`, eff42eb4): every part of the list, then its text, from the package or from the folder.
3. **The page `/licences`** (abaf91c7), with links from `/privacy` and the profile.
4. **Documents and records:** `docs/browser-reader.md`, both `design.md`, the release note, the capability `official-web-app/licences`; `tools/browser-reader-files` changed; the notice's record no longer says that the profile lacks the link.

`tools/reader-packages.json` and all npm files are unchanged.

## What it does to the reader's files

| | Before | After |
|---|---|---|
| Version | `0.1.0-25fbaae35684` | `0.1.0-596ae01d286c` |
| Files | 11 | 12 |
| `licences.txt` | none | 580,191 bytes, about 116 KB compressed with gzip |

The version is a checksum of all files, so it changes. A player's browser loads the text only when they open it, but gets the other files once more under the new address.

## Tests, on the final state

| Command | Result |
|---|---|
| `test_build_reader.py`, `test_reader_in_browser.py`, `test_reader_page.py`, `test_official_web_app_apart.py`, `test_no_fixed_sleeps.py`, `test_python_version.py` | 118 passed, none skipped |
| `npm test` in `official-web-app/` | 571 passed |
| `npm run build` there | done |
| `test/database/privacy`, `attack`, `kept` | 58 passed |
| `test/browser/pages` | 29 passed |
| `test/browser/delete`, `share` | 43 passed |
| `check-rules`, `tcw validate` | no fault |

**Seen failing:** the page's tests against a build without the page; the tool's tests, and the browser tests for the list, the profile's link and the narrow window, with the code broken on purpose.

## What the plan or spec got wrong

- **FFmpeg's text in OpenCV's package is not whole:** it lacks the end of the LGPL. The whole one is now in the folder. The passages for libwebp, libtiff, Protocol Buffers and FlatBuffers were compared with those of the exact versions, and have the same words.
- **zlib and libpng** have passages there too, with the years of other versions. Theirs are in the folder.
- **mimalloc** has no licence file in Python's source. Its text is the passage in Python's own `Doc/license.rst`.
- **libjpeg asks for a sentence** in what comes with it. The page says it.
- **The type of `.txt`** was there already, in both places.

## Left for others

- **core-js 3.38.1 is in the pages' scripts too** (MIT, by Denis Pushkarev): Next.js puts it into a file for old browsers. The script itself names its maker and links to the licence, but `/licences` does not name it, and its text is in no installed package that was looked at.
  The spec names only React and Next.js.
