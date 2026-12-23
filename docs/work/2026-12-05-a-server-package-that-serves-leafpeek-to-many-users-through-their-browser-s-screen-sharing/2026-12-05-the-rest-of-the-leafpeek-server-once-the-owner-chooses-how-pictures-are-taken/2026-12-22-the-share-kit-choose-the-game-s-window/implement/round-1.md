# Implement, round 1

Branch `share-kit`, worktree `.claude/worktrees/share-kit`. It answers no rejection. **The owner reviews `web/library/src/share/` before this is merged.** No package was added.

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

- **`AGENTS.md` is not changed.** The request wants the owner's review named there. It is the agents' own instructions, and changing them needs the owner's word. Proposed, under "Working here":
  "The owner reviews each change under `web/library/src/share/` (the share kit) before it is merged (design section 2)."
- **A canvas has no kind and no scale,** so in the browser only `unknown` and "not said" were seen. The other answers are tested with stand-ins alone.

## Records

No capability and no taxonomy term changed, as declared.

## Left open

- **For the owner:** after the choice the page stays in front, not the game (spec, section 1).
- **Only a person with a real share can check** what `spec/qa-plan.md` lists.
