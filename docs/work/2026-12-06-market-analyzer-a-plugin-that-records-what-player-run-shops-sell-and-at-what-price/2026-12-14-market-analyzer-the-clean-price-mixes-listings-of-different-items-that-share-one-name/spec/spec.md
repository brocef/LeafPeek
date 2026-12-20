# Spec: no cost to make for a piece of equipment whose name several items share

**Decision (2026-12-19, by the orchestrator): rule a, for all 18 names,** the 11 male and female pairs and Hero's Gladius included.
A wrong price shown as certain is worse than none, and nothing recorded shows that the two versions of a pair cost the same.
Telling the listings apart by picture (b) is not built, leaving it to the other item (c) is not taken, and the store does not change.

## Capability changes

- `plugins/market-analyzer`: the verdict on a scrolled item gives no figure when several items have its name, and says so.
- `tools/price`: the same, also with `--id`.

No taxonomy term changes.

## Problem

A shop row shows a name and no more. `prices.low` (`leafpeek/plugins/market_analyzer/prices.py:69`) takes the clean price from
every shop's newest listing of that name, whichever item it is. `verdict.judge` (`verdict.py:154`) builds the cost to make on it.

All counts were made on 2026-12-19 from this repository's tables and, read-only, the owner's Market Analyzer database.

### How many items

The item table has 115 names that several items share, 65 of them with equipment. For **18 names** the code can reach a clean
price and a verdict today: their slots, standard stats and scrolls are all known. Each gave a figure with invented listings.
The other 47 are Cash Shop equipment only or with a non-equipment item, and have no record in the equipment table.

| Why the name is shared | Names |
|---|---|
| two different pieces of equipment (1) | Blue Moon: earring 1032011, female top 1041078 |
| a male and a female version with the same stats and slots (11) | Red, Blue and Black Cloth Vest; Red, Blue and Black Cloth Pants; Red, Blue and Green Bennis Chainmail; Dark Shadow; Dark Shadow Pants |
| also a piece of Cash Shop equipment (5) | Black Cat Gloves, Blue Headband, Red Headband, Lollipop, Moon Bunny Hat |
| also an Etc item (1) | Hero's Gladius |

**Can players sell them?** The tables do not say what can be traded. The listings show that Cash Shop equipment is sold in
player shops: 43 such names, in 53 listings. Dark Shadow and Dark Shadow Pants were seen too. That the Etc item Hero's Gladius
can be sold is not known.

### Does it happen in the recorded listings

Not yet. The database has 63 visits to 51 sellers' shops, with 457 listing records of 274 names, from 2026-12-08 to 2026-12-14.

- Two of the 18 names are in it, Dark Shadow (221,999) and Dark Shadow Pants (179,999), with one listing each.
- A clean price needs 3 shops, so neither has one.
- With one listing each, nothing can be said about separate groups of prices.
- Only 15 equipment names were seen in 3 or more shops over the whole time, so few items reach a verdict at all so far.

The browser app's own database is empty.

### What the player sees

Invented example: tops at 20,000 and 25,000, earrings at 900,000, 950,000 and 1,000,000. The mouse is on an earring with
Critical Damage +3 at 2,000,000.

| Clean price from | Shown |
|---|---|
| the earrings alone | Cost to make: 9.50M (clean 900k). Asking 2.00M: 79% less than making one |
| all five, as today | Cost to make: 750k (clean 25k). Asking 2.00M: **167% more than making one: a bad deal** |

Nothing says that the figure is mixed. This is also an error in the direction that the design says does not occur: "every known
error in the cost raises it" (`docs/design.md:1876`). Here the cost is too low, and a cheap item is called a bad deal.

- **Overlay and panel:** as above for 17 of the names. For Hero's Gladius the reader gives no category, as the name is in two
  (`player_shop.py:358`), so its row is not taken for equipment (`main.py:262`) and no verdict is drawn.
- **`leafpeek price`:** all 18. It asks for `--id` for Blue Moon only, since only there the stats differ (`price.py:69`). The
  price it then uses is still the mixed one.
- **Web page:** it has no verdict. It shows one usual price, history and list of listings for the name, and does not say that
  several items have it. It only leaves out the ID.
- **The usual price (`prices.usual`)** is taken by name in the same way. Rows known as equipment get no percent label
  (`main.py:304`), so it does not reach the overlay for 17 of the names. A Hero's Gladius row, with no category, can get one.

### What already tells the items apart

- **The description** does, while the mouse is on a row: its type and "(M)" or "(F)" choose the right item's stats and scrolls
  (`verdict.item`, `verdict.py:99`). That concerns one listing at one moment, and it is not kept.
- **The row's picture** is read for its count and its fingerprint (a hash of part of the picture). The fingerprint is used only to
  tell a shortened scroll name's tier (`player_shop.py:349`) and is then dropped. It is not in the reading, the visit or the store.
