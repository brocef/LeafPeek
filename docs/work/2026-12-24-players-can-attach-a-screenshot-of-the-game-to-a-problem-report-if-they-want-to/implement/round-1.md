# Implement round 1

Steps 1 to 3 of the plan, on the branch `report-pictures`, worktree `.claude/worktrees/report-pictures`. Steps 4 to 7 are not begun. **No picture can be sent anywhere, and no page shows a player anything of this.**

## What was done

1. **What may be shown** (`leafpeek/host/showable.py`, `BrowserReader.showable` in `in_browser.py`). Python gives the places to show and those to cover last, or nothing when the picture was not read to its end or a search failed.
2. **A page can ask the reader for a picture** (`takePicture` in `web/library/src/reader/`). The countdown is in the worker. Only of a window that is shared alone.
3. **The PNG check** (`official-web-app/shared/png.ts`), the limits (`shared/feedback.ts`), and the part of the page (`report-picture.ts`, `report-picture-words.ts`, `ReportPicture.tsx`), which no page takes in.

## That no name stays

- **The owner's pictures** (read only, counts alone kept): 1,559 pictures compared, as sent from both systems, at normal and double size and in a high window. 1,970 names could be read in the whole ones, none in the covered picture and none in the frame's. 3 values differ, 2 of them below a covered maker's line.
- **Made-up games** that differ in the names alone give the same pictures: with a shop anywhere, windows over each other, descriptions with a maker, no status bar, both systems, both sizes. The same through the whole reader in Chromium, where 0 pixels differ in either picture.
- **The part of the page,** driven by hand-written steps in Chromium with two sets of names: the four files (covered, with a frame over the shop's title and chat, covered by hand, that cover taken away) are the same byte for byte.
- **Each rule was taken away once,** and tests failed: 14 rules of step 1, 15 of step 2, 20 of step 3. Two of step 3 were not noticed at first (the check sums, the largest frame) and got tests. The test in the browser failed with one name left uncovered.

**Known gap:** a shop of which another window hides both the coin and an arrow is not found. Its names can then be in the frame's picture. They could also be in the covered one, where that shop lay over the inventory: the review found it, and round 3 mends it.

## The countdown on a hidden page

In Chromium without a window, behind another tab: the page's own timer of 100 ms came once a second. Pictures asked for after 0, 5, 10 and 30 seconds came 0.4 to 0.7 seconds after their time. **Not tried:** a real shared window, Edge, Windows. That stays in the QA plan.

## Tests, run just now

| Command | Result |
|---|---|
| `pytest -n 3 -rs` on 14 files near the change | 257 passed, none skipped |
| `npm test` at the root | 1,020 and 14 passed |
| `npm test` in `official-web-app` | 813 passed |
| `npm run check:next` (after step 2) | passed |
| `check-rules leafpeek/`, `tcw validate` | nothing found; 0 errors, 0 warnings |

**Not run:** the full suite, `npm run test:full` and anything on Windows.

## What the plan or the spec got wrong

Both have a new last section. In short: the shop's window is 523 wide; more has to be covered than the spec's table says; the table for pictures waits for step 4; the page's part came earlier, hidden.

**A fault of this round:** the second and the third commit fail `tests/test_built_app.py`, since the built page's record was made before Git knew two new files. The fourth commit corrects it.

## Records and documents

`apps/reader-in-browser` says that a page can ask for a picture. The other four capabilities and the term change with step 6. `docs/displays.md`, `docs/for-developers.md`, `docs/design.md` (12.5) and `official-web-app/docs/design.md` ("Feedback") are changed. No package, no migration, nothing in `web/library/src/share/` or `leafpeek/platform/`.
