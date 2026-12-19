# Implement round 1

Branch `one-picture`, worktree `.claude/worktrees/one-picture`.

## What was done

1. **`tests/test_market_analyzer.py`**: 18 test cases that give `main`'s own plugin the host's messages through `Plugin.receive`.
2. **`leafpeek/plugins/market_analyzer/main.py`**: `Analyzer.step` remembers the `read_at` of the shop it last took in, and does not hand the
   same one on again. Without a visible shop or a read seller, every drawing still goes on, so that time can end a visit.
3. **Release note** under `## Fixed`.

## Checks

- Before the fix: 13 failed, 85 passed in `tests/test_market_analyzer.py`. The 13 are the click, the typed text, the table page and the same state
  once more, for a false cut (with and without `picture_time`) and for a misread row, and the values sent ahead of their picture's time.
- After the fix: 98 passed there. With `test_market_deals.py`, `test_market_scroll_overlay.py` and `test_plugins.py`: 298 passed.
- `test_remembered_on_real_pictures.py`, `test_price_command.py` and `test_scroll_verdict.py`: 144 passed.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run, as the brief asked.

Five cases passed before the fix, since they name what must stay. They were tried against wrong fixes:

- Taking pictures with equal rows for one picture: the test of two pictures that confirm each other fails.
- Leaving out every repeat, also with no visible shop or no seller: the three tests of a shop that is gone fail.
- Going by `picture_time`: the test of values ahead of their picture's time fails, and so do the cases without `picture_time`.
- Drawing nothing for a picture already taken in: the test that a click changes the panel at once fails.

## What the spec or plan got wrong

- **The request says a click or typing is needed. It is not.** The host sends its state every 0.1 seconds and takes 4 pictures a second, so most
  pictures were drawn two or three times anyway. The rule of two pictures in a row rarely held before this fix.
- The request proposes `picture_time`. The shop's own `read_at` is used, for the reasons in the spec.

## Records

No capability or taxonomy term changed: the capability already promised this.

## Autonomous decisions

- **`read_at` instead of `picture_time`.** It also works when `picture_time` is None, and the host can send a new picture's values with the last
  picture's `picture_time`.
- **The item was moved to implement on this branch**, as the brief asked, though the general rules leave moves to the orchestrator.
- **The QA plan is at the end of the spec** and not posted as a comment.

## Found, not repaired here

- **The verdict on a hovered item counts drawings too** (`Analyzer._verdict`, `hover`). It waits for two drawings that pair the description with
  the same row, because the description follows the mouse one picture late. One picture is usually drawn more than once, so the wait does
  little, and a verdict may be shown for the wrong row for one picture. It stores nothing.
- **A picture sent again by its sender** (`submit(..., again=True)`) has a new `read_at` and `picture_time`, and plugins are not told. It would
  still confirm itself. Player shops are not read from a browser's pictures today, so it matters once they are, or for a program that pushes
  other pictures that way.
- No other plugin counts drawings.