- **Known pictures** do not help: none of the 105 shipped or the owner's 121 learned pictures is of one of the 18 names. Pictures
  are learned from NPC shops and descriptions, not from player shops (`leafpeek/engine/learning.py:53`).

## Goals

- No cost to make, and no judgement of an asking price, rests on listings that may be of another item.
- The player is told why there is none.

## Non-goals

- Telling the listings of one name apart.
- The usual price and the web page for shared names. See "Found beside this".
- Clean and scrolled listings of one item being mixed. That is
  `2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-so-clean-and-scrolled-listings-can-be-told`.

## Design

### The choices

| | What the player gets | Size (estimated) |
|---|---|---|
| **a. say it, no figure** | a reason instead of a figure, for 18 names | about 10 lines of code in 2 files, and tests |
| a2. say it, beside the figure | a figure that can be wrong many times over, with a warning | about 20 lines in 3 files: overlay, panel and command each need the warning |
| b. tell them apart by the row's picture | a right figure, once 3 shops list that item | about 60 to 100 lines in 5 files, and a change of what the store keeps |
| c. leave it to the hovered-listing item | the wrong figure until that item is built; afterwards right only for listings the mouse was on | none here |

**Why not b.** It needs a new field in the reading and in a visit's rows, and a new column in the store. Old listings stay
without one. A visit counts rows that show the same, so a picture partly under the mouse would make one listing count as two
unless that is handled. A browser's pictures are never exact, so fingerprints do not match there. And no picture of the 18
names is known yet. That is much work for 18 names, none of which has reached a clean price.

**Why not c alone.** That item is a request without a plan, at low priority. It can lift this rule later, for the listings
whose item it has recorded.

### The rule (a)

When more than one item of the game has the equipment's name, in any category and the Cash Shop included, `judge` gives no
figure. The reason is: **"can't be priced, since several items share its name"**.

- It is decided from the item table, in one new function in `leafpeek/tables/items.py`. The equipment table alone would miss
  the six names shared with a Cash Shop or Etc item.
- It counts items, by their game IDs, not entries: an item listed twice in the table, also in two categories, is one item.
- `judge` asks it before it looks up any price or works out any cost, so a shared name takes no more time than before. It answers with the existing `CannotMake`. The overlay (grey line),
  the panel and the command (exit code 1) already show that answer's reason, so none of them changes.
- What is decided earlier stays: a clean item still says nothing, and stats that do not match still say so.
- `--id` does not lift it, since the ID chooses the item and not its listings.

**The male and female versions are included.** Their stats are the same, but a character can wear only one of them, and nothing
recorded shows that they cost the same. One rule for every shared name is also the smallest. The cost of including them is that
11 names lose a figure that may have been nearly right.

The sentence at `docs/design.md:1876` stays true with this rule; the design gains one sentence that says the rule. The two
capability records gain it under their gaps.

### Found beside this

Each needs its own decision:

- The usual price and the web page mix the items of a shared name without saying so. Of the 115 names, 55 are not read as
  equipment, so their rows can get a percent label on the overlay. Some are harmless (Gloves Attack Scroll: Lesser has two IDs
  with one effect). The others were not checked.
- A row of equipment whose name is also in another category (Hero's Gladius) is not known as equipment, so it can get a
  percent label that equipment must not have.

## Acceptance criteria

With listings of the item and of every scroll it needs in 3 shops:

1. `judge` for Blue Moon as an earring with something scrolled gives `CannotMake` with the reason above. Today it gives a figure.
2. The same holds for every record of the 18 names. The test takes the names from the tables, and checks that there are some of
   each of the four kinds above.
3. Blue Avenger, whose name no other item has, gives the same figure as before.
4. The overlay's lines, joined, are "Cost to make: can't be priced, since several items share its name". The panel says
   "Blue Moon (+1): can't be priced, since several items share its name."
5. `leafpeek price "Blue Moon" --id 1032011 --stats Evasion+4` prints that reason and no cost, and exits with 1. Without `--id` it
   still lists the IDs and exits with 2.
6. A clean Blue Moon earring still gives `Clean`.
7. An item listed twice with one ID, in one category or in two, is not "several items": it still gets a figure.
8. For a shared name, `judge` looks up no price and starts no cost calculation.
9. The design and the two capability records say the rule.

Two existing tests expect Blue Moon's missing scroll prices to be named, and change with the rule:
`test_blue_moon_needs_its_type` and `test_a_name_several_differing_items_share_needs_an_id`.

## Risks

- **A figure is withheld that was right**, when only one of the items is ever sold. Accepted: the listings cannot show it.
- **A new table version can add shared names.** The rule follows the table, so they are covered with no change.
- **Assumption:** a shop row shows no "(M)" or "(F)". `docs/recordings.md:363` says so, and the two Dark Shadow listings were read
  without one. No recorded row of the other names was looked at.
