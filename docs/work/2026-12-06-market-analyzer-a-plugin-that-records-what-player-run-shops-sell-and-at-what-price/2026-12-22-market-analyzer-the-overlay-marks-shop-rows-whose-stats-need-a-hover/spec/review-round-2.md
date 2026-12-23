# Review round 2 of the spec (22 December 2026)

A second skeptical reviewer found 8 points, 1 of them blocking. All were accepted; the first was narrowed. "Spec 3" is the spec's section 3.

| # | Finding | Decided | Changed |
|---|---|---|---|
| 1 | Hovering up the list, only the last hover counts; down it, 21 to 24 % at 3 seconds a row with a maker's line | For a row read before and read alike again, the 3 seconds count from the last picture with a description of the list | Spec 3, rule 5 and the table; criterion 6; the plan's test table |
| 2 | "Not whole" would forget everything in every list of more than six rows | It forgets only in a list once seen whole | Spec 3; plan, step 2; criterion 6 also with a list of eight |
| 3 | A replaced check: gone or kept? | It gets an end and stays stored | Spec 4 and 5; the plan's test table |
| 4 | An ended check does not say which of several alike rows it was | Say it, for the later pricing | Spec 5 |
| 5 | Alike rows more than six places apart count as one | Name it | Spec, risks |
| 6 | A row sold long ago ends a good check | Said as it is: `Checks` holds counts, not places. Guessing the other way would keep the check of a sold piece | Spec 4's table; plan, step 2 |
| 7 | A change under the description can still give a wrong tie | Both seeds' counts | Spec, risks; the figure in round 1 |
| 8 | An end in a later part of the own shop's visit is missing in the earlier part | A check is known by its key and the time it was read; an end in any visit counts | Spec 4; criterion 13; plan, steps 6 and 7 |

## What was narrowed in finding 1

The reviewer's words were "any description over the list". A model of the rule, asked with the real `verdict.pair`, showed a new wrong check with that:

- **The case:** a window lies over rows 3 to 6, and its piece over row 3 has that row's name. The player goes on to hover other pieces of the window for some seconds and closes it.
  Before, the 3 seconds had run out. With "any description" the window's piece is tied to row 3.
- **So only a description of the list counts:** no unread row well above it, and the name of a row known at its place.
- **What remains:** rows of the list hovered meanwhile also prolong the wait. The spec's risk of a window names it.

## The counts

| | Before | Now |
|---|---|---|
| Made-up lists, wrong ties, first seed | 70 of 107,163 | 70 of 110,812 |
| The same, second seed | 94 of 107,805 | 94 of 111,485 |
| Recorded hovers, one good picture; two | 25 of 79; 6 of 19 | 25 of 79; 6 of 19 |
| Six rows hovered upward, 3 seconds each: checks | 1 | 6 |
| Made-up play with windows, two seeds: checks from a window's piece | 152 and 129 | 190 and 180 ("any description": 264 and 248) |

- **The recorded hovers** gain nothing: in them no tie waited for more than 2 pictures, so the short wait was enough.
- **The made-up play** has three item names only and opens a window in 1 of 10 steps, so its window counts compare the rules and say nothing about how often it happens.
- **No wrong check** came from the next shop, a list that scrolls while a row waits, or a price lowered while covered on a row read before. The longer wait adds a wrong one only where
  a price changed and changed back while the row was covered.

The counts come from `rule.py`, `rule_lists.py` and `extra.py`, beside the author's other programs in the scratch folder, not in the repository.
