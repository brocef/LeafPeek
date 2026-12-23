# Review round 1 of the spec (22 December 2026)

A skeptical reviewer found 9 points, none blocking. The local model found no defect that holds. All 9 were accepted. "Spec 3" is the spec's section 3.

| # | Finding | Decided | Changed |
|---|---|---|---|
| 1 | "The owner's answer changes this line alone" is not true: texts and 60 more tests change | Two questions, two functions; list what each changes; the tests' helpers make both values | Spec 4; criterion 5; plan, step 1 and "If the owner answers" |
| 2 | An old sold value goes before a fresh listed one | The rule stays, as the owner chose "sold"; the page says how old | Spec 6, `last seen 6 days ago`; Risks |
| 3 | The functions cannot take one group's rows | The calculation takes rows, a thin wrapper reads the store, the page reads each item once | Spec 1; Non-goals, for noticed sales of equipment; plan, steps 2 and 5 |
| 4 | Equipment loses its "~" price, and the owner is not told | Say it, with the counts | Spec 7; QA plan, 3 |
| 5 | The list of tests that change is incomplete | Complete it; the search also finds `"usual"` in quotes | Plan, steps 5 and 6 |
| 6 | A sold row in the own shop loses "listed" below text size 1.32 | The sold value moves to the upper line when the lower one is too short | Spec 5; criterion 6 |
| 7 | The page's counts are not fully defined | Each different sold price once in the average; the count is the larger of sold rows and noticed sales, so it does not fall | Spec 2; criterion 8 |
| 8 | Prices within one shop | Measured both ways; the simpler stays | Spec 1 |
| 9 | Several characters of one seller | They count as several shops, as today | Spec 1 |
| – | Of 29 rows with a sold value 9 read as bad deals, none as good | Say it: the sold value is a low figure by its nature | Spec 3; QA plan, 1 |

## What was measured for the changes

- **Finding 1.** With the helpers changed, the same 58 of 579 cases need a change under each of the four combinations of answers. Before, "never listed" alone made 116 fail, the lean 56.
- **Finding 6.** Both values stay up to text size 1.32 for five pairs of prices from 1,190 to 99.9M, single and in a bundle of 200. Before, a sold bundle at 12,000 and 13,500 lost one at 1.2.
- **Finding 8.** 291 shops' items on both records, 4 at several prices: no shop's price and none of the 23 values differ between the two ways.

## Left out to keep the length

The line of the table on how far a value from 1, 2 or 3 shops is off (9 items, thin evidence), and the ratio of sold to listed (0.94 over 11 items).
