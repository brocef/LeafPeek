# Plan: the share kit

For the spec beside it. Paths begin at the repository's root. Each new test is seen failing first, or the behaviour it names is broken once to see it fail; `implement/round-1.md` says which.
No package is added. **Nothing here calls the real `getDisplayMedia`.**

## Step 1: the page's half

- **New:** `web/library/src/share/share.ts` (`missing`, `chooseWindow`, `Share`, `Source`; section 1's list at its top), `web/library/src/share/index.ts`.
- **Tests:** `web/library/test/share/stand-ins.ts` (a track, a stream, the chooser, the processor and pictures, which note each call), `web/library/test/share/share.test.ts`.
- **Done when** criteria 1 to 6 pass. For 6, the test compares with the two texts that `leafpeek/engine/inputs.py:39-45` tells apart, "… on Win32" and "… on MacIntel".

## Step 2: the worker's half

- **New:** `web/library/src/share/newest.ts`; its export in `index.ts`.
- **Tests:** `web/library/test/share/newest.test.ts`. A real `ReadableStream` with made-up pictures; the tests wait on `arrived` and `ended`, never for a time.
- **Done when** criterion 7 passes.

## Step 3: the entry, and what holds the kit to its promises

- **Change:** `web/library/package.json` (`./share`), `web/library/scripts/import-check.mjs`, `web/next-check/app/shell.tsx` (names what is missing), `tests/test_web_library.py` (`EXPORTS`).
- **Tests:** `web/library/test/share/promises.test.ts` (criterion 8), which also finds a made-up offending line.
- **Done when** `npm test`, `npm run check:next` and `tests/test_web_library.py` pass.

## Step 4: the plain page

- **New:** `web/library/try/share.html`, `share.js`, `share-worker.js`. It imports `../dist/share/index.js`, so it needs `npm run build` first.
- **Done when** criterion 10 was seen in a headless Chromium that is on this computer already, driven by a script in the scratch folder, which is not committed.

## Step 5: documentation sync, and the built app

- `docs/displays.md` [Public-Display-API]: "Choosing the game's window in a page of your own", after "On a web page": the two halves, an example, the two ends, and how to open the plain page.
- `docs/design.md` [Design-Decision]: section 2 (who reviews the kit, and where it is), section 12.5 (the decisions), section 15 (nothing: the folder list names `library/` as a whole).
- `AGENTS.md` [Agent-Rules]: one line, that the owner reviews each change of the kit before it is merged.
- **Not touched:** README, `examples/`, `docs/plugins.md`, `CONTRIBUTING.md`, `docs/compatibility.md` (no browser's mark changes), and no release note (nothing a player or plugin author notices).
- `npm run build:app`, with what it writes in `leafpeek/host/web/app/`. Last, since every file under `web/library/` counts.
- **Done when** criterion 9's Python tests, `check-rules` and `tcw validate` pass.

## Verification

What the tests cannot check needs a person with a real share: `../spec/qa-plan.md`.
