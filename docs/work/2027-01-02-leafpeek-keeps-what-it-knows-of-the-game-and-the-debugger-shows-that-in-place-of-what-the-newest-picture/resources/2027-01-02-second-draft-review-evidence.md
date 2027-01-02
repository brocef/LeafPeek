# Second draft, sections 2 to 5, 8, 9, 11: NOT READY. Six MUST points, four of them a false "sure".

Read: request, second draft, measurements, first review, the map; code at d0e600d1b (`rust/engine/src/learning.rs`, `resting.rs`, `state.rs`, `engine.rs`, `rust/market/src/to_sell.rs`, `rust/reader/src/dragged_item.rs`, `player_shop.rs`, `rust/helpers/src/shop_slots.rs`, `plugins/party_quester/stacks.ts`) and `icon-table:rust/reader/src/tables/icon_numbers.rs`. Nothing was run.

Writing: A5 = a look-alike that is truly A, five of them. s1 = slot 1. L1, L2 = looks.

## 1. The first review's seven MUST points

- M1 answered: "A change of a place lies between the last look that read it and the first that reads it otherwise", with rules 2 and 3.
- M2 answered: rule 4, "It stays so until it is pointed at again".
- M3 partly: "Until then each part in sight is a piece of its own". The grown tab still fails (finding 4).
- M4 partly: "Fitting by content counts only with something in common that stands once in the list". But "certain when a page between shows the number" is not true for 93, which is page 2 of 3 and page 3 of 5 (`shop_slots.rs`, `count`, takes the fewest). True only if a shop has at most 4 pages. Not checked; say it.
- M5 answered: step 8.
- M6 answered: "It ends when another look does not fit it, the list leaves sight, or after 30 seconds". "Does not fit" needs a meaning: contradicts, or is not proven equal.
- M7 partly: the arrows are answered by measurement 1. The drag is not (finding 5). "Rows move up" cannot be said by the one function "where does this look stand".

## 2. Sequences played (14)

Right, no finding: half an exchange under the hand (rule 3, then 2); exchange and use with equal counts (rule 4, stays); exchange, then scrolled away and back (two changes, rule 2); sorting with a third look-alike (rule 2, "only now shows one"); 10 to 7 under a window; merged stacks; same picture twice; shop page at 186 then 93 (likely, then moved); row taken out beside an equal row ("was"). The other five:

**Finding 1, MUST. A late description names the wrong slot "sure".**
Use tab, bar read. Row 0 = A5, row 1 below it = B3, both pointed before. Mouse rests on row 0, description "A". The player turns the wheel one row. The mouse now stands on B3; the game still draws "A" for a picture or more (checked: `resting.rs` lines 5 to 9 and `SETTLES = 3`; `to_sell.rs`, comment on `LeftOver`). L2: step 6 names the slot under the mouse A, and rule 6 ("what it says holds") makes it sure and the true A "was". If the mouse moves on, it stays. The same after sorting or a change of tab.
The draft has no rule for when a pointing counts. Today's are: two new pictures agree (`learning.rs`, `Pointing::name`), exactly one slot under the mouse's two points can be it (`Pointing::slot`), not at the picture's edge, and nothing for 3 looks after the list changed.
Mend: write these four as rule 0, "when a description names a place". Rule 6 then needs two looks too.

**Finding 2, MUST. No rule for time without looks.**
s1 = A5, s2 = B3, both sure. The share is paused for ten minutes. The player exchanges them, uses two A, picks up two B. L2 equals L1: both "sure", both false. The case "another character without a login screen" is the same: a login takes seconds that no look saw. Today's state knows gaps and pauses (`state.rs:15` `GAP`, `:162` `paused`); the draft's step 1 has only the 2 and 30 seconds.
Also rule 3's "or the name is sure again": s2 under a window for a minute, exchange, two A used, one B gained; s1 reads 4, s2 uncovered reads 3 unchanged: "A4, sure", false.
Mend: one sentence. A name stays sure only from look to look less than N seconds apart with its place read; longer counts as rule 5, and for the character as step 3's doubt. Rule 3 returns to "sure" only inside N.

**Finding 3, MUST. A part of a tab never seen counts as holding nothing.**
Tab of 8 rows, only the top known. s9 = A5 pointed. The player scrolls down with a description open (bar covered, so the look is "kept apart" and never joins), exchanges s9 with B3 in row 7, scrolls back. L2: s9 reads 3. The state knows no other look-alike, so rules 2 to 4 say nothing: "A3, sure". True: B3. This is M1 again.
Mend: in rules 3 and 4, while `whole` is false, every place not yet read counts as a look-alike not read.

**Finding 4, MUST. A tab that grew is not noticed at the bar's ends.**
By measurement 4 the handle stands at 15 + 151 × row / (rows − 6): at 166 for the last part of any length. Length 8 known. The player buys a row. A look at 166 "fits" 8 and is laid on rows 2 to 7; it shows 3 to 8. Slot numbers are wrong, true row 2 is lost, and `countOf` gives an "at most" that is too low. Section 9 says "the length known before no longer fits"; nothing makes that so.
Mend: the length is forgotten after the Cash Shop was seen and at each new `play`; and a look at the end whose rows contradict the known ones in more than one place makes pieces again.

