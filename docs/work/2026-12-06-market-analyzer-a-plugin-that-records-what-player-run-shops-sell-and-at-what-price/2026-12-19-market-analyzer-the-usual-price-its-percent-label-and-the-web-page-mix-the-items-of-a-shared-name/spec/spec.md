# Spec: no percent label for a name that can be several different items, and the web page says so

**Waiting for the orchestrator's decision** on the rule (Design, "The choices"). No code is changed yet.

## Capability changes

- `plugins/market-analyzer`: a shop row gets no percent label when its name can be several different items, and the web page says
  that such a name's prices can be of different items.

No taxonomy term changes.

## Problem

A shop row shows a name and no more. `prices.usual` (`leafpeek/plugins/market_analyzer/prices.py:52`) takes every listing and sale of
that name, whichever item it is. The percent label (`main.py:302`) and the web page (`prices.item`, `prices.py:104`) rest on it.

All counts were made on 2026-12-19 from this repository's tables and, read-only, the owner's learned items and Market Analyzer
database.

### The 55 names

115 names belong to several IDs. 60 are equipment only, and their rows get no label (`main.py:304`). The other 55:

| Kind | Names | Decided by |
|---|---|---|
| one item to the player | 10 | `equipment.json`: both IDs of the scroll have the same kind, success rate, destroy rate and effect |
| really different items | 12 | `items.json`: 11 are in two categories, and Snowman is a pet and a weather effect |
| not known | 33 | nothing: `items.json` has only the name, category and sub-category, and they are the same for every ID |

- **One item (10):** the Lesser scrolls for Earring Crit. Damage, Earring Evasion, Topwear DEF, Bottomwear DEF, Gloves Attack, Gloves
  Magic Attack, and Overall Armor STR, DEX, INT and LUK.
- **Different (12):** Hero's Gladius, Leaf, Free Spirit, Pepe Beak, Maplemas Wreath, Moon Bunny's Rice Cake, GM's Blessing of Wind,
  Inkwell's Blessing, Red Snail Invasion, Orange Mushroom Invasion, Ribbon Pig Invasion, Snowman.
- **Not known, Use (9):** Red Potion, Blue Potion, Elixir, Lemon, Cake, Pet Food, Return Scroll - Nearest Town, Lie Detector Test,
  Compensation Box.
- **Not known, Etc (16):** Jr. Sentinel Shellpiece, Nependeath Seed, Dark Nependeath Seed, Old Gold Watch, Old Ring, Maple Leaf, Dark
  Marble, The Proof of a Hero, Encrypted Document, Dances with Balrog's Letter, Lewis's Letter, Omok Table, and the Omok Pieces
  Slime, Mushroom, Pig and Octopus.
- **Not known, Cash and Setup (8):** Megaphone, Super Megaphone, Item Megaphone, Double Item Megaphone, Husky, Snail, Regular Store
  Permit, The Red Relaxer.

The known pictures do not help. 8 of the 55 names have a shipped picture and 2 (Elixir, Lie Detector Test) a learned one, one
picture each, kept by name and not by ID. The tables do not say either which items players can sell.

### In the recorded listings

The database has 63 visits, with listings of 274 names, from 2026-12-08 to 2026-12-14. 3 of the 55 names are in it:

| Name | Shops | Prices |
|---|---|---|
| Blue Potion | 2 | 212, and 210 (sold) |
| Elixir | 2 | 850, and 850 (sold) |
| Gloves Attack Scroll: Lesser | 1 | 449,999 |

- None has prices in separate groups. Two listings are too few to show that there are none.
- None would have got a label, at any moment and however far back the market price looks: that takes 3 other shops, or 10 sales.
- Only 5 names that are not equipment were seen in 3 shops at all, none of them shared.

### Every one of the 55 can get a label today

Tried with a drawn shop row for each name, read by the real reader, and invented listings in 3 shops: all 55 got a label.

The 11 names in two categories get no category from the reader (`player_shop.py:358`), so the check for "Equip" at `main.py:304`
lets them through. Among them are Hero's Gladius and the four names shared with Cash Shop equipment (Leaf, Free Spirit, Pepe Beak,
Maplemas Wreath).

Invented example, Leaf: three shops list the Etc item at 100, 110 and 120, and three the cash hat at 900,000, 925,000 and 950,000.

- The usual price is 925,000.
- A row that asks 110 for the Etc item, its normal price, is labelled **-100%** and counted as a good deal.
- A row that asks 900,000 for the Etc item is labelled **-3%**, nearly a normal price.

