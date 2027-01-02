# Step 6a: the planted faults, and why some cannot be noticed

Lines are those of `plugins/market_analyzer/` after the mends that followed the two reviews. "Rules" means `market-store.test.ts`, "ends" means `market-store-ends.test.ts`, and "damaged" means `market-store-damaged.test.ts`. "Kept" means the questions in `plugins/test/market-written-cases.jsonl.gz`, each with Rust's answer. "Chance" means 10,000 steps of `cargo dev market-questions written`.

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

## One for each mend after the reviews

| Mend | The fault | Noticed by |
|---|---|---|
| A failure at the question for the notes closes the database | the notes are asked for after the opening | rules, ends |
| A damaged value stops no later visit | no row is looked at alone; a bundle of 0 counts; a number beyond 2 to the power of 53 is taken | damaged, rules |
| A file with a row whose own number is damaged is set aside | it is not looked for; only too high ones are; it is no "damaged"; the file is changed before | damaged |
| The count of given numbers is set right | not at all; too low is right; each of the places that name a number is left out | damaged |
| A damaged row of `counted` still marks an opening | it counts as missing | rules |
| What the evening has stored is not stored again | the damaged part counts as nothing known | rules |
| `counted` goes with the other rows | it stays | rules |
| The first of two items with one name | without the order | rules |
| A channel goes to its own seller's visit | the seller is not looked at | rules |
| One that waits keeps its place | it goes to the end | rules |
| One thing that is refused for its own sake | one try less; also for "full"; also by a channel behind it; only the first of two is given up; the tries are not counted anew after a write | rules |
| Rows under a number that no visit has yet go | they stay | damaged |
| A visit that is given up | what is stored of it does not count as ended; the opening is not remembered, or not noted; it can come again; a note stays given up with its visit | rules |
| Both errors are told | the second alone | rules |
| A late answer of a database that was given up | `close` and `saved()` do not look which one it was | rules |

The code before the mends fails 30 of the tests that came with the mends.

## Faults planted by a script

The script ran before files with a damaged number were set aside whole. What came after it was planted by hand (above).

708 small changes in `store.ts` and the files in `store/` that 6a wrote, one at a time: a comparison turned, a part of a condition or a whole statement left out, a number one higher, an order left out.

| Noticed by | Changes |
|---|---|
| rules | 558 |
| damaged | 13 |
| ends | 9 |
| kept | 33 |
| nothing | 95 |

Of the 95 that are left, the type check refuses 40. The other 55 are below.

**The faults first showed what was untested,** and these tests came from them: how often a file is tried again, the order after "over", a goodbye with a shop still open, damaged numbers in old records, notes on other shops, two records of one evening in an old store, a visit whose world does not read, a channel that is known already, each of the tries of a thing that is refused alone, and what becomes of sales where one of an evening is damaged.

A visit's columns `last`, `reads` and `certain`, which no answer of Rust's shows, are held against its rows after each step by chance.

### What this record had wrong before

- **"The first of two items: without the order SQLite goes by the key."** It goes by the index of the names, in the order of their categories. The test had its two items in that order, and so it noticed nothing.
- **"SQLite gives the rows in the order of their key" for the old rows of an offer.** It gives them by item and not by place. In 60 of 60 shuffled tables the order was another one. It changes nothing for another reason (below).
- **"Nothing is lost when a late answer is not held against its database."** The stand-in for the kit made a new kit at each opening, and so hid what the real one does. With one kit for all openings, an answer of `close` or a refusal of `saved()` that comes late gives up the new database as well.

**Every question with an order was asked again without it,** on 60 shuffled tables each. Only the slots and the notes on stocked shops come in the wanted order anyway.

### Why: `store.ts`

