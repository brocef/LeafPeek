# Implement, round 1

## For the owner's review

**Nothing is merged before you have read the kit.** This section is all you need, and it is up to date with round 2 (the mends after a review). The branch is `share-kit`, in `.claude/worktrees/share-kit`.

**Read these,** in `web/library/src/share/`:

| File | Lines | What it is |
|---|---|---|
| `share.ts` | 109 | on the page: opens the browser's chooser, tells when the share has ended |
| `newest.ts` | 50 | in the worker: holds the newest picture, closes the others |
| `index.ts` | 4 | names what the two files offer |

**What the kit asks of the browser**

- one window, which the player chooses in the browser's own chooser (they can still choose a screen or a tab, and the kit says which it was);
- no sound;
- at most 8192 × 8192, and 10 pictures a second;
- that the page stays in front after the choice. The request said "the game". The page was kept, as in your trial, because the check of what LeafPeek reads comes next there. The other way is one word: tell us if you want it.

**What it never does, and what holds that**

The tests are in `web/library/test/share/`. `promises.test.ts` looks for names in the source: an early warning, no proof. Your reading is the real check.

| Never | Held by |
|---|---|
| takes sound, or asks for anything but the list above | `share.test.ts`, "asks for a window, no sound, …" |
| sends anything, or stores anything in the browser | `promises.test.ts`, "sends and keeps nothing, …" |
| keeps a picture it has passed over, or any after the end | `newest.test.ts`, "closes those it passed over" and the tests of the end |
| leaves a share running when `chooseWindow()` fails, or after an end | `share.test.ts`, "ends the share when its pictures cannot be had", "gives no share when it had ended before it was given" and "the end of a share" |
| leaves the taking of pictures to other code of the web library | `promises.test.ts`, "is the only code of the library that takes pictures" |
| opens the chooser by itself, copies a picture, changes a share after it began, touches the game | **no test: only reading shows it.** `chooseWindow()` is the one place that opens the chooser. |

**What the kit leaves to the page that uses it.** `docs/displays.md` says each of these; the site (child 7) has to do them.

- **If the reader in the worker fails, the share goes on** until the page stops it: the browser knows nothing of the reader. The plain page does stop it.
- **Privacy Mode may unlock only on three things together:** the share's end, the worker's end, and the end of the reading under way. If the worker has died, the page ends it itself, and that counts as the last two.
- **A second press makes a second share,** and a share can still arrive after the player left the page's view. The page has to prevent the one and stop the other.

**What only a real share answers.** Nobody has tried the kit with one; `../spec/qa-plan.md` has the steps.

1. Does the chooser show windows first and offer no sound, and does the page stay in front?
2. Does the kit say `window`, `monitor` and `browser` rightly for a window, a screen and a tab?
3. Do the pictures follow the game's window to another size and another screen, with scale 2 on a Retina screen and 1 on another?
4. Do "Stop sharing", closing the game and the computer's sleep each reach the page and the worker, also while a picture is being read?
5. Is nothing shared after the chooser was closed, or after macOS refused the browser?
6. Do pictures go on for five minutes behind the game?
7. On Windows: how large is the picture beside the game, in a window and in full screen?
8. Do Safari and Firefox say what they lack?
9. After the game was minimised or the screen locked, do pictures come back, or does the share end?
10. If another window is chosen from the browser's or macOS's own control during a share, does the kit's word for the kind of share follow?
11. If the worker fails during a share, does the browser's sign of sharing go away?

**One line for you to add to `AGENTS.md`,** if you agree. It is the agents' own instructions, so no agent changed it. Under "Working here":
"The owner reviews each change under `web/library/src/share/` (the share kit) before it is merged (design section 2)."

## The rest, for the record

It answers no rejection. No package was added.

## Done

1. **The page's half,** `web/library/src/share/share.ts`: `missing()`, `chooseWindow()`, and the `Share` with its end, source and browser.
2. **The worker's half,** `newest.ts`: `NewestPicture`.
3. **The entry** `@leafpeek/web/share`, loaded by the import check and built into the Next.js check, where nobody presses its button. `test/share/promises.test.ts` holds the kit to what it says it never does.
4. **The plain page,** `web/library/try/`.
5. **Documents:** `docs/displays.md` ("Choosing the game's window in a page of your own"), `docs/design.md` (sections 2 and 12.5). The app's record of what it was built from is new; the built app itself did not change.

## Test results, 2026-12-23

| Command | Result |
|---|---|
| `npm test` at the root | library 628 passed (31 of them the kit's), local app 6 passed, types right |
| `npm run check:next` | builds |
| `pytest -n 0 tests/test_web_library.py tests/test_built_app.py tests/test_official_web_app_apart.py` | 28 passed |
| `check-rules leafpeek/`, `tcw validate` | exit 0; 0 errors, 0 warnings |

The whole Python suite was not run: the orchestrator does that. No live test, and the real `getDisplayMedia` was never called.

**Seen failing:** most tests were written with the code and passed at first. So 24 behaviours were broken one at a time, and each time a test failed. Two gaps came out of that: a check that nothing needed was removed, and the test of
`stop()` now sees that a late picture is not told. The promises' test failed for a request added to the kit, an import from outside it, and a chooser opened in another file.

**Criterion 10, by hand,** in a headless Chromium 159.0.8154.6 on this Mac, with the canvas and with the browser's own chooser replaced before any script ran:

- Pictures came at 1366 × 796, then at 2732 × 1592, then at 1366 × 796 again, in one share.
- After "Stop" the page said "by the page" and the worker "ended after 7 pictures". A second share began in the same page.
- The browser's end was made by hand: the canvas's track was stopped and its event sent. The page said "by the browser", and the worker ended too.
- After loading, the page made no request at all.

## What the plan or spec got wrong

- **`AGENTS.md` is not changed,** though the request wants the owner's review named there. Changing it needs the owner's word; the line is proposed above.
- **A canvas has no kind and no scale,** so in the browser only `unknown` and "not said" were seen. The other answers are tested with stand-ins alone.

## Records

No capability and no taxonomy term changed, as declared.
