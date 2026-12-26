# Spec: a shop row's icon as a second way to know its item

Measured on 25 December 2026. **Recommendation: do not build it.** The letters still in sight beside a cover give about 16 times as many rows (Design).

## Capability changes

None.

## Problem

The owner's thought: the mouse covers an icon less often than a name. **That is true, but it seldom helps.** What covers most is an item's description, which opens to the right of the mouse. It covers names and prices together, and a row needs its price too.

**Looked at:** every stored picture with a shop. Player shops: 495 of Chrome's pictures (80 visits, typically half a second apart) and 1,877 of the Mac's own, mostly of a few shops. NPC shops: 744 of the Mac's own. The cut-out rows in `tests/fixtures` all show their names, so they say nothing about covers.

### 1. What covers what, in player shops

| | Chrome | Mac |
|---|---|---|
| Rows with an item | 2,304 | 11,254 |
| **Not read** | **603** | **1,152** |
| covered by a description / the hand / another window | 283 / 208 / 112 | 806 / 344 / 2 |
| Name unread, icon free | 270 | 268 |
| Name read, icon covered | 40 | 111 |
| Both lost | 153 | 569 |
| Neither lost (the price is, or once the count) | 140 | 204 |
| **Only the name missing, price and count read** | **152** | **56** |
| of these, icon free | 115 | 44 |
| **of these, the icon names one item** | **25** | **15** |
| of these, not read earlier in the visit | 3 | 0 |

- "Another window" is mostly the one for putting an item up for sale in one's own shop.
- Most free icons that name nothing are equipment scrolls: 74 of the 115, and 29 of the 44.
- The 25 and 15 assume that LeafPeek knows the icon of every item seen in any stored picture. Knowing only those of the other shops, it is 17 and 0.

**NPC shops** (Mac only): 1,698 rows not read. In 138 only the name is missing, and in 127 of them the icon is exactly that of one item read elsewhere. Chrome's pictures have no covered NPC row.

### 2. At the end of a visit

- **Chrome:** 692 places in a list, on a page that is known. In 47 the name was never read. In 28 of those the price or the count was never read either. **The icon would have given 2 whole rows**; the letters in sight name 17.
- **Mac:** 116 places, and every name was read at some time.
- LeafPeek sees more pictures in play than were stored, so fewer rows should stay unknown there.

**The row under the mouse** did not read in 108 of Chrome's pictures where its description did. The name was missing in 45, and in 12 of them it had not been read before. There **the description itself says the name**, so the icon adds nothing to the "checked already" line. For the labels the price is missing in most.

### 3. Can an icon name an item?

- **The same item always has the same icon.** On the Mac each of 69 items had exactly one, over 10,417 rows. In Chrome's pictures no row for sale was off in even one pixel by the inventory's measure (243 items). A sold row's icon is the computed paler one, within 1 step of colour. The count never reaches the part compared.
- **Many items share one.** 550 of the table's 5,386 IDs do, in 124 groups; 218 of them are equipment scrolls. Of the rows on record 22% (Chrome) and 16% (Mac) are of such items.
- **Some differ by very little.** Of the 288 pixels compared, Black Green-Lined and Black Blue-Lined Shoes differ in 8, Yellow Shades and Black Sunglasses in 28. The inventory's limit in a browser's pictures is 30.
- **So a browser's icon can name the wrong item.** Naming each shop's rows by the icons of all other shops: 181 right, **3 wrong**, 405 without a name. All 3 are those two pairs, where only the other item's icon was known. On the Mac, where colours are exact, none was wrong.

### 4. Where the icons would come from

- **Those LeafPeek ships** cover 37 of the 345 items in Chrome's pictures, and 13 of the Mac's 69. A player's shop also draws them at one of three columns, not always where the inventory does.
- **Learned from rows whose name reads:** works, but only for items seen before. It named 181 of 589.
- **OSMS's icons:** none is stored here and none was downloaded, so whether they equal the game's pixels once drawn **is not known**. The item on the inventory measured about 98% on six items, without their place in the slot. Design section 11 says that no name depends on them; that would have to change.

### 5. Both together

A warning would have found nothing. In 589 rows of Chrome's and 102 of the Mac's (each item once a shop) no name was misread. The only 3 disagreements were the icon's mistakes.

## Goals

The owner can decide with these numbers whether anything is built.

## Non-goals

- The inventory, which has no names to read. It keeps its item of 6 December.
- Changing how the scroll tiers are told by their icon today.
- Reading through a description's see-through box. It was seen, not measured.

## Design

**Do not name rows by their icon, and do not warn by it.** Gain: 3 rows of 603 that were not known already. Cost: a store of icons, a rule for near and shared ones, and a new way to be wrong.

**Better, as an item of its own: use the letters still in sight.** Today a line that something covers is read only when it is certainly complete (`_complete`, `leafpeek/builtin/player_shop.py`). Yet "Adamantium Tower Shie" can be only one item, and "1 for 15,999 m" only one price.

- **The name** counts when exactly one item of the table begins with the whole letters in sight. For an equipment scroll whose kind is certain, the icon says the tier, as today.
- **The price** counts once the "m" of "mesos" is whole.

| Rows gained | Chrome, of 603 | not read whole before | Mac, of 1,152 |
|---|---|---|---|
| By the icon | 25 | 3 | 15 |
| By the name's letters | 143 | 55 | 56 |
| **By the letters of name and price** | **390** | **136** | **260** |
| With the icon as well | 394 | 136 | 260 |

**Tried for mistakes:** 286 names covered from every third column on, and 568 prices from every second: 14,300 and 35,959 tries, none wrong. Of the names given in the table above, 24 could not be checked, since the row never read. In NPC shops the letters would give the name and the price of 698 of the 1,698 rows; their counts were not looked at.

**If the owner still wants the icon,** then only in LeafPeek's own capture, by exact colours, learned from rows whose name reads, and never for a shared icon.

## Acceptance criteria

1. The owner has chosen: nothing, the letters, or the icon.
2. For "nothing" or "the letters" this item is discarded with that reason, and no code of it exists. For "the letters" a new item has the rule and the numbers above.
3. For "the icon" this spec is revised first: it names the source of the icons, and a test in which each of the two near pairs above gets no name while only the other item's icon is known.

## Risks

- **Few shops.** The Mac's pictures show few different ones, and Chrome's are of one day. The shares can differ elsewhere.
- **The icon's gain is counted high** (every icon known), so the real one is smaller.
- **A new item that the table lacks** could be taken for the one item that begins the same. This is a risk of the letters, and of shortened names today.
- **The measuring scripts were not kept.** The rules for letters are trials, not finished code.
