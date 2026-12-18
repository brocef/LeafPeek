# Spec: the colon-path test of the web page runs on Windows, and checks the colon there too

## Capability changes

None. A test-only change: the server refuses a listed path with a colon exactly as today. No capability or taxonomy term
changes; `capabilities.yaml` declares no changes.

## Problem

`tests/test_web_page.py::test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served` (`:572-590`, web
app child 3, review round 1, finding 6) copies the built app into a temporary folder, adds files the build did not make,
lists them in `built-from.json`, and checks that each answers 404. Its first added file is `a:b.js`, written with
`(copy / "a:b.js").write_text(...)` (`:580`). On Windows that raises `FileNotFoundError: [Errno 2] No such file or
directory: 'a:b.js'`. `pathlib` reads `a:` as a drive, so `copy / "a:b.js"` is the drive-relative path `a:b.js`, on
drive A, not a file in `copy`. The test's `except OSError` covers only the link step after it. It fails the same way on
`origin/main` (the request).

### What the colon refusal guards, and what each name shows

The server refuses a listed path with a colon in `_plain` (`leafpeek/host/web_page.py:42-50`): on Windows, `C:` names a
drive and `name:stream` a file's hidden stream. After the colon check, `_plain` also checks that the path's real place is
inside the app's folder. Checked on Windows, Python 3.14.10, 2026-12-17:

| Listed name | `APP / name` on Windows | Inside the app's folder after `resolve()` | Can the test write it on Windows |
|---|---|---|---|
| `a:b.js` | `a:b.js`, on drive A | no | no (the failure) |
| `colon.js:stream` | `<app>\colon.js:stream`, a stream of `colon.js` | yes | yes: NTFS makes `colon.js` (empty) and its stream |

So on Windows:

- **`a:b.js` cannot show whether the colon check is there.** Without it, the folder check refuses the name anyway (404).
  Listing it, unwritten, still checks that it is refused, which is what the request asks.
- **A stream name can.** Without the colon check, `colon.js:stream` passes the folder check and the server would read the
  stream and answer 200 with it: the danger `_plain`'s docstring names. With the check, 404.

On the Mac both names are ordinary file names, written in the folder; without the colon check each would be served (200).

## Goals

1. The test passes on Windows and on the Mac.
2. On every system it still checks that a listed `a:b.js` is refused, and the test also catches a server without the colon
   check on Windows, not only on the Mac.

## Non-goals

- Any change to the server: `_plain` refuses a colon as today.
- The link case (`link.js`), which stays as it is.

## Design

**D1. `a:b.js` is listed on every system, and written only where the system can.** The write moves into a `try` whose
`except OSError` passes, as the link step already does: on Windows the name is listed in `built-from.json` without a
file. The server refuses it before reading, so its answer does not depend on the file. No check of the system's name:
the test writes what it can.

**D2. A stream name, written on every system.** `colon.js:stream` is written (on Windows as a stream of `colon.js`, on
the Mac as a file with a colon in its name) and listed. It must answer 404 like the others. `colon.js` itself, which NTFS
makes on Windows, is not listed, so it answers 404 too and needs nothing.

The assertions are unchanged: every listed name the build did not make answers 404, and `/` still answers 200.

## Acceptance criteria

1. On Windows, `pytest tests/test_web_page.py` passes, the colon-path test included.
2. The test lists `a:b.js` and `colon.js:stream` on every system and checks that each answers 404.
3. With the colon check taken out of `_plain` (`":" in path` removed), the test fails on Windows, on the `colon.js:stream`
   case (200 instead of 404). The implement round shows this once, and the code is put back.
4. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.

## Risks

- **A file system without streams** (FAT32 or exFAT, for example) refuses the stream's name. The temporary folder is
  `C:\Temp\leafpeek-tests`, on the system drive, which is NTFS on every supported Windows. If it ever is not, the write
  fails and the test says so, rather than passing without checking.
- **The Mac run is the reviewer's**: there the test writes both names as plain files, as before for `a:b.js`.
