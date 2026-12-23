# Implement, round 1

Branch `reader-pack`, worktree `.claude/worktrees/reader-pack`. Not merged. Not run: the full suite, and anything on Windows. Both are the orchestrator's, before the merge.

**The owner reviews this part before it is merged.** What to look at is the first section of `docs/browser-reader.md`.

## What was done

1. **The list** (`tools/reader-packages.json`, da9b7c1f): four downloads and 29 parts. Every source and recipe address answered, and FFmpeg's source has the checksum in the list.
2. **The build step** (`tools/build_reader.py`, da9b7c1f).
3. **Reading in a browser** (`tools/browser_reading/`, 4d95c484), and the test that compares it with the desktop.
4. **The comparison by hand** (`tools/compare_reader.py`, 4d95c484).
5. **Documents and the capability record** (82384029): `docs/browser-reader.md` is new; `docs/design.md`, `CONTRIBUTING.md`, `AGENTS.md`; `tools/browser-reader-files`, partial.
6. **The real run.** Version `0.1.0-9fed7cf1b1dd`, 10 files, the same with Python 3.13 and 3.14 on this Mac.

## The kept pictures, compared once

| Pictures | Values read | Differences in values, reasons, areas, accepted values and events |
|---|---|---|
| 545 that Chrome shared | 8,752 | 0 |
| 760 recorded | 10,537 | 0 |
| the same 760, by the rules for a browser's pictures | 10,509 | 0 |

## Tests

- `tests/test_reader_in_browser.py`, `test_build_reader.py`, `test_no_fixed_sleeps.py`, `test_os_boundary.py`, `test_untracked_pictures.py`, `test_official_web_app_apart.py` and `test_python_version.py`: 110 passed, none skipped,
  with the downloads named by `LEAFPEEK_READER_DOWNLOADS`. The comparison itself takes about 6 seconds, with Playwright's Chromium.
- **Seen failing:** most tests were written after their code, so the code was broken on purpose, once for each rule. Two breaks were not found at first. One was a count, now exact. The other was a file that a plugin needs: its
  problem shows only at the host's second step, so the check takes two. One break changes nothing: a zip entry says by itself that it is not compressed.
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## What the plan or spec got wrong

- **The first check of a package's name read too far:** a description may hold a line that begins with "Version:". A test found it; only the header is read now.
- **The packed files** are those that Git does not ignore, not those it tracks, so that a new file does not fail the test before it is added.
- **LeafPeek's whole host** starts in the browser too. The spec compared only the engine, which would not notice a missing part of a plugin.
- **A host may not compress packages.** The spec counted on it. It is now among its risks.

## Left for others

- **The downloads must be fetched once on each computer that runs the comparison:** `python tools/build_reader.py --download-only`. I did not write into the home folder, so without that the test is skipped, also here.
- **Child 4** adds `worker.js` to what `make` gives, and to LeafPeek's files in the list. The site's image refuses a version without one.
