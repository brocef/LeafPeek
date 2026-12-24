# Implement round 1

Branch `overview-cards`, worktree `.claude/worktrees/overview-cards`, not pushed. Nothing changed in `leafpeek/platform/`, in the packages, in the share kit or in the official web app.

## What was done

- **Step 1, a plugin's own card:** `plugin.overview` in the kit, `overview` in the drawing, the view and both readers. The page draws these cards first and has the line beside its heading. The overlay does not read the list.
- **Step 2, the Progression Tracker's card:** the buttons, four figures and a last line. What the tracker remembers for the card's calm numbers is not touched when only the panel is asked, and asking for the card changes nothing that is saved.
- **Step 3, the Market Analyzer's card:** a line, a table and a line, from the same record of the open shop as the page's "Shop open now". The page gives up 800 letters and 40 entries.
- **Step 4, the look and the documents:** the page of a made-up shop and session through a real host looks as the sketch does, so no style changed. The documents are those of the plan's table.

## Tests

- **Seen failing:** the tests of steps 1 and 2 without the code. Those of step 3 were first run with the code there, so they were tried by breaking it on purpose, nine ways, and each way failed at least one test. The look and the tracker were tried in the same way.
- **Near tests, the last run, after main was merged:** 4,396 passed, none skipped, `tests/test_reader_in_browser.py` among them, and 6 timing tests passed in one process. The full suite was not run.
- **Node:** `npm test` in the root 1,009 and 14 passed; `npm run check:next` built. In `official-web-app`, before main was merged: `npm test` 747 passed, and the build part of `test:full` 102 passed.
- **Not run:** the database and browser parts of `npm run test:full`, which the plan names. They need Docker, and one shares a screen in a browser. `examples/web_page.py` was not started either, since it pictures the game; `tests/test_host.py` runs its `serve`.
- `check-rules leafpeek/` finds nothing, and `tcw validate` reports 0 errors and 0 warnings.
- **Time:** for the fullest page the host checks a drawing with the card in 0.9 ms, and in 0.3 ms without it. Making the card anew takes 0.5 ms, which happens only when something in it changed.

## What no test holds

- **Criterion 25, and 19 to 24, with Windows' own font.** `tests/test_overview_in_browser.py` must run on the Windows PC and not be skipped.
- **At 700 pixels,** "1.04M last 10 min" goes about 2 pixels into the tile's inner margin and stays 6 within its edge. With letters 3% wider it would pass the edge by 0.7 pixels. The test asks for wider letters only where criterion 25 does, at 1,280.

## Where this differs from the plan or the sketch

- **Two open items on the Market Analyzer's page:** in the test's full page with a shop of six rows, the lists of the item opened earlier now give way, where both items kept three lines before, since the card needs the room. The test has that case and one with four rows, where both keep three. An ordinary page keeps all its lines.
- **The time to the next level** also stands on a paused or ended session's card when the panel says it, as the spec's text has it. The sketch left it out there.
- **`tests/test_overview_cards.py`** came in step 2 and not in step 4, so that the browser's test had real drawings sooner.
- **The browser's test** changes one word of the page server's security header, so that its own page may hold LeafPeek's page in frames.

## Records and documents

- Capabilities: `tools/plugins-web-page`, `plugins/market-analyzer`, `plugins/progression-tracker`, `apps/displays`. Taxonomy: `web-app`.
- `README.md`, `docs/bundled-plugins.md`, `docs/plugins.md`, `docs/displays.md`, `docs/for-developers.md`, `docs/design.md` and a release note.

## After main was merged

- **The rate after a break:** the mended `RateTracker` has it at once, so the sentence about "–" for 30 seconds after a long pause is struck from the spec and from criterion 12. The test now asks that the rate after an 11-minute pause is the one
  before it. It fails with the helper as it was.
- **The texts on the two cards** moved with their plugins to `docs/bundled-plugins.md`.
- **The README has a picture of the Overview,** `docs/screenshots/overview.png` (279 KB), made by `tools/readme_pictures.py`. It is 1,200 pixels wide, so that the cards stand side by side. The Debugger is turned off in it, and the page looks right so.
