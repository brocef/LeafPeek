# Plan: the reader in a browser worker, and a small page for it

For the spec of 2026-12-23. The tests pass after each step. Criteria are the spec's.

| | Step | Files | Proved by |
|---|---|---|---|
| 1 | **A shop visit's end** counts pictures (spec, section 7) | `leafpeek/plugins/market_analyzer/visits.py`, `main.py` (hands over the picture's time); `tests/test_picture_rate.py` | 12: seen failing first |
| 2 | **Python's side:** `BrowserReader` with `shared_from`, `picture`, `again`, `step`, `send`, `share_over`; the log's handler for a console | `leafpeek/host/in_browser.py`; `tests/test_in_browser.py` | 8, 10, 11, in regular Python with made pictures |
| 3 | **Messages and pace** | `web/library/src/reader/messages.ts`, `pace.ts`; `web/library/test/reader/pace.test.ts` | 2, 3, 5 with a made-up clock |
| 4 | **The loop in the worker,** given its clock, its Python and its page, so it runs in Node | `web/library/src/reader/reading.ts`; `web/library/test/reader/reading.test.ts` | 2 to 5, 9 |
| 5 | **The page's side,** with its entry | `web/library/src/reader/reader.ts`, `index.ts`; `web/library/package.json`, `scripts/import-check.mjs`; `web/next-check/` as for the share kit; `web/library/test/reader/reader.test.ts`; `tests/test_web_library.py` (`EXPORTS`) | 9, 10 |
| 6 | **The worker itself,** built into one file, with its checksums | `web/library/src/reader/worker.ts`; `web/library/reader/worker.js` (built); `web/local-app/reader/worker.config.ts`, `web/local-app/scripts/record-worker.mjs`, both `package.json` (`build:reader`); `tests/test_built_worker.py` | 13 |
| 7 | **`worker.js` in the reader's files,** once `reader-pack` is in main | `tools/build_reader.py`, `tools/reader-packages.json` (names the file under LeafPeek), `tests/test_build_reader.py` | the build step's own tests |
| 8 | **The small page** and the command that gives it out | `web/local-app/reader/index.html`, `main.tsx`, `strip.tsx`, `page.css`, `page.config.ts`; `tools/reader_page.py`; `tests/test_reader_page.py` | the command's own tests; 1 in step 9 |
| 9 | **In a real browser,** with a canvas | `tests/reader_page/try.js`, `tests/test_reader_page_in_browser.py`, on `tools/browser_reading/chromium.py` | 1, 4, 6; skipped with a reason without Chromium or downloads |
| 10 | **Measured once** over the kept pictures | nothing in the repository but `implement/round-1.md`; the program stays in the scratch folder | 7 |
| 11 | **Records and documents** (below), `npm run build:reader`, then `npm run build:app` | | 14 |

Step 7 waits for `reader-pack`. Steps 1 to 6 and the page of step 8 do not, so they come first whatever happens there.

## Documentation Sync

| Document | Change |
|---|---|
| `docs/displays.md` [Public-Display-API] | "LeafPeek's reader in a page of your own": `BrowserReader`, the policy, the end, the small page. "Without threads" loses "No page uses it yet". |
| `docs/design.md` [Design-Decision] | 12.5: the reader in a worker, its pace, no cut title bar, the committed `worker.js`. The file tree of section 15. |
| `docs/browser-reader.md` | "So far there are only the files" goes (with step 7) |
| `CONTRIBUTING.md` [Development-Workflow] | `npm run build:reader`, and the browser test |
| `docs/release-notes/upcoming/2026-12-22-the-reader-in-a-browser-worker-and-a.md` [User-Visible] | the shop visit; the reader for developers |
| `docs/capabilities/`, `docs/taxonomy/` | as `capabilities.yaml` declares |

- **Not fired:** `README.md` (no command of `leafpeek`, no exported Python name, nothing a player sees on the page), `docs/plugins.md` (`picture_time` is there already), `docs/compatibility.md` (no reader's limit changes; a row for reading in the browser comes when the owner
  has tried it).
- **`AGENTS.md`** should say in a line that `npm run build:reader` follows a change under `web/library/src/reader/` or `src/share/`. The line is proposed in `implement/round-1.md`, as the share kit's item did.

## Verification: what tests cannot check

- **A real share, with the game,** in front and hidden: the QA plan, by the owner.
- **Two hours of play:** step 10 reads as many pictures without the pauses between them.
- **On Windows:** the orchestrator runs the suite there before the merge.
