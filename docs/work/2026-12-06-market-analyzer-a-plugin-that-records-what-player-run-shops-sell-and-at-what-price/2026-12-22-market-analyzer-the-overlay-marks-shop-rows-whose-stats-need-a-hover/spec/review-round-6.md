# Review round 6 of the spec (23 December 2026)

Two reviews of round 5's later visits: Codex (four findings that block, three to fix) and a skeptical reviewer (one that blocks, five to fix, two minor). All accepted.

**The common change: keep what was seen, never what was concluded.** Round 5 stored with each visit what it had worked out, and the next visit built on that. Now each visit stores only what its own slots showed and what
was hovered in it. A check is looked for in the visit in which it was hovered, that visit is compared directly with now, and the visits in between can only speak against it.

| From | Finding | Change |
|---|---|---|
| Codex 1 | A removal seen on page 1 only is lost for the third visit | The common change; criterion 17 |
| Codex 2 | A row that did not read loses its check | The same. A slot in sight and not read is stored empty, and says nothing |
| Codex 3 | A guessed last page becomes certain | A number found by trying is never stored as certain, and of two equally good places none is taken |
| Codex 4 | "Sold in the last 7 days" has no time of the sale | The first visit that saw the piece sold. One entry for each piece, put together before the cut at 7 days |
| Codex 5 | Two checks of one picture share their time in the records of 22 December | The stats belong to a piece's name too |
| Codex 6 | An older LeafPeek's visit with another price is skipped | Its listings can speak against a check |
| Codex 7 | Missing tests | In the plan, with the number of sold lines drawn |
| Reviewer 1 | `A B C D E F`, then `A C D E F B`: the new B gets the old one's check | "The only one of its kind" is asked only without a slot, or past the third |
| Reviewer 2 | New hovers are not used as evidence | Two hovers with other numbers in one place are a change. A check taken over wrongly is dropped, not ended |
| Reviewer 3 | A sold row hovered again counts as a second sale | Said in spec 6. The pricing rule leaves it out when the stats are the same too; an alike piece with other stats counts |
| Reviewer 4 | An ended check comes back | The visit's own checks are left out, ended ones too |
| Reviewer 5 | A title misread in the first picture | The earlier visits are asked for again when title or map changes |
| Reviewer 6, 7 | Measured too late; criteria that pass with nothing built | Step 2 of the plan; each row that asks is tried beside the same shop without the condition |
| Reviewer 8 | New rows may not stand last | In the risks, with its number, and in the QA plan |

**No longer needed, and taken out:** slots not seen that are carried on; an end for a check taken over; the search for an end in every visit of the seller; the test whether the comparison puts a piece in a slot not seen.

## The model
As in round 5: 2,000 made-up shops a line, four visits each, the same seed. Two kinds of change are new: 1 in 5 changes swaps a piece for one alike, put up last, or puts a new row between the others. Each cell: rows
hovered before that ask again; checks that went to a piece with other numbers.

| Alike rows | Between the visits | Round 5 | **Round 6, as reviewed** |
|---|---|---|---|
| rare | only sales | 0 of 33,939; 0 of 33,939 | **5 of 34,036; 0 of 34,031** |
| rare | all changes | 757 of 32,968; 9 of 32,223 | **839 of 32,561; 7 of 31,727** |
| rare | and set up anew | 1,359 of 30,644; 46 of 29,332 | **1,258 of 30,003; 34 of 28,785** |
| rare | and one swapped for one alike | 871 of 31,222; 1,244 of 31,889 | **799 of 31,322; 399 of 31,034** |
| rare | and new rows between | 1,711 of 33,221; 22 of 31,525 | **2,047 of 33,275; 27 of 31,252** |
| common | only sales | 9 of 34,291; 0 of 34,282 | **6 of 34,780; 1 of 34,774** |
| common | all changes | 1,425 of 32,470; 41 of 31,082 | **1,685 of 32,434; 43 of 30,785** |
| common | and set up anew | 6,014 of 29,554; 203 of 23,696 | **5,874 of 30,187; 179 of 24,461** |
| common | and one swapped for one alike | 1,853 of 31,377; 620 of 30,282 | **2,095 of 31,363; 383 of 29,721** |
| common | and new rows between | 5,874 of 33,239; 347 of 27,643 | **6,248 of 33,360; 315 of 27,378** |
| every row | only sales | 17 of 34,227; 4 of 34,215 | **20 of 34,709; 0 of 34,689** |
| every row | all changes | 3,975 of 32,565; 337 of 28,790 | **4,369 of 32,400; 488 of 28,352** |
| every row | and set up anew | 6,616 of 29,961; 2,448 of 24,516 | **6,991 of 30,302; 2,518 of 24,602** |
| every row | and one swapped for one alike | 5,916 of 30,384; 2,108 of 25,989 | **6,835 of 31,100; 2,237 of 25,856** |
| every row | and new rows between | 6,105 of 33,339; 3,013 of 29,376 | **6,597 of 32,756; 2,891 of 28,211** |

