# Spec: a price is read when only its end, "esos", is covered

## Capability changes

- **Changed:** `reading/player-shops`.
- No new taxonomy term. In the Market Analyzer one thing changes: how it knows the game's "To sell" dialog (below).

## Problem

A covered price line was read only when the whole "N for P mesos" was in sight. But the digits end before the "m", so a cover over "esos" hides nothing that matters.

## Goal

A price is read when the text before the cover is "N for P m" with the whole "m". The row is then an ordinary one: no mark, no new column.

## Design

**Why this is proof.** Nothing but "mesos" follows the digits. So all digits are in sight once the "m" is, just as with a whole price.

**The rule** (`_covered_price`, `leafpeek/builtin/player_shop.py`):

1. The text must begin at the game's column, as today.
2. It must be "N for P m", with commas where they belong. "e", "es", "eso" or "esos" may follow.
3. The letter that the cover cuts reads as nothing. So the ink is also read without it, up to the last empty column.

**When the "m" is whole.** It is known by all its pixels, and it has no empty column inside it.

| Beside the "m" | What happens |
|---|---|
| The hand, with its black outline | The one column in the ink's colour is left out first, as today. The rest must show the whole "m". |
| A description, without an outline | The "m" can touch it. |
| A strip of the row's own colour, which cannot be seen | It cuts the "m" to something like an "r" or "n", which is not read. |
| The outline in the place of the "m"'s last stroke | Can read as an "m". That is right: the rest of the "m" is in sight, and with it all digits. |

A strip of the row's own colour alone, with no other cover beside it, may hide "esos" too. The price is then read by the same proof.

**What is said of rows that stay unread** does not change. A price with its end covered still counts as a covered line when `PlayerShop.covered` is asked whether something lies over the row.

**What is said of rows that now read** (added after the review of the code). The Market Analyzer draws no labels in the own shop while three or more rows are covered, since the "To sell" dialog lies there. A row that now reads has nothing in `covered`, so fewer counted.

- A new list, `PlayerShop.price_end_covered`, says True for a row that was read though something certainly lies over the end of its price. The Market Analyzer counts the True of both lists.
- `covered` keeps its meaning: it speaks only of rows that did not read. A plugin that takes True there for "not read" stays right.
- Where the whole "mesos" is in sight and the cover only touches it, nothing of the price is covered, and the list says False.

Bundles need nothing more, as N stands first. A sold row has its own colours and the same rule. A cover in front of the price leaves it unread, as nothing right of a cover is read.

## Not built

- **Names from their first letters.** The 86 drawable names of the table update of 14 December (fe47613e) were read against the table before it. 6 got another item's name with 12 or more letters in sight, one still with 22: "Red Christmas Recharger Chair Exchange Coupon" became the Chair. "Nothing in the visit contradicts it" is no evidence, since the same picture gives the same mistake. The gain would be 32 of 672 places in Chrome's visits, and none on the Mac.
- **Letters through the see-through box.** 17 new rows in 80 visits. Dark badges and the picture's shadow hide digits, and 0, 6, 8 and 9 differ by 5 pixels, with no table to catch a wrong price.

**For whoever takes names up again:**

- Some apostrophes are drawn one column wider (`_curly` in `gain_messages.py`; 266 names), so both forms must be drawn.
- "Counts in prices, never in sales" does not fit `sold_from`.
- An open description that names the item would be proof.
- The first draft of this spec, with all its measurements, is in commit 28433eca.

## Acceptance criteria

1. **Nothing changes that reads today:** over all stored pictures with a player's shop, every row that read before reads the same.
2. **New rows are right:** none differs from the same place of the same shop read whole in another picture.
3. **Made-up prices:** at least 20,000 under covers at every column, with both letter sets, exact and as a browser sends them: no wrong price.
4. **Named cases,** each with a test: a cut "m"; a strip of the row's own colour; a cover's own ink beside the "m"; wrong commas; a cover in front; a bundle; a sold row.
5. **Time:** a row that is not covered costs nothing more.
6. **The "To sell" dialog** is known in the same stored pictures as before, and `covered` says the same of every row that stays unread.

## Risks

- **An old limit stays:** a strip of the row's own colour over the left side of an 8 can make a 3 of it, with or without this rule.
- **A cover with text of its own** in the row's exact colours, showing an "m" at the right place, would be taken for the price's. Made up, it gave 3 wrong prices in 59,240, as many as before this change. No window known has these colours.
