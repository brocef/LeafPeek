# Plan: the reader's files for the browser, with exact versions

Written on 2026-12-23, for `../spec/spec.md`. "Criterion" is one of that spec. Each step is a commit, and its tests are seen failing first.

## Steps

1. **The list.** `tools/reader-packages.json`: the four downloads, and every package in them with version, licence, source and the file it is in, taken from the recipes at the tag `314-20260911`, Pyodide's build files at 314.0.8 and
   OpenCV's own build report. *Done when* it is read by step 2 and each source's address answers.
2. **The build step.** `tools/build_reader.py`: the downloads, the packing, the version, the list check and the folder. `tests/test_build_reader.py`, with small made-up downloads.
   *Done when* criteria 1 to 4 and 7 are tested. The number for the made-up tree is written into the test.
3. **Reading in a browser.** `tools/browser_reading/`: `reading.py` (reads a picture with the engine and writes everything out as text, the same file on both sides), `worker.js` and `page.html` (load the files, ask for pictures, send
   back what was read), `chromium.py` (finds a Chromium; the small server; starts and ends the browser).
   `tests/test_reader_in_browser.py`: the comparison, that a changed value is found, and that a missing download or browser gives a reason that helps. *Done when* criteria 5 and 6 hold.
4. **The comparison by hand.** `tools/compare_reader.py`, tested in `tests/test_reader_in_browser.py` with a made-up data folder: only counts are printed, and no name of a file.
5. **Documents and records** (below). A test in `tests/test_build_reader.py` compares the table with the list (criterion 9).
6. **The real run.** The command with the real downloads, and the 1,305 kept pictures once, in one process with `nice`. The counts go into `docs/browser-reader.md` (criterion 8).

7. **Round 2** (2026-12-23, after the code review): the packages stay as published, only files that Git tracks are packed, and a comparison that shows nothing is an error. *Done when* `../implement/round-2.md` answers
   each finding, and criteria 1, 3, 4, 6 and 8 hold as the spec now says them.

## Documentation Sync

| Entry | Fires? |
|---|---|
| `docs/browser-reader.md` | new: "What we give out" for the owner, making the files, giving them out, taking a new version, the comparisons |
| `docs/design.md` [Design-Decision] | yes: section 14.4 (the comparison), section 15 (`tools/`, and the dependencies for the browser) |
| `CONTRIBUTING.md` [Development-Workflow] | yes: under "Running the tests", the one download and what a skipped comparison means |
| `AGENTS.md` [Agent-Rules] | yes: one line with the command |
| `docs/capabilities/tools/browser-reader-files` | new, partial |
| README, examples, plugins, displays, recordings, game data, items, compatibility, release notes | no: no player, plugin author or display sees a change, and no reader changes |

## Verification

- **On Windows** the tests must run once before the merge (the orchestrator's Windows session): the number for the made-up tree, and the comparison in Edge or Playwright's Chromium.
- **The owner** reads "What we give out" in `docs/browser-reader.md` and approves or not.
- What is compiled into Pyodide and OpenCV cannot be tested; a reviewer compares the list with the recipes it names.
