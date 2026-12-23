# Review round 4 of the spec: the last two reviews (23 December 2026)

A skeptical reviewer and Codex read the spec and plan of a14c9453. No further review is planned before the code. "R" is the reviewer, "C" is Codex; sections are the spec's as they are numbered now.

| From | Finding | Decision | Change |
|---|---|---|---|
| R1 | **Blocks.** With 7 days no group ever fills: the owner's 79 checks in 15 shops give 60 groups, one of them in two shops, none in three | 30 days for equipment that needs a hover, on game and page, and each value says how old its newest price is. Every other item keeps its days | Sections 3, 5, 6, 7; criteria 5 and 8 |
| R2 | Scrolled pieces with other attack look alike on the game | The name is the primary totals and what is left: `71 attack, 0 left`. Only the clean, average piece has words of its own | Section 6 |
| R3 | Two open questions hold up the work | The owner's list as they gave it, without Accuracy on gloves and Evasion on shoes. Every item opens on its clean, average piece. Neither waits for an answer | Sections 2 and 7 |
| R4 | Part 1a need not wait for 1b | Right: it can be merged by itself | After section 8; plan, head |
| R5 | Leftover second rules | Cosmetic pieces keep their last own price. "Seen sold", "Seen listed" and both averages go for equipment in 1b | Sections 7 and 8 |
| R6 | Texts | `clean, average: listed 15,000`; on the page `none checked: hover one` | Sections 6 and 7 |
| R, cuts | Part 2, the verdict and `leafpeek price` | Taken out, an item of its own. "Or change one number" stays | Old section 7, criterion 11 and plan step 6 are gone |
| C1 | **Blocks.** The guard against a check wrongly taken over misses sales older than the look-back | Mended where it goes wrong: what a later visit has as sold is never given to a row for sale. The guard falls away | Section 4; plan, step 1 |
| C2 | Label and value can come from two groups, since the cache knows no group | One check and one group for each row, found once for each drawing | Criterion 6; plan, step 5 |
| C3 | A place on the screen is no lasting slot | What is set is kept by the item's name; in "Shop open now" by the slot's number, or the place until that is known, and it goes along | Section 7; plan, step 6 |
| C4 | Transitions without a test | Tests without a write in between | Criterion 6; plan, step 5 |

## Worked out while writing it down

- **The wrong take-over is no rare case.** Round 3 found 3 in 15,179 lines, in large shops. The shortest sequence is a shop of two alike pieces: one sells, is cleared, and another is put up at its price. The visit in between shows more
  change than a third of the rows, so it says nothing of slots, and the older visit gave the sold piece's check to the new one.
- **The short form of a name** was `2 stats differ` or `0 of 7 left`, which would make two groups look alike again (R2). It is now the totals that are not the standard ones, and what is left.
- **The age** is the first thing to give way beside a row. In the own shop two values with an age each do not fit at text size 1, so there the page alone has it. Few prices beside a row have none for the same reason.
- **The list's column "7 days"** keeps what its title says, with the checked pieces of these 7 days. All else beside a value of equipment covers 30.