- **Better:** a piece swapped for one alike, where alike rows are rare: 399 wrong checks in place of 1,244. Of these, 177 are swaps of the last row, which no list shows. Most of the other 222 are in shops of which so few
  rows are known that one swap is more than a third: they count as set up anew. Giving no check there leaves 35, but 2,037 rows ask in place of 869.
- **A little worse:** all changes, where alike rows are common or every row is alike. Over seven seeds about 1.8 in 100 checks are wrong in place of 1.5 where every row is alike (469 to 559 a run, before 337 to 527), and
  about 12 in 100 more rows ask than before. Two reasons: nothing worked out is kept, and a doubt in a visit between closes a row. A piece taken out and one alike put up, each between other visits, look like no change
  when the first visit is compared directly with now.
- **Conclusions kept from visit to visit,** tried with the new rule, every row alike: fewer rows ask (3,330 against 4,369), as many are wrong (500 against 488), and more in shops set up anew (3,097 against 2,518). They
  also bring back the first three findings.
- **A doubt that does not close the row:** 812 wrong in place of 518 where every row is alike (seed 11).
- **New hovers as evidence** change nothing that can be measured here: a player in the model hovers only rows that ask. They stay for the case the reviewer showed: of 12 alike rows with the fifth taken out, one hover
  settles the six rows below it.
- **Left out at first:** a rule that a row put up after the end of the list in between is a new piece. Four visits showed no clear difference; thirty did (below).

## After the round: a check lasts as long as the shop keeps being visited
The first answer looked at the newest 20 visits of the last 7 days, so a check ended 7 days after its hover. That broke the owner's words, "no hover needed for what was hovered in the prior visit". Decided: the shop's visits
count back from now while no two neighbouring ones lie more than 7 days apart.

- **No limit on the number of visits.** The comparison was made cheaper instead, with the same answers in 30,000 random lists: its table is only as wide as the rows taken out, it stops once more than a third has changed, and
  a visit without a hover that shows the same as a newer one is passed over.
- **A longer life needs one rule more.** Over 30 visits the first answer gave ever more pieces the check of one alike that was long gone. A visit that saw the end of its list, or all of it, without the row now closes the row.
  That alone took away 21 to 87 of 100 wrong checks. It needs no column: a last page of fewer than six rows is an end; a full one is not known to be, and says nothing.
- **A page that would need more than a third changed** is no longer a possible place for a last page at `7?`.
- **Tried and left out:** that a guessed last page never closes a row. Fewer rows asked, and where every row is alike at least twice as many checks were wrong, but for shops set up anew.

Of 100 rows hovered before, those that ask again; of 100 checks taken over, the wrong ones. 2,000 shops over 4 visits and 300 over 30, the same seed:

| Alike rows | Between the visits | 4 visits: first answer | **now** | 30 visits: first answer | **now** |
|---|---|---|---|---|---|
| rare | only sales | 0.0; 0.00 | **0.0; 0.00** | 5.5; 1.76 | **2.9; 0.30** |
| common | only sales | 0.0; 0.00 | **0.0; 0.00** | 7.1; 2.24 | **4.6; 0.64** |
| every row | only sales | 0.1; 0.00 | **0.0; 0.01** | 13.7; 1.09 | **11.8; 0.10** |
| rare | all changes | 2.6; 0.02 | **2.8; 0.01** | 6.4; 1.11 | **5.1; 0.42** |
| common | all changes | 5.2; 0.14 | **4.8; 0.19** | 9.4; 2.04 | **6.9; 0.95** |
| every row | all changes | 13.5; 1.72 | **12.9; 1.53** | 18.9; 6.07 | **16.9; 4.19** |
| every row | and set up anew | 23.1; 10.23 | **23.7; 11.16** | 25.3; 22.78 | **24.2; 19.07** |
| rare | and one swapped for one alike | 2.6; 1.29 | **3.1; 1.07** | 6.7; 6.24 | **5.5; 4.76** |
| common | and new rows between | 18.7; 1.15 | **18.1; 1.59** | 20.9; 3.44 | **18.6; 3.32** |

"Only sales" over 30 visits is not only sales: a shop that has sold out puts up new pieces in the model.

**What still ends a check** of an unchanged piece: more than 7 days without a visit; another title or map; a doubt among alike rows; and more than a third of the list changed since the hover, unless the piece is the only one
alike. The last one is what is left of the difference to the owner's words. Keeping conclusions from visit to visit would lower it, but beside the first answer it made about twice as many checks wrong over 30 visits where alike rows are common.

**What looking back costs,** on a made-up database of 36,500 other visits, on this Mac; the pictures at the worst of four rates of change, from none to a piece in each visit:

| The shop | Its visits read, once | A picture with new rows |
|---|---|---|
| 20 rows, 5 times a day for 30 days | 4 ms | 4 ms |
| 96 rows, the same | 13 ms | 171 ms |
| 20 rows, 50 times a day | 42 ms | 10 ms |

The records have 20 rows and 8 visits of one seller in 7 days at most. Without an index of `checks` by visit each visit takes 5 ms to read.

**Not settled:** how often shops are set up anew in another order (asked of the owner). The numbers come from `later6.py`, `later8.py`, `later9.py`, `run9.py`, `cost6.py` and `cost9.py` in the author's scratch folder.
