# Plan: the older whole copy is offered when a saved file is damaged

The spec says what and why. "Criterion" is a number of its list. All commands run in the item's worktree, after `npm ci` there. Heavy runs go through the shared lock.

## Order

| Step | What | Rests on |
|---|---|---|
| 1 | The repair from memory | – |
| 2 | The reader tells of the other copy and takes an older one | 1 |
| 3 | The words, in the library and on the small page | 2 |
| 4 | The official site asks | 3 |
| 5 | The real browser | 4 |
| 6 | Documents and records | 5 |

Each step leaves a tree whose tests pass. Nothing under `web/library/src/share/` changes, and no package is added. In steps 1 and 2 the tests are written first and seen to fail.

## 1. The repair from memory

- `web/library/src/reader/store.ts`: `Store` gets `unread(): ReadonlySet<string>`, the files that the good copy could not give. The store of one database gives none.
- `web/library/src/reader/pair.ts`
  - `whole` tries every file, notes each that cannot be read, and fails only then. When a read fails with an error, it first lets a silence through (`unlessSilent`) and asks for the list, so that an ended connection notes nothing.
  - After a good save, each file that was given whole is noted no more. (Corrected while building: one that is gone needs nothing, since a file that comes back is given whole anyway.) `patient` hands `unread` on.
- `web/library/src/reader/keeping.ts`, `save`: a noted file counts as one of which no number is known, so it goes with all its parts. Files that are held back are passed over before that, as today.
- `web/library/test/reader/made-up-store.ts`: `unread` gives none.
- **Tests:** `web/library/test/reader/pair.test.ts`, criterion 1, also with a file of which a part has changed meanwhile.

**Planted faults:** nothing is noted; a file stays noted after its save (later saves are then whole); a held-back file is given from memory; an ended connection notes files.

**Done when:** `npx vitest run test/reader` in `web/library/` and the type check pass.

## 2. The reader tells and takes

- `store.ts`: new type `Older` with `savedAt`, `files` (the sizes by path) and `take()`, which writes nothing. `Store` gets `other(): Older | "did not open" | null`. The store of one database gives null.
- `pair.ts`
  - `Look` also keeps the list's files. After line 120 `both` works out the offer: the taken copy is the damaged newest, the other is whole, and `mayStandIn` holds. `byTime` does not matter.
  - In the `catch` at line 92: `"did not open"`, if the first copy is not whole and `isMissing` says no.
  - `take()` sets `behind`: false for the older copy, true for the damaged. So `newest()` reads the older one, and the next save writes the damaged one whole and first. The count stays the higher of the two.
  - `take()` also sets `chosen`, a field of `Pair`. While it is set, `both` takes that copy if it is there, and fails if it does not open. A save that one copy took clears it. Until then `behind()` says yes. (Added while building: if the damaged copy does not open again after the choice, nothing else asks for a save, and the next visit would ask the player once more.)
- `web/library/src/reader/messages.ts`: `other` in `Keeping`, and the third answer in `go_on`.
- `keeping.ts`
  - `Answer` gets `"the older copy"`. `OPENING` and the states `on` and `off` have `other: null`.
  - The reading of the files in `load` becomes a function, since it can run twice.
  - `damaged` tells an older copy only if its list has one of the lost files.
  - After `"the older copy"`: `take()`, empty the folder, and read again. (Corrected while building: no look for a deletion right before it, since the one after the reading gives the same end.) If anything fails then, stop: with `TAKEN_AWAY` after a deletion, else with "the older copy could not be read" through `notLoaded`.
  - `goOn` ignores `"the older copy"` while none is offered, and the question stays open.
- `web/library/src/reader/reader.ts`: the comment of `goOn`.
- `web/library/test/reader/made-up-store.ts`: `other` gives null.
- **Tests:** `pair.test.ts`, a new group with criteria 2 to 11, each of 3 to 7 with the newest in either place. `web/library/test/reader/keeping.test.ts`: the test that lists every field gets `other: null`. They wait with the made-up clock and `settled`, or `setImmediate` where more files are read.

**Planted faults:** `take()` leaves the damaged copy as not behind; the folder is not emptied; a damaged copy is offered; one without a lost file is offered; `goOn` passes the answer on while nothing is offered; `chosen` is not looked at; `chosen` is never cleared; the second copy that did not open is not told; it is told in a browser that refuses buckets.

- **Moved here from steps 3 and 4 while building,** since the type checks ask for the new field at once: `other: null` in the made-up states of `web/local-app/test/strip.test.ts` and `official-web-app/test/made-up-reader.ts`, and `#keeping` of the site's `sharing.ts` hands `other` on, with its test.

**Done when:** as in step 1. Then `npm run build:app` at the root, and its files are committed. (So too after step 1, since `rust/dev/tests/repository/built.rs` holds the built worker to its sources.)

## 3. The words and the small page

