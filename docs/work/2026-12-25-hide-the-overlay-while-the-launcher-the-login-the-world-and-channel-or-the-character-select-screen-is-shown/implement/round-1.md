# Round 1

Steps 1 to 7 are done, on the branch `before-play` in the worktree `.claude/worktrees/agent-a94b32f90836e11b2`. Step 8 waits for its recording.

## What was done

1. A window of 802 × 600 is not the game on the Mac (`leafpeek/platform/mac/windows.py`).
2. `leafpeek/builtin/before_play.py` finds the book. Its four marks were looked at before they were committed: edges of the book, wood and a maple leaf on the clasp; no name, no ID, no logo.
3. `leafpeek/engine/before_play.py` keeps the flag; `Looked` holds `before_play` and `played`.
4. The view has `before_play`, and the overlay is minimized by it.
5. Automatic recordings and debug pictures leave out what came before play.
6. The checks below.
7. The documents, the release note, the term `game-state/before-play` and the four capabilities.

## The replays (criteria 1 to 4)

| Recording | `before_play` is on |
|---|---|
| `login-channel-2026-12-25` | pictures 1 to 122, off from 123 |
| `auto-new-level-digit-20261216-130102` | 1 to 20, off from 21 |
| `game-restart` | 518 to 551 by the files' numbers, off before and after |
| `map-change-1` to `-4`, `gains-bright`, `gains-bright-2`, `auto-new-level-digit-20261211-113610` | never |

Looking for the book took 0.04 ms at 1366 × 768 and 0.23 ms at twice that size.

## Tests

- The full suite once: 16,363 passed, 225 skipped, 1 failed and 13 errors; then the timing tests: 143 passed, 4 skipped. All 14 said that the built web app was not current. After `npm run build:app`, `test_built_app.py`, `test_built_worker.py`,
  `test_reader_in_browser.py` and `test_web_page.py` gave 126 passed and 1 skipped (Windows only). The full suite was not run again.
- `npm test`: 1,145 and 14 passed. `check-rules` and `tcw validate`: no findings.
- Skipped for want of the package `websockets` in the main tree's `.venv`: all of `test_overlay_page_in_browser.py` and `test_page_link.py`, and six tests of `test_overlay_page.py`. Not run on Windows.

## What the plan or spec got wrong

- **`Clips.latest` can be a picture of the login that the engine has not read yet,** while a failure from play is due. A debug picture is now of the newest picture known to show play (`Clips.latest_in_play`).
- **`StateView.in_play` would have joined the public names of the engine's state,** which a test lists. It is `_in_play`.
- **`views.ts` is an input of the built web app,** so `build:app` was needed. Only `built-from.json` changed.
- The overlay's tests are in a file of their own, `tests/test_overlay_before_play.py`: `test_host.py` imports `test_overlay.py`, so the reverse would go round in a circle.
- The design's part on the overlay before play is in section 12.8, where the dock is described, and not in 12.5.
