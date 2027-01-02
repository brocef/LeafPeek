# Step 5: the planted faults, why some cannot be noticed, and what was never asked

Lines are those of `plugins/market_analyzer/` in the commit that added this file. "Kept" means the questions in `plugins/test/market-visits-cases.jsonl.gz`, each with Rust's answer. "Rules" means `market-visits-rules.test.ts`. "Chance" means 10,000 questions of `cargo dev market-questions visits`.

## The ten of the plan

| Fault | Noticed by |
|---|---|
| 1. Clocks: `place` compares `started` | the book, chance |
| 2. Clocks: a part's `first` is when the visit `began` | the book, chance |
| 3. Exactly 2 seconds without the shop end no visit | kept, chance |
| 4. One picture without the shop ends a visit | the book, chance |
| 5. A shop seen again goes on, however long ago it began | the book, chance |
| 6. It goes on with a visit in another world | the book, chance |
| 7. A change that one of two pictures read cuts the visit (planted in two ways) | the book, chance |
| 8. After a change otherwise the next part keeps the old view | the book, chance |
| 9. The first of several stacks counts | the book, chance |
| 10. A look's row counts without "BUY ITEM" | rules, kept, chance |

## The open ones in `rust/books/faults-market.md`

These were planted in Rust in December, and no question noticed them then.

| Place in Rust | Now |
|---|---|
| `visit.rs` 56, 59, 77, 255 | kept, first found by chance |
| `visit.rs` 290, another item in the row's place | kept, by hand: a row is taken out at the top while a sale on the last page was read only once |
| `visit.rs` 372, a shop of 0 pages | kept, by hand. No picture gives 0 |
| `visit.rs` 407, the first page looks like the last | the book |
| `visit.rs` 428, rows listed 0 times | kept, first found by chance |
| `visits.rs` 149, all three | kept: two by chance, one by hand |
| `visits.rs` 224, 258, 571 | kept, first found by chance |
| `visits.rs` 618, one sold row more | kept, by hand: one price for one in two bundles |

## Faults planted by a script

1,369 small changes in the three files, one at a time: a comparison turned, a part of a condition or a whole statement left out, a number one higher or lower, a field not set, a copy not made.

| Noticed by | Changes |
|---|---|
| the book | 941 |
| the program breaks, or never ends | 19 |
| kept | 348 |
| rules: how many visits wait for a channel (`visits.ts` 45, 161), and that no list is changed in place (`visit.ts` 359) | 6 |
| nothing | 55 |

**What nothing had noticed was tried again:** by sequences made by hand against it, and by 250,000 questions by chance more. That found one more, `visit.ts` 75, which the 348 include. Of the 55 that are left, 16 are refused by the type check.

### Why: the opening of the own shop (`visit.ts` 198 to 205, `visits.ts` 189, 145)

- **A visit that is being stocked has nothing recorded.** `stocking` is only set where `recorded` is false, or where the visit is stocked already. And `recorded` is only false from a visit's first picture on, before any row was taken. So at the opening the view, what is held, the stacks, their order, `unsure` and `together` are empty already. To empty them again changes nothing.
- **198, `recorded`:** both callers of `opens` set it right after. That `compared` is set there does matter, and has a question.
- **205, `certain`:** it is only filled in a visit that is open, and no visit opens twice.
- **`visits.ts` 189:** every way through the rest of `#button` sets `recorded` again.
- **`visits.ts` 145:** a visit of another player's shop is never stocked, and always recorded. So it does not come there.

### Why: the rest of `visit.ts`

- **71:** how many empty places are put after a short picture. All beyond six are cut, by the shortest of the three lists and by `filled`.
- **79:** a page that shows no change is always explained by its last place, before and after the places not read are filled in. So nothing is counted, and nothing thrown away.
- **96, 316:** `undefined` for null, where only "is there one" is asked.
- **219:** it only saves work.
- **243, 277:** `certain` and the watched pages are only filled in a part that is open.
- **260:** of no row and of one the last page is the first.
- **272:** the sign for "past the end" has the price 0. Only a row with no name and the price 0 is of its kind, and the kit reads none. Such a row was asked by hand too.
- **273:** a row that is not sold is set to "not sold".
- **310, 318, 319:** with fewer than three pages no page lies between. The last page is not older than itself. A page after it has no rows.

