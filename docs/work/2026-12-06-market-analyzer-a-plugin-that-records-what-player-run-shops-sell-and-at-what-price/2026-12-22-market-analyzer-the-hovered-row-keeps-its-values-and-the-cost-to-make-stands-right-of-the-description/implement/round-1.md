# Implement round 1

Written on 23 December 2026, after the merge, from the commits and the kept logs. Branches `hovered-row-labels` and `cost-beside-the-description`, both merged into `main` with ca14bc0e. It answers no rejection.

## What was done

- **The hovered row keeps its labels** (41f54125). The description's box no longer reaches over the row under the mouse where the shop's rows show that the maker's line is not there.
- **The panel's three hints** about a hover are shorter, so that they fit.
- **The cost to make stands to the right of the description** (51706609), past its border (1d4769ad), and below it only where the right has no room.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Tests

- New ones for each criterion, in `tests/test_market_checks.py` and `tests/test_market_scroll_overlay.py`. The commits do not say whether they were seen failing first.
- **Full tests on the Mac,** after both were merged into the later visits' branch: 11,624 passed, 156 skipped; the timing tests, 141 passed, 2 skipped. The same on 87bccb84: 12,201 passed, 156 skipped.
- **On Windows:** the handoff of 23 December says that 87bccb84 ran clean in full there.

## Not checked

- The running game.
- No trace was found of a review of these three commits by somebody who did not write them.

## Changed since by other items

`_no_maker` also takes the place of the pointer's hand now, where LeafPeek finds it.

## What the plan or spec got wrong

Nothing is recorded. Both were written afterwards.

## Records

- **The capability `plugins/market-analyzer` is not up to date:** it still says that the cost to make is seen below the description. It is not changed here, since the branch `sold-only` changes the same line of that file.
- `docs/design.md` says both changes.
