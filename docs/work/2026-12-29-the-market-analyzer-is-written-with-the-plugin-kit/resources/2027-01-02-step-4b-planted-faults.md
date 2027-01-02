# Step 4b: the planted faults, why some cannot be noticed, and what was never asked

Lines are those of `plugins/market_analyzer/` at the end of step 4b. "Kept" means the questions in `plugins/test/market-hovers-cases.jsonl.gz`, each with Rust's answer. "Chance" means 20,000 questions of `cargo dev market-questions hovers`.

## The ten of the plan

| Fault | Noticed by |
|---|---|
| 1. `row`: two alike rows are told apart by their price | kept, chance |
| 2. `row`: with the hand known, nobody asks for a window over the list | the book, kept, chance |
| 3. `look`: a hover goes on although the rows under it changed | nobody in `look` (see line 583 below). Left out of `#follow`, which decides it: the book, kept, chance |
| 4. While the page is not known, a row counts that only one picture read | the book, chance |
| 5. A hover still waits after the page was turned | kept |
| 6. A description from before the page was turned belongs to a row | the book, kept, chance |
| 7. A hover still waits although the page has fewer rows | the book, chance |
| 8. A known row is waited for only from that hover's own last picture | kept, chance |
| 9. A row that only one of two pictures read counts as in plain view | the book, kept, chance |
| 10. A slot on another page counts as the one under the mouse | kept, chance |

## The open ones in `rust/books/faults-market.md`

These are faults that were planted in Rust in December and that no question noticed then. None is a known fault of LeafPeek. Lines are those of that list.

| Place in Rust | Now |
|---|---|
| `hovers.rs` 252 (both), 402, 605, 634 `page`, 652 `==`, 720, 721 (both), 882 | kept |
| `hovers.rs` 231, 634 `differs`, 652 `ptr_eq`, 778, 808 | cannot be noticed: lines 213, 583, 322, 671 and 688 below |
| `hovers.rs` 224, 225, 231, 252, 340, 377, 378, 392, 394, 582, 998, moved by one | the book or kept, each |
| `under_mouse.rs` 214, 274, 392 (both), 397 `same_slot`, 416 | kept |
| `under_mouse.rs` 397 `has_check` | cannot be noticed: line 347 below |
| `under_mouse.rs` 179, 208 | the book or kept |
| `pairing.rs` 76; 83 `<=` | the book |
| `pairing.rs` 83 `y < place.y`; 120 | cannot be noticed: a point on the row's first line is found one step before; a row has the same price as itself |

## Faults planted by a script

2,029 small changes, one at a time: a comparison turned, a part of a condition or a whole statement left out, a number one higher or lower, one of two sets taken for both. The book noticed 1,554. Of the other 475 the kept questions notice 396. **79 are left.**

Each was read, and an input that shows it was tried by hand where one seemed possible: 41 that chance had not noticed were found that way. Of the 79, the 51 in `hovers.ts` that are not the first value of a field were also asked about 300,000 wholly free runs each, with up to three points, any covers, any pages and a clock that goes back. Of 18 faults that can be noticed, that search found 15, so it is no proof. These are the reasons:

**`hovers.ts`**

