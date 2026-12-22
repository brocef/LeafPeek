# Implement, round 3: two small changes

Branch `market-page`, worktree `.claude/worktrees/market-page`. No rejection is answered: none was made. Both were asked for by the orchestrator.

## What was done

- **The own shop's title** reads "Your shop · …". The web library writes a tone's word before a title that has no sign, so it read "info Your shop · …". The title has no tone now.
- **The player's own listing among an item's sellers** ("your shop") keeps its percent without green or red, wherever that item is opened: in the open shop, in the list,
  among the newest listings, and by a search. Good and bad are the buyer's view. The other sellers' percents keep their colours.
- Main is merged in. It brought documents only.

The spec, the release note and the capability `plugins/market-analyzer` say so.

## Tests

- Seen failing before the change: the four ways to open an item, the own shop's title in Python, and the title in the web library's test ("info Your shop · …").
- `tests/data/market-page.json` was written again. Only the own shop's tone went from it.
- The built app's record changed, since the web library's tests count as its inputs. The app itself did not.

Run on the finished branch, with main merged in:

- Python, the Market Analyzer and the built app: all passed, 547. The Market Analyzer has no timing tests.
- `npm test`: 524 and 6 passed. `check-rules` and `tcw validate`: no faults.
- The full suite was not run, nor anything on Windows.
