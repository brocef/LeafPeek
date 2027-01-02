# Step 6a: the planted faults, and why some cannot be noticed

Lines are those of `plugins/market_analyzer/` in the commit that added this file. "Rules" means `market-store.test.ts`, "ends" means `market-store-ends.test.ts`. "Kept" means the questions in `plugins/test/market-written-cases.jsonl.gz`, each with Rust's answer. "Chance" means 10,000 steps of `cargo dev market-questions written`.

## The ten of the plan

| Fault | Noticed by |
|---|---|
| 1. A visit counts as kept once it is written | rules, ends |
| 2. `toldLate` does not get what is not saved | rules (the five steps), ends |
| 3. After "over" the order is that of the last write | rules |
| 4. A visit's number is taken as its own without looking at its start | rules. Nothing had noticed it at first: the older file now also has a visit of the same seller |
| 5. The number stays at the visit after a write that failed | rules |
| 6. The old rows go after the new ones have come | rules, ends, chance |
| 7. A visit that is written again is held against the shop's last one | ends, chance |
| 8. A glimpse is passed over into the evening before | rules, chance |
| 9. A missing number above the visit before is not looked for | rules |
| 10. The price of stars is that of the visit that it is compared with | chance |

## Faults planted by a script

580 small changes in `store.ts`, `store/before.ts`, `store/writing.ts` and `store/opening.ts`, one at a time: a comparison turned, a part of a condition or a whole statement left out, a number one higher, an order left out.

| Noticed by | Changes |
|---|---|
| rules | 458 |
| ends | 8 |
| kept | 34 |
| nothing | 80 |

Of the 80 that are left, the type check refuses 34. The other 46 are below.

**The faults first showed what was untested,** and these tests came from them: how often a file is tried again, the order after "over", a goodbye with a shop still open, damaged numbers in old records, notes on other shops, two records of one evening in an old store, a visit whose world does not read, a channel that is known already. **Writing down the reasons found one more.** A damaged price of throwing stars was asked for as it lay there. The kit refuses an answer with a whole number beyond 2 to the power of 53, so no later visit to that shop could have been written. The same held for an evening's sales. Both are left out now, with a test each.

A visit's columns `last`, `reads` and `certain`, which no answer of Rust's shows, are now held against its rows after each step by chance.

### Why: `store.ts`

- **112, the time at `place`:** `take` comes with every picture and tells the time. `place` alone decides nothing by it but whether 10 seconds are over, and the next picture decides that again.
- **132, 222, what is written is emptied or not:** after a close that went well nothing is there any more, and without a database nothing is in the list. After "over" all of it is in the list of what waits, and the next write takes its place there.
- **136, 206, 210, whether the database is still the same one:** an answer that comes late, of a database that was given up. What is not saved lies in the list of what waits by then, and is written from there. Without the look nothing is lost: at worst the file is opened once more, 10 seconds later.
- **196, counted by 2:** only the order of the counts is used.
- **221, one that waits twice:** it is written twice, into the same rows.
- **233, the pause before the opening:** it lets the plugin draw first. No row hangs on it.

### Why: `store/before.ts`

- **51, `limit 2`, and no order:** the highest number is taken of what comes.
- **73, 97, 164, a 0 in the place of null, or a 2 in that of a 1:** no number of a visit is 0, and only whether a row comes counts.
- **113, damaged text:** without the line the list is not there, and the next line says the same.
- **141, 151, 171, 174, the order left out:** SQLite gives the rows in the order of their key, which is the wanted one. The order stays written down, since SQLite promises it only then.
- **148, 155, 0 pages for none:** `knownPages` takes both as not known.

### Why: `store/opening.ts`

- **10:** every error of the kit is an `Error` with a word.
- **26:** both questions always give a row.
- **28:** the sentence of an error.

### Why: `store/writing.ts`

- **22:** 250 rows in one statement or 251. No shop has as many.
- **54, the first of two items:** without the order SQLite goes by the key. `limit 2` takes the first too.
- **68, equal names:** a piece has each of its numbers once.
- **88, the order of an evening's records:** the larger number of each and the sum are the same in every order.
- **116, 141, 146, 191, 198, a 0 in the place of null, and the question left out:** no number is 0, and a statement with `= null` finds no row.
- **158, a seller's world that is not known:** the table takes no null, and `or ignore` leaves the row out.
- **175:** the larger number of each or the sum, where one side is empty.
- **177:** 0 and null both say that nobody saw the opening.

## What was never asked

- **Rust has no store that refuses for a while, is over, or has summed up days.** So no kept question has one. Rules and ends hold these to what the store has without it.
- **A statement that is refused before anything else happens** and one that is refused after it was done are played for "over" alone. For "full" the kit takes back the whole thing in both cases.