### Why: the rest of `visits.ts` and `looks.ts`

- **88, 355, 358, 372, 518:** the other half of the condition has the case already. A view that two pictures confirm keeps each row that it had.
- **152:** `#end` is only called with an open visit.
- **223, 224:** it saves the question in which worlds the seller is known.
- **258, 352, 370:** null or `undefined`, where both say "none".
- **390, `isCounted` alone:** a place without a row is never counted.
- **390, 479:** not copied. An iterator has the same functions.
- **414:** each way through `holdBack` sets `held`.
- **483:** what sold is of a kind that stands in the sight, and the sight is made of these rows.
- **`looks.ts` 36, 48, 53:** set again before anybody asks.

### Two reasons that were wrong

**`visit.ts` 75,** the shortest of three lists. The reason was: what a picture has beyond six rows is cut by `filled`. But where the page has become another one, the picture itself is what it is filled from, and nothing cuts it. Seed 203 showed it.

**`visit.ts` 314,** whether the last page is the one at the bar's end. The reason was to be: no other page gets its numbers. The kit was asked about each place of the bar, and one pixel before the end it does. There is a question for it now.

## Changes in place

What a visit hands to its checks is kept there as it is, where Rust copies it. So one rule seals all that is handed over, all the way down, and plays the book and the kept questions on. Seven changes in place were planted: it noticed each, and five of them nothing else noticed.

## How much was compared

- **The book:** 28,197 answers, in 295 runs and 34 questions to `compare`. None differs.
- **Taken out of the book:** `shut`, which stands in 1,133 answers, and the step `seen before` in three runs. Rust was asked these three again without it.
- **Kept:** the three runs and 95 questions. None differs.
- **By chance,** in the form that the command has now: seeds 101 to 108 and 201 to 225, with 10,000 each. In an earlier form: 1 to 8 with 10,000, and 11 to 20 with 40,000 each. None differs.

| Rust test | Its successor |
|---|---|
| `looks.rs`: its 12 tests | each under nearly the same words in `market-visits-rules.test.ts` |
| `unnamed_shop.rs`: `the_rows_of_a_shop_without_a_name_never_go_to_the_seller_who_comes_next` | "the rows of a shop without a name never go to the seller who comes next" |
| `unnamed_shop.rs`: `nothing_is_stored_of_the_own_shop_without_its_name` | "nothing is kept of the own shop without its name". That nothing is stored: step 6 |
| `unnamed_shop.rs`: `every_visit_and_sale_of_2000_evenings_is_as_without_the_looks` | "every visit is as without the looks", with one evening. The 2,000 with their sales need the store: step 9 or 10a |
| `unnamed_shop.rs`: the others | play the store or the whole plugin: 6, 7, 9, 10a |
| `visit.rs`, `visits.rs` | have none |

## What the questions by chance never make

Each was looked at by reading both versions.

- **What another LeafPeek did on the same database.** It is left out on purpose; the plan says why.
- **More than 500 visits without a channel.** A rule has it.
- **Two sellers whose names differ in I and l alone,** other than the player. A seller is compared as read, in both versions.
- **A time that is no number,** or has no end. Both clocks always give numbers.
- **`known` that fails.** In Rust the visits that `see` had found are lost then, when the store fails in that moment (`analyzer.rs`). Here it may not throw: step 10a has to see to that.
- **What the hovers do** between the pictures. They read a visit's `checks` and `taken`: step 10a.
- **Pages of a shop that do not fit its rows,** other than a few by hand.

## A mistake of the trial itself

The script that made questions shorter took only the first line of each run, since the generator writes a run's fields in another order than the book. It said of 308 faults that nothing noticed them. So at the end all 1,369 were asked again of the book and the kept file alone. Only the question for `visit.ts` 75 came after that.
