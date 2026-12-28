# Planted faults in the Market Analyzer

On 2026-12-27 the Windows PC planted 3,615 small faults in `rust/market`, one at a time, and asked the five books of the market about each (`leafpeek-dev faults`; the list is `market.md` of the
branch `fault-lists`). 1,327 were left: 1,237 that no book noticed, and 90 in places that no book came to.

| | Faults |
|---|---|
| Noticed by the tests in `rust/market/tests` and beside the code | 21 |
| Noticed by the books now, each asked again with the new books | 592 |
| Open: nothing changes | 337 |
| Open: only what is kept or worked out anew | 38 |
| Open: a limit or a measure moved a little | 174 |
| Open: in the code that compares with Python, `proof` | 46 |
| Open: could be seen, and no case was found | 119 |

`leafpeek-dev faults --tests market` leaves out `tests/reading.rs`, which needs the feature `proof`; it was asked too.

## The new cases

They are made by chance, asked of Python, and only the fewest that notice something are kept: single questions, runs of one object, evenings of a shop, and evenings of the own shop that one or two LeafPeeks
see. Each run is kept only as far as the step that matters. `tools/answers_market_chance.py` and `tools/answers_market_asked.py` make them, and `NEEDED` and its like there name the ones that are kept.
The books grew by 0.93 MB. `rust/market/tests/unread_parts.rs` holds what no book asks: what is said of numbers that do not read.

No answer of Rust was another one than Python's in more than 1,500 evenings, 7,000 runs and 400,000 questions, but for one: which of two pages Python takes when both fit was left to chance in Python
(`_doubt_moved`, in wanted-differences.md of the work item).

## Open, and why they may stay so

The numbers are lines of the files in `rust/market/src`.

**Nothing changes.** Judged by reading the code; no question of these cases speaks against it. The answer is the same with the fault: a number that is replaced before it is used, or that stands for "none" and is only compared with real ones; a shortcut to an answer
that the rest gives too; a limit beyond the end of a list; one more round of a search that has ended; a fraction of a day where days are whole; a comparison with 0 where both sides give the same at 0; a list's room
at its start; a value that no item, no equipment and no reader has. analyzer.rs 258; analyzer/checking.rs 122; analyzer/labels.rs 49, 70, 112, 264, 291, 300; analyzer/shop.rs 162, 163, 340, 396, 399, 485, 519, 520, 528, 533; checks.rs 30, 53, 59, 95, 334, 445, 446, 519, 532, 540; dates.rs 50, 53, 108; db.rs 94, 196, 251, 320; field.rs 60, 91, 96, 99, 109; groups.rs 56; later.rs 165, 166, 174, 189, 197, 199, 207, 213, 214, 218, 220, 223, 229, 230, 232, 233, 234, 235, 240, 241, 284, 288, 319, 322, 324, 401, 434, 445, 465, 534; names.rs 49; page.rs 431; page/cells.rs 70, 85, 129, 131, 139, 163, 198, 231, 240, 254, 270, 284, 322, 332; page/items.rs 58, 63, 163, 357, 428, 596, 607; page/shop.rs 249; pairing.rs 120; pictures.rs 24; prices.rs 253, 256, 273, 275, 278, 290, 292, 461, 481, 500, 567, 581, 638, 639, 726, 734; scrolling.rs 72, 136, 154, 161, 189, 213, 218, 220; small.rs 152; sold.rs 70, 96, 110, 169; stocking.rs 73, 140, 163, 169, 171, 174, 176, 194, 198, 212, 214; store/writing.rs 312; under_mouse.rs 208; verdict.rs 96, 98, 154, 257, 258, 278, 311; visit.rs 49, 51, 52, 54, 67, 247, 290, 323, 324, 328, 356, 390; visits.rs 278, 279, 348, 393, 700; worlds.rs 41; hovers.rs 582; slot_sales.rs 118, 159, 202, 209, 221; store.rs 267, 362, 385; store/earlier.rs 159, 242; store/opening.rs 224, 229; store/reading.rs 141, 271, 460, 490, 507.

**Only what is kept or worked out anew.** The answer is the same and comes a little earlier or later, or is asked of the database once more: analyzer/checking.rs 299; counts.rs 19; later.rs 142; names.rs 90, 98, 104; ordered.rs 24; page.rs 228, 292; small.rs 80, 107; store.rs 55, 296, 304, 307; store/writing.rs 136, 344; analyzer.rs 479, 530; db.rs 224; store/opening.rs 294.

