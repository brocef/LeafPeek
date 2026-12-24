# Plan: what plugins keep, saved in the browser

For the spec of 2026-12-23. The tests pass after each step. Criteria are the spec's. "App" is `official-web-app/`, "reader" is `web/library/src/reader/`. "Child 31" is `2026-12-23-web-app-two-tabs-slow-computers-and-a`.

**Before step 1** these are merged: "Share the game" with `browser-reader` and `reader-pack`, and **step 1 of child 31** (the account's `part`, the option `keep`, the lock in `hold.ts`, `current().keeping`). Steps 1 and 2 need none of them but `browser-reader`, and can go first.

## Steps

| | Step | Files | Proved by |
|---|---|---|---|
| 1 | **Python's side:** the format's number, and the test that no journal is left | `leafpeek/host/in_browser.py` (`KEPT_FORMAT = 1`); `tests/test_in_browser.py` | 13 |
| 2 | **The store:** a part's database, whole reading and one-transaction saving | reader: new `store.ts`; new `tests/test_store_in_browser.py`, `tests/reader_page/store.js` | 2, 3 for the store alone |
| 3 | **What to save, and when,** without browser or Python | reader: new `keeping.ts`; new `web/library/test/reader/keeping.test.ts` | 4, 6, 10; section 6's table |
| 4 | **In the worker:** loading before the host, a look after each step, `finish`, `goOn` | reader: `worker.ts`, `reading.ts`, `messages.ts`, `reader.ts`, `index.ts`; `web/library/reader/worker.js` (built); `web/library/test/reader/reading.test.ts`, `reader.test.ts`; new `tests/test_kept_in_browser.py`, `tests/reader_page/kept.js` | 1, 2, 7, 8, 10 |
| 5 | **The page: sentences, buttons, the mark, the browser's question** | App: `app/(player)/sharing.ts`, `sharing-words.ts`, `ShareCard.tsx`, `ShareStrip.tsx`, new `mark-of-data.ts`; `test/plain/sharing.test.ts`; new `test/browser/kept.test.ts` | 3 to 6, 11 |
| 6 | **Leaving and signing out** | App: `sharing.ts`, `Shell.tsx`, `Profile.tsx`, `ShareCard.tsx`; `test/browser/kept.test.ts`, `share.test.ts` | 9, 12 |
| 7 | **Records and documents** (below), `npm run build:reader`, `npm run build:app`, App: `npm run library`; then all commands of criterion 14 | | 14 |

Steps 2 and 3 hold what can lose data, and stand alone. They are reviewed most closely.

## What each step needs to know

**Step 1**

- The test drives `BrowserReader` in regular Python over made pictures (`tests/parts_pictures.py`): a shop, a session begun and ended by `send`. After each step it looks for `*-journal` and `*-wal` below the folder. See it fail once with a `begin` left open in `Store.write`.
- The worker reads the number from Python before it opens the database, so it stands in one place.

**Step 2: `store.ts`**

- Database `leafpeek:<part>`, version 1, one object store `files`: key is the path, value a `Uint8Array`. The key `/list` holds `{ format, savedAt, files: { path: size } }`; no file's path begins with `/`.
- `open(part)`, `list()`, `read(path)`, `save(changed, gone, list)`. `save` calls `transaction("files", "readwrite", { durability: "strict" })`, puts everything, and then `commit()`.
- **It settles only on `complete` or `abort`.** An error of one request is never held back (`preventDefault`), and an exception from `put` calls `abort()`. So half a save cannot happen.
- **A look must not create a database:** without data `open` makes it, so ask only with `keep`.
- The browser test imports `web/library/dist/reader/store.js` in a worker. It starts Chromium by `tools/browser_reading/chromium.py` with a profile of its own, and kills it (`Popen.kill`, on Windows with its children) after a number of confirmed saves drawn at random with a fixed seed: no sleep. Then a second start with the same profile reads.
- Three files of 2 MB, each filled with the save's number, show a mixture at once. One refused file is a function in place of the bytes: `put` throws `DataCloneError`.

**Step 3: `keeping.ts`**

- `class Keeping(store, files, format, clock)`. `files` is what it needs of Python's folder: `walk()` giving path, size and time of change; `read(path)`, which copies; `write(path, bytes)`.
- `load()`: reads the list; `newer` when its number is higher; reads each file by itself, so that one refused read names one file; compares sizes; `damaged` with the names. It writes into `files` only when all is well or after `goOn`.
- `look()`: nothing while a save is under way or not due. It leaves out `logs/`. Changed is: another size or time than at the last **confirmed** save, or a time not before that look. So a failed save is tried again whole.
- Due: 1 second after the last began, 10 times the last one's length, 10 seconds after a failure.
- `last()`: waits for the one under way, then saves whatever is left, whether due or not.
- Limits: 200 MB and 2,000 files, warning at three quarters, as constants with the parent's section 9 named.

**Step 4**

- `load()` in `worker.ts`: Python and the lock at the same time, then `keeping.load()`, then `coreOf`. In `newer` and `damaged` it waits for the message `go_on`.
- `files` is made of Pyodide's `FS`: `readdir`, `stat`, `readFile`, `writeFile`, `mkdirTree`.
- `Reading.pass()` calls `look()` after each step. The host makes one at least each second (`QUIET`), so nothing else is needed. The call does not wait for the save.
- `finish`: `Reading` ends its share and timers, `core.close()` (new in `Core`, Python's `BrowserReader.close`), `keeping.last()`, `hold.free()`, then `{ type: "finished", why: string | null }`. A second `finish` after a failure begins at `last()`.
- `BrowserReader.finish()` on the page settles with that, or with `NOT_RUNNING` when the worker is gone. It sets no limit of time: the page's card does.
- **Kills with the whole reader:** 5, since each start loads Python. The visit and the session are made with the pictures of step 1. The page posts "saved at" to the test's server, which kills when it hears it.
- **Two versions** for criterion 7: `build_reader.make` twice, the second with a changed comment in one Python file, given out from the same address.

**Step 5**

- `mark-of-data.ts`: `markIsThere(part)`, `setMark(part)` over `localStorage["leafpeek-kept-<part>"]`, each quiet when `localStorage` is refused. `Sharing` sets it after the first `savedAt`, and then calls `navigator.storage.persist()`. It says "deleted" when `keeping.empty` and the mark are both there.
- `beforeunload` is listened to only in `failing`, `full` and `off`.
- **Full:** the DevTools command `Storage.overrideQuotaForOrigin`. The address needs a slash at its end; without one it changes nothing *(tried)*.
- **Newer, damaged, deleted:** the test changes the database from the page between two readers.
- The texts are the spec's, word for word, in `sharing-words.ts`. The privacy sentence of "Share the game" changes in the same place.

**Step 6**

- `leave()` becomes `async`: it draws the card, calls `finish()`, and settles when the page may go. `Shell` calls `location.replace` after it.
- **"Sign out"** is a form today, and stays one: `Profile` holds its `submit` back, waits for `leave()`, and then submits it. Without a reader nothing is held back, so it works as before.
- "Try again" calls `finish()` once more. "Leave without saving" calls `end()`.
- A silent reader in the test: `route` answers `worker.js` with a small worker that says `ready` and then nothing. The page's clock is Playwright's, so 10 seconds pass at once.

**Each new test is seen failing once** without what it tests: `preventDefault` on a refused file, `look()` between two halves of a step, the lock freed before the save, `logs/` not left out.

## Documentation Sync

| Document | Change |
|---|---|
| `docs/displays.md` [Public-Display-API] | "LeafPeek's reader in a page of your own": `keep`, `keeping` and its states, `finish()`, `goOn()`, what is lost, and who names the part |
| `docs/plugins.md` [Public-Plugin-API] | "In the host's own Python": when a plugin's files are safe in a browser, that a changed file is written whole, and no `journal_mode` of `memory` or `off` |
| `docs/design.md` [Design-Decision] | 12.5: what is kept, one transaction, why not `syncfs`, the format's number |
| App: `docs/design.md` | New "What the browser keeps": the part's name without a key, the mark, leaving. "Not yet" loses its sentence |
| App: `README.md` | what stays in the browser, and that removing the containers does not remove it |
| `docs/release-notes/upcoming/2026-12-22-plugins-data-saved-in-the-browser-one.md` [User-Visible] | for players of the site; for authors of web apps and plugins |
| `docs/capabilities/`, by the skill `tcw:capabilities-create` | as `capabilities.yaml` declares |
| The parent's `spec/spec.md` | Sections 1 and 9: no key and no cookie; IndexedDB without `syncfs`. **By the orchestrator,** if it agrees |

**Not fired:** the repository's `README.md` (no command, and the site is not open), `docs/compatibility.md` (no reader's limit changes), `AGENTS.md` and `CONTRIBUTING.md` (no new command or guard).

## Verification: what tests cannot check

- **A power cut:** nobody has tried it. `strict` is what the browser offers.
- **Chrome deleting a site's data because the disk is full:** a test deletes the database instead. That `localStorage` stays then is read from Chromium's code, not tried.
- **An hour of play, and the game's own values:** the owner, by `spec/qa-plan.md`.
- **On Windows:** the orchestrator runs the suites there before the merge. Killing a browser differs there, so step 2's test matters most.
