# Implement round 1

Branch `second-shop`, worktree `.claude/worktrees/second-shop`.

## What was done

1. **`tests/test_market_second_shop.py`** (new): 16 cases for the spec's eight criteria.
2. **`main.py`**: `_seller` gives the open visit's seller only when a row read is one the visit saw, or, with no row read, when the title is read and the same.
3. **Release note** under `## Fixed`.

## Checks

- Against the old code: 5 of the 16 cases fail, all for the bug (criteria 1 to 3). The other 11 name what must stay.
- The 11 were each seen failing against a wrong change: a part of the rule taken away, the open visit's seller never used, or the second shop stored under the first.
- With the fix: the Market Analyzer's files, 334 passed.
- On trial merges, the same files: 400 passed with `identical-pages`, 420 with `row-values`.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run, as the brief asked, nor the game.

## Merging

- `identical-pages`: no conflict.
- `row-values`: one conflict, in `docs/capabilities/plugins/market-analyzer/description.md`. It is there with main too, and this change does not touch that file.

## What the spec or plan got wrong

Nothing in the design. The first version of the tests read the panel's rows wrongly, so all but two failed for that reason; it was corrected before the fix was written.

## Records

- No capability or taxonomy term changed (`capabilities.yaml` is empty).

## Not done

- The QA plan is at the end of the spec and not posted, since comments are left to the orchestrator.

## Found, not repaired here

- The capability record says that no unreadable seller was seen in 1,404 recorded pictures. In the 495 browser pictures of 2026-12-19 the seller was not read in 16, in 5
  shops; 4 of those shops were never read, so they would not be recorded.