**A limit or a measure moved a little.** No rule of docs/design.md or docs/bundled-plugins.md names these: a label or a row's edge by less than a pixel or two, a wait by a part of a second, the room of the page,
the 150 points of a curve and the 5 seconds within which two LeafPeeks see one opening by one step, and prices or files that only another program can have written: analyzer/checking.rs 55, 72; analyzer/labels.rs 51, 179, 185, 247; analyzer/shop.rs 115, 116, 127, 163, 336, 403, 523, 528, 644; counts.rs 114; dates.rs 56, 57; hovers.rs 224, 225, 231, 252, 340, 377, 378, 392, 394, 998; page.rs 361, 373, 393, 397; page/cells.rs 70, 97, 109, 132, 134, 146, 254, 271, 322; page/items.rs 88, 280, 350, 386, 414, 557, 607; page/shop.rs 220; pairing.rs 76, 83; prices.rs 570, 591, 615, 742, 748; scrolling.rs 138; stocking.rs 56, 67; store.rs 55, 270, 427, 433; store/opening.rs 138, 180, 185, 198, 235, 248; store/writing.rs 37, 193, 255, 299; under_mouse.rs 179; verdict.rs 301; visit.rs 405; visits.rs 174, 331, 354; analyzer.rs 675; page/room.rs 108, 127.

**In `proof`.** This code turns answers into Python's form for the comparison, and no player has it: proof/evening.rs 70, 71, 144, 145, 155, 163; proof/store.rs 84, 86, 543, 614, 616, 642, 647; proof/together.rs 38, 94, 96, 132; proof.rs 303, 702, 736.

## Open, and could be seen

Nobody showed that these change nothing. Each part was asked with all the kinds of evenings, runs and questions above that come to it.