- **118, the time at `place`:** `take` comes with every picture and tells the time.
- **138, what is written is emptied:** without a database nothing is in the list.
- **161, 253, one that waits twice:** it is written twice, into the same rows. A note goes again with the visit that follows it.
- **202:** the word in the log, which is always there by then.
- **228, counted by 2:** only the order of the counts is used.
- **238, `saved()` that went well and comes late:** what was written since has higher counts, and stays in the list.
- **254:** after "over" all of the list waits, and the next write takes its place there.
- **265, the pause before the opening:** it lets the plugin draw first. No row hangs on it.

### Why: `store/before.ts`

- **21:** one single number, 2 to the power of 53 less 1.
- **45:** the question always gives a row.
- **72, the order of a seller's worlds:** they become a set of names. Turned round, 30,000 steps by chance have the same answers.
- **73, the number of a world whose name is damaged:** it is asked only together with that name.
- **102, `limit`, and no order:** the highest number is taken of what comes.
- **120, 159, a 2 in the place of a 1:** only whether a row comes counts.
- **173, damaged text:** without the line the list is not there, and the next line says the same.
- **191, 208, 217, 0 or nothing in the place of null:** `knownPages` and `storedPages` take both as not known, and the next line asks only whether there is something.
- **202, the order of the old rows:** `compare` asks for the lowest price, for sums, and for whether there is one. Turned round, 30,000 steps by chance have the same answers.
- **212, 236, the order of slots and of notes:** SQLite gives them so. The order stays written down, since SQLite promises it only then.
- **226, a 0 in the place of null:** no number of a visit is 0.

### Why: `store/writing.ts`

- **22:** 250 rows in one statement or 251. No shop has as many.
- **54, `limit 2`:** the first is taken.
- **68, equal names:** a piece has each of its numbers once. Of the answer only the sign counts.
- **93, the order of an evening's records:** the larger number of each and the sum are the same in every order.
- **93, the edges of the time:** a record of the own shop that began within 5 seconds of the opening is found by its start already, in the part of the question before it.
- **133, 160, 165, 177, a 0 in the place of null, or a 2 in that of a 1:** no number and no price for one that is compared is 0, and only whether a row comes counts.
- **177, a seller's world that is not known:** the table takes no null, and `or ignore` leaves the row out.
- **194:** the sum with nothing, or the larger number of it and nothing.
- **196, 217, a 0 in the place of null, and the question left out:** a statement with `= null` finds no row.

### Why: `store/opening.ts` and `store/problem.ts`

- **`upToDate`:** both questions always give a row. The sentence of an error.
- **`countOn`, a new store without a count:** a count of 0 says the same as none.
- **`problem.ts` 7:** every error of the kit is an `Error` with a word.


## After the second review

156 faults by the script for the lines that changed since the 708, lines as in the commit that adds this part: rules 111, damaged 27, nothing 18. Nine more were unnoticed at first. They led to five tests, and to one needless line that went.

Why the 18 are not noticed:

- **`store.ts` 212, 214:** the words in the log, and a 0 in the place of null, which the next lines read alike.
- **`opening.ts` 36, 37, 49:** both questions always give a row, a row with the number 0 adds nothing to a highest number, and only whether a row comes counts. Without a row the sum is null, and then the count alone decides.
- **`opening.ts` 37, the larger of the two limits:** it matters only where a visit has a number beyond 2 to the power of 51. The count is then set to that number at each start.
- **`opening.ts` 50:** the sentence of an error.
- **`writing.ts` 184, 239, 244, a 0 in the place of null, or the question left out:** `delete` with `= null` finds no row, and a look's rows can be cleared twice.

## What was never asked

- **Rust has no store that refuses for a while, is over, or has summed up days.** So no kept question has one. Rules and ends hold these to what the store has without it.
- **A statement that is refused before anything else happens** and one that is refused after it was done are played for "over" alone. For "full" the kit takes back the whole thing in both cases.
- **A damaged text in a table that is asked by it,** such as a seller's name, makes the seller another one. The old one's visits are then compared with nothing.
