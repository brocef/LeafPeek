# Implement round 1

Branch `tab-lock`, worktree `.claude/worktrees/tab-lock`. It answers no rejection, since this is the first round.

**It covers step 1 of the plan, the lock.** Steps 2 to 5 ("Use it here", the slow computer, the reader that says nothing, and their records) follow after the saving (`2026-12-22-plugins-data-saved-in-the-browser-one`), as the plan's order says. The item stays open until then.

## What was done

1. **1a, the account's part:** `46dfd4ed`. The server gives the page the name of the player's part of the browser's storage.
2. **1b, the lock in the reader:** `ac13cbe3`. `hold.ts`, the reader's option `keep`, and `heldElsewhere`, `whenFree` and `onTaken` for the page.
3. **1c, the sentence:** `80591e2a`. A second tab says that LeafPeek runs in the first, and its button comes back by itself.
4. **1d, the documents:** `ebdbbd18`.
5. **What an independent review found:** `484f25e2`, with `0fa51ff9` and `4782c7fb` for the tests and the build's record.
6. **A reader that loaded for ever,** in the commit that adds this file. It is told next.

## The failure in "that share in the same moment"

**What was seen:** Start stayed off in the winner's tab. That tab had the lock and its share, and said "LeafPeek is loading: Python (1 of 3)" for ever.

**Two causes, both in the reader, not in the test:**

- **Both readers downloaded the same files at once,** since each loaded Python while it asked for the lock. The browser joins two such downloads. When the file is too large for its cache, it breaks one of the two off (`net::ERR_CACHE_WRITE_FAILURE`).
- **Pyodide does not say that its WebAssembly could not be loaded.** It writes a warning into the console and is never settled. So the page waited for ever, whatever the time limit.

**It did not come with `484f25e2`.** Which of the two downloads breaks off is chance. Counted in fresh browser contexts on this Mac:

| Worker | Cache | A download broke off | The winner was stuck |
|---|---|---|---|
| of `ebdbbd18`, before the review's changes | in memory | 10 of 10 | 6 of 10 |
| of `4782c7fb` | in memory | 12 of 12 | 6 of 12 |
| of `4782c7fb` | on disk | 0 of 12 | 0 of 12 |
| mended | in memory | 0 of 12 | 0 of 12 |

**Whom it can meet:** the test's browser keeps its cache in memory. With a cache on disk it was not seen. The second cause does not need two tabs: any broken connection during that download left the player waiting for ever.

**The mend,** in `web/library/src/reader/worker.ts`:

- The reader takes the lock first and loads Python then. A free lock costs no time, and a tab that must give way downloads nothing.
- When the WebAssembly cannot be loaded, the reader fails. The page then says "LeafPeek could not be loaded" with the reason, and the next press makes another reader.

**The tests,** in `official-web-app/test/browser/share.test.ts`:

- "that share in the same moment" also checks that the other tab loaded nothing but `worker.js`. Without the mend it failed.
- "a reader whose … breaks off while it is loaded" cuts the connection in the middle of a file, for four files. Without the mend `pyodide.asm.wasm` failed after 20 seconds; the other three passed, so they only guard what was right already.
- With the mend these five tests passed six times in a row.

## Test results on the Mac

- `npm test` at the root: 712 and 14 passed, with the type checks.
- `npm test` in `official-web-app/`: 482 passed, with the type check.
- The whole of `share.test.ts`: 24 passed.
- `tests/test_hold_in_browser.py`, `test_built_app.py`, `test_reader_in_browser.py`, `test_reader_page.py`: passed. `test_reader_page_in_browser.py` passed after `npm run build:reader-page`; before that one test in it was skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

**Not run here:** the full Python suite, the app's database and build tests, and its other browser files, though `test/browser/front.ts`, which they use, got a new option that is off unless a test sets it. Nothing of this mend was run on Windows.

## What the plan or spec got wrong

- **"While Python loads"** (spec, section 2, and step 1b): the lock is now taken before Python is loaded. The spec is changed, with a note for step 2, where a reader that asks another one to let go may load Python meanwhile.
- **The other differences** stand at the spec's beginning.
- **Left for step 2:** a tab whose chooser was closed keeps the lock, though it looks idle.

## Records changed

None yet. The changes that `capabilities.yaml` declares belong to step 5, as the plan says.