| File | What it decides | Faults |
|---|---|---|
| analyzer/checking.rs | What the panel says of the item under the mouse, and for how long: "Kept", "checked already", or which way to move the mouse. A check itself is made elsewhere | 72: `&& self.checked.is_some_and(\|checked\| looke…` left out; 72: `GONE (2.0)` to `6.0`; 81: `covered.get(*i) == Some(&Some(false)) \|\|` left out; 81: `\|\| in_view.as_ref().is_some_and(\|in_view\| i…` left out; 139: `tie.fits &&` left out; 157: `\|\| self.places.perhaps_turned()` left out; 163: `\|\| self.places.sure` left out; 165: `&& numbers.read()` left out; 206: `numbers.read() &&` left out; 224: `tie.fits &&` left out; 224: `&& self.keeps(&tie.numbers, &tie.row, tie.s…` left out; 233: `!matches!(why, Some(Why::StatsUnread \| Why:…` left out; 233: `&& is_checked(row, *spot)` left out; 239: `&& (places.page.is_some() \|\| rows.iter().an…` left out; 264: `made.is_none() &&` left out; 299: `shop.0.is_empty() \|\|` left out |
| analyzer/labels.rs | Which of a checked piece's labels stand beside a row that has room for only some | 70: `CHOICES` to `CHOICES - 1`; 282: `1` to `0`; 284: `!upper.is_empty() &&` left out; 291: `&& !drawn.is_empty()` left out; 310: `1` to `2` |
| analyzer/shop.rs | Whether the second line "clean, average" stands beside a row, whether a deal counts whose percent gave way to the verdict's lines, and what is said when a description lies over the whole list. Tried with 600 evenings, 80 of them with both values of each ware | 121: `1` to `2`; 123: `!name.is_empty() &&` left out; 123: `&& lacks("stats")` left out; 230: `!key.contains(&None) &&` left out; 230: `&& memory.key == key` left out; 340: `CHOICES` to `CHOICES - 1`; 354: `mine &&` left out; 354: `&& known.listed.is_some()` left out; 390: `!given.cost.is_empty() &&` left out; 390: `&& given.percent.is_some()` left out; 390: `&& beside_row(*place, &Beside { cost: &[], …` left out; 448: `\|\| equipment::of(name, None, None).next().i…` left out; 467: `&& place_of(one).is_some_and(\|other\| (other…` left out; 490: `new("descriptions", first.0) &&` left out; 504: `0` to `-1`; 504: `0` to `1`; 609: `seller.is_some() &&` left out; 633: `needs_hover(&row.name) \|\|` left out; 633: `\|\| differs(&row.name)` left out |
| checks.rs | Which slot a check goes to after rows moved up on a page. 46,000 questions to `moves` and 3,000 runs of checks saw no other answer | 81: `*k >= rows.len() \|\|` left out; 81: `>=` to `>`; 93: `>` to `>=`; 431: `&& !held.sold` left out; 431: `&& row.sold` left out |
| hovers.rs | To which row a hover belongs in the picture in which the list, the page or the box changes. The usual cases are held; these need two such changes at once | 231: `self.exact &&` left out; 252: `self.exact &&` left out; 252: `&& !self.at_edge` left out; 402: `&& self.sight.lies_over(*i)` left out; 605: `hover.borrow().page == page &&` left out; 634: `&& last.page == page` left out; 634: `&& !differs(&read, &last.latest)` left out; 652: `Rc::ptr_eq(hover, &same) \|\|` left out; 652: `\|\| *hover.borrow() == *same.borrow()` left out; 720: `!changed &&` left out; 721: `self.turn.is_none() &&` left out; 721: `&& !self.changed` left out; 778: `!Rc::ptr_eq(last, &shared) &&` left out; 808: `&& hover.page.is_some()` left out; 882: `&& (!hover.sight.on_text() \|\| !looked.is_di…` left out |
| later.rs | Whether a check of an earlier visit is taken over where a visit does not know its last page. 84,000 questions saw no other answer | 66: `self.0.len() == other.0.len() &&` left out; 66: `&& self.0.iter().all(\|name\| other.contains(…` left out; 141: `&& self.asked == other.asked` left out; 142: `&& (Arc::ptr_eq(&self.earlier, &other.earli…` left out; 316: `ROWS` to `ROWS + 1`; 316: `ROWS` to `ROWS * 3 + 5`; 318: `2` to `1`; 318: `2` to `3`; 475: `&& visit.listings.is_empty()` left out; 481: `>` to `>=`; 481: `ROWS` to `ROWS - 1`; 481: `ROWS` to `ROWS + 1`; 481: `ROWS` to `ROWS * 3 + 5`; 481: `0` to `-1`; 481: `0` to `1` |
| page/shop.rs | Whether a row says that its price moved to another cell | 298: `before != settled &&` left out |
| prices.rs | Prices of too few sales beside a value that is known; the words take the value first | 430: `&& !known` left out |
| rows.rs | A stack that counts as one | 60: `1` to `0` |
| stocking.rs | Whether the own shop's list goes on being known when a page is added or shrinks while rows do not read | 67: `&& page.last` left out; 167: `&& picture.len() == ROWS` left out; 209: `<` to `<=`; 209: `AT_ONCE (4)` to `AT_ONCE - 1`; 209: `AT_ONCE (4)` to `AT_ONCE + 1` |
| store/writing.rs | Which sales two LeafPeeks share, for two items or prices sold since one opening. 160 evenings of two LeafPeeks saw no other answer | 56: `place.kind == kind &&` left out; 82: `sale.name == name &&` left out; 151: `visit.opened &&` left out |
| under_mouse.rs | How long the panel's sentence stays after the mouse left the row | 214: `&& other_spot.is_some()` left out; 274: `self.made.is_some() &&` left out; 392: `&& *page == Some(spot.page)` left out; 392: `&& rows.contains(&spot.row)` left out; 397: `has_check(self.why) &&` left out; 397: `&& same_slot(self.at.as_ref(), Some(at))` left out; 416: `self.item.is_some() &&` left out |
| visit.rs | What was sold from the own shop on a page of which rows do not read. 320 evenings of the own shop saw no other answer | 56: `alike(one, new) \|\|` left out; 59: `\|\| new.left() > old.left()` left out; 77: `\|\| old.sold` left out; 255: `&& was.iter().zip(&rows).all(\|(old, new)\| o…` left out; 290: `row.same_kind(new) &&` left out; 372: `0` to `-1`; 407: `1` to `0`; 428: `0` to `-1` |
| visits.rs | A shop that was being stocked when the database was locked, and a view with another number of rows than the one before | 149: `visit.stocking \|\|` left out; 149: `\|\| (is_open && !visit.recorded)` left out; 149: `is_open &&` left out; 224: `new &&` left out; 258: `\|\| visit.stocking` left out; 571: `kept.rows.len() == top.len() &&` left out; 571: `&& top.len() == picture.len()` left out; 618: `0` to `1` |
| worlds.rs | Which visits count while no world is known | 56: `server.is_none() &&` left out |
| analyzer.rs | Whether the open shop is forgotten when the world becomes known | 412: `&& self.refused.is_none()` left out; 443: `before.is_some() &&` left out; 443: `&& now.is_some()` left out |
| slot_sales.rs | A last page of which no row read | 93: `0` to `1` |
| store.rs | Whether a seller had an item before, while this is not kept | 307: `\|\| self.had(seller, name)?` left out |
| store/earlier.rs | A check that ended, and the time beside it | 208: `1` to `0`; 213: `end.is_none() &&` left out |
| store/reading.rs | Whether a slot's number is certain | 453: `2` to `1`; 453: `2` to `3` |
