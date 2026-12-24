# Implement, round 2: four mends of the licences

Branch `licences`, worktree `.claude/worktrees/licences`. Not merged. It answers the orchestrator's message of 2026-12-23. Not run: the full suites, the container tests, and anything on Windows.

## What was mended

1. **`/licences` names every program found in the pages' scripts.** Added: core-js 3.38.1, whatwg-fetch 3.0.0 and object-assign 4.1.1 (Next.js's file for older browsers), SWC's helpers, process, and GitHub's mark. Each text opens on the page.
2. **The note on FFmpeg** in `tools/reader-packages.json` says where the whole text is. No version changed; the commit holds nothing else.
3. **`tools/reader_page.py`** gives `.txt` out as text in UTF-8.
4. **The small page of the reader** links to `packages.json` and `licences.txt`. `npm run build:app` changed only `built-from.json`, the record of what the app is built from.

The note is part of `packages.json` and of `licences.txt`, so the reader's version is now `0.1.0-b80856e58b38`.

## How the programs were found

- **Next.js's file for older browsers:** `packages/next-polyfill-nomodule` in Next.js's source at v16.5.3 names three packages with exact versions. The file itself says core-js 3.38.1.
- **The other scripts:** one build with source maps, which name the packages behind each script. The setting was taken back. Of the packages' sources, those with a notice of somebody else were looked at.
- **The texts** of the three come from their own source at the tag of that version, and are the same as in the packages that npm gives out. The others are compared with what is installed.

## Tests, on the final state

| Command | Result |
|---|---|
| `test_build_reader.py`, `test_reader_in_browser.py`, `test_reader_page.py`, `test_reader_page_in_browser.py`, `test_built_app.py`, `test_official_web_app_apart.py` | 88 passed, none skipped |
| `web/local-app`: its tests, types | 14 passed, no fault |
| `npm test` in `official-web-app/`, and its build | 574 passed, done |
| `test/database/privacy`, `test/browser/pages` | 10 and 29 passed |
| `check-rules`, `tcw validate` | no fault |

**Seen failing** on the code of round 1: the type of `.txt`, the small page's links, and four of the plain tests. The one on core-js also with another version written into the page's text.

## What the plan or spec got wrong

The spec named only React and Next.js in the pages' scripts. Its table at the beginning says so now.

## What could not be found out

- **Which release of Octicons GitHub's mark was taken from.** The drawing is the same in v18.0.0, v19.0.0, v19.15.0 and v19.20.0. The text is that of v18.0.0; from v19.15.0 on only the year differs.
- **No test sees a new package in the other scripts.** That needs a build with source maps. `official-web-app/docs/design.md` says when to look.

## Left for others

The scripts of LeafPeek's own web page (`leafpeek/host/web/app/`) and of the small page hold React without its notice too.
