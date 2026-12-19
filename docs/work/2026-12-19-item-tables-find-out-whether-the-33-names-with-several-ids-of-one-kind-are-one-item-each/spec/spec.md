# Spec: are the 33 shared names one item each?

**Decision (2026-12-19, by the orchestrator): option B.** The item table keeps one answer for a name: that the records of its IDs agree in
everything OSMS says of them. Equipment is left out, and no percent changes.

- This is so for 14 of the 33 names, Red Potion, Blue Potion and Elixir among them. The web page stops saying that their prices can be
  of different items.
- **Why:** the sentence went on the page on 2026-12-19, and for the three potions it is now shown to be needless. Option C rests on marks
  nobody has explained. Option D takes labels away without a shown reason.

## Capability changes

- `plugins/market-analyzer`: the web page's sentence goes for 14 names. The percent labels stay as they are.
- No taxonomy term changes.

## Problem

`equipment.shared` (`leafpeek/tables/equipment.py:111`) answers "not known" for 33 names, since the tables hold only their name, category
and sub-category. The answer is used in two places:

- **The percent label** (`leafpeek/plugins/market_analyzer/main.py:307`) is left out only for "different items", so the 33 keep it.
- **The web page** (`prices.py:113`, `web/index.html:115`) says of the 33 that their prices can be of different items.

### What was compared

OSMS's files were fetched once on 2026-12-19 with the project's own functions, and passed their check.

- **`items.json` and `cash_shop.json` are the same files, byte for byte, as those the shipped tables were made from.** So nothing changed
  for the 115 shared names.
- The generation id is another (`a8fcc99f...`, shipped `fee9af63...`), because `meta.json` and `maps.json` are newer. An update today would
  add one map, 80004900 Lightless Hollow, and change no item and no equipment.

Every field of every ID's record was compared. Two fields say nothing: the ID, and the picture's address, which is made from the ID. The
pictures themselves were not fetched or compared.

### The 33 names

| Group | Names | What differs |
|---|---|---|
| 1. Every field agrees | 14 | nothing |
| 2. Same item, described in other words | 2 | the wording |
| 3. Different letters, all quest items | 2 | whom the letter is for |
| 4. All IDs but one are marked as a quest item or not tradeable | 4 | see below |
| 5. One ID is marked as limited in time | 4 | that mark only |
| 6. Cash Shop items | 7 | see below |

**Group 1: every field agrees (14)**

| Name | IDs | What the records say, the same for each ID |
|---|---|---|
| Red Potion | 2000000, 2000007 | price 5, restores 100 HP |
| Blue Potion | 2000003, 2000008 | price 22, restores 200 MP |
| Elixir | 2000004, 2000011 | price 500, restores 35% of HP and MP, cooldown 30 |
| Compensation Box | 2430053 to 2430057 | price 1, `notSale`, `timeLimited`, stack of 1 |
| Maple Leaf | 4031134, 4031151 | price 1, `quest`, `tradeBlock`, `timeLimited`, stack of 100 |
| Dark Marble | 4031017, 4031019, 4031021, 4031023 | `quest`, no price |
| The Proof of a Hero | 4031018, 4031020, 4031022, 4031024 | `quest`, no price |
| Encrypted Document | 4031131, 4031132 | price 1, `quest` |
| Old Ring | 4031100, 4031101, 4031102 | price 1, `quest` |
| Omok Table | 4031046, 4031049, 4031052, 4031055, 4031058, 4031061 | price 1, `quest` |
| Omok Piece: Slime | 4031047, 4031050, 4031053 | price 1, `quest` |
| Omok Piece: Mushroom | 4031048, 4031057, 4031060 | price 1, `quest` |
| Omok Piece: Pig | 4031051, 4031056, 4031062 | price 1, `quest` |
| Omok Piece: Octopus | 4031054, 4031059, 4031063 | price 1, `quest` |

**Groups 2 to 5 (12)**