- **New:** `web/library/src/read/other-copy.ts`: `otherCopyWords({ lost, other }, zone?)` gives null, or `{ about, tryAgain, useOlder, goOn }`: the texts above the buttons, and one for each button. `useOlder` is null if the copy did not open.
- **Changed:** `web/library/src/read/held-back.ts` exports `titleFrom` for it.
- **New:** `web/library/test/other-copy.test.ts`: criterion 12 for the library, with the zone "UTC".
- **Changed:** `web/library/src/reader/index.ts` exports the function beside `heldBackWords`.
- **Changed:** `web/local-app/reader/strip.tsx`: the texts, and the buttons "Try again" (calls `anew`), "Use the older copy", "Go on without these files" and "Go on and keep nothing", each with its text beside it. Without `other` it stays as today.
- **Changed:** `web/local-app/test/strip.test.ts`: its made-up `KEEPING` gets `other: null`.
- **New:** `web/local-app/test/question.test.ts`, in `jsdom`, which the workspace already has: the strip is drawn with a made-up reader, each button is pressed, and the answer is looked at (criterion 13). Also without `other`, and with the field absent.

**Done when:** `npm test` and `npm run check:next` pass at the root. `npm run build:app` again, and its files are committed.

## 4. The official site

Run `npm run library` in `official-web-app/` first.

- **Changed:** `official-web-app/app/(player)/sharing.ts`: `#keeping` hands on `other`.
- **Changed:** `official-web-app/app/(player)/sharing-words.ts`: `USE_OLDER = "Use the older copy"`.
- **Changed:** `official-web-app/app/(player)/ShareCard.tsx`: the texts below the question, and each button with its text: "Try again", "Use the older copy", "Go on without them".
- **Changed:** `official-web-app/test/plain/sharing.test.ts`: `other` reaches the state, and the third answer goes to the reader. `ShareCard` is rendered with `renderToStaticMarkup`, as in `overlay.test.ts`: texts and buttons in their order in the three situations, and today's look with null and with the field absent (criterion 12). Presses come in step 5, since this folder has no made-up browser page.

**Done when:** `npm test` passes in that folder.

## 5. The real browser

- **Changed:** `tests/reader_page/kept.js` and `tests/browser/reader.test.mjs` (criterion 14). After the part on the copy of version 0.4: `harm` gives the first copy a list whose count is three higher and whose time is later, and `loses` takes the settings out of it. The reader tells `other`, gets the answer, and ends. `stored()` already fails if the copies differ.
- **Changed:** `official-web-app/test/browser/share.test.ts` (criteria 13 and 15), in the test "data of a newer LeafPeek, damaged ones and deleted ones are told": `inOneCopy` gets a way to set the second copy's count three lower and its time two hours and a quarter earlier. The first copy loses the settings, and the page shows texts and buttons. "Try again" is pressed and the question comes back. After "Use the older copy" the setting is there. Then the same start with "Go on without them".
- **Changed** (found while building): `tests/browser/large-files.test.mjs`, which lists every field of `keeping`, gets `other: null`.
- Wait for states and texts with the helpers that are there (`until`, `says`), never for a time.

**Done when:** `npm run build`, `npm run build:reader-page` and `npm run test:browser` at the root pass with nothing skipped, and so does `npm run test:full` in `official-web-app/`.

## 6. Documentation Sync

| Document | Fires | What changes |
|---|---|---|
| `docs/displays.md` | Public-Display-API | The row `damaged`: `other`, the third answer, `otherCopyWords`. What a page must show before it sends "without the lost files": that an older copy is overwritten, or that one could not be looked at. The button for the older copy only with its times. The row of `goOn`. "How much is written": also a file that one copy could not give |
| `docs/design.md` | Design-Decision | 12.5, "A copy that is behind is written first" (the repair) and "At the start the copy with the higher count is taken" (the offer, why nothing is mixed, why the older copy is written even if the damaged one refuses), with the date |
| `official-web-app/docs/design.md` | (added while building) | The line on what the card asks for damaged data |
| `docs/release-notes/upcoming/<folder>.md` | User-Visible | "Fixed": the second copy no longer stays old because of one file. "Changed": when a saved file is damaged, LeafPeek says whether an older copy is there and from when it is, and you can use it |
| `docs/capabilities/apps/reader-in-browser/`, `docs/capabilities/official-web-app/kept-between-visits/` | `capabilities.yaml` | One sentence each, by `tcw capabilities procedure create` |

The others do not fire. `docs/privacy.md`: what is kept, where and for how long stays the same. `README.md`, `docs/plugins.md` and `docs/compatibility.md`: nothing they describe changes. `docs/screenshots/`: no picture shows this question.

**Done when:** `tcw validate` is clean, and the checks that AGENTS.md asks for before a commit pass.

## Verification

- **For a person:** read the question on the official site once in its real look, with the made-up damage of step 5, and say whether it is clear what each button loses.
- **On Windows:** the near tests and the browser tests run there before the merge, as with each change.
- **Not checked by any test:** a real damage of Chromium's files that leaves the database open. The tests take entries out by hand.
