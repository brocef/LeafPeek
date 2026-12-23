# Review round 2 of the spec and plan (22 December 2026)

Codex read the corrected spec and plan and found 6 points, one blocking. All 6 were accepted, the first narrowed. "Spec 2" is the spec's section 2.

| # | Finding | Decided | Changed |
|---|---|---|---|
| 1 | "Rows sold" counts what was seen, not rows | Say so in the words: "Seen sold". A noticed sale is one record, however many pieces went. The count stays an estimate | Spec 2 and 6; criterion 8, for a shrinking stack, a bundle and a row listed again; plan, step 2 |
| 2 | `against` is not "the only place" that decides | It decides for ordinary market comparisons. The verdict's making cost and the prices of scrolls stay on rows for sale | Spec 4 and 7; criteria 5 (all four pairs, on the game and the page) and 9; plan, steps 2 to 5 |
| 3 | No fallback where a description covers one of the two lines | One line wherever the two do not both fit, at any text size | Spec 5; criterion 12; plan, step 4 |
| 4 | "No table or column added" cannot hold for the oldest database | "No additional change for this item" | Criterion 10; plan, step 7: one test from the schema just before, one from the oldest |
| 5 | **Blocks.** Step 4 tests what step 5 builds | Criterion 11 is split; the calls of `Store.listings` and `Store.sales` are counted | Criterion 11; plan, steps 4 and 5 |
| 6 | A shop that sold out gets its older price back as "listed" | A fault in the program as it is, corrected in this item: first the newest visit that had the item, sold or not, then its rows for sale | Spec 1; criterion 2; Risks; plan, steps 2 and 8 (release note) and the count for the owner's PC |

## What was measured

- **Finding 6,** on copies of both records, over 7 and over 30 days: 0 of 63 values change or go, and 0 of 569 lowest prices. Only 1 of 127 sellers and 5 of 51 were seen more than once, so this says little.
  A made-up case shows the fault: listed 950 with the older price of a shop that sold out, 1,000 without it. No test of today covers it; with the correction alone all 746 cases pass.
- **Finding 3,** at all 36 heights of the mouse in a row: the three forms of spec 5, with no height left undecided.
- **The tests that change:** 68 of 746 cases on the newest code, the same under each pair of answers (before: 58 of 579, on older code).

## Also changed

- **The labels** follow the newest code: the marks before `market ?`, also beside sold equipment, and the hovered row that keeps its values. No name has both a mark and a market value.
- **"1 of 2 checked" is not built on,** since the owner decided that a piece is known by its slot in the shop.
- **Two points decided after round 1** were not in the spec yet: "Seen listed" and "Average listed" count a row once however many visits saw it, and with "never listed" no percent stands beside `market ?`.
- **To keep the length** the table of the shops needed became a sentence.
