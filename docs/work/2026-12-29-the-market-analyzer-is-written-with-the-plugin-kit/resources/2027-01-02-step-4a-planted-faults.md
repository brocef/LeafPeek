# Step 4a: the planted faults, why some cannot be noticed, and what was never asked

Lines are those of `plugins/market_analyzer/` in commit 83e1d42d3, before the review. "Kept" means the questions in `plugins/test/market-checks-cases.jsonl.gz`, each with Rust's answer. "Rules" means `market-checks-rules.test.ts`. "Chance" means 10,000 questions of `cargo dev market-questions checks`.

## The ten of the plan

| Fault | Noticed by |
|---|---|
| 1. `canBe`: the count is not asked | the book, kept, chance |
| 2. `samePage`: the row that is gone is never the first | the book, chance |
| 3. `moves`: two other rows, and nothing moved | the book, kept, chance |
| 4. The only one of its kind is not known to be itself | the book, chance |
| 5. A loose check counts although two rows are alike | the book, chance |
| 6. `gone` is asked by object | kept, chance |
| 7. `sure` is the same list as `now` | the book, kept, chance |
| 8. A check that a visit had as sold goes to a row for sale | the book, chance |
| 9. Visits with other page counts are compared by numbers | the book, kept, chance |
| 10. Of two lines with one stat the first counts | kept, chance |

## The open ones in `rust/books/faults-market.md`

These are faults that were planted in Rust in December and that no question noticed then. None is a known fault of LeafPeek.

| Place in Rust | Now |
|---|---|
| `checks.rs` 30, a number of slots other than 0 | rules, with a made-up table. The game's has no piece with 0 |
| `checks.rs` 81, 95 | kept. 81 only with a list of what was there that is longer than the page was, which no picture gives |
| `checks.rs` 53, `now.sold \|\| !then.sold` | cannot be noticed: a row that is for sale again fails `noMoreLeft` as well |
| `checks.rs` 59, one place more | cannot be noticed: nothing is known of a seventh row, so it can be any. To leave the first place out is noticed |
| `checks.rs` 93, `>=` | cannot be noticed: the first half of the `\|\|` has the case of equal numbers already |
| `checks.rs` 431, `!held.sold` or `row.sold` | cannot be noticed: here the kind is the same and the key is not, so one of both is sold and the other is not. Either half says all |
| `later.rs` 141, 142, 475 | kept |
| `later.rs` 316, 318, 481 | the book, kept or chance, each change |

## Faults planted by a script

2,517 small changes, one at a time: a comparison turned, a part of a condition or a whole statement left out, a number one higher or lower, a copy not made. The book noticed 1,677, and 20 never ended. Of the other 820 the kept questions notice 645, and other tests 7. One is gone with its line. **167 are left.** They were asked 260,000 questions by chance too, and 25 seconds each of inputs that are odd on purpose. Most only save work, or are refused by the type check. Those at a rule:

**`checks.ts`**

- **87, 118, 373, 81:** see the table above.
- **304,** whether a check is `gone` already. Only checks that hold are let go, and one that is gone does not hold.
- **320,** `sure` not copied. The branch is only for a picture with its page, and `see` then ends by making `sure` anew.
- **337,** a picture without its page. No row has "no page" as its place, so nothing is compared.
- **385, 389,** as many pages as before. A sight gets the numbers that it has. Without a number before, the type check refuses it; for 385 there is a question as well.
- **386,** another row than the first. Whether a place has a number depends on its page alone.
- **454, 461.** With one answer there is nothing to choose. `moves` tells nothing of rows past the length, and nothing known means that the check ends.
- **617.** Without a later page there is none to forget.
- **620,** whether this page's number is certain. All numbers are, once the number of pages is known. Before that only the first page's are, and it comes first.
- **632,** the first page. Nothing stands before it that could become unknown.
- **666,** a known row after the page. It passed `canHaveCome` with the last row, so it is of that kind, and `isElsewhere` finds it.
- **714, 715,** not copied. The part before is finished then: `partFrom` is called once for it, and nobody asks for what `together` kept again.
- **750,** a check that is for sale. It would be set to what it is.
- **776,** the order of equal times, or 0 for 1. Sorting asks only whether the answer is below 0.

**`later.ts`**

- **103, 108, 404,** the same object, or asked again. It only saves work: the same question has the same answer. That another visit, page count or sight makes it another question is noticed.
- **144 to 200,** the table of `ways`.
  - Its width, 166, 167 and 185 only save work. A way with more rows taken out than the table is wide has more changes than that width. So the loop goes on until the fewest fit in, or `most` is reached.
  - A cell that is read beside the table has the changes of a way with all its width taken out, and at least one more. That is never the fewest.
  - 177, 183, 190, 193: a row's place never gets smaller from one row to the next. What once stands past the list's end does so at the end too, and is left out there. For 190 this holds only while the last slot is not before one that is in sight; a question has the other case.
