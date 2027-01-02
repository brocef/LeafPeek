# Breaking the first draft: state and evidence (sections 1, 3, 4, 5, 8)

Read: the request, the facts, the first draft; `plugins/party_quester/stacks.ts`, `plugins/progression_tracker/bag/compare.ts` and `places.ts`,
`rust/helpers/src/shop_slots.rs`, `covered.rs` (head), `rust/engine/src/learning.rs` (`Pointing`), `rust/reader/src/player_shop.rs` (marks),
`docs/design.md` (6.5 inventory part, 8 helpers, Party Quester, Tracker, sales by place). Nothing was run. Each finding says whether it was
checked in the code ("checked") or is a suspicion that needs an answer ("question").

Writing: slot 1 = A x5 means scroll A, five of them. A and B share one picture. L1, L2 are looks; "lost" is a look that never came.

## MUST: the design has to change

### M1. Half of an exchange is taken for "a stack used": two wrong names shown as `holds` (checked against the draft and stacks.ts)

Rule 3.2 says "two or more places of one group changed between two looks", and "one place alone is a stack used or filled".
It compares one pair of looks. A hand or a description hides one of the two places in nearly every exchange.

1. L1: slot 1 = A x5 (pointed, `holds`), slot 2 = B x3 (pointed, `holds`). Counts differ, so both `holds`.
2. Between looks (0.5 s, or a lost look): click slot 1, click slot 2. The game exchanges them. No look shows a drag.
3. L2: the hand still lies on slot 2, so it is `Covered`. Slot 1 reads x3. One place changed: "a stack used". Name A stays on slot 1, count 3 `now`.
4. L3: the mouse has left. Slot 2 reads x5; its last known count was 3. Again one place changed in this pair of looks: "a stack filled". Name B stays.

The design shows: slot 1 = A x3, slot 2 = B x5, names `holds`. True: slot 1 = B x3, slot 2 = A x5.
The same happens with no hand at all: hover slot 9, its description covers slots 3 and 4, exchange them between looks, and the two come out from
under the description in different looks (case 8d, "Uncovered: 7 now, the name stays", is this sequence with a second place).

Party Quester already knows this. It keeps each change as the two looks between which it happened (`Between`, `together`, `swapped`,
stacks.ts:46 to 48 and 111) and takes a new number only "from a look in which every place that can be the item reads and the mouse hides no slot"
(stacks.ts:6, 228 to 237; design 2748: "the change can be half of a swap"). The draft dropped both.

Smallest mend: a change of a place is the span from the last look in which that place read to the first in which it reads otherwise. Two changes
in one group whose spans overlap count as together. And while any place that can be of the group is unread, a changed count at another is not
"one alone": the names of the group are `last` until every such place has read.

### M2. `last` can come back to `holds` with no new pointing (checked against the draft; two people would build it differently)

Section 3 says a name "`holds` while ... no other place has the same look and the same count. Else it is `last`." Read as a condition worked out
anew each time, it gives this:

1. L1: slot 1 = A x5 (pointed), slot 2 = B x6.
2. Lost look. The player exchanges them (6, 5) and uses one B, which now lies in slot 1: (B x5, A x5).
3. L2: slot 1 reads 5 (no change), slot 2 reads 5 (one change: "a stack used"). Equal counts, so name A on slot 1 is `last`. Still honest.
4. L3: one more B used: slot 1 = x4. Counts differ again. By the sentence as written, name A `holds`.

Shown: A x4 `holds`. True: B x4. Section 10 claims "an exchange with one used at the same time does [count as two changes]"; here it shows as one.
Smallest mend: a name that fell to `last` stays `last` until it is pointed at again. Say so in section 3 as a rule of its own.

### M3. "The tab and the slot" cannot be had from the inventory's scroll bar (checked)

Section 3: a part is held by "the tab and the slot", and "where the list stands comes from the scroll bar". The inventory's reader gives only the
row at which the handle begins, 15 at the top and 166 at the end (design.md:1249 to 1251; places.ts:34 to 37). How many slots that is depends on
the tab's length, which no picture says. That is why Party Quester keeps places by the part in sight, never by slot ("Places count in one part of
a tab that scrolls, or a stack would count twice", design 2750; stacks.ts:129), and why the Tracker joins top and end only when they "fit in just
one way, with 3 different names in common" within 10 seconds (design 2774).

Sequence (a tab that grew by a row): the end part was known at handle 166. The player buys a row of slots. Handle 166 now shows slots one row
further down. A tab whose end is mostly empty or look-alikes fits the old places, so old names and `last` counts are laid on the wrong slots; and a
stack in both the top part and the end part is counted twice by the plugin of walk 7.2 that "adds up the counts by name".

Smallest mend: the key of an inventory place is (tab, part in sight, slot of the window), as Party Quester has it. Parts are laid over each other
into true slot numbers only by a fit that is unique and has unlike things in common, and that laying is dropped when the fit breaks. Say what a
plugin that sums does with a stack that two parts both show.

### M4. A player's shop: the fit by shift proves nothing, and the commonest second page is never placed (checked)

