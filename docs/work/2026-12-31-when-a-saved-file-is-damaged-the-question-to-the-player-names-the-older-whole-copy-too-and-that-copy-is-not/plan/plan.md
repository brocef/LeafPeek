# Plan: the older whole copy is offered when a saved file is damaged

The spec says what and why. "Criterion" is a number of its list. All commands run in the item's worktree, after `npm ci` there. Heavy runs go through the shared lock.

## Order

| Step | What | Rests on |
|---|---|---|
| 1 | The reader offers the older copy and takes it | – |
| 2 | The words, in the library and on the small page | 1 |
| 3 | The official site asks | 2 |
| 4 | The real browser | 3 |
| 5 | Documents and records | 4 |

Each step leaves a tree whose tests pass. Nothing under `web/library/src/share/` changes, and no package is added.

## 1. The reader

Write the tests first. Criterion 1 is the first failing one: today `older` is missing from what the page is told.

**Changed:**

- `web/library/src/reader/store.ts`
  - New type `Older`: `savedAt`, `files` (the sizes by path) and `take()`. From `take()` on the store reads that copy. It writes nothing.
  - `Store` gets `older(): Older | null`. The store of one database gives null.
- `web/library/src/reader/pair.ts`
  - `Look` also keeps the list's files.
  - `both` works out the offer after line 120: the taken copy is the damaged newest, the other is whole, and `mayStandIn` holds. `byTime` does not matter here.
  - `take()` sets `behind` of each copy: false for the older, true for the damaged. Everything else follows from that: `newest()` reads the older one, and the next save writes the damaged one whole and first. The count stays the higher of the two.
  - The store with the time limits (`patient`) hands `older` on.
- `web/library/src/reader/messages.ts`: `older: { savedAt: number; newest: number } | null` in `Keeping`; the third answer in `go_on`.
- `web/library/src/reader/keeping.ts`
  - `Answer` gets `"the older copy"`, `OPENING` gets `older: null`, and the states `on` and `off` set it to null.
  - The reading of a store in `load` becomes a function of its own, since it can now run twice. The opening runs once.
  - `damaged` tells `older` only if the older copy lists one of the lost files.
  - After the answer `"the older copy"`: if the store was deleted meanwhile, stop as today. Else `take()`, empty the folder, and read again. If a file is lost in this second reading, stop with "the older copy could not be read" through `notLoaded`, and do not ask again.
  - `goOn` ignores `"the older copy"` while `older` is null, and the question stays open.
- `web/library/src/reader/reader.ts`: the comment of `goOn`.
- `web/library/test/reader/made-up-store.ts`: `older` gives null.

**Tests:**

- `web/library/test/reader/pair.test.ts`: a new group "an older whole copy, which is offered" with criteria 1 to 8. The case of criterion 1 also runs in its second form: one refused save, then a file that cannot be read.
- `web/library/test/reader/keeping.test.ts`: the test that lists every field of `keeping` gets `older: null`.
- Waiting is done with the made-up clock and `settled`, or `setImmediate` where more files are read.

**Planted faults, each of which a test must notice:**

- `take()` leaves the damaged copy as not behind;
- the folder is not emptied before the second reading;
- the offer is made for a damaged copy;
- the offer is made although no lost file is in it;
- `goOn` passes the answer on while nothing is offered.

**Done when:** `npx vitest run test/reader` in `web/library/` and the type check pass. Then `npm run build:app` at the root, and its files are committed.

## 2. The words and the small page

- **New:** `web/library/src/read/older-copy.ts`: `olderCopyWords(older, zone?)` gives the four texts of the spec, Design, 5. Times through `clockText`, which takes seconds.
- **New:** `web/library/test/older-copy.test.ts`: the four texts with the zone "UTC".
- **Changed:** `web/library/src/reader/index.ts`: exports it beside `heldBackWords`.
- **Changed:** `web/local-app/reader/strip.tsx`: `troubles` adds the texts when `older` is set. A button "Use the older copy" stands before "Go on without these files".
- **Changed:** `web/local-app/test/strip.test.ts`: the texts with `older`, and one sentence as today without it. Its made-up `KEEPING` gets `older: null`.

**Done when:** criterion 9 holds for the library and the small page, and `npm test` and `npm run check:next` pass at the root. `npm run build:app` again, and its files are committed.

## 3. The official site

Run `npm run library` in `official-web-app/` first.

- **Changed:** `official-web-app/app/(player)/sharing.ts`: `#keeping` hands on `older`.
- **Changed:** `official-web-app/app/(player)/sharing-words.ts`: `USE_OLDER = "Use the older copy"`.
- **Changed:** `official-web-app/app/(player)/ShareCard.tsx`: the texts below the question, and the button between "Try again" and "Go on without them".
- **Changed:** `official-web-app/test/plain/sharing.test.ts`: `older` reaches the state, and the third answer goes to the reader. `ShareCard` is rendered with `renderToStaticMarkup`, as `overlay.test.ts` does it, with `older` and without: the texts and the buttons in their order (criterion 9).

**Done when:** `npm test` passes in that folder.

## 4. The real browser

- **Changed:** `tests/reader_page/kept.js` and `tests/browser/reader.test.mjs` (criterion 10). After the part on the copy of version 0.4: `harm` gives the first copy a list whose count is three higher and whose time is later, and `loses` takes the settings out of it. The reader tells `older`, gets the answer, and ends. `stored()` already fails if the copies differ.
- **Changed:** `official-web-app/test/browser/share.test.ts` (criterion 11), in the test "data of a newer LeafPeek, damaged ones and deleted ones are told": `inOneCopy` gets a way to set the second copy's count three lower and its time earlier. Then the first copy loses the settings, the page shows the texts and the three buttons, and after the press the setting is there.
- Wait for states and texts with the helpers that are there (`until`, `says`), never for a time.

**Done when:** `npm run build`, `npm run build:reader-page` and `npm run test:browser` at the root pass with nothing skipped, and so does `npm run test:full` in `official-web-app/`.

## 5. Documentation Sync

| Document | Fires | What changes |
|---|---|---|
| `docs/displays.md` | Public-Display-API | The row `damaged`: `older`, the third answer, `olderCopyWords`, and that a page must show what going on overwrites. The row of `goOn` |
| `docs/design.md` | Design-Decision | 12.5, "At the start the copy with the higher count is taken": the offer, why whole copies are not mixed, and the date |
| `docs/release-notes/upcoming/<folder>.md` | User-Visible | "Changed": when a saved file is damaged and an older whole copy is there, LeafPeek says from when it is, and you can use it |
| `docs/capabilities/apps/reader-in-browser/`, `docs/capabilities/official-web-app/kept-between-visits/` | `capabilities.yaml` | One sentence each, by `tcw capabilities procedure create` |

The others do not fire. `docs/privacy.md`: what is kept, where and for how long stays the same. `README.md`, `docs/plugins.md` and `docs/compatibility.md`: nothing they describe changes. `docs/screenshots/`: no picture shows this question.

**Done when:** `tcw validate` is clean, and the checks that AGENTS.md asks for before a commit pass.

## Verification

- **For a person:** read the question on the official site once in its real look, with the made-up damage of step 4, and say whether it is clear what each button loses.
- **On Windows:** the near tests and the browser tests run there before the merge, as with each change.
- **Not checked by any test:** a real damage of Chromium's files that leaves the database open. The tests take entries out by hand.