- **231, 235.** Of slots past the first page nothing is asked there.
- **264.** Where every number is certain, nothing is moved.
- **345, 349, 352 to 354, 456,** visits that are not asked. An older one than the oldest check has none to give. One that shows what a newer one showed, without a check, says the same again.
- **367.** A slot that has a check is passed over.
- **415, 435, 463, 464.** No check is no answer either way; with the same slots there are as many places, and each has one; a piece is given once.

**`groups.ts`.** 54: a standard of 0 varies by 0 either way. 82, 174: one kind has one list of primary stats. **`spot.ts` 24:** as `checks.ts` 776. **`ordered.ts` 4:** the order stays the same with the distance one larger.

### Reasons that were wrong

The review showed that one reason was wrong. So each that stands at a rule in `later.ts` was read again with the question whether an input can be built by hand. Three more were wrong or held only for what a real visit stores. All four have kept questions now.

- **377,** a visit that saw the shop empty. A newer visit from before slots were stored can give its loose check before the empty one is asked. Then an older row must not be looked for. Found by the review.
- **431,** the seventh place. A picture with seven rows, each with a place, shows it. The reader gives six.
- **268, 273,** the order in which pages are tried. The distance of a place is counted from the last slot, as if that were one with an uncertain number. Where a certain slot stands after an uncertain one, a place that looks too far can be the best. No real visit stores that.
- **190,** as said above.

Tried by hand as well, and not noticed by any input: 103, 108 and 404 (the same visits asked again in another list); the other lines of the table, with 36 inputs; 231 and 235 (visits without a first page); 264; 345, 349, 352 to 354 and 456 (the oldest check before, between and after visits without one, the same list with other page counts, and one whose title was not read); 367 (two checks for one slot); 415 (a sight that speaks against a guess); 435 (a place read a pixel off, with as many rows and fewer); 463 and 464 (one piece in two slots).

A search by chance over shops of one or two slots then looked at every fault in `later.ts` from line 103 on. It was let loose only once it had found 377 by itself.

## How much was compared

- **The book:** 996 answers. **Kept:** 173 questions.
- **By chance,** in the form that the command had by the first review: seeds 1 to 25 with 10,000 each, and 41 to 43 with 60,000 each. In earlier forms: 101 to 130 with 10,000, 31 to 34 with 40,000, 11 to 14 with 20,000. None differs. After the review: see below.
- **Odd on purpose,** not from the command: two times some 145,000 lines. None differs.
- **After the review,** with `moves_in_order`: seeds 201 to 210 with 10,000 each. None differs.

| Rust test | Its successor |
|---|---|
| `checks.rs`: `what_it_showed_of_another_list_keeps_its_old_numbers` | the same name in `market-checks-rules.test.ts`, with two sights more |
| `groups.rs`: its 4 tests | "gloves that differ in one attack alone are in two groups", "gloves alike in all that counts share a group", "the attack of gloves stands first in their words", "no gloves have an attack of their own" |
| `later.rs` | has none |

## What the questions by chance never make

Each was looked at by reading both versions.

- **A name with a curly apostrophe.** The kit's table finds it with a straight one as well, and Rust's does not. No name in the table has one; a test holds that. A name that was read or stored with one would count as equipment only in the new version.
- **A time that is no number (`NaN`).** Rust reads one from a damaged record, and JavaScript's `JSON.parse` refuses the record. Whoever reads records decides that: step 2.
- **The order of checks with endless times.** They are asked, but only in a check's own time. The times of pictures are the computer's clock and always numbers.
- **More than six rows with a place.** Seven rows are asked, the seventh without one.
- **`oneNamed` with anything but a name.** Step 4b hands in another question, and has to ask it.
- **Parts of parts.** Two parts are compared after each step: the one in sight, and the one before it.
- **What the visit does between the steps.** Here the steps come in an order that the real visit seldom has. Step 5 plays the real ones.

## Two mistakes of the trial itself

- **Vitest keeps the files that it transformed.** A fault planted by a plugin of Vite was left out of every run after the first, and "nothing noticed" looked like a result. With `--fsModuleCache=false`, and one fault that has to be noticed asked first, it is one. Faults written into the file, as in step 3, do not have this.
- **A list ordered by its entries' texts** has letters beyond ASCII as their numbers in Rust's books. The test did not, and showed a difference in 1 of 200,000 answers that was its own.
