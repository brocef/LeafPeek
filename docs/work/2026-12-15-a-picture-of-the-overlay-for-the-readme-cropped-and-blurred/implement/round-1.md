## What was done

Branch `more-screenshots`, worktree `.claude/worktrees/more-screenshots`. Nothing is pushed.

1. `tools/readme_game.py` holds the five scenes of the real game with their covering boxes; `tools/readme_pictures.py` draws the real overlay on the covered frame.
2. `docs/screenshots/item-history.png` is new.
3. `npm run pictures` in `official-web-app/` makes `docs/pictures/sign-in.png` and `reading.png` there. The canvas of the browser tests can show other pictures than its own.
4. README.md shows the three new pictures without the game.
5. **Not done: approval.** The five pictures of the game are not committed. They wait in a folder outside the repository, with the patch that places them in README.md. `docs/screenshots/overlay.png` is still the old sketch.

## Test results

- `tools/test.py`'s two passes: 18,623 passed and 258 skipped; the timing tests 152 passed and 2 skipped.
- `official-web-app`: `npm test` 942 passed; `test/browser/share.test.ts`, which uses the canvas, 47 passed. The rest of `npm run test:full` was not run.
- `leafpeek check-rules leafpeek/` and `tcw validate`: no findings.
- The new test of the covering failed for all five scenes when the covering was broken on purpose.
- Names: the enlarged quarters were looked at twice. The second reader, who was not told what was covered, read no name but the invented ShopSeven, and named two unsure specks. Both were compared with the uncovered frames: ground and scenery.

## What the plan or spec got wrong

- The site's pictures were first meant for `docs/screenshots/`. Its test compares that folder with the library's own tool, which may not name the site, so they stand in the app's own folder.

## Records

- No capability or term changes.
- `AGENTS.md` and the Screenshots entry in `.tcw/tcw-config.yaml` still state the old rule. The change to both is a patch that waits for the owner.
