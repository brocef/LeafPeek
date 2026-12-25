# Implement, round 1

Branch `checked-before`, worktree `.claude/worktrees/agent-a7b864d7e183c38e0`. Not merged. It answers no rejection.

## What was done

1. **Step 1** (655b1ce2): `Places.one_row`, `Places.unread_slot`, `Checks.one_named` and `later.seen_then`. Nothing used them yet.
2. **Step 2** (865d5e92): `This row is checked already` and `Checked on an earlier visit`, on the overlay and the page. LeafPeek's own line gives way there.
3. **Step 3** (11028a75): `This item needs no check.`, on the page.
4. **Step 4** (6ca31acb): the documents and the capability.

## Tests

`tools/test.py` on 6ca31acb: 15,723 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed.
Lines of the new code were broken one at a time, to see that a test fails. Those that no test noticed got one, or were taken out.

## What the spec and plan had wrong

- **A part that does not read during the hover that made the check.** The spec gave the overlay no line there, so LeafPeek's own line would have said that the part does not read. The overlay now says `Kept for this row`, only then.
- **A shop opened again within a minute** goes on with its visit, so no earlier visit has the check. The slot's own check is asked there (section 2a).
- **One more old test changed** than the plan named: `test_a_kept_piece_does_without_its_name`.
- **Stone Golem Hat** is in no item table, so it gets no sentence about needing no check.

## Known limits

- With two rows in question, a row not read in this visit still asks for a mouse move, also where the other row is read and is another item. The rule asks for one single row.
- With the scroll bar hidden, such a row asks as before.

## Not tried

The game itself, Windows, and pictures from a browser.

## Records changed

The capability `plugins/market-analyzer`, its description and gaps. No term of the taxonomy.
