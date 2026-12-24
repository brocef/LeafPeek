# Plan: two tabs, slow computers, and a reader that is stuck

For the spec of 2026-12-23. The tests pass after each step. Criteria are the spec's. "App" is `official-web-app/`, "reader" is `web/library/src/reader/`. "Child 9" is `2026-12-22-plugins-data-saved-in-the-browser-one`.

## Order over both items

| | What | Builds on |
|---|---|---|
| 1 | **Step 1 here: the lock.** Built, reviewed and merged by itself | "Share the game" merged, with `browser-reader` and `reader-pack` |
| 2 | **Child 9, whole.** After it the owner plays, and keeps settings and history | step 1 |
| 3 | **Steps 2 to 5 here** | child 9 |

**For the orchestrator:** today child 9 is blocked by this item. Once step 1 is merged, that blocker goes, and child 9 blocks this item instead. This item stays open until step 5.

## Steps

| | Step | Files | Proved by |
|---|---|---|---|
| 1a | **The account's part** | App: new `shared/part.ts`; `shared/sign-in.ts` (`Player` gets `part`); `app/(player)/page.tsx`, `Shell.tsx` (hand it on); new `test/plain/part.test.ts`; `test/database/` (the same part after the account was made anew) | their tests |
| 1b | **The lock in the reader** | reader: new `hold.ts`; `messages.ts`, `reader.ts`, `worker.ts`, `index.ts`; `web/library/reader/worker.js` (built); `web/library/test/reader/hold.test.ts`, `reader.test.ts`; new `tests/test_hold_in_browser.py`, `tests/reader_page/hold.js` | 2, 3, 4 |
| 1c | **The sentence** | App: `app/(player)/sharing.ts`, `sharing-words.ts`, `ShareCard.tsx`; `test/plain/sharing.test.ts`; `test/browser/share.test.ts` ("two tabs"), which has the real reader already | 1, 2 |
| 1d | **Documents of step 1** (below), `npm run build:reader`, `npm run build:app`, App: `npm run library` | | 14 |
| 2 | **"Use it here"** | reader: `hold.ts`, `messages.ts`, `reader.ts`, `reading.ts`, `worker.ts`; App: `sharing.ts`, `sharing-words.ts`, `ShareCard.tsx`; the tests of 1b and 1c | 5 to 9 |
| 3 | **A slow computer** | App: `ShareStrip.tsx`, `sharing-words.ts`; `test/plain/sharing.test.ts` | 10 |
| 4 | **A reader that says nothing** | App: new `app/(player)/quiet.ts`, new `test/plain/quiet.test.ts`; `sharing.ts`, `sharing-words.ts`, `ShareStrip.tsx`; new `test/browser/stuck.test.ts` | 11 to 13 |
| 5 | **Records and documents**, then all commands of criterion 14 | | 14 |

## What each step needs to know

