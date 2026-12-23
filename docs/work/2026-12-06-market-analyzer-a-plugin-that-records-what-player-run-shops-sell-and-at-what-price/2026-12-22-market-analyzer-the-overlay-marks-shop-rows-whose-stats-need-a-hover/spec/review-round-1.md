# Review round 1 of the spec (22 December 2026)

A skeptical reviewer found 11 points, 2 of them blocking. The local model found no defect. All were accepted. "Spec 3" is the spec's section 3.

| # | Finding | Decided | Changed |
|---|---|---|---|
| 1 | The memory of rows can tie a wrong price: a list that grew, the next shop, a window over the list | The memory belongs to one seller and title, goes when the bar says "not whole", and no tie is made when a row well above is unread | Spec 3, rules 5 and 6; criterion 7 |
| 2 | Checks are deleted for listings that stay recorded | "Ended" stops the check from then on; what is stored stays with its visit | Spec 4 and 5, a column for the end; criterion 9 |
| 3 | Too few hovers count | A tie that lacks only the reading of its row waits for it | Spec 3, rule 5: at most 3 seconds; the words about live pictures are gone |
| 4 | The hint sends the mouse to the middle of the row, where a check can fail | "move up or down within the row" | Spec 3, the hint; a third hint while a tie waits |
| 5 | The panel says "its stats were not read" beside numbers that were | Panel and check must not contradict each other | Spec 3, last point; criterion 11 |
| 6 | Hero's Gladius can never be checked | The tie asks `needs_hover` | Spec 3, rule 3; criterion 2 |
| 7 | Thin evidence for part 2 | Give the counts as found | Spec 4, the last paragraph |
| 8 | "Half the items" says nothing for one or two items | The title must be read in both visits | Spec 4; criterion 13 |
| 9 | Two shops of one seller | The newest visit that matches | Spec 4; criterion 13 |
| 10 | Within 60 seconds a new title does not ask again | Say it as it is | Spec 4's table |
| 11 | No criterion for a refused write; an older LeafPeek only by hand | A criterion; the command is written down | Criterion 12; the plan's verification |
| – | A smaller first part | The page goes to part 2 | Spec 2; the plan's parts |

## The further condition for a list that changes while it is covered

**Chosen:** a row read only before the hover never makes a check. It must be read in the hover's own pictures, or again within 3 seconds after them.

- **Wrong ties** in the made-up lists fall from 311 of 116,931 to 70 of 107,163. In 58 of the 70 the numbers do belong to the row's piece, whose price changed.
- **The cost:** 25 of the 79 recorded hovers count, not 33; with two pictures 6 of 19, not 8.
- **Tried and left out:** how old the reading is, how many other rows are read, and whether the bar is read. At best each left 1 wrong tie in about 400 to 600; the chosen condition leaves 1 in about 1,150 to 1,500 (two seeds).
- **Refusing a row never read before the hover** would leave 1 wrong tie of 72,677 and cost 2 more hovers. It would undo decision 3, so it was not taken.

**A window over the hovered row and those below:** no check while it stays. If it goes within the 3 seconds, one case remains, named in the risks.

The counts come from `held.py`, `heldreal.py`, `ages.py`, `kinds.py` and `chosen.py`, beside the author's programs in the scratch folder, not in the repository.
