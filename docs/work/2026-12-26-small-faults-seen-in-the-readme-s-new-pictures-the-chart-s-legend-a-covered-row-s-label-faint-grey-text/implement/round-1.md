# Implement, round 1

Branch `picture-faults`, in the worktree `.claude/worktrees/picture-faults`. Code: f54a317b. Not merged and not pushed.

## What was done

1. **The legend.** The new test failed first (no circle beside "Listed"), then passed with the change in `Chart.tsx` and `styles.css`. The web app was built anew, and `docs/screenshots/item-history.png` was made again and looked at: the dot stands beside "Listed".
2. **The row without a label.** Nothing was changed: it was decided so on 25 December. The spec has the pictures and the rules.
3. **The grey text.** Measured, and a proposal is in the spec. `look.json` and the overlay are unchanged. The pictures of now and proposed are outside the repository, with the orchestrator.

## Test results

- `npm test` at the root: 1228 passed in the library and 14 in the local app, with the type checks and the import check; exit 0.
- `test_built_app.py`, `test_look.py`, `test_official_web_app_apart.py` and the tests of the documents: 184 passed.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- Not run: the full suite, `npm run check:next` (the library's exports and packages are the same), the official web app's tests, and anything on Windows.

## What the plan or spec got wrong

- **The request** says that the row got no label in the README's new pictures. In those that are committed every row has one, so the exact picture was not found. The same recording has the case elsewhere.
- **The request** takes the grey line for the faint text. By its colour it is just above the limit; the two moss texts are below it.

## Records

A release note. No capability or taxonomy record changed.

## Left

The owner's choice on the grey text. If they agree, it is a change of two places in `leafpeek/host/overlay_layout.py` with its tests.
