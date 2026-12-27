# Implement round 1

Built on the Mac, on branch `version-shown` (worktree `.claude/worktrees/version-shown`), from `web-controls-2` eba5bcc1.

## The change

1. **The library.** `Brand` and `App` take an optional `version`, drawn as "Version 0.2.0" under the name. `App` falls back to the version in the view's `controls`. With neither, no element is drawn.
2. **The official web app.** `leafpeekVersion` in `shared/version.ts` takes the reader's version without its checksum. The player's page, the sign-in page, the pages of text and the page for an unknown address show it.
3. **The local page** is built again. No Python changed: `controls` name the version to other computers on the home network too.

## Measured on the local page

In Chromium, with the first view held back and then let through, in windows 1280 and 390 pixels wide. The leaf, the name, the link to GitHub and the connection's line have the same places before and after. The version is 17 pixels high and ends 4.6 pixels above the connection's line.

At 390 pixels the local page scrolls sideways. It does so before the version arrives too: the pages are meant for windows from 700 pixels on.

## Tests

- `web/library/test/pages/version.test.tsx` and new cases in `official-web-app/test/plain/version.test.ts`, both seen to fail first.
- One in `official-web-app/test/browser/pages.test.ts`: four pages, two widths, with and without a reader. It compares the places. It was first run with the change in place, and was not seen to fail.

## Checks

- Root: `npm test` (1221 and 14 passed), `npm run check:next`. `tests/test_built_app.py`, `test_own_controls.py` and `test_readme_pictures.py` passed. The whole Python suite was not run.
- `official-web-app`: `npm test` (950 passed) and `npm run test:full` (102, 473 and 132 passed). One of the 132 was a temporary test that made the pictures, since removed.
- `check-rules leafpeek/` and `tcw validate`: clean.

## What the plan or spec got wrong

Nothing in what is shown. The line first ended less than a pixel above the connection's line, so it was moved up by 4 pixels.

## Records and documents

Both capabilities, `docs/displays.md`, a release note, and the README's pictures `overview.png` and `market-analyzer.png`.

**For the release:** these two pictures now show the version of the day they were made, 0.1.0. Make them again once `__version__` is 0.2.0.
