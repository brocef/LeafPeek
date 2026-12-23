# Review round 2 of the spec (23 December 2026)

Codex reviewed the spec and plan of commit 4e3a2ce6. Its verdict: NOT DONE, two findings block. "Spec 3" is the spec's section 3.

| # | Finding | Decision | Change |
|---|---|---|---|
| 1 | Accuracy on gloves and Evasion on shoes are on the list before the owner approved them | Asked of the owner, not answered. They stay, each one word on one line; the answer goes in before part 1a | Spec 2; plan, head |
| 2 | A checked row of "Shop open now" opens on its own stats | The same: `Page.opens_on`, before part 1b | Spec 8; plan, head and step 5 |
| 3 | Only numbers that were seen can be set | Rejected for now: another number could only say `no checked price`, and the page has no number field. Named as a limit, and asked in the QA plan | Spec 8; QA plan |
| 4 | **Blocks.** Two records of one name could share a group | Narrowed: counted again, Blue Moon alone of 1,228 names has records that differ in build, and its kinds differ | Spec 9; plan, step 1: a test on the tables |
| 5 | A missing stat line counts as 0 | Accepted: a group needs a complete reading. The reader gives numbers only when every line was read, so a stat missing from a check is truly not shown | Spec 2; criterion 2; plan, step 1: each line covered in turn |
| 6 | **Blocks.** A check is stored with several visits, for sale and sold | Accepted: one piece over all visits; sold wins, dated by the first visit that saw it; an end counts everywhere | Spec 3; criterion 8; plan, steps 2 and 3 |
| 7 | An older check counts though a newer visit no longer shows the piece | Accepted: the shop's newest visit that had the item decides, before the group; with a slot known, the slot | Spec 3; criterion 8; plan, step 2. The risk "a price a shop has changed since" is gone |
| 8 | The verdict's fallback mixes checked and unchecked prices | Accepted: it says "from checked and unchecked listings" | Spec 7; criterion 11 |
| 9 | "9 rows, 4 checked" is not defined | Accepted: `5 pieces, 3 shops`; rows not checked are counted apart | Spec 8; criterion 12 |
| 10 | 1a and 1b merged apart | Narrowed: built apart, merged one right after the other | Spec, after section 9; plan, head |
| 11 | Tests on made-up prices alone | Accepted: criteria 5, 7 and 8 write visits with the real store | Plan, steps 2 and 3 |

## The owner's newer words: a piece is known by its slot

- **Gone:** `1 of 2 checked`, `2 of 2 checked`, and every rule for alike rows. Each row has its own check and its own group.
- **The page:** what is set in "Shop open now" is kept by the row's slot, no longer by item and price, or two alike rows would share it.
- **The labels** as the newest code draws them (51706609): the hovered row keeps its own, and the cost to make stands right of the description. It begins 36 pixels below the mouse, so it never lies on the hovered row's labels.

## A sold row that is hovered again

The hover item leaves it to this rule to count it once, by the same item, price and bundle in that shop. **The stats were added to that:** by the owner's words two alike pieces with other stats are two pieces, and without
the stats the second one hovered in a later visit would be lost. With the same stats the shop's price is the same either way.

## Not done

- **The page's sizes were not measured again.** The new words in the list are as long as the old. The plan's tests count the finished page.
- **Codex's separate finding,** a hover given to the wrong one of alike rows, belongs to the hover item.
