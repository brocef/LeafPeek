# Implement round 2 of part C: what the two reviews found (25 December 2026)

Branch `world-prices`. The findings, and what became of each, are in `review/part-c-round-1.md`.

## Done

1. **An open shop has the prices of its seller's world** while the player's is unknown (`Analyzer._likely_world`): its visit's own world, or the only one in which its seller was seen, or else the newest one. Kept prices, the verdict, the own last price and the page follow it, from one shop to the next too, since all of them have the world beside them. It stays while the shop's visit lasts, so a picture without the shop changes nothing. The spec's section 7 says so, with the reason.
2. **The page names the world** once two are on record (`Page._in`, `Page._where`):

   | Where | Words |
   |---|---|
   | At the top | `Prices from`: `Zenith`, or `Zenith (assumed): yours was not read, so the last one known` |
   | Above an item's figures | `In Zenith (assumed), the last 7 days, every shop's prices, for one` |
   | The same, equipment | `In Zenith, the last 30 days, every shop's prices for one piece with these stats` |
   | Nothing listed | `Not listed in Zenith in the last 7 days.`, `No prices in Zenith in this time`, `not seen in your shop in Zenith` |
   | Nothing checked | `No checked piece with these stats was listed in Zenith in the last 30 days.`, and the like |
   | Below the open shop | `Market value: the last 7 days in Zenith (assumed), without this shop's own prices.` |
   | Below the list | `“Sold”, “Listed” and “Lowest now” are of the last 7 days in Zenith (assumed), and ...` |
   | "Where" of the newest listings | `Zenith · Ch 4 · Free Market <1>`, or `World ? · ...` |

3. **`leafpeek price`** then prints `World: Zenith, the last one known (each world has its own prices)`.
4. **Words** put right in the guide, the release note, round 1's record, the design and the capabilities.
5. **A stored world, or a seller, that is no valid text** no longer stops a visit from being saved. Such a world is taken out at the next start, since every question that reads it is refused. `leafpeek price`, which writes nothing, can still fail on such a record until then.

## Decided

- **A visit without a world between two of one world** does not count for that world: a known limit. It would not be a small rule, since every question to the store finds a shop's visits by seller and world alone, and it would still be a guess.
- **The overlay does not name the world.** Its first line has room, but it counts the visits of both worlds, so a world there would say something wrong.
- **"On record" is taken by the letter.** Whoever comes to Zenith for the first time, with only Windia on record, sees no world named until the first shop there is recorded.

The other known limits are in the spec's section 7. Two of them were run: the false sale that stays, and the sale that an older LeafPeek stores twice.

## Seen in a real page

A Chromium without a window drew the built page with made-up shops, at 700 pixels, the narrowest window the pages are meant for (design), and at 1,280. At 700 the first try, `The last 7 days, every shop's prices in Zenith (assumed)`, was cut within "(assumed)", so the world now stands first. "Where" wraps, and a row is as high as with one world. These pictures are not kept, and no test measures them.

## Proof

- **The owner's records** (a copy: 67 visits, 55 sellers, 289 names, no world): 5,319 answers, the pages among them, are the same as with `star-stacks`, which has none of part C.
- **200 random runs** of 60 visits by 8 sellers, of whom some are in both worlds and some visits have no world:
  - For each world, all answers are those of the old code on a database with only the visits that count there: 400 of 400, of which 339 have a market value.
  - No listing with a known other world was given. Of 33,822 listings, 801 without a world were of the other one: 354 of sellers never seen with a world, and 447 of a name in both that was seen with one only. The spec names both cases.
  - 4,209 sums of noticed sales are exactly what was sold. 574 shops cannot be told apart by anyone, being of a name in both with visits without a world, and were not counted.
  - 1,800 shops opened with the world unknown got the right world and its price, 1,538 with a sold value.
- These runs have no hovered pieces and no throwing stars. Round 1's had.

## Tests

- 21 new tests in `tests/test_market_worlds.py`. 16 failed before the change; the others hold what already was so. One of them is the missing one: an unknown world at a seller known only in the other one.
- The full suite, `tools/test.py`, once: 16,995 passed and 234 skipped, then the timing tests with 149 passed and 2 skipped. After it only documents changed.
- `world-channel` and `star-stacks` had not moved, so nothing was merged.
- `check-rules leafpeek/` and `tcw validate` find nothing. Nothing under `web/` changed, so `npm test` was not run.

## Not verified

Play with the game, Windows, and a share from a browser.
