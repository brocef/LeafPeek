# Implement round 5 (26 December 2026)

Branch `open-store-button`. The last review found round 4 ready, with a few small things. They are done here, and `next-0.2.0` (56401ef8) is merged in: the minimap's title beside the wreath, hovers below a row that does not read, and a seller's name that fills its box.

## Done

1. **Two LeafPeeks on one database** counted a sale of the first record after the opening twice, new in round 4. Now such a record leaves out what another LeafPeek's record of the same opening has already (`Store._not_counted_yet`):
   - **The same opening** is one of the same seller and world that began within 5 seconds, in a record that this LeafPeek did not write itself. So one LeafPeek alone never leaves anything out.
   - **Only the difference is left out,** item by item and price by price. The two records together have what the one that saw more did, whichever writes first. When one LeafPeek is closed, the other one's later sales still count.
   - **It is one step of the database:** it is asked after the record itself was written and before the write is final, when no other program can write. No table is changed.
2. **Two tests** for lines that could be undone without a failing test: a row of the list that never was read, and the thumb's place, which tells the second of four pages from the middle one of three.
3. **The release note** says that a sale can be missed, or now and then made up, where stacks of one item at one price lie on two pages.
4. **False sales between the parts of an open shop:** `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not` covers them. The reviewer's numbers were added there.

## The merge

- `PlayerShop` has both new fields, `text_in_view` and then `own_open`. The documents have the statements of both sides.
- **No clash in meaning was found.** Each place where the branches meet has a test now:
  - **Hovers in the own shop:** 1,920 made-up hovers, while the shop is stocked, opened in the middle of the hover, and open. Reasons and checks were the same as in a shop whose button is not known.
  - **An item held over the list** while the shop is stocked and opened, read by the real reader: no sale, and a bundle sold afterwards counts once.
  - **A seller's name of 12 wide letters** reads together with the button.

## Known, and left as it is

- The false sales between the parts of an open shop (4 above).
- Two LeafPeeks on one database can still count a sale twice where only one of them is sure of every count of the list. The spec has it under Risks.
- With two LeafPeeks a later record of an open shop is compared with the last finished one, which can be the other LeafPeek's of the same moment. Then a sale is missed: 3 in the 150 evenings. The rule is main's.
- All else under Risks in the spec.

## Test results

- **The near tests of all four branches,** of the Market Analyzer, the shops, the minimap, reports and `tests/test_reader_in_browser.py`: 6,520 passed, 37 skipped. In the browser file one test was skipped because the web library is not built in this worktree, and one because it is for Windows; the others ran.
- **The new tests fail without what they test:** five of the nine for two LeafPeeks (the other four say what must not be left out), and each of the two for the list.
- **Evenings with two LeafPeeks on one database,** 150 of each kind, 50,496 items sold in each. The share found is low because these evenings are made to be hard:

| | Main | Round 4 | Now |
|---|---|---|---|
| Both watch from the start: evenings with a false sale, items made up | 70, 4,345 | 117, 11,280 | 0, 0 |
| The second one starts during the stocking | 75, 5,140 | 117, 11,084 | 0, 0 |

- **What two find against one alone,** in the first 150 evenings: the same, but for three sales, which are missed in round 4 too. See "Known".
- `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Not verified

The full run on both computers, criterion 19 on the Windows computer, and a real opening and a real sale with this code.