### The web page

For such a name it shows one usual price, the averages, the history and the listings with "vs usual", all mixed. The only sign is
that the ID after the name is missing (`web/index.html:108`).

## Goals

- No percent label rests on another item's prices.
- A name whose IDs are shown to be one item keeps its label.
- The web page says when its prices can be of different items.

## Non-goals

- Telling the listings of one name apart. The item that records a hovered listing
  (`2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-so-clean-and-scrolled-listings-can-be-told`) could.
- The cost to make. Of the shared names it looks up only the 10 scrolls, each one item.
- What the store keeps, and the reader's category for a name in two categories.

## Design

### The choices

| | Label kept | Label lost | What can still be wrong |
|---|---|---|---|
| **a. only where a table shows one item** (proposed) | the 10 scrolls | 45 names: 12 different, 33 not known | nothing the tables can show |
| b. unless a table shows different items | the 10 scrolls and the 33 not known | the 12 different | a wrong percent for any of the 33 that is really two items |
| c. as a, with a list kept by hand of names the owner confirms | the 10 and those on the list | the rest | a mistake in the list |

**Which error is worse.** A wrong label looks as certain as a right one, and the player can pay by it. A missing label looks like
any item not yet seen in 3 shops. The item this one comes from was decided the same way: a wrong price shown as certain is worse
than none.

**What a costs.** Red Potion, Blue Potion and Elixir lose a label that is right if their IDs are one potion. No label was lost in the
recordings, since none of the 55 reached one.

**How they could get it back.** `leafpeek tables update` already reads OSMS's items.json, whose records have a price and stats for
every item (`tests/osms/items.json` shows the form). It could keep whether the IDs of a name agree in them. That needs a fetch from
the network, and nobody has looked at whether those fields tell the IDs apart, so it is a separate item, which would also
widen this rule.

### The rule (a)

A name is **mixed** when several IDs have it (`items.several`) and they are not all equipment scrolls with the same effect.

- One new function in `leafpeek/tables/equipment.py`, which holds the scrolls. It is decided from the tables, with no list of names.
- `Analyzer._label` gives no label for a mixed name. This also settles Hero's Gladius and the four Cash Shop names: a row without a
  category always has a name in two categories, so it is always mixed.
- The panel's count of good and bad deals leaves such rows out, as it does every row without a label. It gives no reason.
- `prices.item` says whether the name is mixed. The page then shows one sentence under "Usual price: ..." (`web/index.html:114`):
  **"Several of the game's items have this name, and a shop's list does not say which one is sold, so these prices can be of
  different items."**
- The sentence shows for 105 names: these 45 and the 60 of equipment. The history, the numbers and "vs usual" stay.

Estimated size: about 15 lines of code in 4 files (`equipment.py`, `main.py`, `prices.py`, `web/index.html`), and tests.

### Documents

`docs/design.md` (beside the rule for the cost to make), the gaps of `plugins/market-analyzer`, the Market Analyzer's part of
`README.md`, `docs/plugins.md`, and a release note. `docs/compatibility.md` is not touched: no system, window size or reader's limit
changes.

## Acceptance criteria

With listings of the name at one price in 3 other shops, and a row for sale:

1. Each of the 45 names gets no label. The test takes the names from the tables, and checks that Red Potion, Snowman, Leaf and
   Hero's Gladius are among them.
2. Each of the 10 scroll names still gets its label, and so does Opal, whose name no other item has.
3. A drawn Hero's Gladius row, read by the reader, has no category and gets no label. Today it gets one.
4. An item listed twice in the table with one ID keeps its label.
5. A scroll name that an item which is not a scroll also has gets no label.
6. The panel counts no good or bad deal for a row of a mixed name.
7. The page's data says that Red Potion and Blue Moon are mixed, and that Opal and Gloves Attack Scroll: Lesser are not. Its usual
   price, history and listings are the same as before for all four.
8. The page shows the sentence for Red Potion and not for Opal.
9. The design and the capability record say the rule.

One existing test expects a label on a Red Potion row and needs another item: `test_the_other_rows_labels_are_unchanged`
(`tests/test_market_scroll_overlay.py`).

## Risks

- **A right label is withheld** for any of the 33 that is one item. Accepted under a, for the reason above.
- **A player may wonder why Red Potion has no label.** The web page says why; the overlay does not.
- **"vs usual" on the page can still be far off for a mixed name.** The sentence stands above it. Leaving the column empty for
  these names would be one more line, if wanted.
- **A new table version can add shared names.** The rule follows the tables.
