# Review round 3 of the spec: matched to the built code (23 December 2026)

The hover item's later visits and page and the two values were built after round 2. Spec and plan were compared with the code at b511dda4. The groups, the primary stats, the page and the parts 1a, 1b and 2 stay.

| What the plan had | Now | Why |
|---|---|---|
| `Store.checked`, points 1, 2 and 4: a rule of its own for sold pieces | `Store.sold`, as it is | It does all of it: one piece over all visits, ended checks, a sold row hovered again, the first visit's date, then the look-back. It also tells enhancements left and a shop set up anew apart |
| Point 3: what is for sale, by the slot of each check | The lines of "Listed now": the shop's newest visit that had the item | Below. This takes back findings 6 and 7 of round 2 as far as they speak of slots |
| Handing `listed_from` rows with a changed visit number | The newest visit first, then the group | Then `sold_from` and `listed_from` work unchanged |
| "Not checked": the newest visit's rows, for sale and sold | The lines of the two tables without a group | So the groups and "Not checked" together are the item's pieces |
| Six steps to shorten the page | The three that are built, and two new ones | Measured again: 16,189, 16,713 and 15,889 letters, each within 18,000 |
| A group is named until there is a percent | Until it has a value | A sold row never gets a percent |
| Tests that change on the game: those with a cosmetic piece | Three that read a checked row; those with a cosmetic piece are on the page | Tried with the change patched in |

## What is for sale: the rule by slot against the page's

**A sequence.** `A` to `L` on two pages, G checked in slot 7. A is taken out, so G stands in slot 6. The next visit opens page 1 only, and G is hovered there. Nobody saw slot 7, so by slots the old check still counts, beside the new one.

**Played through the plugin:** 1,800 made-up shops of six kinds, each piece with stats of its own, counted after each of six visits, about 56,000 lines for sale.

| | The page's rule | By slot |
|---|---|---|
| A piece twice for sale | 82 | 1,579 |
| Gone, and still for sale | 220 | 3,163 |
| For sale and sold | 44 | 285 |
| Checked and for sale, but missing: on a page not opened | 2,832 | 1,805 |
| the same, in sight, since the row asks for a hover again | 3,677 | 3,367 |

What the page's rule still has wrong comes from checks that a later visit gave to an alike row. A piece on a page not opened comes back with that page, with no new hover.

## Checked
- **In 800 shops of four of these kinds,** after the last visit, there were as many lines for sale as rows for sale in sight, 3,405, and no stored check stood on two of them.
- **3 checks of 15,179** were for sale and sold in shops that also changed while open: an older visit gave its check to an alike row though a visit in between had it sold. Plan, step 2 gives such a line without its check.
- **Prices by group** from `Store.sold` and these lines, with no code of the plugin changed: four shops list; one then has other stats only; three sell with no new hover, and are seen sold again: 315,000 listed by 4 shops,
  320,000 by 3, then 320,000 sold in 3 shops with the first date, and none after the look-back.

## No longer as decided
- A checked piece on a page that the newest visit did not open is not listed until that page is seen, as for every item.
- **The item list costs more:** `Store.sold` reads all visits of the sellers. Plan, steps 2 and 5 have the times.
