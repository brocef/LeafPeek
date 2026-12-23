# Implement, round 2

Branch `reader-pack`, worktree `.claude/worktrees/reader-pack`, with main merged in. Not merged into main. It answers the code review of 2026-12-23, which has no round file. Not run: the full suite, and anything on Windows.

| Finding | What was done |
|---|---|
| 1. Private files can get in | True. Only files that Git tracks are packed, as they stand in the working folder. Without Git the command stops and says what to hand in: `--tracked FILE`, with the output of `git ls-files -z leafpeek tasks`. A tracked file that is missing stops it too. The spec (section 3) and `docs/browser-reader.md` say what an image build hands in; the site's `Dockerfile` is unchanged, since child 5 fills its stage `reader`. |
| 2. `LEFT_OUT` forgets new files | True, though the repository has no `platform/linux/` yet. Of `platform/`, three files go in by name. The test holds the rule: what stands in `platform/` itself goes in, and no folder of it. A new file there fails the test until somebody decides. |
| 3. Two builds at once | True. Each run works in a folder of its own. Folders left by runs that were ended are removed after a day. |
| 4. The comparison | The test fails where `LEAFPEEK_READER_DOWNLOADS` names a folder without the files. Each way must read EXP, HP, MP, level and every kind of panel; on Windows' way without map and descriptions, since the made pictures hold a Mac's letters. `compare_reader.py` ends with an error when anything differs, and when a set has no pictures or nothing was read. |
| 5. The licence list | Both libraries are MIT; Pyodide keeps its own rewritten copy of them, which the list names. The page's word "unchanged" is now true, by finding 6. Three parts (Emscripten's libraries, libffi, hiwire) are also in `pyodide.asm.mjs`, which the list did not say. |
| 6. Packages as published | Done. Pyodide's list is given out whole, which is the least code: Pyodide fetches only what is asked for. OpenCV's 17 files for finding faces and number plates have an entry: 15 hold a licence like BSD-3-Clause, and two name none, so OpenCV's Apache-2.0 is taken. |
| 7. `--development` | Stays. The spec says that a later item uses it. |

## Measured

- **Version `0.1.0-99e8c1a0afa3`:** 10 files, 30.1 MB. Made with Python 3.13 and 3.14 on this Mac, and in a copy without Git from the handed list: the same bytes each time.
- **To download:** 19.7 to 20.8 MB when the web server compresses every file, 22.0 to 23.0 when it leaves out `.zip` and `.whl`. The ranges are brotli at its best level, brotli at level 4, and gzip.
- **The kept pictures, compared anew** with these files: 545, 760 and 760 pictures, 8,752, 10,537 and 10,509 values read, no difference. The command ended without an error.

## Tests

- `tests/test_build_reader.py` and `tests/test_reader_in_browser.py`: 40 passed, none skipped. With eleven more files, among them those that read the documents: 553 passed.
- **Seen failing:** each mended rule was broken on purpose, 12 breaks in all. Two were not found at first: a skip inside a test only skips that test, and the case that another run finishes in the last moment had no test. Both are now found.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## What the plan or spec got wrong

- **"Files that Git does not ignore" was no safe rule:** a private file that nobody told Git about would have been published.
- **Packing again without compression** counted on a host that compresses every type.
- **A deleted or renamed file** now stops the build, and so the comparison test, until `git add` tells Git of it.

## Records

No capability or taxonomy record changed: `tools/browser-reader-files` stays true as it is.

## Left for others

- **Child 5** chooses how the files reach the site's image; the spec's section 3 lists three ways.
- **Child 4** adds `worker.js`, as round 1 says.