| Group | Name | Field | Values |
|---|---|---|---|
| 2 | Nependeath Seed | description | 4000035 "A seed cut out of a Nependeath...", 4000099 "A seed cut from a Nependeath...". Price 42 and stack of 200 for both |
| 2 | Dark Nependeath Seed | description | 4000038 and 4000108, reworded in the same way. Price 47 and stack of 200 for both |
| 3 | Dances with Balrog's Letter | description | 4031013 is for the Warrior Job Instructor, 4031090 for Lewis. Both `quest` |
| 3 | Lewis's Letter | description | 4031089 is for Dances with Balrog, 4031091 for Chief Stan. Both `quest` |
| 4 | Jr. Sentinel Shellpiece | `quest`, price, description | 4000000: quest item, no price. 4000067: no mark, price 26. Reworded |
| 4 | Old Gold Watch | `quest`, price | 4031006: quest item, no price. 4001005: no mark, price 1 |
| 4 | Lie Detector Test | `tradeBlock`, `quest`, `timeLimited`, price, description | 2190000: `tradeBlock`, price 5000. 2190001: `tradeBlock`, `quest`, `timeLimited`, no price. 2190002: `timeLimited`, price 1, and a wait of 1 hour where the others say 2 minutes |
| 4 | The Red Relaxer | `tradeBlock`, description | 3010002: `tradeBlock`, 30 HP every 10 seconds. 3015007: no `tradeBlock`, 35 MP every 10 seconds |
| 5 | Lemon | `timeLimited` | 2010005 no, 2010008 yes |
| 5 | Cake | `timeLimited` | 2020002 no, 2020023 yes |
| 5 | Pet Food | `timeLimited` | 2120000 no, 2120001 yes |
| 5 | Return Scroll - Nearest Town | `timeLimited` | 2030000 no, 2030011 yes |

**Group 6: Cash Shop items (7)**

| Name | Field | Values |
|---|---|---|
| Super Megaphone | description | 5070001 from level 10, 5070011 from level 15 |
| Item Megaphone | description | 5070006 from level 10, 5070026 from level 15 |
| Double Item Megaphone | description | 5070016 from level 10, 5070116 from level 15 |
| Megaphone | description, count, days, price | 5070000 and 5070020: 1 piece, 90 days, 350. 5070010 and 5070030: 20 pieces, 30 days, no price. The first of each pair is from level 10, the second from level 15 |
| Regular Store Permit | price | 5140000 1500, 5140006 100 |
| Husky | `life`, description | 5000006 7, 5000021 30. Reworded |
| Snail | `life`, `limited_life`, description | 5000054: 30 and 18000. 5000033 and 5000034: neither, and they "cannot have [their] magic duration extended" |

### The check of the method

- **The 12 names of different items** differ as expected. Eleven are in two categories, with other fields to match (Leaf has a price and a
  stack size as an Etc item, and neither as a hat). Snowman is a pet and a weather effect.
- **The 10 Lesser scrolls** agree in everything a buyer sees. One field differs in all ten: the second ID has `accountSharable`, which
  the update already knows not to be an effect (`NOT_EFFECTS`). So "every field agrees" would not find them, and their own rule must stay.
- **Equipment must be left out of such a rule.** For 39 of the 60 equipment names every field agrees too. All 39 are Cash Shop items, and
  36 have an empty description: the records agree because they say almost nothing.

### Does a field say whether players can sell an item?

**Partly, and not safely enough to build on.** OSMS does not explain its fields. What they mean is taken from their names.

- `tradeBlock` (72 items), `quest` (175) and `pquest` (11) look like marks for items that cannot be traded. For `pquest` the owner's
  notes agree: Coupon and Pass are untradeable.
- **None of the marks is on any of the 274 names seen in recorded shops.** 97 of those are Use, Etc or Setup items, and 351 of the 1,211
  such items in OSMS have a mark. This supports the reading but does not prove it: marked items may only be rare.
- **A missing mark proves nothing.** Amorian Relaxer and Warrior Throne say "Cannot be traded or dropped" and have no `tradeBlock`, only
  `notSale`.
- `notSale` and `timeLimited` do not settle it. Aurora Stamp, Compensation Box and others have them, and nothing says if players can sell
  them.
- The Cash Shop's records have no such field. Players do sell Cash Shop items: 48 of the 274 names are sold only there.

