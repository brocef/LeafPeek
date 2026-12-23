# Review round 4 of the spec (22 December 2026)

The owner: "We should not require hovers for any items that were hovered in the prior visit", but sales since must still be noticed. The spec let a sold row take over only a sold row's
check. Part 2 alone changes (spec 4 and 5, criterion 13; plan, steps 6 and 7).

| Question | Decided |
|---|---|
| When does a sold row take a check over? | By counting the rows of that item, price and bundle: all for sale have sold and none came or went, or all were checked with the same numbers |
| One of two sold, numbers differ or one unchecked | Both say `hover to check`. **This falls short of the owner's words:** nothing shows which one sold |
| An alike piece put up in a sold one's place | The same: either of them may be the sold one |
| An alike row sold long ago scrolls into sight | It has the check until the piece itself is read too; then there is a row more, and the check goes without an end |
| Is it the same shop after a sale? | Yes: the list is compared by names, and sold rows keep theirs. Title, seller and map are as before |
| How often does one piece count? | Once: item, price, bundle and the time of the hover tell it, in however many visits |

**Not asked for: "both lists seen whole".** A list of more than six rows never says it was. In the model it would lower the wrong checks from 13 to 7 (common alike rows: 68 to 43), and ask for 1 or 2
more of 100 sold pieces.

## The model

5,000 made-up shops of 1 to 16 rows, four visits each. In between up to three changes: a sale, a piece taken out or put up, an alike one put up beside a sold one, sold rows cleared, a new price. In
3 of 10 visits only a part of a long list is seen. A check is wrong when no piece with its numbers stands there, for sale or sold as the check says.

| Alike rows | Rule | Sold pieces hovered before: no new hover | Those for sale | Taken over as newly sold, wrong | Others, wrong |
|---|---|---|---|---|---|
| rare | before | 22,668 of 33,440 | 53,059 of 54,563 | none taken over | 188 of 76,049 |
| rare | now | 31,524 of 32,732 | 53,148 of 54,892 | 13 of 7,309 | 92 of 77,565 |
| common | before | 19,056 of 32,034 | 42,612 of 50,325 | none taken over | 1,800 of 65,036 |
| common | now | 24,492 of 32,099 | 38,606 of 50,236 | 68 of 3,609 | 585 of 60,764 |

**The price:** where alike rows are common, more pieces for sale are asked for again than before, since a count that does not fit gives no check. Where shops only sell, lists are seen whole and alike rows are counted exactly, no check is wrong (20,532 newly sold). The wrong ones come from pieces swapped, rows not seen, and alike rows far apart.

## The records on this Mac

- **Alike rows** of equipment that needs a hover, in copies of the records: at most 11 of 226 cases (own capture) and 28 of 401 (browser), a case being one item, price and bundle in one visit.
- **Sales between two visits: none.** Of 29 such cases looked for in a later visit of the same shop, 18 were seen again, all as before. So the rule is tried on made-up shops only.

**Cut from the spec:** what became of the other 55 recorded hovers (25 rows not read in time, 18 near two rows, 11 at the edge, 1 without numbers), and how many of 33 and 9 were sold (8 and 3), and how faded rows read: above an open description
86 of 97 (for sale 316 of 366), in the first picture after it 77 of 78 (312 of 321). The counts come from `later4.py` and `alike.py` in the author's scratch folder.
