# Step 3: the planted faults, and why some cannot be noticed

Lines are those of `plugins/market_analyzer/` at the end of step 3. "Kept" means the questions in `plugins/test/market-listed-cases.jsonl`, each with Rust's answer. "Rules" means `market-listed-rules.test.ts`. "Chance" means 10,000 questions of `cargo dev market-questions listed`, seed 1.

## The ten of the plan

| Fault | Noticed by |
|---|---|
| 1. `<` for `<=` where two counts are compared | kept, chance |
| 2. A limit of 2 in place of 1 | kept, chance |
| 3. The condition on `twice` left out | kept, chance |
| 4. `page.last` left out in `isNextPage` | nothing can: see below |
| 5. `AT_ONCE` one higher | kept |
| 6. `0` for `1`, a last page of which no row read | the book |
| 7. `Row::items`: a stack counts as 0 | kept, chance |
| 7, in its place while nothing reached it: two sights of different kinds are one | kept |
| 8. Texts ordered as JavaScript does | kept, chance |
| 9. A gap of exactly `LONGEST_GAP` is too long | the book, chance |
| 10. `null` and `undefined` taken for the same | rules, chance |

**Fault 4.** `#follow` asks `isNextPage` only after it has returned for a page that is not the last. In `#gather` a page that is neither the first nor the last already makes the other half of the `||` true, and `isNextPage` is false for the first page. So `page.last` decides nothing.

## Faults planted by a script

2,020 small changes, one at a time: a comparison turned, a part of a condition left out, a number one higher or lower. The book noticed 1,272, counting a few that ended the program. Of the other 748 the kept questions noticed 591, and 4 never ended. 153 were left. Most of them plainly change no answer. Those at the places below are rules, and each was looked at.

**Noticed since, by a new question or a test:**

| Place | Change | Noticed by |
|---|---|---|
| `stocking.ts:75` | four of the nine: `last` counts for nothing, or the position alone decides | kept, "list 20": the bar reads 186 on a page that is not said to be the last |
| `slot-sales.ts:83` | `whole` is not compared | kept, `most_sold` |
| `pairing.ts:23` | `sold` or `equip` of a place that is not known turned | kept, `unread_place`. Step 4b needs it: `hovers.rs:424` takes `sold` from there |
| `sold.ts:52` | `certain` begins as false | rules. In Rust `reading.rs:474` always sets it, so no caller sees its first value |
| `spot-price.ts:19` | every ID has to be a star's, not one | rules, with a made-up record. In today's table each record with a star's ID has only that one |
| `spot-price.ts:31` | one cheap item of the name is enough | rules, with a made-up name. Of today's nine names of both sorts NPCs pay differently, or not more than 1 meso |

**Cannot be noticed.** Each condition stays as it is in Rust.

- **`stocking.ts:75`, the other five.** Only `#changed` asks it, and only for a last page that is not the first (`page.first ||` stands before it). The list is known then, so a page was seen before, and `one` is never null. `pageOf` gives a first page the position 0 and a last one 186. So the position alone follows from `first` and `last`, and where `last` and the position are the same, `first` is too.
- **`sold.ts:140`,** `by === undefined`. Without it a piece that nobody saw sold goes on with no `by`. Every comparison with that is false, `followedBack` finds no visit and returns, and `sales` takes only pieces whose `by` is a visit's number. The type check refuses it as well.
- **`sold.ts:145`,** `!sold`, and `<` against `<=`. `by` is the first visit that has the piece as sold, and a visit has each piece once. So every earlier one has it for sale, and the one at `by` is sold: either half leaves out the same rows.
- **`sold.ts:154`.** `by` is the number of a visit, so `here` is always there. Without a slot the loop finds nothing under it: no check stands at "no slot", and no row does. It changes neither number and returns the same two.
- **`sold.ts:205`.** A price that only `known` has is not in sight and has no piece sold now. In a visit that is not whole it then adds no date, and keeps its number: `Math.max(0, before) + 0`. Its place in the order is the one that it had.
- **`sold.ts:210`.** What is in `added` was put into `pieces` in the same turn, so `own` is there, and "both" and "the second" are the same. Without `added`, `more` would be 0: after each visit every piece known has a sale of its own.
  - `taken` finds as many as can be. It goes from the latest `after` down and takes the newest date that fits. A date that fits one piece and is older than another fits all the later pieces that the newer one fits, so taking the newest costs nobody a sale.
  - More dates never leave fewer pieces with one. When new pieces come, all of them have this visit as their `by`, and as many dates of this visit are added as pieces are left over. The old ones can keep theirs, and each new one can take a date of this visit.
- **`sold.ts:227`,** the order with and without a piece. Two entries reach it only with the same visit and price. Those with a piece were put in before the one without, and sorting keeps the order of what compares as equal. So 0 gives the same as 1 and -1. Two without a piece never meet: `alone` has one number for each visit. Leaving out the question for `other.piece` is refused by the type check.
- **`slot-sales.ts:133`,** `old.whole`. `soldOf` asks `mostOf` only where `leastSold` gave a number. For a whole stack with both counts known it does so only when they are equal, and their difference is 0.
- **`slot-sales.ts:184`,** `>=`. Nothing was found before it. Pairs of equal length were all tried there, as they come first, and `soldOf` refused each. Cut to their own length they are the same pairs, and it refuses them again.
- **`slot-sales.ts:195`,** all of it. It only saves work. Without kinds `byKind` has nothing to tell. Of two equal sights, one way is that the list stayed as it was. That way sells nothing, and the least of all ways counts.
- **`slot-sales.ts:206`,** `kinds.length === 0`. Then nothing of the first sight is known, and any list can have come from it. So there is always a way, the answer is never null, and without kinds it is empty. That both sights are equal does matter here, and is noticed.
- **`spot-price.ts:31`,** `paid !== null`. `null > 1` is false in JavaScript. The type check refuses it.
- **`names.ts:77`,** `<` against `<=`. It is asked only of a visit that does not stand by itself. The last visit always does: the oldest are summed up first, and 100 stay (`APART`; another number comes only from a test, and only 0 would matter).

## What the review found, and the questions by chance had not

- **Two pictures of unequal length** (`filled`, and `over`, `at` and `without` of `Waiting`). Rust cuts the longer one, and the TypeScript did not. The questions by chance had cut both to one length themselves, so they could not show it. A quarter of them no longer does.
- **A price without an end in a damaged record of counts** (`Counts.read`). No question had one.

Both answer as Rust does now, with kept questions.