**Step 1a** *(built otherwise: the spec's beginning says how the id is found)*

- `partOf(who)` gives the first 22 characters of the SHA-256 of `leafpeek:<who>`, as `base64url`. `who` is `discord:<id>` or `name:<name>`.
- `readSession` has it from the made-up address: `<id>@discord.invalid`, or `name.<name>@discord.invalid`. `who` itself never leaves `sign-in.ts`.
- **Child 34** replaces `sign-in.ts`. It keeps `part`, from the Discord id of the identity, or the name. A test holds one written-out value for each of the two, so a change is noticed whichever is merged second.

**Step 1b**

- `hold.ts`, for the worker: `class Hold(part, tell)` with `take(): Promise<void>` and `free()`. It calls `navigator.locks.request("leafpeek:" + part, …)` with a promise that `free()` settles. A timer of 5 seconds tells `elsewhere`; the request stays in line. On getting the lock it posts "mine".
- For the page, from `index.ts`: `heldElsewhere(part)`, `whenFree(part)`, and `onTaken(part, listener)`, which hears "mine".
- `load` in `messages.ts` gets `keep?: string`. `load()` in `worker.ts` waits for both Python and the lock before `coreOf`. `FromReader` gets `{ type: "keeping", state: "opening" | "elsewhere" | "on" }`, and `ReaderState` gets `keeping`, null without `keep`. Child 9 widens both.
- `locks` and `BroadcastChannel` are parameters with the browser's own as default, so the tests in Node give made-up ones.
- **The browser test** needs neither Python nor pictures: `hold.js` starts workers that import `web/library/dist/reader/hold.js`, given out by a small server as in `tests/test_reader_page_in_browser.py`. It is skipped without a Chromium or without `dist`.

**Step 1c**

- `Sharing` gets `part`, and a state `elsewhere`, looked up when it is made and changed by `whenFree` and `onTaken`. After `whenFree` it looks once more, since another tab may stand in line.
- When the reader says `elsewhere` after a press, its share is stopped and the reader ended.
- Two tabs in a test are two pages of one Playwright context. The real reader comes from `test/real-reader.ts`.

**Step 2**

*(Built a little otherwise: the table at the spec's beginning says how.)*

- `Hold.take(true)` posts "let go". `Hold` calls the worker's own `finish` (child 9, its step 4) when it hears that while it holds the lock, and frees the lock only when `finish` says that all is saved.
- The worker tells its page `{ type: "leaving" }` first, so the card changes at once. The page then stops the share.
- `BrowserReader.take()` is called after `chooseWindow()` has given a share. `share()` in `Sharing` calls the chooser before its first `await`, as today.
- The state `asking` becomes `silent` after 10 seconds, by the page's timer.
- **For criterion 6** the browser test's workers post each getting, freeing, beginning and end of a save with `performance.timeOrigin + performance.now()`, and the test looks for spans that overlap.
- **A hanging holder** in the test is a worker that loops after "load". Never use a time of its own to end it: the test closes that tab.

**Step 4**

- `quiet.ts` is a small class without React: `look(now, silent)` each second gives whether to offer. It holds when it last looked: more than 2 seconds ago means that the page stood still, and then 3 good looks are needed before `silent >= 20 000` counts. Tests give it made-up times, so criteria 12 and 13 need no waiting.
- "Start the reader again" is `share()` with the old reader ended before the new one is made.
- "Start it without plugins" sets `plugins: false` in `Sharing`. After the check it passes the reader's connection on without calling `begin()`. "Start the plugins" calls it.
- **The looping plugin** in `stuck.test.ts`: Playwright's `context.route` answers `leafpeek.zip` with a copy in which the Debugger's `main.py` loops at its first state. The copy is made in the test's own folder, by the Python that `scripts/reader.ts` finds.

## Documentation Sync

| Document | Step | Change |
|---|---|---|
| `docs/displays.md` [Public-Display-API] | 1d, 5 | "LeafPeek's reader in a page of your own": `keep` and the lock, `heldElsewhere`, `whenFree`, `onTaken`; then `take()`, and a reader without plugins |
| `docs/design.md` [Design-Decision] | 1d | 12.5: the worker holds the lock, and nobody takes it by force |
| App: `docs/design.md` | 1d, 5 | "Sharing the game": two tabs, the part's name; then the stuck reader and its two buttons |
| `docs/release-notes/upcoming/2026-12-23-web-app-two-tabs-slow-computers-and-a.md` [User-Visible] | 1d, 5 | a second tab; then "Use it here", the slow computer, the stuck reader |
| `docs/capabilities/`, by the skill `tcw:capabilities-create` | 5 | as `capabilities.yaml` declares |

**Not fired:** `README.md` (no command, and the site is not open), `docs/plugins.md` (a plugin gets what it got), `docs/compatibility.md` (no reader's limit changes), `CONTRIBUTING.md` and `AGENTS.md` (no new command).

## Verification: what tests cannot check

- **Sleep, an ordinary laptop, a real share:** the owner, by `spec/qa-plan.md`. An agent never starts a share.
- **A tab that Chrome itself freezes:** not made in a test. Chrome's documentation says that it does not happen here, and "No answer" covers it.
- **On Windows:** the orchestrator runs the suites there before each of the two merges.
