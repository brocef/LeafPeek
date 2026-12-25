---
verdict: rejected
judges: 1
---

# Review round 1

A reviewer agent that did not write the code read 1196259b to 3ae05487 and found the four faults below. Another agent mended them in a184da84.

**Why "rejected":** the faults were in what implement round 1 built. The agent that mended them wrote this round, so it does not accept its own work. A new verdict needs an implement round 2 and somebody else's look at a184da84.

## The findings

Each was first shown by a test that failed.

### 1. A check made while the name did not read counted as another piece's

A later hover that read `(+6)` never got the sentence, since the check had no (+N). **Mended** in `Numbers.agree`.

- The (+N) and the gender are read with the name. Where the name did not read, now or for the check, neither speaks against it.
- "No (+N)" is a (+0), and still differs from a (+6). "No gender" still differs from "M" where both names read.
- The stats and the enhancements left must agree as before.

### 2. The sentence went when the scroll bar began or ceased to read

**Mended** for what is told alone (`Places._turn`, beside `Places._old`).

- The same page and list as before: no page was turned.
- Another page after pictures without the bar: said only where every slot was seen and one row alone can have the name.
- The bar read in both pictures: as before.

`_old` is set and used for the ties as before. In a shop with a page not seen, and with all rows covered, the sentence still goes while the bar does not read. That is rule 6 of the spec, and the capability's gaps have it.

### 3. The overlay's `Kept for this row` came and went

**Mended.** Once a part did not read, the line stays until that hover ends or the check goes. It does not come for `word_unread`, the one code without a short line of LeafPeek's own. A test asks this of every code.

### 4. That line did not say until when, without a database

**Mended.** The page's words have 49 letters and the overlay has room for 47. So the overlay says `Kept until the Market Analyzer stops`.

### Not mended here

`Checks._take`: a hover without a name replaces a fuller check. Another agent has it.

## The criteria

Checked by the agent that made the mends, with `tests/test_market_under_mouse.py` and `tests/test_market_checks.py`.

| Criterion | Result | Evidence new in this round |
|---|---|---|
| 1 to 3 | met | also with a check made without a name |
| 4 | met | the bar goes, comes, and does both, in a shop of one page and of three; and with a page not seen |
| 5, 6, 8, 12, 13, 16 to 18 | met | their tests pass unchanged |
| 7 | met | also over a covered row, with and without stats |
| 9 | met | its test is unchanged |
| 10 | met | also with the bar hidden while the page turned |
| 11 | met | a stat that reads in some pictures only, with the unread parts passed |
| 14 | met | its test is unchanged; and 420 random games left the same database as at 1196259b |
| 15 | met | also the words without a database |

## Other trials

- **Each new line was broken by itself,** 17 in all: a test notices each.
- **2,500 random shops whose pieces are swapped, sold and taken out,** played before and after the mends. The sentence was untrue in the same 24 shops, all with a check carried over to another piece, which the spec's risks name.
  In one of them it now stays two pictures longer. The sentences told rose from 22,143 to 25,060.

## Tests

`tools/test.py` on a184da84: 15,783 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed.
`check-rules leafpeek/` finds nothing.

Not tried: the game itself, Windows, and pictures from a browser.

## Records

The capability `plugins/market-analyzer` and its gaps still say what the code does, and did not change. The spec and `docs/design.md` were corrected.
