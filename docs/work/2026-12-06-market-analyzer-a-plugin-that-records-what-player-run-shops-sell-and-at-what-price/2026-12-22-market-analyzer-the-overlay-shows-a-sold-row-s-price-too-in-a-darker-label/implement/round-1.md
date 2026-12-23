# Implement round 1

Written on 23 December 2026, after the merge, from the commit and the kept logs. Branch `sold-rows`, one commit for the code (627948df), merged into `main` with ca14bc0e. It answers no rejection.

## What was done

- **The label** (plan step 2): a sold row has its price and market value beside it, light on dark, with no percent and without the player's last own price. In the own shop too.
- **The tests** (step 1): twelve new ones in `tests/test_market_row_values.py`; two older ones in it and in `tests/test_market_deals.py` no longer say that a sold row has no label.
- **The kept drawings** (step 3): 90 lines added, none removed, as the plan foresaw.
- **Documents** (step 4): `README.md`, `docs/plugins.md`, `docs/design.md`, the capability and a release note.
- `look.json`, `leafpeek/platform/` and the dependencies did not change.

## Tests

- **Full tests on the Mac,** the branch at 627948df: 10,877 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- **On Windows:** the handoff of 23 December says that 87bccb84, which holds this change, ran clean in full there.

## Read by others

- **The spec and the plan:** corrected after a first review (3ebb1c45, f2ebe755). Codex read them again on 22 December at 23:26, reading only: DONE, nothing blocks.
- Codex wanted two things in this change: that the spec names an older limit, a label that stays beside the wrong row after a scroll nobody could see; and a check that `look.json` is unchanged. No decision on the first was
  found. The second holds: the commit does not touch the file.
- It named two for a change of their own: that same limit, and a seller's older listing that counts again once their newest visit shows only a sold one. No decision on them was found here.
- **The code:** no trace was found of a review, so there is no review round.

## Changed since by other items

- **The words:** a market value now has its word, `market sold 1,190` or `market listed 1,190`, and the own shop shows both.
- **Equipment that can be scrolled** has `hover to check` on a sold row too, in the same dark colours. The spec here says that a sold row has no such mark; the owner decided otherwise the same evening.

## What the plan or spec got wrong

- That a sold piece can no longer be hovered. The owner's recorded pictures show that it can (the hover mark's comment of 22 December).

## Records

The capability `plugins/market-analyzer` says it.