- **165,** the number of rows, or that the other has the row. Two hovers are compared only when they are of one page and the unread rows are the same. The one that waits has taken in all that was read on its page since, so it lacks none of the other's rows.
- **206, 213 (seven changes),** a list without places, or a sight without a point. They are asked only of a row in question, and such a sight has none. The hand is asked for just before.
- **225,** `undefined` for `NaN`. Both make every comparison false.
- **318,** the time of the first picture. A hover waits only from its second one, which sets it.
- **322,** the same object. It is equal to itself by what it holds.
- **323, twice,** the row that it was tied to. A hover that has one has read its rows, so it does not wait, and none that waits can be like it.
- **363,** the same as last time. It would be taken out and put in at the same place.
- **388,** a cover above the first unread row. Such a row reads in both pictures and has something over its end well above the box, so `windowShows` says the same. This holds because rows stand in order of their places.
- **421,** the names of the rows instead of the description's own. A row can be the piece's only if the equipment table has its name, and no name there is a shortened one. So both names are equal.
- **423, 424, 750,** "not certain" and "no row" taken for each other, or a row that is `undefined`. All rows in question have been read there. Whether one of them can be the piece's is asked again in `#whyOf`, from the same rows.
- **497 to 536 (13 changes),** the first value of a field. The first picture is of a new list, so `forget` sets it, or it is set with the field that lets it be asked. `sure` before the first picture is asked by nobody.
- **543 `#read`, and its 0; 544 (seven changes),** what `forget` empties. `#read` counts only once a page was read. `#inPlain` is set in the same picture. `#plain` is asked only for rows in `#bare`, which has its two pictures at the same time. `#length` and `#turned` are asked only after the bar was read.
- **573, 574, 646, 703, 719, 815 (twice),** a page that is not known. Each line alone keeps nothing for it or finds nothing for it; the other lines do the same.
- **583,** whether the rows read otherwise. `#follow` compares the same two pictures just before, and calls the description an old one. Then there is no last hover.
- **584,** the order of what was known before. It is only asked whether a row is in it.
- **596, 682, 598, 684,** a row that is no number, or a number without its row. Nothing is kept under such a name, and a row that was found has been read.
- **636,** counted although there is none. It begins at 0 with each new one.
- **652, twice.** Without a page that was read, `#lastPage` is null either way. A page that was read has its rows.
- **671,** the same hover as in the picture before. It then has two pictures, and has not moved.
- **688,** a row that was found on no known page. `#whyOf` has given a reason already then.
- **720.** The second is there only with the first.
- **744,** some or every. With the hand known there is one row, since rows lie apart: they are 36 pixels high and begin 40 apart.

**`under-mouse.ts`**

- **140,** 0 or -1 as the limit. 0 is dealt with before, and the numbers are whole.
- **235, 237, 244 (five changes), 352,** `#isAgain`, `#isTwice` and `#parts` after `forget`. They are asked only with an item, and whatever brings one sets them, or finds `#isTwice` false.
- **250, 251, 360.** Something stands only with an item, and a name is a text or null.
- **260,** two pictures without a name. `name` gives null for those as well.
- **347,** a slot without a check. `at` is emptied with each reason that is none.

## What the questions by chance never make

Each was looked at by reading both versions.

- **A place that is no number, or a row without a place above a box.** Rust's `min` passes over `NaN`, and JavaScript's does not. It is asked only of rows that have a place.
- **Places that are not in order from the top.** The kit gives them in order.
- **A hover of a page of which nothing is kept.** Rust's `?` gives none there. Each picture with a page keeps its rows first, so there is always an entry.
- **A time that is no number, and a name with a curly apostrophe:** as in step 4a.
- **Hovers and checks together,** and the real order of steps. `checked_already` and `tell_under` come in 10a, and the real visits in step 5.

## How many answers were compared

The book's 5,264; 600,000 by chance (seeds 1 to 60, 10,000 each); 52,148 of wholly free pictures; the kept ones. **None differs.**

## What was found on the way

- **A row whose shortened name fits several items never comes here.** The reader leaves the whole row unread (`docs/design.md`, "Player shop"), so it has no price, and the player is told that the row does not read. `canBeCalled` says no to such a name, and that needs no mending.
- **One hover can give its tie twice,** as two alike hovers that wait, when a row that is not under the mouse sold between them. Both versions do. It is the same row with the same numbers, and `Checks.add` leaves out the second. Step 10a has to keep that.

## The Rust tests and their successors

| In Rust | In TypeScript |
|---|---|
| the 3 beside `hovers.rs`, the 1 beside `under_mouse.rs` | `market-hovers-rules.test.ts`, one for one |
| the 2 in `rust/market/tests/unread_parts.rs` | the same file |
| the codes in `rust/telling/src/readings_file.rs` | the same file reads them from there |