A player's shop turns whole pages and the last page is not filled up from the page before (shop_slots.rs:3; design, "The true place of a row").
So two pages never share a row, and "the one shift at which everything seen now fits what is known" can only ever fit a page that is already known.

(a) Wrong place shown as `now`. Shop of 12 equal rows (one scroll, one price; common). Page 1 is known. The player turns the page while a
description hides the thumb. L2 shows six rows equal to page 1, bar unread. Only page 1 is known, so exactly one shift fits: the rows are taken as
rows 1 to 6, `now`. True: rows 7 to 12. A hover is then hung on the wrong row. `ShopSlots` names this as a known limit and marks it; the draft
states it as certain.

(b) Never joined. The bottom position says "the last page of any list". The number of pages is known only once a thumb between the ends was seen
(shop_slots.rs:229 to 237). In a shop of two pages there is no such position, ever. So page 2 of the commonest shop with more than one page stays
a loose piece for the whole visit, or is placed by an assumption the draft does not state. Today it is shown as `7?`, a likely place.

(c) The page count is "the fewest pages that fit" (position 93 is page 2 of 3, and also page 3 of 5). With a lost look between, rows are numbered
wrongly with no doubt shown. Rare; same mend.

Smallest mend: a fit against the known list places a look only when the list is known whole, or when a row that is the only one of its kind on its
page agrees (the rule `RememberedShop` has). And a place has a certainty of its own (certain, likely, not known), as `7?` has today;
`place: Place | null` cannot say "likely".

### M5. Standing is worked out in step 4, before the steps that decide it (checked against section 4)

Step 4 turns `now` into `holds` or `last`. Whether a name `holds` depends on step 6 (did two places change, is there now an equal stack, did the
list stay in sight) and step 7 (a drag, a description that says otherwise).

Sequence: slot 1 = A x5 pointed, slot 2 = B x6. L2 shows slot 2 = x5 and the hand on slot 1. Step 4 runs on the old counts (5 and 6): name A
`holds`. Step 6 then takes in the count 5. Nothing goes back to the name. For that look, or until something else touches it, A is `holds` beside an
equal stack, which section 3 forbids. The other order (lists and panels first, standing last) gives `last`, which is right.

Smallest mend: standing is the last step, a function of the finished state and this snapshot, with no memory of its own beyond M2's "fell to `last`".

### M6. The loose piece has no end, no limit, and no rule against a wrong join (checked against section 3 and stacks.ts)

The draft says only: "kept as a loose piece ... joins the list when a later look fits both". Party Quester's own (stacks.ts:195 to 201, 272 to 280)
has three rules the draft lacks.

- Joined wrongly, in time: pointed at slot 3 with the bar hidden; inventory closed; an exchange while it is open elsewhere; reopened with the bar
  in sight and everything fitting (equal counts). The piece joins and the name arrives fresh, as `holds`. Party Quester drops the piece when the tab
  leaves sight (stacks.ts:191).
- Joined wrongly, in place: M4(a) with a hover in the piece: it joins the wrong page.
- Joined without proof: the pointed slot is still under the hand in the joining look. Party Quester asks that every pointed slot reads (`isSeen`).
- Without end: every look that fits neither the list nor the piece before it is a new piece, if nothing says otherwise. With the bar unread for a
  whole visit ("common on Windows", design section 8) that is one piece for each look.

Smallest mend: at most one piece for each list; a newer look that does not fit it replaces it; it ends with the list leaving sight, a break, and an
age; it joins only in a look where its pointed places read and (for shops) a row that is alone of its kind agrees; a name that joins has the
standing it would have had, never better than `last` after any of the above.

### M7. Section 5's "None" is not honest in three places (checked against the facts document)

1. **The state compares pictures.** Section 2 puts "pictures of slots while something is dragged, to compare and not to show" into the snapshot.
   Section 1's test is "does it need pixels? Then it is in the snapshot", and section 2 promises "nothing after it touches a pixel". Comparing two
   pictures in `rust/known` is touching pixels, and from a browser no two pictures are equal, so the comparison needs a tolerance, which is reading.
   Row 56 is listed as "the loose piece; step 7" with no word of this. Mend: the reader gives each slot's look as a value that can be compared
   (the group, or a number for the picture), or this is named as the one exception with its reason.
2. **"Nobody writes a memory" holds for no list that exists.** The declaration shown has `key`, `stands`, `look`, `pointed`, `changes_unseen`,
   `twice`. None can say: pages turned whole, a page count worked out from thumb places, rows that move up, sold rows, empty places under a cover
   (`ShopSlots.length`), another shop of the same title, the own shop while stocked, the NPC shop's own side keyed by mesos, or M3's parts. Each needs
   the "one named function". Mend: write the player's shop's declaration out before deciding; count the named functions honestly in section 5.
3. **Row 3, question:** "the state asks whether one [mark] stands where the shop stood". design.md:1272 says other windows draw the same thumb, and
   the facts (8.1) leave open whether they draw the same arrows. If the inventory's arrow passes for the shop's, an inventory dragged over the place
   of a closed shop keeps it "open" with all rows `last`, without the 2 seconds ever starting. Needs a count on stored pictures before section 5 says
   "goes".

