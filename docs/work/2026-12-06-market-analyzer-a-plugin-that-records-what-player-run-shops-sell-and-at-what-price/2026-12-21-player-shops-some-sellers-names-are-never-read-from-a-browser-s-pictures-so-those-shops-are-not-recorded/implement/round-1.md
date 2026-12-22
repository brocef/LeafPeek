# Implement round 1

Branch `unread-sellers`, worktree `.claude/worktrees/unread-sellers`. It answers the spec review and decision of 2026-12-21 (the item's newest comment).

## What was done

1. **`tests/test_player_shop_browser.py`**: a dark strip over "Tobble9" and "Sunnyvale", and nine made-up names in plain view, in all 16 ways (two sets of letters, two systems, four
   starts).
2. **`leafpeek/builtin/player_shop.py`**: the blue behind a seller's name has limits of its own in a browser's pictures, 3 in brightness and 22 in each channel (6 and 40 before).
   The white's limit in each channel is 20 (40 before).
3. **Records**: the Gaps of the two capabilities, the comment above `SELLER`, `docs/design.md`, `docs/compatibility.md` and a release note.

## Checks

- Before the fix all 64 strip cases failed. With limits that are too close (2 and 16) the plain-view test fails.
- The 495 real pictures: every whole reading is equal to the one before, with 479 sellers, 490 titles and 1,701 rows.
- `pytest` on the player shop's and the Market Analyzer's files, with `-n 2`: 1,210 passed, 33 skipped.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the full suite, and anything in the game.

## What the spec or plan got wrong

- The first version's limits (2 and 16 for the blue, 4 and 12 for the white) were measured on lined-up pictures only. At the other starts they left most or all made-up names unread,
  so looser ones were chosen. The spec says from what.
- The hole is not closed to the last strip: of 31,700 made ones, 3 still give another name, all at starts that are off, where 116 did.

## Records

- Changed: `leafpeek.capabilities/reading/player-shops`, `leafpeek.capabilities/plugins/market-analyzer` (Gaps only). No taxonomy term.
- The QA plan is at the end of the spec and not posted, since comments are left to the orchestrator.

## Found, not repaired here

- A pale strip of nearly a row's own colour can hide the first digits of its price line ("690 for" reads "90 for"), or a name's last word. The spec's "Titles and rows" has the figures.
