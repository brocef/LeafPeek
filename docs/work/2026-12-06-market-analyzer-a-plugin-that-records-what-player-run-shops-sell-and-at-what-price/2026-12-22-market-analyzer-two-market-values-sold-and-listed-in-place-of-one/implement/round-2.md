# Implement round 2 (23 December 2026): the owner's two answers

Branch `sold-only`, worktree `.claude/worktrees/sold-only`, from 7812a37c. Not merged. It answers no rejection: the owner answered the two questions that the first round left open.

## The answers

- **What another player's shop shows** (22 December): "only show bid when browsing other shops". Bid is the sold value.
- **What the percent compares with** (23 December): "Sale price or "-" if not enough sales data".

## What was done

- **The percent, its colour and the deals** compare with the sold value alone, on the game and on the page, for items and for price groups of equipment. `prices.shown` and `prices.against` are gone.
- **`-` stands where the percent would be** when too few were seen sold, in black on white. It gives way to a description and to every other label. A mark or a price group's name keeps that place, and a sold row gets no sign.
- **Another player's shop** shows nothing of what shops ask: no listed value, no few listed prices, and no listed value for the clean, average piece (`GroupPrices.beside`). The player's own shop shows both kinds as before.
- **`-` in place of `?`** for a market value that is not known. The web page keeps its own dash, `–`, and says `too few seen sold` below it.
- **On the page** the column of an item's listings is always "Against sold". The buttons that set other stats still name the sold price, or else the listed one, each with its word: an item's details are no shop, and both values stand there.

## Decided while building

- **A checked piece that was only seen for sale** keeps the name of its price group in another player's shop: `DEX 7, acc 5, 7 left` `880K, market -`. In the own shop, where its listed value is shown, `-` stands there.
- **A name of different items,** such as Leaf, gets `-` in the percent's place too.
- **`show_deals` turns the sign off,** with the percent.
- **At a large text size** the sign can cost a value its word "market" (`-` `listed 1.35M`), as a percent does, but never a whole label.

## Tests

The new tests failed first: 99 on the old code. Each of 23 rules was broken once in a copy, and tests besides the kept drawings failed each time.

- `tools/test.py` on e7b1934c: 12,174 passed, 156 skipped, **1 failed**; then the timing tests, 141 passed and 2 skipped. The one, in `tests/test_same_drawings.py`, looked for a percent in shops that only list. Its shops now sell too.
  After that the test files that have to do with the plugin passed (4,770, 80 skipped). The full run was not repeated.
- `npm test`: 565 and 6 passed. `tcw validate`: 0 errors. `check-rules`: nothing found.

## Measured

On made-up shops only: 80 recorded shops with 30 items, a few of them common, and 100 shops looked at, with 497 rows of ordinary items and 100 of a checked hat. The same shops for both codes.

| Rows that were sold when recorded | Ordinary rows with a percent before | now | with `-` now | Hats with a percent before | now |
|---|---|---|---|---|---|
| 10% | 489 | 250 | 247 | 100 | 67 |
| 20% | 489 | 335 | 162 | 100 | 82 |
| 35% | 489 | 450 | 47 | 100 | 100 |

The hats without one say what they are. Real records are thinner: in round 1, of 199 rows for sale from a browser 54 had a value to compare with, 26 of them a sold one.

## What the spec got wrong

Its section 4 held the open question, and now holds the answer. Both specs' tables and criteria follow it.

## Records changed

`leafpeek.capabilities/plugins/market-analyzer` (description and Gaps). The term `market-value` holds as it is. Also the README, `docs/plugins.md`, `docs/design.md` (12.5 and the review history) and three release notes.

## Not checked

The running game, Windows and its own text, and any player's records.