## LATER: real, but the design can go ahead with them written down

### L1. Shops have no stated rule for `holds`, and a pointed fact in a shop is not covered
Rules 3.1 to 3.4 are written for look-alikes in the inventory. In another player's shop any row can be bought or taken out unseen at any time.
Sequence: row 3 = sword (hovered, its stats pointed), row 4 = a sword of the same name and price. The seller takes out row 3; row 4 moves up. Row 3
shows the same look. The stats stay on row 3. design section 8 names this as a known limit of today's checks. Mend: in a shop nothing is `holds`; a
pointed fact is `last` wherever another row of the same name, price and bundle is on the page or the next page is not known whole.

### L2. Another shop of the same title
2 of 58 titles belonged to two sellers (design section 8). With the seller unread, closing one and opening the other inside 2 seconds, or with a lost
look, keeps the first shop's pages as `last` beside the second's. `RememberedShop` asks for a row that agrees in each picture. The draft does not
say what makes a list the same list for a shop. Mend: state the key (seller, title, map) and that rule.

### L3. Sorting shows as one change inside a group
Rule 3.2 counts changes "of one group". Slot 2 = A x3 (pointed), slot 3 = B x4, and C x3 of the same look further down. Sorting brings C to slot 2,
A to slot 3, B to slot 4. Inside the group's old places only slot 3 changed (4 to 3); slot 4 was not of the group before. Two readers disagree on
whether slot 4 counts. If not: name A `holds` on C. Party Quester asks the wider question: any two places of the part that show another item at once
(stacks.ts:219). Mend: take that rule, and count a place that enters the group.

### L4. Forgetting on one look: rule 3.1 and rule 3.4
"Doubt on one" means one misread look of a slot, or one description hung on the neighbouring slot (a description that lingers for a picture while the
mouse moves on; the hand between two slots), ends a name; rule 3.4 ends the whole group's names. That is the moment the owner described: pointing at
scrolls one after another. `Pointing` today asks for two new pictures that agree (learning.rs:664 to 668). How often it happens is not known (facts
8.5: one case in the books). Mend: the first contradicting look makes the name `last`; the second ends it. Measure before deciding.

### L5. With stacks of one, `holds` is never reached
Scrolls mostly lie one to a stack. Then every pointed name has an equal stack beside it and is `last` from the first look. The name is still shown,
so the owner's wish is met if the Debugger draws `last` names plainly. But `last` then means three unlike things: a count under a cover, a name that
only a deliberate unseen exchange could spoil, and anything from five minutes ago. Party Quester today shows the second as good (design 2752 lists it
among "five wrong numbers [that] stay possible"). Decide whether a plugin may tell these apart (a reason beside `last`), or Party Quester's answers
change when `stacks.ts` goes.

### L6. What three standings cannot say, or say in two ways
- A bound: "at least" (stacks.ts:41), stock that only falls (own shop).
- "A and B lie in slots 1 and 2, in some order" after an exchange of two pointed look-alikes: both names go, though the sum by group is known.
- A likely place (M4).
- Two people differ on: a name after its slot was covered and uncovered; after scrolling away and back; a level worked out from EXP while the badge
  is covered (`now` or `holds`?); the old value while a new reading waits (case h says `last`, though nothing can have changed); `inventory.open`,
  a plain yes or no, beside case f's "open `last`".

### L7. Step 1 and rules that run on time
"The same picture again: only times move". Case f ("after 2 seconds no shop") and the identity check need to end things while only repeated
pictures come. Say that step 1 confirms nothing but that endings by time still run. And define "a break without pictures": a still game gives a
browser no new picture, and the page then sends the old one again each second.

### L8. Using up and refilling inside one gap
Slot 1 = A x1 is used (or sold at an NPC) and a B x1 lands in the same first empty slot before the next look that reads it. Nothing shows. Needs a gap
or an open NPC shop. Mend: while an NPC shop, a trade or the storage is open, names are `last` (the Tracker already ends its comparing at a shop).

## What can be left out with no case lost

1. **Rule 3.3 (a seen drag).** With M1's spans, an exchange of unequal stacks shows as two changes and one of equal stacks is `last` already. Rule 3.3
   adds only forgetting on a drag that was put back. Keep the drag for step 7's "To sell" alone.
2. **`now` as a standing.** It is `seen_at` equal to the newest picture's time, which every fact carries. Two standings (`holds`, `last`) and the
   times say the same, and one source of disagreement goes.
3. **Rule 3.4 as a rule of its own.** "What is seen now wins" already replaces the name at that place; the rest of the group falls to `last` by M2.
4. **The page count by "fewest pages"** can wait: with a certainty on places (M4), an unplaced middle page is honest.

Not removable: the loose piece (a description covers the bar at every hover, so without it no name would ever land), and the equal-stack rule.

## What I could not check
- Whether the game has a sort button, stack splitting, or lets the inventory stay open beside an NPC shop: the repository speaks of sorting and
  merging ("put onto others") but I found no statement on splitting.
- Whether the inventory's arrows match the shop's templates (M7.3).
- How often a description lingers on the wrong slot in a browser's pictures (L4).