**Another shop of the same title** opened between two looks: the pages in sight are right, the others stay as the first shop's. Nothing is "sure" only because "nothing in a shop is sure once it is not seen" covers the seller too. LATER (finding 9).

## 3. Forgetting too much

**Finding 7, LATER.** On an ordinary evening names are sure only inside one opening of a tab seen whole:
- Rule 5: one closing or one change of tab makes every name "was" until pointed again. That is today's Party Quester (design.md:2746), now for everything.
- Rule 2 takes names away altogether when two look-alike stacks both grew while the window was closed, which is every stage of a party quest. Exchanged with equal counts gives "was"; two innocent changes give nothing. Mend: rule 2 gives "was, could be exchanged" as well.
- Merged stacks of one sure name: "names go". Mend: rule 2 applies only where the two names differ or one is missing.
- Rule 2, "the names of these look-alikes": the two places or the whole group? Say the two.
- Rule 3 with a look-alike under a window all evening: "being checked" for ever. Honest; name it in 11.
- Weak point 1 overstates: measurement 5 found two scrolls of one tier in 3 of 35 looks. Equipment is the common case (48 of 101), and the rules do not say whether stats read by a hover are kept by place with twins of one name as look-alikes.

So the owner's wish is met only if "was" names are drawn plainly. Say that in section 8.

## 4. The order

**Finding 6, MUST (small).**
- Step 3 (who plays) needs step 4: the doubt comes from a name or level, and step 4 decides whether that is "looks wrong, being checked" or another character.
- Step 2 ends the map's things at once; the map is a value that can be misread once.
- Step 5 needs step 6 twice: which shop a look belongs to (the seller), and whether "the places pointed at read" for the look kept apart.
Mend: 2 and 3 work from values after step 4; split step 6 into "which opening" before lists and "pointing" after.

## 5. "None"

**Finding 5, MUST. The 32 numbers cannot do the drag as written, and no exception is needed.**
- Checked: the drag compares the item's picture in its description with a later slot (`to_sell.rs`, `same_item`, called in `Note::dragged`), only over the pixels that are the item's own in the slot, by brightness and by each colour, because "brightness alone took a Speed Potion for a Sniper Potion". Section 2 gives numbers "of each slot", none of the description's picture. There the ground is see-through, and the numbers add up every pixel of a fixed part less the empty slot's colour (`icon_numbers.rs`, `seen`, `sums`).
- A slot has no single 32 numbers: `Looks::of` makes one set for each of 25 places of the icon and each way the colours can be off. Two slots have no stated limit for "the same"; limits belong to table entries.
- Mend: the snapshot carries what `dragged_item` gives today (the own pixels as text, `types/src/dragged_item.rs`), and the pure function `same_item` moves into `types`. Comparing two values of two snapshots is not reading a picture, and `rust/known` still needs neither `picture` nor `reader`. Rules 1 and 4 can go by what the slot read (`Read`, `OneOf`), not by numbers.

**Finding 8, LATER. Row 7 (`Resting`) is among "go with the table of all items", and does not go.** The table cannot say which of two look-alikes one above the other a description is of; the resting hand does, in LeafPeek's own capture. Either it becomes a rule of step 6 with the hand's tip in the snapshot, or it is named as dropped.

The rest is honest: the corner (row 3; the reader reads no row without the coin today either), the hand on a description, the Cash Shop, the letters (they come from the setting, `engine.rs:543`). One question: "the same picture again" in own capture is told by equal pixels of the picture before. The snapshot needs a sum of the picture's pixels for the state to compare.

## 6. Contradictions

**Finding 9, LATER.**
- "Sure: no sign that it changed" against rules 4 and 5, which make "was" with no sign. The true rule is "no sign, and no time in which it could change unseen". Write that; it is finding 2's sentence.
- "One look makes it doubtful, a second ends it" against rule 2 and rule 6 (at once) and case "Sorted: at once or at the second look".
- Section 3's table has pieces that last for a tab of unknown length; the bullet below has one look kept apart for 30 seconds. Say which is which: bar read and length unknown is a piece, keyed by tab and bar; bar unread is the look apart. The top (15) is always row 0 and certain.
- "Times that can overlap": two spans that only touch do not (`stacks.ts`, `together`).
- What makes a shop the same opening is nowhere: title, seller, a row in common.
- Section 5 says "None" and, below, "the one exception" if the trial fails.

## 7. What can go

- The 32 numbers of each slot (finding 5). 200 KB shrink with them.
- Rule 3, as a rule of its own: "a place not read since the change began counts as changed" inside rule 2.
- The 30 seconds of the look kept apart: the other two endings cover every case.
- Rule 2's own outcome, if it becomes rule 4's.

## Not checked

Whether the game sorts or splits stacks; the most pages of a shop; how often a description is late in a browser's pictures.

NOT READY. MUST: 1, 2, 3, 4, 5, 6.
