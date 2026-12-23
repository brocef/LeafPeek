# Implement round 4 (23 December 2026): the review's two findings

Branch `sold-only`, after round 3. A separate reviewer read ca14bc0e..3d8ccfa8 and ended with DONE; it had two findings for this change, and both are accepted.

## What was done

1. **`-` gives way before any other label loses a word.** It stayed wherever the number of labels grew, and so could cost a value its word "market", the own price or its age: `-` `yours 1,100` where `yours 1,100, 3d ago` had room.
   Criterion 5 says that it takes no other label's room. It now stands only where every other label reads as it would without it. This takes back what round 2 decided about large text sizes.
2. **The descriptions of `good_deal_percent` and `bad_deal_percent`** say that both also judge a scrolled item's price against what making one would cost.

The capability `plugins/market-analyzer` still said that the cost to make stands below the description. It stands to the right of it since another item of 22 December, and the record says so now.

## Tests

- The test of the sign, at 20 text sizes and 48 widths, now compares the words. It failed on the old code in both kinds of shop.
- On 3d8ccfa8, before this round: 12,190 passed, 156 skipped; the timing tests, 141 passed, 2 skipped.
- With this round: the plugin's test files, `test_same_drawings.py` and `test_price_command.py`, 1,635 passed. The full run comes with the review round.

## A question for the owner

The cost to make a scrolled piece, shown in another player's shop, comes from what shops ask. The spec's section 7 wants it so. Their words "only show bid when browsing other shops" name no exception. Left as it is until they say.
