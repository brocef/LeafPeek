# Implement round 1

Branch `market-truth`, worktree `.claude/worktrees/market-truth`. Not merged.

## What was done

1. **`tests/test_market_misread_sale.py`**: 24 cases.
2. **`checks.misread`**: the one rule, for the listings and for the checks. `Checks._take_back` goes by it.
3. **`Visit.look`** in place of `Visit.add`: a picture with a sold row waits until that place is read again. **`Visit.settle`**: once the shop is out of sight, its last sales stay.
4. **`docs/design.md`** (12.5) and a release note.

## The count

In the spec's table: 0 misreadings in 325 rows read as sold, and 24 rows in the owner's records that are sold and for sale in one visit, which is the most that can be wrong.

## Checks

- Before the change 12 of the first 22 cases failed: the misreadings, and the two in which a check was given back wrongly. The other 10 say which sales must stay.
- Each of 11 parts of the rule was broken by itself in a copy. Two were not noticed at first; a case was added for each, and now a test fails for all 11.
- The tests of the Market Analyzer, the shops and the player-shop reader, 6 workers: 3,226 passed, 33 skipped.
- `check-rules leafpeek/`: nothing found. `tcw validate`: 0 errors.
- Not run: the full suite, the timing tests, Windows, the running game.

## What the request got wrong

It took the misreading for something that happens. None was found, and the reader makes it nearly impossible.

## Autonomous decisions

- **Mended although none was seen.** The mend is small, and the check of such a row was taken back while its listing was not, so the two could disagree.
- **When in doubt the sale stays:** after another page, after the shop was out of sight, and where an alike row can have moved up. A real sale lost is worse here than a rare false one.
- **The check follows the listing** in the last two cases. Before, a check was given back there, perhaps to another piece. It costs a hover.
- **A row for sale at another count** takes the sale back too, since a stack can have been sold from in between.
- **`Visit.add` went:** only two test helpers still used it.
- **The QA plan is at the end of the spec** and not posted, since the orchestrator posts comments.

## Open question for the owner

**Shall the 24 rows in the records be looked at?** They cannot be told from two alike rows of which one sold, or from a real sale during the visit, and no stored picture shows them. The
proposal is to leave them: none is known to be wrong, and they leave the values after 7 to 30 days by themselves.

## Records

No capability or taxonomy term changed. Nothing stored was changed; the owner's records were only read, in a copy.