If the marks mean what they seem to, a shop row of the 4 names in group 4 can only be one item, and the 2 letters in group 3 are never in a
shop.

### The answer

- **16 are one item to a buyer**, as far as the data shows: groups 1 and 2.
- **17 differ in some field.** For 6 of them (groups 3 and 4) the marks suggest that at most one ID can be in a shop.
- **11 stay open:** groups 5 and 6. The records differ, and nothing says if both can be sold, or that buyers pay differently.
- **None is shown to be items that a player would price differently in a shop.** Husky, Snail and Megaphone come nearest.

## Goals

- The web page does not warn of different items where the source shows no difference.
- The rule is worked out from the source at each update, with no list of names kept by hand.

## Non-goals

- Taking the percent from any of the 33. The data does not show a reason to.
- Keeping prices, descriptions, marks or pictures in the tables (`docs/game-data.md`).
- The 60 equipment names, whose records say too little.
- Deciding which items players can sell.

## Design

### The options

| | Percent label | Sentence on the web page | Cost |
|---|---|---|---|
| A. Change nothing | as today | 105 names | none |
| **B. Keep "every field agrees"** (chosen) | as today | 91 names: goes for the 14 of group 1 | one mark in the item table, one rule in the update |
| C. B, and leave out IDs marked `quest`, `pquest` or `tradeBlock` | as today | 85 names: goes for groups 3 and 4 too | as B, and it rests on marks nobody has explained |
| D. Take the label from names whose records differ | lost for up to 19 names | as B | percents lost with no shown reason |

**For B.** The sentence is misleading today for the three potions, which are among the most traded items. The rule needs no judgement about
what a field means: any difference at all leaves the answer at "not known".

**What B is worth is small.** Of the 14 names, only the three potions carry no mark at all. The other 11 are probably never or hardly ever in
a shop, so in practice the page changes for those three. If that is not worth a change to the tables, A is a sound choice: no label is known to be wrong.

**Against C.** It settles 6 more names that are hardly ever in a shop, or never, and a mark can be missing, as the two chairs show.

**Against D.** It breaks the limit that a name loses its percent only when the data shows items that a player would price differently.

### The rule in option B

- `build` (`leafpeek/tools/tables.py:187`) compares the whole records of a name's IDs, without the ID and the picture's address. A field
  OSMS adds later is compared too, so a new difference is noticed without a change here.
- It looks only at names whose IDs are all in one category and one sub-category, and are not equipment.
- Where all agree, each of the name's records in the item table gets the mark `one_item`, and none of the fields. A record without it says
  nothing.
- `equipment.shared` gives "one item" for such a name. The rules for scrolls and for two categories come first, as today.
- `docs/game-data.md`, the tables' own text on what was changed from OSMS's files, `docs/design.md` (line 1897 on) and the capability's
  gaps say so.

The tables can be made from the files already fetched (`tables update --from`), with no second fetch. That also brings in the one new map
and the new generation id.

## Acceptance criteria

1. `equipment.shared` gives "one item" for exactly 24 of the 55 names that are not equipment alone: the 10 scrolls and the 14 of group 1.
   It gives "different items" for the same 12 as today, and "not known" for the other 19.
2. The web page's data says that prices can be of different items for 91 names (105 today). Lemon, Nependeath Seed, Leaf and Blue Moon are
   among them; Red Potion, Blue Potion and Elixir are not.
3. Every name that gets a percent label today still gets it, and the 12 still get none.
4. An update from made-up files gives "not known" when two IDs of a name differ in any one field, one the tables do not otherwise use
   included, and "one item" when only the ID and the picture's address differ.
5. An update gives no "one item" to two pieces of equipment whose records agree.
6. No price, description, mark or picture address of these items is in the shipped tables.
7. Beside the new answers, the updated tables differ from today's only in map 80004900 and the text about their source.

## Risks

- **Records that agree are not proof.** The game could treat the two IDs differently in a way OSMS does not list, or draw them
  differently. The page would then leave out a sentence that was right. The percent is the same either way.
- **The label can still be wrong for the 11 open names,** as today. None of them is in the recorded listings.
- **A later OSMS file can change the answer** for a name, by adding a field to one ID. The update's list of changes shows it.
